"""Grounded record answers and citation checks; no model or database calls."""
import re


def issue_request(question):
    text = question.lower()
    topic = re.search(r'\b(?:problem\w*|ärende\w*)\b', text)
    reported = re.search(r'\b(?:rap{1,2}orter(?:ad\w*|at)|sparad\w*|anmäld\w*)\b', text)
    listing = re.search(r'\b(?:vilka|visa|lista|finns|ser|jag|många)\b', text)
    return bool(topic and listing and (reported or re.search(r'\bärenden\b', text)))


def contextual_note_scope(question, object_ref=None):
    """General issue lists cover the building; local references keep file scope."""
    local = re.search(
        r'\b(?:här|denna|detta|denne|aktuell(?:a|t)?|aktiv(?:a|t)?|vald(?:a)?|valt|markerad(?:e)?|markerat)\b'
        r'|\b(?:i|på|från|för)\s+(?:(?:den|det|de)\s+)?(?:ritning\w*|rapport\w*|underlag\w*|modell\w*|objekt\w*|filen|fliken)\b',
        question.lower())
    return 'project' if issue_request(question) and not object_ref and not local else 'linked'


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
        return 'Ärenden och anteckningar är avstängda för denna fråga. Inkludera anteckningar i sökningen för att lista rapporterade problem.'
    label = 'valt objekt' if scope['objectRef'] else 'byggnaden' if scope['noteScope'] == 'project' else 'valda underlag'
    statuses = coverage.get('issueStatuses')
    status_label = ' med status ' + ', '.join({'open': 'Öppet', 'in_progress': 'Pågår', 'resolved': 'Åtgärdat'}[s] for s in statuses) if statuses else ''
    count = coverage['issueCount']
    if not count:
        return f'Inga rapporterade problem{status_label} hittades i urvalet. Detta säger inget om andra urval.'
    text = f'Rapporterade problem i {label}{status_label}: {count}. Användaruppgifter, inte verifierade fysiska fel.'
    if len(result['results']) < count:
        text += f" Visar de första {len(result['results'])}. Avgränsa urvalet för att se fler."
    return text + '\n\n' + '\n\n'.join(
        f"- {plain(s['title'])} — {plain(s['statusLabel'])}. {plain(s['locationLabel'])}. [{s['index']}]"
        for s in result['results'])


def calculation_answer(result):
    """Describe the frozen full-scope calculation, never count the citations."""
    calculation = result['calculation']
    status, value = calculation['status'], calculation['value']
    if status in ('empty-scope', 'no-models'):
        return 'Ingen modell finns i valt underlag. Välj en modell för att räkna objekt eller summera egenskaper.'
    if calculation['operation'] == 'unsupported':
        return calculation['reason']
    operation = calculation['operation']
    subject = 'Antal objekt' if operation == 'count' else 'Summa för ' + plain(calculation['propertyPath'])
    number = format(value, '.12g').replace('.', ',') if value is not None else None
    if value is None:
        text = f'{subject}: kan inte beräknas säkert.'
    else:
        label = subject if status == 'complete' else 'Ofullständigt underlag — ' + subject.lower()
        text = f"{label}: {number} {calculation.get('unit') or ''}.".replace(' .', '.')
    text += f"\n\nBeräkningen omfattar alla {calculation['matchedCount']} matchande indexerade objekt i valda modellrevisioner. Träfflistans gräns påverkar inte beräkningen."
    text += '\nObjekt räknas per filversion; samma fysiska objekt i flera modeller eller revisioner kan därför räknas flera gånger.'
    if status != 'complete':
        text += '\nResultatet är inte en verifierad totalsumma för hela underlaget.'
    files = result['coverage'].get('files', [])
    legacy = sum(file.get('status') == 'manifest-only' for file in files)
    documents = sum(file.get('kind') != 'model' for file in files)
    if legacy:
        text += f'\n{legacy} modellrevisioner saknar fullständigt IFC-index; endast tidigare konverterade objekt ingår.'
    if documents:
        text += f'\n{documents} dokument ingår inte i modellberäkningen.'
    if operation == 'sum':
        text += (f"\nSummerade värden: {calculation['includedCount']}. Saknad egenskap: {calculation['missingCount']}. "
                 f"Ogiltig eller okänd enhet/värde: {calculation['incompatibleCount']}. Tvetydig egenskap: {calculation['ambiguousCount']}.")
    if calculation.get('reason'):
        text += '\n' + calculation['reason']
    if result['results']:
        text += '\n\nExempel på matchande objekt:\n' + '\n'.join(
            f"- {plain(source['title'])} · {plain(source.get('objectId'))} [{source['index']}]" for source in result['results'])
    return text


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
        return 'Jag hittade inget källstöd i det valda urvalet. Det betyder inte att rapporterade problem saknas. Förtydliga vilket underlag eller sparat problem frågan gäller.'
    return 'AI-svarets källhänvisningar kunde inte verifieras. Här är källutdragen:\n\n' + '\n\n'.join(
        f"{plain(s['title'])} [{s['index']}]\n\n{plain(s['excerpt'])}" for s in sources)
