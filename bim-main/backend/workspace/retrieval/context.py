"""LlamaIndex retrieval over frozen source records, without LLM extraction.

The graph remains the immutable IFC projection. Retrieval collects evidence,
not total counts or physical-impact conclusions. No provider or global Settings
are initialized here. Tokenization reads the vocabulary shipped by LlamaIndex.
"""
from base64 import b64decode
from collections import Counter, defaultdict, deque
from copy import deepcopy
from functools import lru_cache
import hashlib
from importlib.resources import files
import json
import math

from llama_index.core.base.base_retriever import BaseRetriever
from llama_index.core.callbacks import CallbackManager
from llama_index.core.schema import NodeWithScore, QueryBundle, TextNode
import tiktoken

from workspace.models.index import semantic_index
from workspace.retrieval.lexical import lexical_score
from workspace.retrieval.notes import graph_note, note_source, note_topic, object_line, object_notes, prioritize_records
from workspace.retrieval.scope import _about_object, note_versions
from workspace.retrieval.structured import _source, _summary, level_names


CANDIDATE_LIMIT = 240
MAX_SCAN_RECORDS = 500_000
MAX_SCAN_CHARS = 16_000_000
MAX_GRAPH_EDGES = 100_000
MAX_SOURCE_TOKENS = 2400
GRAPH_DEPTH = 6
GRAPH_SEEDS = 8


@lru_cache(maxsize=1)
def _encoding():
    # Load the packaged cl100k vocabulary directly. Calling get_encoding() can
    # download data when a user-defined cache is empty; this path cannot.
    data = files('llama_index.core').joinpath(
        '_static/tiktoken_cache/9b5ad71b2ce5302211f9c61530b329a4922fc6a4').read_bytes()
    if hashlib.sha256(data).hexdigest() != '223921b76ee99bde995b7ff738513eef100fb51d18c93597a113bcffe865b2a7':
        raise RuntimeError('Packaged retrieval tokenizer checksum mismatch')
    ranks = {b64decode(token): int(rank) for token, rank in (line.split() for line in data.splitlines())}
    return tiktoken.Encoding(name='workspace-cl100k', mergeable_ranks=ranks, special_tokens={},
        pat_str=r"'(?i:[sdmt]|ll|ve|re)|[^\r\n\p{L}\p{N}]?+\p{L}++|\p{N}{1,3}+| ?[^\s\p{L}\p{N}]++[\r\n]*+|\s++$|\s*[\r\n]|\s+(?!\S)|\s")


def _json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def count_tokens(text):
    """cl100k source-context tokens; not the entire provider request's usage."""
    return len(_encoding().encode_ordinary(text))


def _identity(source):
    if source.get('kind') == 'entityRevision':
        return _json(['note', source.get('buildingId'), source['entityId'], source['entityRevision']])
    return _json([source.get('buildingId'), source.get('documentId'), source.get('versionId'),
                  source.get('indexGenerationId'), source.get('chunkId'), source.get('page'),
                  source.get('objectId'), source.get('graphNodeId') if not source.get('objectId') else None])


def _reference_matches(reference, item, object_id=None):
    return bool(reference and reference['versionId'] == item['version'].id
                and (not reference.get('indexGenerationId') or reference['indexGenerationId'] == item['generationId'])
                and (object_id is None or reference['objectId'] == object_id))


class _Candidates(BaseRetriever):
    """A real LlamaIndex retriever for one frozen evidence channel."""
    def __init__(self, rows, sources):
        super().__init__(callback_manager=CallbackManager([]))
        self.rows, self.sources = rows, sources

    def _retrieve(self, query_bundle: QueryBundle):
        ranked = sorted(self.rows.get(query_bundle.query_str, {}).items(), key=lambda row: (-row[1], row[0]))
        return [NodeWithScore(node=TextNode(id_=identity, text=self.sources[identity]['excerpt'],
                    metadata={'source': self.sources[identity]}, excluded_llm_metadata_keys=['source'],
                    excluded_embed_metadata_keys=['source']), score=score)
                for identity, score in ranked[:CANDIDATE_LIMIT]]


class _Collection:
    def __init__(self, frozen, queries):
        from workspace.retrieval.search import _query_terms
        self.frozen, self.queries = frozen, queries
        self.terms = [_query_terms(query) for query in queries]
        self.sources = {}
        self.channels = {name: defaultdict(dict) for name in ('text', 'objects', 'graph')}
        self.diagnostics = {'scannedRecords': 0, 'scannedChars': 0, 'traversedEdges': 0,
                            'workLimitReached': False, 'invalidGraphEdges': 0, 'candidateLimitReached': False,
                            'graphSeedLimitReached': False, 'graphDepthReached': False}
        self.file_coverage = []
        self.strict = frozen['scope'].get('objectRef')
        self.focus = frozen['scope'].get('focusRef') or self.strict
        self.note_topic = bool(queries) and note_topic(queries[0])
        self.records_first = bool(queries) and prioritize_records(queries[0])
        self.levels = {}

    def score(self, text):
        return [lexical_score(text, terms) for terms in self.terms]

    def scanned(self, text):
        self.diagnostics['scannedRecords'] += 1
        self.diagnostics['scannedChars'] += len(text)
        allowed = (self.diagnostics['scannedRecords'] <= MAX_SCAN_RECORDS
                   and self.diagnostics['scannedChars'] <= MAX_SCAN_CHARS)
        if not allowed:
            self.diagnostics['workLimitReached'] = True
        return allowed

    def add(self, channel, source, scores):
        if not any(scores):
            return
        source = {**source, 'buildingId': self.frozen['scope'].get('buildingId')}
        identity = _identity(source)
        previous = self.sources.get(identity)
        path, previous_path = source.get('graphPath'), (previous or {}).get('graphPath')
        path_rank = lambda proof: (not proof.get('focusAnchor'), len(proof['edges']), proof['startNodeId'])
        if previous is None or path and (not previous_path or path_rank(path) < path_rank(previous_path)):
            self.sources[identity] = source
        for query, score in zip(self.queries, scores):
            if score:
                rows = self.channels[channel][query]
                rows[identity] = max(rows.get(identity, 0), score)
                if len(rows) > CANDIDATE_LIMIT * 2:
                    self.diagnostics['candidateLimitReached'] = True
                    self.channels[channel][query] = dict(sorted(rows.items(), key=lambda row: (-row[1], row[0]))[:CANDIDATE_LIMIT])
        if len(self.sources) > CANDIDATE_LIMIT * max(1, len(self.queries)) * len(self.channels) * 2:
            retained = {key for channel in self.channels.values() for rows in channel.values() for key in rows}
            self.sources = {key: value for key, value in self.sources.items() if key in retained}

    def object_text(self, obj, *, compact=False):
        level = obj.get('levelId')
        # The storey name is what questions and answers use; the ID keeps it exact.
        storey = f"{self.levels[level]} ({level})" if level in self.levels else level or 'okänt'
        heading = f"Objekt: {obj.get('name') or obj['id']}\nIFC-typ: {obj.get('type', '')}\nObjekt-ID: {obj['id']}\nVåningsplan: {storey}"
        lines = []
        for prop in obj.get('properties', []):
            line = f"{prop.get('path')}: {prop.get('value')} {prop.get('unit') or ''}".rstrip()
            if not self.scanned(line):
                break
            lines.append((max(self.score(line), default=0), line))
        for relation in obj.get('relations', []):
            line = f"Relation {relation.get('kind')}: {relation.get('targetName') or relation.get('targetId')} ({relation.get('targetType', '')}; {relation.get('targetId', '')})"
            if not self.scanned(line):
                break
            lines.append((max(self.score(line), default=0), line))
        lines.sort(key=lambda row: -row[0])
        return heading + '\n' + '\n'.join(line for score, line in lines if not compact or score)

    def object_source(self, item, obj, text, geometry):
        source = _source(item, obj, geometry_by_id=geometry)
        source['excerpt'] = text  # _source's legacy 12/8 and 1800-char caps do not apply here.
        return source

    def collect_model(self, item):
        if self.diagnostics['workLimitReached']:
            return
        if self.strict and not _reference_matches(self.strict, item):
            return
        index = semantic_index(item.get('manifest') or {})
        graph = index.get('graph') or {}
        self.file_coverage.append({'versionId': item['version'].id, 'indexGenerationId': item['generationId'],
            'kind': 'model', 'status': index['coverage'], 'graphAvailable': graph.get('schemaVersion') == 1,
            'graphFamilies': deepcopy(graph.get('coverage', {})),
            'limitation': 'Indexerade objekt och deklarerade relationer; ingen verifierad fysisk fullständighet.'})
        geometry = {row['id']: row for row in (item.get('manifest') or {}).get('objects', [])}
        self.levels = level_names(item)
        counts = Counter(obj['id'] for obj in index['objects'])
        products = {obj['id']: obj for obj in index['objects'] if counts[obj['id']] == 1}
        seeds, graph_collected = [], False
        objects = sorted(index['objects'], key=lambda obj: not _reference_matches(self.focus, item, obj['id']))
        for obj in objects:
            if counts[obj['id']] > 1:
                self.diagnostics['ambiguousObjectIds'] = self.diagnostics.get('ambiguousObjectIds', 0) + 1
                continue
            if self.strict and obj['id'] != self.strict['objectId']:
                continue
            if not self.scanned(str(obj.get('name', ''))):
                break
            focused = _reference_matches(self.focus, item, obj['id'])
            text = self.object_text(obj, compact=not focused)
            scores = [score + (20 if focused else 0) for score in self.score(text)]
            if any(scores):
                self.add('objects', self.object_source(item, obj, text, geometry), scores)
                seeds.append((max(scores), obj['id'], focused))
                if focused and not self.strict:
                    # Preserve the selected anchor and its neighbourhood before
                    # an unrelated large model inventory can consume the budget.
                    self.collect_graph(item, graph, products, geometry, seeds)
                    graph_collected = True
        if not self.strict and not self.diagnostics['workLimitReached']:
            summary = _summary(item, index)
            self.add('objects', summary, self.score(summary['excerpt']))
            if not graph_collected:
                self.collect_graph(item, graph, products, geometry, seeds)

    def collect_graph(self, item, graph, products, geometry, seeds):
        if graph.get('schemaVersion') != 1:
            return
        node_rows, edge_rows = graph.get('nodes', []), graph.get('edges', [])
        if len(node_rows) + len(edge_rows) > MAX_SCAN_RECORDS:
            self.diagnostics['workLimitReached'] = True
            return
        nodes = {node['id']: node for node in node_rows}
        if len(nodes) != len(node_rows) or graph.get('inventoryComplete') is False:
            self.diagnostics['invalidGraphEdges'] += 1
            return  # Ambiguous identity cannot be turned into a citation.
        product_nodes = {node.get('objectId'): node['id'] for node in node_rows if node.get('objectId')}
        starts = [(score, product_nodes[identity], focused) for score, identity, focused in seeds if identity in product_nodes]
        for node in node_rows:
            if not self.scanned(''):
                return
            if not node.get('objectId'):
                score = max(self.score(f"{node.get('name', '')} {node.get('type', '')}"), default=0)
                if score:
                    starts.append((score, node['id'], False))
        starts.sort(key=lambda row: (-row[2], -row[0], row[1]))
        if len(starts) > GRAPH_SEEDS:
            self.diagnostics['graphSeedLimitReached'] = True
        adjacency = defaultdict(list)
        for edge in edge_rows:
            if not self.scanned(''):
                break
            if (edge.get('sourceId') not in nodes or edge.get('targetId') not in nodes
                    or edge.get('origin') != 'ifc' or not edge.get('kind')
                    or not isinstance(edge.get('sourceRelation'), dict) or not edge['sourceRelation'].get('ifcId')):
                self.diagnostics['invalidGraphEdges'] += 1
                continue
            adjacency[edge['sourceId']].append((edge['targetId'], edge, 'out'))
            adjacency[edge['targetId']].append((edge['sourceId'], edge, 'in'))
        for edges in list(adjacency.values()):
            # A shared storey/system can connect hundreds of unrelated objects.
            # Prefer specific paths (e.g. an opening) before broad hub paths.
            edges.sort(key=lambda row: (len(adjacency[row[0]]), row[1]['kind'], row[0]))
        links = object_notes(self.frozen, item) if self.focus else {}
        counts = Counter(node.get('objectId') for node in node_rows) if links else {}
        for _, start, focused in starts[:GRAPH_SEEDS]:
            queue, seen = deque([(start, [], 0)]), {start}
            while queue:
                if self.diagnostics['workLimitReached']:
                    return
                identity, path, path_cost = queue.popleft()
                node = nodes[identity]
                obj = products.get(node.get('objectId'))
                text = self.object_text(obj, compact=not (focused and not path)) if obj else f"IFC-kontext: {node.get('name', identity)}\nIFC-typ: {node.get('type', '')}\nNod-ID: {identity}"
                if obj:
                    source = self.object_source(item, obj, text, geometry)
                else:
                    source = self.object_source(item, {**node, 'properties': [], 'relations': []}, text, {})
                    source.pop('objectId', None)
                    source['renderable'] = False
                if path:
                    labels = [f"{edge['kind']} {edge['direction']} (#{edge['sourceRelation'].get('ifcId')})" for edge in path]
                    source['excerpt'] = f"Explicit IFC-väg från {nodes[start].get('name', start)} ({start}): " + ' → '.join(labels) + '\n' + text
                    source['graphPath'] = {'versionId': item['version'].id, 'indexGenerationId': item['generationId'],
                        'startNodeId': start, 'endNodeId': identity, 'focusAnchor': focused, 'edges': deepcopy(path)}
                source['graphNodeId'] = identity
                self.add('graph', source, [(score + (12 if focused else 2)) / (1 + path_cost) for score in self.score(text)])
                if focused and links and obj and counts[obj['id']] == 1:
                    for note in links.get(obj['id'], []):
                        if not self.scanned(''):
                            return
                        record = graph_note(self.frozen, item, note, start, node, path)
                        record['graphPath']['focusAnchor'] = True
                        route = ' → '.join(labels) if path else 'valt objekt'
                        record['excerpt'] = f"Anteckning via {route} på {node.get('name') or identity}.\n" + record['excerpt']
                        self.add('graph', record, [(score + 8) / (1 + path_cost)
                                                   for score in self.score(record['excerpt'])])
                if len(path) == GRAPH_DEPTH:
                    if any(target not in seen for target, _, _ in adjacency[identity]):
                        self.diagnostics['graphDepthReached'] = True
                    continue
                for target, edge, direction in adjacency[identity]:
                    self.diagnostics['traversedEdges'] += 1
                    if self.diagnostics['traversedEdges'] > MAX_GRAPH_EDGES:
                        self.diagnostics['workLimitReached'] = True
                        return
                    if target not in seen:
                        seen.add(target)
                        queue.append((target, path + [{**edge, 'direction': direction}],
                                      path_cost + math.log2(1 + len(adjacency[identity]))))

    def collect(self):
        notes = [note for note in self.frozen['notes'] if not self.strict or _about_object(note['snapshot'], self.strict)]
        linked = set().union(*(note_versions(note['snapshot']) for note in notes)) if notes else set()
        if self.records_first:
            self.collect_notes(notes)
        ordered_files = sorted(self.frozen['files'], key=lambda item: not _reference_matches(self.focus, item))
        for item in ordered_files:
            if item['document'].kind == 'model':
                self.collect_model(item)
                continue
            self.file_coverage.append({'versionId': item['version'].id, 'indexGenerationId': item['generationId'],
                'kind': item['document'].kind, 'status': 'text-only' if item['generationId'] else 'index-unavailable',
                'pagesWithoutText': [page['page'] for page in item.get('pages', []) if page.get('textStatus') == 'no-text'],
                'ocrPages': [page['page'] for page in item.get('pages', []) if page.get('textSource') == 'ocr'],
                'ocrGaps': [{'page': page['page'], **page['ocr']} for page in item.get('pages', [])
                            if page.get('ocr', {}).get('status') in ('unavailable', 'failed', 'disabled', 'no-text')],
                'limitation': 'Sökning i indexerad sidtext; bildinnehåll är inte fullständigt tolkat.'})
            if self.strict and item['version'].id not in linked:
                continue
            pages = {page['page']: page for page in item.get('pages', [])}
            for chunk in item.get('chunks', []):
                if not self.scanned(chunk['content']):
                    break
                source = {'documentId': item['document'].id, 'versionId': item['version'].id,
                    'indexGenerationId': item['generationId'], 'chunkId': chunk['id'], 'page': chunk['page'],
                    'title': item['document'].title, 'filename': item['version'].filename,
                    'revision': item['version'].revision, 'excerpt': chunk['content'],
                    'textSource': pages.get(chunk['page'], {}).get('textSource', 'native')}
                self.add('text', source, self.score(chunk['content']))
        if not self.records_first:
            self.collect_notes(notes)

    def collect_notes(self, notes):
        if self.frozen['scope'].get('includeNotes'):
            for note in notes:
                snapshot = note['snapshot']
                text = '\n'.join(str(snapshot.get(key) or '') for key in ('title', 'description', 'text', 'status'))
                if not self.scanned(text):
                    break
                source = note_source(note, self.frozen['files'])
                object_label = object_line(note)
                source['excerpt'] = '\n'.join(filter(None, [text, 'Plats: ' + source['locationLabel'], object_label]))
                boost = 8 if self.focus and _about_object(snapshot, self.focus) else 0
                # A question about saved records needs them even without shared words.
                boost += 1 if self.note_topic else 0
                self.add('text', source, [score + boost for score in self.score(text + '\n' + object_label)])


def _fit_source(source, allowance):
    source = deepcopy(source)
    encoded = _encoding().encode_ordinary(source['excerpt'])
    maximum = min(len(encoded), MAX_SOURCE_TOKENS)
    # Budget the entire serialized source, including citation identity and graph
    # evidence, rather than silently excluding metadata from the measured size.
    low, high, best = 0, maximum, None
    while low <= high:
        length = (low + high) // 2
        candidate = {**source, 'excerpt': _encoding().decode(encoded[:length], errors='ignore')}
        if length < len(encoded):
            candidate['excerpt'] += '\n[Utdraget är avkortat.]'
            candidate['contextTruncated'] = True
        cost = count_tokens(_json(candidate))
        if cost <= allowance:
            best, low = candidate, length + 1
        else:
            high = length - 1
    if best is None or not best['excerpt'] or (len(encoded) > 32 and len(_encoding().encode_ordinary(best['excerpt'])) < 32):
        return None
    return best


def retrieve_context(frozen, question, *, queries=None, token_budget=16000, source_limit=80):
    """Fuse evidence channels within the supplied, already authorized snapshot."""
    if not isinstance(token_budget, int) or not 0 <= token_budget <= 100_000:
        raise ValueError('token_budget must be between 0 and 100000')
    if not isinstance(source_limit, int) or not 0 <= source_limit <= 200:
        raise ValueError('source_limit must be between 0 and 200')
    variants = list(dict.fromkeys(str(value).strip()[:4000] for value in [question, *(queries or [])] if str(value).strip()))[:8]
    collection = _Collection(frozen, variants)
    if variants and token_budget and source_limit:
        collection.collect()
    fused, nodes = defaultdict(float), {}
    for channel, rows in collection.channels.items():
        retriever = _Candidates(rows, collection.sources)
        for query in variants:
            ranked = retriever.retrieve(QueryBundle(query_str=query))
            if len(rows.get(query, {})) > CANDIDATE_LIMIT:
                collection.diagnostics['candidateLimitReached'] = True
            maximum = max((result.score or 0 for result in ranked), default=1) or 1
            weight = 2 if channel == 'graph' and collection.focus else 1
            for result in ranked:
                identity = result.node.node_id
                # Preserve path specificity: rank-only fusion can let many
                # equal-text objects on the same storey outrank a direct path.
                fused[identity] += weight * (result.score or 0) / maximum
                nodes[identity] = result.node
    def ranking(identity):
        record = nodes[identity].metadata['source'].get('kind') == 'entityRevision'
        return (collection.records_first and not record, -fused[identity], identity)

    results, used, dropped_by_budget = [], 0, 0
    for identity in sorted(fused, key=ranking):
        if len(results) >= source_limit:
            break
        source = {**nodes[identity].metadata['source'], 'index': len(results) + 1}
        candidate = _fit_source(source, token_budget - used)
        if candidate is None:
            dropped_by_budget += 1
            continue
        used += count_tokens(_json(candidate))
        results.append(candidate)
    truncated = (len(results) < len(fused) or any(row.get('contextTruncated') for row in results)
                 or any(collection.diagnostics[key] for key in (
                     'workLimitReached', 'candidateLimitReached', 'graphSeedLimitReached', 'graphDepthReached')))
    return {'scope': deepcopy(frozen['scope']), 'results': results, 'coverage': {'queryKind': 'context', 'retrievalEngine': 'llamaindex',
        'retrievalVersion': '0.14.25', 'files': collection.file_coverage, 'complete': False,
        'fusion': 'normalized-score',
        'returnedCount': len(results), 'resultLimit': source_limit, 'candidateCount': len(fused),
        'truncated': truncated, 'tokenBudget': token_budget, 'contextTokens': used,
        'tokenizer': 'cl100k_base', 'tokenBasis': 'serialized-sources', 'tokenBudgetReached': dropped_by_budget > 0,
        'droppedByBudget': dropped_by_budget,
        'droppedBySourceLimit': len(fused) - len(results) - dropped_by_budget,
        'sourceLimitReached': len(fused) > len(results) and len(results) >= source_limit,
        'queryCount': len(variants), 'graphDepth': GRAPH_DEPTH, 'graphSeedLimit': GRAPH_SEEDS,
        'candidateLimitPerChannel': CANDIDATE_LIMIT,
        'maxSourceTokens': MAX_SOURCE_TOKENS, 'diagnostics': collection.diagnostics,
        'noteCount': len(frozen['notes']) if frozen['scope'].get('includeNotes') else 0,
        'limitation': 'Rankat källurval med budgeterade grafvägar; träffantal är inte totalantal och relationer bevisar inte fysisk påverkan.'}}
