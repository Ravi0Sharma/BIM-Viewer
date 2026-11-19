"""Workspace retrieval answers."""
import re


def plain(value):
    # Record fields are data, including any Markdown a user entered in a title.
    return re.sub(r'([\\`*_{}\[\]()<>#!|])', r'\\\1', str(value or '')).replace('\n', ' ')


def _issue_explanation(result, label):
    coverage, sources = result['coverage'], result['results']
    count = coverage['issueCount']
    where = 'på valt objekt' if label == 'valt objekt' else 'i ' + label
    amount = 'ett rapporterat problem' if count == 1 else f'{count} rapporterade problem'
    heading = f'Jag hittade {amount} {where}.'
    if count > len(sources):
        heading += " Här visas det första." if len(sources) == 1 else f" Här visas de första {len(sources)}."
    lines = [heading]
    for source in sources:
        name = plain(source.get('summaryTitle') or source['title'])
        status = plain(source.get('statusLabel'))
        detail = source.get('observation')
        if not detail and source.get('reportedDetail'):
            description = source['reportedDetail']
            detail = 'I ärendet står det ”' + plain(description) + '”.'
        lines.append(f"- **{name}**" + (f" · {status}" if status else '')
                     + f" [{source['index']}] " + (detail or 'Ingen orsak anges.'))
    for path in coverage.get('issuePaths', []):
        first, second = path['issues']
        relation = 'anslutna objekt' if path['edges'] else 'samma objekt'
        lines.append(f'Ärendena [{first}] och [{second}] gäller {relation} i modellen.')
    if coverage.get('issuePathsLimited'):
        lines.append('Bara en del av kopplingarna mellan ärendena visas.')
    if any(s.get('observation') for s in sources):
        lines.append('Modellkontrollen visar avvikelserna. Grundorsaken behöver bekräftas på plats eller mot ritningarna.')
    elif any(s.get('reportedDetail') for s in sources):
        lines.append('Uppgifterna kommer från de sparade ärendena. Angivna orsaker behöver bekräftas.')
    return '\n\n'.join(lines)


def issue_answer(result):
    scope, coverage = result['scope'], result['coverage']
    if not scope['includeNotes']:
        return 'Ärenden och anteckningar är avstängda för denna fråga. Inkludera anteckningar i sökningen för att lista rapporterade problem.'
    label = 'valt objekt' if scope['objectRef'] or coverage.get('issueFocusRef') else 'byggnaden' if scope['noteScope'] == 'project' else 'valda underlag'
    statuses = coverage.get('issueStatuses')
    status_label = ' med status ' + ', '.join({'open': 'Öppet', 'in_progress': 'Pågår', 'resolved': 'Åtgärdat'}[s] for s in statuses) if statuses else ''
    count = coverage['issueCount']
    if not count:
        return f'Inga rapporterade problem{status_label} hittades i urvalet. Detta säger inget om andra urval.'
    if coverage.get('explainIssues'):
        return _issue_explanation(result, label)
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
    if result['coverage'].get('queryKind') == 'graph' and value is None:
        return calculation['reason']
    if calculation['operation'] == 'unsupported':
        return calculation['reason']
    operation = calculation['operation']
    if operation == 'material':
        from workspace.retrieval.materials import answer
        return answer(result)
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
    levels = calculation.get('byLevel') or []
    if value and levels:
        several = len({row['versionId'] for row in levels}) > 1
        text += '\n\nPer våningsplan' + (' och modellrevision' if several else '') + ': ' + ' · '.join(
            (plain(row['title']) + ' – ' if several else '')
            + f"{plain(row['level'] or 'Utan våningskoppling')}: {row['count']}" for row in levels[:20])
        text += f' · +{len(levels) - 20} till.' if len(levels) > 20 else '.'
    if result['results']:
        shown, matched = len(result['results']), calculation['matchedCount']
        text += '\n\n' + (f'Matchande objekt (visar {shown} av {matched}):' if shown < matched else 'Matchande objekt:') + '\n' + '\n'.join(
            '- ' + (f"{plain(source['objectName'])} ({plain(source.get('objectType') or 'okänd IFC-typ')}, "
                    f"{plain(source.get('levelName') or 'utan våningskoppling')}) · {plain(source['title'])}"
                    if source.get('objectName') else f"{plain(source['title'])} · {plain(source.get('objectId'))}")
            + f" [{source['index']}]" for source in result['results'])
    return text
