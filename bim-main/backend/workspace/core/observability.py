"""Best-effort, content-free request measurements. Never serialize request bodies."""
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import hashlib
import json
import logging
import math
import os
from pathlib import Path
import re
import time
import threading
import uuid


logger = logging.getLogger('workspace.chat.trace')
_client = None
_tracer_provider = None
_client_lock = threading.Lock()
_SPANS = {'scope', 'capture', 'planning', 'retrieval', 'tool', 'generation', 'citation-validation', 'persist'}
_MARKS = {'provider_first_token', 'user_first_token'}
_COUNTS = {'citation_count', 'image_bytes', 'image_pixels', 'provider_attempts', 'provider_calls', 'tool_count', 'batch_index', 'attempt'}
_FLAGS = {'cached', 'image_sent', 'citation_fallback'}
_LABELS = {
    'route': {'sources', 'openai', 'calculation', 'records', 'mixed', 'geometry'},
    'status': {'completed', 'failed', 'incomplete', 'interrupted', 'rejected'},
    'visual_kind': {'model', 'drawing'},
    'workflow': {'chat', 'model-analysis', 'analysis-request', 'report-analysis', 'report-batch', 'drawing-to-model'},
}
_IDENTITIES = {'request_id', 'conversation_id', 'message_id', 'building_id', 'visual_context_id', 'job_id', 'model_id'}


def _export_failed():
    # No exception messages: SDK failures may embed endpoint headers or bodies.
    try:
        logger.warning('workspace_chat_trace_export_failed')
    except Exception:
        pass


def langfuse_client():
    """Lazy, process-local SDK. No account or network is needed when disabled."""
    global _client, _tracer_provider
    if os.getenv('WORKSPACE_TRACE_LANGFUSE') != '1':
        return None
    with _client_lock:
        if _client is None:
            if not all(os.getenv(key) for key in ('LANGFUSE_PUBLIC_KEY', 'LANGFUSE_SECRET_KEY', 'LANGFUSE_BASE_URL')):
                raise ValueError('Set LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY and LANGFUSE_BASE_URL')
            from langfuse import Langfuse
            # A private provider prevents other libraries' spans being exported.
            from opentelemetry.sdk.trace import TracerProvider
            provider = TracerProvider()
            try:
                _client = Langfuse(timeout=5, tracer_provider=provider,
                                   should_export_span=lambda span: span.instrumentation_scope.name == 'langfuse-sdk')
            except Exception:
                provider.shutdown()
                raise
            _tracer_provider = provider
        return _client


def shutdown_langfuse():
    """Drain background exports at process exit, never in the request path."""
    global _client, _tracer_provider
    with _client_lock:
        client, _client = _client, None
        provider, _tracer_provider = _tracer_provider, None
    if client is not None:
        try:
            client.shutdown()
        except Exception:
            _export_failed()
    if provider is not None:
        try:
            provider.shutdown()
        except Exception:
            _export_failed()


def score_trace(trace_id, *, correctness=None, source_support=None, observation_id=None):
    """Operator-reviewed scores, not a claim of automatic factual validation."""
    if not re.fullmatch('[0-9a-f]{32}', trace_id):
        raise ValueError('Expected a 32-character lowercase trace ID')
    if observation_id is not None and not re.fullmatch('[0-9a-f]{16}', observation_id):
        raise ValueError('Expected a 16-character lowercase observation ID')
    scores = {name: value for name, value in
              (('correctness', correctness), ('source_support', source_support)) if value is not None}
    if not scores or any(type(value) not in (int, float) or not 0 <= value <= 1 for value in scores.values()):
        raise ValueError('Provide correctness and/or source_support between 0 and 1')
    client = langfuse_client()
    if client is None:
        raise ValueError('Set WORKSPACE_TRACE_LANGFUSE=1 to export scores')
    for name, value in scores.items():
        client.create_score(trace_id=trace_id, name=name, value=value, data_type='NUMERIC',
                            **({'observation_id': observation_id} if observation_id else {}),
                            score_id=hashlib.sha256(f'{trace_id}:{name}{":" + observation_id if observation_id else ""}'.encode()).hexdigest(),
                            metadata={'method': 'operator-reviewed'})


def verify_trace(trace_id, *, since=None):
    """Read back a delivered trace; never print its inputs, outputs or SDK errors."""
    if not re.fullmatch('[0-9a-f]{32}', trace_id):
        raise ValueError('Expected a 32-character lowercase trace ID')
    client = langfuse_client()
    if client is None:
        raise ValueError('Tracing is disabled')
    until = datetime.now(timezone.utc)
    since = datetime.fromisoformat(since) if since else until - timedelta(days=1)
    if since.tzinfo is None:
        since = since.replace(tzinfo=timezone.utc)
    observations, cursor = [], None
    while True:
        page = client.api.observations.get_many(trace_id=trace_id, fields='core,basic,usage',
            from_start_time=since, to_start_time=until, limit=100, cursor=cursor,
            request_options={'max_retries': 0, 'timeout_in_seconds': 10})
        observations.extend(page.data)
        cursor = page.meta.cursor
        if not cursor:
            break
    if not observations:
        raise ValueError('No observations received yet')
    generations = []
    for observation in observations:
        if observation.type == 'GENERATION':
            usage = observation.usage_details or None
            costs = observation.cost_details or None
            # A trace total of zero alone does not prove known zero cost.
            generations.append({'observation_id': observation.id, 'usage': usage,
                                'cost': costs, 'cost_known': bool(costs)})
    return {'trace_id': trace_id, 'received_observations': len(observations),
            'generations': generations, 'url': client.get_trace_url(trace_id=trace_id)}


def _safe_metadata(values):
    """Explicit schema: even an accidental prompt= or api_key= is discarded."""
    clean = {}
    for key, value in values.items():
        if key in _COUNTS and type(value) is int and value >= 0:
            clean[key] = value
        elif key in _FLAGS and type(value) is bool:
            clean[key] = value
        elif key in _LABELS and isinstance(value, str) and value in _LABELS[key]:
            clean[key] = value
        elif key in _IDENTITIES and isinstance(value, str):
            # IDs can be client supplied. Correlate them without exporting their text.
            clean[key + '_hash'] = hashlib.sha256(value.encode()).hexdigest()
        elif key == 'parent_trace_id' and isinstance(value, str) and re.fullmatch('[0-9a-f]{32}', value):
            clean[key] = value
    return clean


class RequestTrace:
    """One server request, including deterministic answers and cache replays.

    `mark` times are measured from request entry, not the start of generation.
    Export is optional. Missing usage and cost stay null, including local answers.
    """

    def __init__(self, *, clock=None, trace_context=None, **metadata):
        context = trace_context if isinstance(trace_context, dict) else {}
        context = {key: value for key, value in context.items()
                   if key in ('trace_id', 'parent_span_id') and isinstance(value, str)
                   and re.fullmatch('[0-9a-f]{32}' if key == 'trace_id' else '[0-9a-f]{16}', value)
                   and int(value, 16) != 0}
        if 'trace_id' not in context:
            context = {}
        self.trace_id = context.get('trace_id') or uuid.uuid4().hex
        self._clock = clock or time.perf_counter
        self._start = self._clock()
        self._finished = False
        self._remote = None
        self._generation = None
        self._model = metadata.get('model_id')
        self.record = {'schema_version': 1, 'trace_id': self.trace_id,
                       'started_at': datetime.now(timezone.utc).isoformat(),
                       'metadata': _safe_metadata(metadata), 'spans': [], 'marks_ms': {},
                       'usage': None, 'cost': None, 'total_ms': None}
        if os.getenv('WORKSPACE_TRACE_LANGFUSE') == '1':
            try:
                self._remote = langfuse_client().start_observation(
                    name='workspace-' + self.record['metadata'].get('workflow', 'chat'),
                    trace_context={**context, 'trace_id': self.trace_id}, metadata=self.record['metadata'])
                self.record['observation_id'] = getattr(self._remote, 'id', None)
                self.record['parent_span_id'] = context.get('parent_span_id')
            except Exception:
                self._export_failed()

    @property
    def context(self):
        context = {'trace_id': self.trace_id}
        span_id = getattr(self._remote, 'id', None)
        if isinstance(span_id, str) and re.fullmatch('[0-9a-f]{16}', span_id):
            context['parent_span_id'] = span_id
        return context

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.finish('failed' if exc_type else 'completed')

    def _elapsed(self):
        return round(max(0.0, self._clock() - self._start) * 1000, 3)

    def _export_failed(self):
        _export_failed()

    def set_metadata(self, **values):
        self.record['metadata'].update(_safe_metadata(values))
        if 'model_id' in values:
            self._model = values['model_id']

    def mark(self, name):
        if name not in _MARKS:
            raise ValueError('Unknown trace mark')
        if name in self.record['marks_ms']:
            return
        self.record['marks_ms'][name] = self._elapsed()
        if name == 'provider_first_token' and self._generation is not None:
            try:
                self._generation.update(completion_start_time=datetime.now(timezone.utc))
            except Exception:
                self._export_failed()

    def record_usage(self, usage, *, phase='generation'):
        if usage is None:
            return
        # Responses and Chat Completions expose different names for the same units.
        read = usage.get if isinstance(usage, dict) else lambda key: getattr(usage, key, None)
        if read('input_tokens') is not None:
            usage = {'prompt_tokens': read('input_tokens'), 'completion_tokens': read('output_tokens'),
                     'total_tokens': read('total_tokens'), 'prompt_tokens_details': read('input_tokens_details')}
        values = usage if isinstance(usage, dict) else {
            key: getattr(usage, key, None) for key in ('prompt_tokens', 'completion_tokens', 'total_tokens')}
        clean = {target: values[source] for source, target in
                 (('prompt_tokens', 'input'), ('completion_tokens', 'output'), ('total_tokens', 'total'))
                 if type(values.get(source)) is int and values[source] >= 0}
        details = values.get('prompt_tokens_details') if isinstance(usage, dict) else getattr(usage, 'prompt_tokens_details', None)
        cached = details.get('cached_tokens') if isinstance(details, dict) else getattr(details, 'cached_tokens', None)
        if type(cached) is int and 'input' in clean and 0 <= cached <= clean['input']:
            # Langfuse flat usage buckets must be exclusive, unlike OpenAI totals.
            clean['input'] -= cached
            clean['input_cached_tokens'] = cached
        if clean:
            if phase == 'planning':
                self.record['planning_usage'] = clean
                return
            self.record['usage'] = clean
            self._record_cost(clean)
            if self._generation is not None:
                try:
                    self._generation.update(usage_details=clean)
                except Exception:
                    self._export_failed()

    def _record_cost(self, usage):
        """Optional operator-supplied price; no guessed prices or token estimates."""
        self.record['cost'] = None
        if self._model != os.getenv('WORKSPACE_TRACE_PRICE_MODEL') or not self._model:
            return
        try:
            version = os.environ['WORKSPACE_TRACE_PRICE_VERSION']
            if not re.fullmatch('[A-Za-z0-9._-]{1,64}', version):
                return
            rates = {kind: float(os.environ['WORKSPACE_TRACE_PRICE_' + kind.upper() + '_USD_PER_MILLION'])
                     for kind in ('input', 'output')}
            if usage.get('input_cached_tokens'):
                rates['input_cached_tokens'] = float(os.environ['WORKSPACE_TRACE_PRICE_CACHED_INPUT_USD_PER_MILLION'])
            if not all(math.isfinite(value) and value >= 0 for value in rates.values()):
                return
            costs = {kind: usage[kind] * rate / 1_000_000 for kind, rate in rates.items()}
            if not all(math.isfinite(value) for value in costs.values()) or not math.isfinite(sum(costs.values())):
                return
        except (KeyError, ValueError, TypeError, OverflowError):
            return
        self.record['cost'] = {**costs, 'total': sum(costs.values()), 'currency': 'USD',
                               'pricing_version': version, 'method': 'configured-token-rates'}
        if self._generation is not None:
            try:
                self._generation.update(cost_details={**costs, 'total': sum(costs.values())})
            except Exception:
                self._export_failed()

    @contextmanager
    def span(self, name):
        if name not in _SPANS:
            raise ValueError('Unknown trace span')
        started = self._elapsed()
        status, remote = 'completed', None
        if self._remote is not None:
            try:
                remote = self._remote.start_observation(name=name,
                    as_type='generation' if name == 'generation' else 'span',
                    **({'model': self._model} if name == 'generation' and self._model else {}))
                if name == 'generation':
                    self._generation = remote
            except Exception:
                self._export_failed()
        try:
            yield
        except BaseException:
            status = 'failed'
            raise
        finally:
            measurement = {'name': name, 'start_ms': started,
                           'duration_ms': round(max(0, self._elapsed() - started), 3), 'status': status}
            self.record['spans'].append(measurement)
            if remote is not None:
                try:
                    remote.update(metadata=measurement, level='ERROR' if status == 'failed' else 'DEFAULT',
                                  status_message=status)
                except Exception:
                    self._export_failed()
                finally:
                    try:
                        remote.end()
                    except Exception:
                        self._export_failed()
            if name == 'generation':
                self._generation = None

    def finish(self, status='completed'):
        if self._finished:
            return self.record
        self._finished = True
        self.set_metadata(status=status)
        self.record['total_ms'] = self._elapsed()
        # JSON never receives raw exception messages, source text, models or prompts.
        serialized = json.dumps(self.record, ensure_ascii=True, allow_nan=False, separators=(',', ':'))
        try:
            logger.info('workspace_chat_trace %s', serialized)
            filename = os.getenv('WORKSPACE_TRACE_FILE')
            if filename:
                with Path(filename).open('a', encoding='utf-8') as output:
                    output.write(serialized + '\n')
        except Exception:
            self._export_failed()
        if self._remote is not None:
            try:
                self._remote.update(metadata=self.record,
                    level='DEFAULT' if status == 'completed' else 'ERROR' if status == 'failed' else 'WARNING',
                    status_message=self.record['metadata']['status'])
            except Exception:
                self._export_failed()
            finally:
                try:
                    self._remote.end()
                except Exception:
                    self._export_failed()
        return self.record


def main():
    import argparse
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parents[3] / '.env')
    parser = argparse.ArgumentParser(description='Check Langfuse or attach reviewed quality scores; no source text is sent.')
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('check', help='Verify configured project credentials against the selected Langfuse server')
    verify = commands.add_parser('verify', help='Read back a delivered trace and its generation usage/cost')
    verify.add_argument('trace_id')
    verify.add_argument('--since', help='ISO date/time; defaults to the last 24 hours (UTC)')
    score = commands.add_parser('score', help='Queue operator-reviewed scores for an existing trace')
    score.add_argument('trace_id')
    score.add_argument('--correctness', type=float)
    score.add_argument('--source-support', type=float)
    score.add_argument('--observation-id', help='Attach scores to a particular job attempt or batch')
    args = parser.parse_args()
    try:
        if args.command == 'check':
            client = langfuse_client()
            if client is None or not client.auth_check():
                raise ValueError('Langfuse unavailable')
            print('Langfuse project authentication OK.')
        elif args.command == 'verify':
            print(json.dumps(verify_trace(args.trace_id, since=args.since), ensure_ascii=True))
        else:
            score_trace(args.trace_id, correctness=args.correctness, source_support=args.source_support,
                        observation_id=args.observation_id)
            print('Reviewed scores queued. Verify delivery in Langfuse.')
    except Exception:
        # Do not echo SDK exceptions, which may include credentials or URLs.
        print('Langfuse check/export failed. Check enable flag, SDK, keys, base URL and network.')
        return 1
    finally:
        shutdown_langfuse()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
