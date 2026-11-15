"""Workspace retrieval notes."""
import re


def issue_request(question):
    text = question.lower()
    topic = re.search(r'\b(?:problem\w*|ärende\w*)\b', text)
    reported = re.search(r'\b(?:rap{1,2}orter(?:ad\w*|at)|sparad\w*|anmäld\w*)\b', text)
    listing = re.search(r'\b(?:vilka|visa|lista|finns|ser|jag|många)\b', text)
    return bool(topic and listing and (reported or re.search(r'\bärenden\b', text)))


def note_topic(question):
    """The question concerns saved user records, whatever words those records use."""
    return bool(re.search(r'\b(?:problem\w*|ärende\w*|anteckning\w*|kommentar\w*|notering\w*|anmärkning\w*'
                          r'|issues?|notes?|comments?)\b', question.casefold()))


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
    return {'kind': 'entityRevision', **{k: note[k] for k in ('entityId', 'entityRevision', 'entityKind')},
            'title': title, 'revision': str(note['entityRevision']), 'excerpt': text[:1800],
            'provenance': 'user-record', 'statusLabel': status, 'locationLabel': place,
            'sourceVersionId': version_id, 'sourceObjectId': location.get('objectId')}
