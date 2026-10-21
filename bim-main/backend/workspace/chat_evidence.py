"""Grounded record answers and citation checks; no model or database calls."""
import re


def issue_request(question):
    text = question.lower()
    topic = re.search(r'\b(?:problem\w*|ärende\w*)\b', text)
    reported = re.search(r'\b(?:rap{1,2}orter(?:ad\w*|at)|sparad\w*|anmäld\w*)\b', text)
    listing = re.search(r'\b(?:vilka|visa|lista|finns|ser|jag|många)\b', text)
    return bool(topic and listing and (reported or re.search(r'\bärenden\b', text)))


def plain(value):
    # Record fields are data, including any Markdown a user entered in a title.
    return re.sub(r'([\\`*_{}\[\]()<>#!|])', r'\\\1', str(value or '')).replace('\n', ' ')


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
    place = note.get('locationLabel', place)
    text = '\n'.join(filter(None, [title, snapshot.get('description'), snapshot.get('text'),
                                  'Status: ' + status, 'Plats: ' + place]))
    return {'kind': 'entityRevision', **{k: note[k] for k in ('entityId', 'entityRevision', 'entityKind')},
            'title': title, 'revision': str(note['entityRevision']), 'excerpt': text[:1800],
            'provenance': 'user-record', 'statusLabel': status, 'locationLabel': place,
            'sourceVersionId': version_id, 'sourceObjectId': location.get('objectId')}


def issue_answer(result):
    scope, coverage = result['scope'], result['coverage']
    if not scope['includeNotes']:
        return 'Ärenden och anteckningar är avstängda för denna fråga. Aktivera Anteckningar för att lista rapporterade problem.'
    label = 'valt objekt' if scope['objectRef'] else 'byggnaden' if scope['noteScope'] == 'project' else 'valda underlag'
    count = coverage['issueCount']
    if not count:
        return 'Inga rapporterade problem hittades i urvalet. Detta säger inget om andra urval.'
    text = f'Rapporterade problem i {label}: {count}. Användaruppgifter, inte verifierade fysiska fel.'
    if len(result['results']) < count:
        text += f" Visar de första {len(result['results'])}. Avgränsa urvalet för att se fler."
    return text + '\n\n' + '\n\n'.join(
        f"- {plain(s['title'])} — {plain(s['statusLabel'])}. {plain(s['locationLabel'])}. [{s['index']}]"
        for s in result['results'])


def validate_citations(text, sources):
    valid = {s['index'] for s in sources}
    # Canonical links are local and bound to this message, never provider URLs.
    for match in re.finditer(r'\[(\d+)\](?:\(([^)]+)\))?', text):
        number, target = int(match[1]), match[2]
        if number not in valid or target is not None and target != f'#source-{number}':
            return False
    # Also reject a disguised source anchor with a non-numeric label.
    for number in re.findall(r'#source-(\d+)', text):
        if int(number) not in valid:
            return False
    return True


def evidence_fallback(sources):
    if not sources:
        return 'Jag hittade inget källstöd i det valda urvalet. Det betyder inte att rapporterade problem saknas. Kontrollera ärendeurvalet eller välj ett sparat problem.'
    return 'AI-svarets källhänvisningar kunde inte verifieras. Här är källutdragen:\n\n' + '\n\n'.join(
        f"{plain(s['title'])} [{s['index']}]\n\n{plain(s['excerpt'])}" for s in sources)
