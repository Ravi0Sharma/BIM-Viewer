"""Durable request correlation and a separate observation for every job attempt."""
from contextlib import contextmanager

from workspace.core.observability import RequestTrace
from workspace.jobs.queue import LostLease, owns


@contextmanager
def analysis_trace(database, job_id, token):
    with database.transaction() as session:
        job = owns(session, job_id, token)
        trace = RequestTrace(workflow=job.type, job_id=job_id, building_id=job.building_id,
                             attempt=job.attempts, parent_trace_id=job.payload.get('traceId'),
                             trace_context=job.payload.get('traceContext'))
        job.result = {**(job.result or {}), 'traceId': trace.trace_id,
                      'traceAttempts': [*(job.result or {}).get('traceAttempts', []),
                                        {'attempt': job.attempts, **trace.context}]}
    status = 'failed'
    try:
        yield trace
        status = 'completed'
    except LostLease:
        status = 'interrupted'
        raise
    finally:
        trace.finish(status)
