"""Workspace retrieval notes."""
from collections import defaultdict
import re


# Restrict typo tolerance to the record nouns. Do not rewrite IDs, user text or
# general queries sent to the planner.
def _near_problem(word):
    if not 6 <= len(word) <= 8 or not word.startswith('pr'):
        return word
    target = 'problem'
    if word == target:
        return word
    i = next((i for i, (a, b) in enumerate(zip(word, target)) if a != b), min(len(word), len(target)))
    if len(word) == len(target):
        match = (word[i + 1:] == target[i + 1:] or
                 word[i:i + 2][::-1] == target[i:i + 2] and word[i + 2:] == target[i + 2:])
    elif len(word) < len(target):
        match = word[i:] == target[i + 1:]
    else:
        match = word[i + 1:] == target[i:]
    return target if match else word


def _record_text(question):
    return re.sub(r'\bpr[a-zåäö]{4,6}\b', lambda match: _near_problem(match[0]), question.casefold())


_OVERVIEW = re.compile(
    r'(?:vilka|vad (?:har vi för|finns det för)|visa|lista|sammanfatta|hur många) '
    r'(?:(?:alla|öppna|pågående|lösta|åtgärdade|rapporterade|sparade|anmälda) )*'
    r'(?:problem|problemen|ärenden|ärendena)'
    r'(?: har vi| finns(?: det)?| ser du| är rapporterade)?'
    r'(?: (?:här|(?:i|på|för) (?:projektet|byggnaden|modellen|ritningen|valda underlag|'
    r'(?:detta|det valda|det här) (?:objekt|rör)|(?:denna|den valda|den här) väggen)))?')
_CAUSE = re.compile(
    r'(?:vad beror (?:det|de|dessa|problemen|ärendena) på|vad orsakar (?:dem|problemen)|'
    r'vad kan (?:det|de|dessa|problemen) bero på|varför(?: (?:uppstod de|har vi dem))?|'
    r'vad (?:är|kan vara) (?:orsaken|orsakerna|grundorsaken)(?: till (?:det|dem|problemen))?|'
    r'(?:deras |möjliga )?(?:grund)?orsaker)')


def issue_overview(question):
    """Match the whole request so a report, trade or floor qualifier stays attached."""
    text = ' '.join(_record_text(question).split()).strip(' ?!.')
    parts = re.split(r'(?:[?,.;!]+ *(?:och )?| och )', text, maxsplit=1)
    if _OVERVIEW.fullmatch(parts[0].strip()):
        if len(parts) == 1:
            return 'list'
        if _CAUSE.fullmatch(parts[1]):
            return 'causes'
    return None


def issue_request(question):
    if issue_overview(question):
        return True
    text = _record_text(question)
    topic = re.search(r'\b(?:problem\w*|ärende\w*)\b', text)
    reported = re.search(r'\b(?:rap{1,2}orter(?:ad\w*|at)|sparad\w*|anmäld\w*)\b', text)
    listing = re.search(r'\b(?:vilka|visa|lista|finns|ser|jag|många)\b', text)
    return bool(topic and listing and (reported or re.search(r'\bärenden\b', text)))


def note_topic(question):
    """The question concerns saved user records, whatever words those records use."""
    return bool(re.search(r'\b(?:problem\w*|ärende\w*|anteckning\w*|kommentar\w*|notering\w*|anmärkning\w*'
                          r'|issues?|notes?|comments?)\b', _record_text(question)))


def prioritize_records(question):
    """Report-specific requests need the document text before saved records."""
    return note_topic(question) and not re.search(
        r'\b(?:rapport(?:er|en|erna)?|ritning\w*|dokument\w*|pdf)\b', question.casefold())


def object_line(note):
    """Indexed facts of the object a record is anchored to, joined when the scope was frozen."""
    linked = note.get('object')
    if not linked:
        return ''
    return (f"Kopplat objekt: {linked['name']} ({linked['type'] or 'okänd IFC-typ'}), "
            f"våningsplan {linked['level'] or 'okänt'}")


def contextual_note_scope(question, object_ref=None):
    """General questions about saved records cover the building; local references keep file scope."""
    local = re.search(
        r'\b(?:här|denna|detta|denne|aktuell(?:a|t)?|aktiv(?:a|t)?|vald(?:a)?|valt|markerad(?:e)?|markerat)\b'
        r'|\b(?:i|på|från|för)\s+(?:(?:den|det|de)\s+)?(?:ritning\w*|rapport\w*|underlag\w*|modell\w*|objekt\w*|filen|fliken)\b',
        question.lower())
    return 'project' if note_topic(question) and not object_ref and not local else 'linked'


def local_object_request(question):
    """Explicit object references narrow an issue list, unlike visual focus alone."""
    return bool(re.search(
        r'\b(?:(?:detta|denna|det här|den här|det valda|den valda|det markerade|den markerade|valt|valda)\s+'
        r'(?:objekt\w*|vägg\w*|rör\w*|fönster\w*|dörr\w*)|(?:för|på|i)\s+(?:objektet|väggen|röret|fönstret|dörren))\b',
        question.casefold()))


def issue_statuses(question):
    """Explicit status words filter saved issues; an unqualified list keeps all."""
    patterns = {'open': r'öpp(?:na|et|en)', 'in_progress': r'pågår|pågående',
                'resolved': r'åtgärda(?:t|de)|löst|lösta|avsluta(?:t|de)'}
    included, excluded = set(), set()
    for status, pattern in patterns.items():
        for match in re.finditer(r'\b(?:' + pattern + r')\b', question.lower()):
            before = question[:match.start()].lower()
            target = excluded if re.search(r'\b(?:inte|ej)\s+(?:är\s+)?$', before) else included
            target.add(status)
    return sorted((included or set(patterns)) - excluded) if included or excluded else None


def note_source(note, files=()):
    snapshot = note['snapshot']
    title = snapshot.get('title') or 'PDF-kommentar'
    status = {'open': 'Öppet', 'in_progress': 'Pågår', 'resolved': 'Åtgärdat'}.get(snapshot.get('status'), '')
    location = snapshot.get('location') or {}
    version_id = location.get('modelVersionId') or location.get('versionId') or snapshot.get('versionId')
    owner = next((item for item in files if item['version'].id == version_id), None)
    place = 'Ej placerat'
    if location:
        place = ('Modell' if location.get('kind') == 'model' else 'Ritning')
        place += ' · ' + (owner['document'].title + ' · rev ' + owner['version'].revision if owner else str(version_id))
        if location.get('page'):
            place += ' · sida ' + str(location['page'])
        if location.get('objectId'):
            place += ' · objekt ' + location['objectId']
    elif version_id:
        # A PDF annotation stores its revision and page directly, without a location.
        place = 'Dokument · ' + (owner['document'].title + ' · rev ' + owner['version'].revision if owner else str(version_id))
        if snapshot.get('page'):
            place += ' · sida ' + str(snapshot['page'])
    place = note.get('locationLabel', place)
    text = '\n'.join(filter(None, [title, snapshot.get('description'), snapshot.get('text'),
                                  'Status: ' + status, 'Plats: ' + place, object_line(note)]))
    identity = f"note:{note['entityId']}:{note['entityRevision']}"
    page = location.get('page') or snapshot.get('page')
    proof = {}
    if page and owner and owner.get('generationId') and not location.get('modelVersionId'):
        page_id = f'page:{version_id}:{page}'
        proof['graphPath'] = {'versionId': version_id, 'indexGenerationId': owner['generationId'],
                              'startNodeId': page_id, 'endNodeId': identity,
                              'edges': [_note_edge(note, page_id, identity)]}
    return {'kind': 'entityRevision', 'graphNodeId': identity, **proof, **{k: note[k] for k in ('entityId', 'entityRevision', 'entityKind')},
            'title': title, 'revision': str(note['entityRevision']), 'excerpt': text[:1800],
            'provenance': 'user-record', 'statusLabel': status, 'locationLabel': place,
            'sourceVersionId': version_id, 'sourceObjectId': location.get('objectId')}


def _note_edge(note, start, end):
    return {'kind': 'hasNote', 'origin': 'user-record', 'direction': 'out',
            'sourceId': start, 'targetId': end,
            'entityId': note['entityId'], 'entityRevision': note['entityRevision']}


def object_notes(frozen, item, *, unverified=None, focus=None):
    """Project only explicit anchors of current revisions in this exact generation."""
    links = defaultdict(list)
    if not frozen['scope'].get('includeNotes'):
        return links
    version, generation = item['version'].id, item['generationId']
    for note in frozen['notes']:
        snapshot = note['snapshot']
        location = snapshot.get('location') or {}
        anchors = [source for source in snapshot.get('sources', []) if source.get('kind') == 'model']
        if location.get('kind') == 'model':
            anchors.append({**location, 'versionId': location.get('modelVersionId')})
        candidates = {anchor['objectId'] for anchor in anchors if anchor.get('objectId')
                      and anchor.get('versionId') == version and (not focus or anchor['objectId'] == focus)}
        verified = {anchor.get('objectId') for anchor in anchors if anchor.get('versionId') == version
                    and generation and anchor.get('indexGenerationId') == generation}
        if unverified is not None and candidates - verified:
            unverified.add(note['entityId'])
        for identity in sorted(candidates & verified):
            links[identity].append(note)
    return links


def graph_note(frozen, item, note, start, node, path):
    """A user-record edge is evidence of attachment only, never an IFC relation."""
    source = note_source(note, frozen['files'])
    identity = source['graphNodeId']
    edge = _note_edge(note, node['id'], identity)
    source.update(buildingId=frozen['scope']['buildingId'],
                  graphPath={'versionId': item['version'].id, 'indexGenerationId': item['generationId'],
                             'startNodeId': start, 'endNodeId': identity, 'edges': [*path, edge]})
    return source
