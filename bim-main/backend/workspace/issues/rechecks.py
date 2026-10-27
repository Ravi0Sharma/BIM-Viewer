"""Persistent issues, immutable baseline findings and per-run evidence."""
from copy import deepcopy
import re

from sqlalchemy import select

from workspace.core.db import Document, Entity, Job, Version
from workspace.models.finding_identity import finding_key, measurement

LABELS = {'persists': 'Kvarstår', 'resolved': 'Åtgärdat',
          'reassess': 'Behöver ombedömas', 'not_checked': 'Kunde inte kontrolleras'}


def baselines(session, building_id):
    """Read original engine findings, never user-edited proposal descriptions."""
    issues = {row.id for row in session.scalars(select(Entity).where(
        Entity.building_id == building_id, Entity.kind == 'issue'))}
    result = []
    for proposal in session.scalars(select(Entity).where(
            Entity.building_id == building_id, Entity.kind == 'proposal')):
        if proposal.data.get('status') != 'accepted' or proposal.data.get('issueId') not in issues:
            continue
        job = session.get(Job, proposal.parent_id)
        if not job or job.type != 'model-analysis' or job.status != 'succeeded':
            continue
        analysis = (job.result or {}).get('analysis', {})
        try:
            index = int(proposal.request_key.removeprefix(job.id + ':'))
            finding = analysis['findings'][index]
        except (AttributeError, KeyError, IndexError, ValueError):
            continue
        result.append({'issueId': proposal.data['issueId'], 'proposalId': proposal.id,
                       'baselineJobId': job.id, 'createdAt': job.created_at,
                       'findingKey': finding_key(finding), 'finding': deepcopy(finding),
                       'contract': contract(analysis), 'parameters': deepcopy(job.payload.get('parameters', {})),
                       'sourceSnapshots': deepcopy(job.payload.get('sourceSnapshots', []))})
    return result


def contract(analysis):
    params = analysis.get('parameters', {})
    return {key: analysis.get(key) for key in ('method', 'engineVersion', 'coordinateFrame', 'units', 'axes')} | {
        'toleranceMetres': params.get('toleranceMetres'), 'mode': params.get('mode')}


def freeze_targets(session, building_id, payload):
    documents = {version.document_id for item in payload.get('sourceSnapshots', [])
                 if (version := session.get(Version, item['versionId'])) is not None}
    return [target for target in baselines(session, building_id)
            if documents.intersection(source['documentId'] for source in target['finding'].get('sources', []))]


def compare(target, analysis):
    baseline = target['finding']
    result = {'issueId': target['issueId'], 'title': baseline.get('title', 'Modellfynd'), 'findingKey': target['findingKey'],
              'baselineJobId': target['baselineJobId'], 'sources': [], 'findings': []}

    def verdict(status, reason):
        return {**result, 'status': status, 'label': LABELS[status], 'reason': reason}

    if not target['findingKey']:
        return verdict('reassess', 'Äldre fynd saknar entydig fyndidentitet. Manuell ombedömning krävs.')
    checks = [check for check in analysis.get('rechecks', []) if check.get('findingKey') == target['findingKey']]
    if len(checks) != 1 or not checks[0].get('checked'):
        return verdict('not_checked', 'Exakt objektpar eller portkoppling saknar genomförd, entydig kontroll.')
    findings = checks[0].get('findings', [])
    result['findings'] = findings
    result['sources'] = [source for finding in findings for source in finding['sources']]
    if not result['sources']:
        models = analysis.get('coverage', {}).get('models', [])
        for source in baseline['sources']:
            owners = [row for row in models if row.get('documentId') == source['documentId']]
            if len(owners) != 1:
                return verdict('not_checked', 'Kontrollens modellrevision är okänd eller tvetydig.')
            result['sources'].append({**source, 'versionId': owners[0]['versionId'],
                                      'indexGenerationId': owners[0]['indexGenerationId'],
                                      'excerpt': 'Objektparet återkontrollerat utan samma fynd.'})
    old_contract, new_contract = target['contract'], contract(analysis)
    if any(value is None for value in old_contract.values()) or old_contract != new_contract:
        return verdict('reassess', 'Kontrollmetod, motor, tolerans eller koordinatförutsättningar har ändrats eller är okända.')
    if len(findings) > 1 or any(finding_key(finding) != target['findingKey'] for finding in findings):
        return verdict('reassess', 'Flera eller tvetydiga fynd matchar tidigare fynd.')
    if findings:
        if measurement(findings[0]) != measurement(baseline):
            return verdict('reassess', 'Fyndet återkommer med ändrade mått, mätpunkter eller klassificering.')
        return verdict('persists', 'Samma fynd återkommer med oförändrade mått och kontrollförutsättningar.')
    return verdict('resolved', 'Samma objektpar kontrollerades med samma förutsättningar utan det tidigare fyndet. Gäller denna kontroll, inte en besiktning.')


def issue_recheck(session, issue):
    targets = [target for target in baselines(session, issue.building_id) if target['issueId'] == issue.id]
    if not targets:
        return None
    history = []
    for target in targets:
        history.append({'jobId': target['baselineJobId'], 'createdAt': target['createdAt'],
                        'status': 'persists', 'label': LABELS['persists'], 'jobStatus': 'succeeded',
                        'reason': 'Ursprungligt godkänt fynd; ingen återkontroll ännu.',
                        'sources': target['finding']['sources'], 'findings': [target['finding']],
                        'sourceSnapshots': target['sourceSnapshots'], 'baseline': True})
    jobs = session.scalars(select(Job).where(Job.building_id == issue.building_id, Job.type == 'model-analysis')
                           .order_by(Job.created_at, Job.id)).all()
    for job in jobs:
        if not any(t['issueId'] == issue.id for t in job.payload.get('recheckTargets', [])):
            continue
        saved = next((item for item in (job.result or {}).get('issueRechecks', []) if item['issueId'] == issue.id), None)
        evidence = saved if job.status == 'succeeded' and saved else {
            'status': 'not_checked', 'label': LABELS['not_checked'], 'sources': [], 'findings': [],
            'reason': {'queued': 'Kontrollen väntar.', 'running': 'Kontrollen pågår.',
                       'failed': 'Kontrollen misslyckades.', 'cancelled': 'Kontrollen avbröts.'}.get(job.status, 'Kontrollbelägg saknas.')}
        history.append({**deepcopy(evidence), 'jobId': job.id, 'createdAt': job.created_at,
                        'jobStatus': job.status, 'sourceSnapshots': deepcopy(job.payload['sourceSnapshots'])})
    history.sort(key=lambda item: (item['createdAt'], item['jobId']))
    latest = history[-1]
    status, reason = latest['status'], latest['reason']
    # An older run finishing last cannot certify a newer current generation.
    current = []
    for document_id in sorted({source['documentId'] for t in targets for source in t['finding']['sources']}):
        document = session.get(Document, document_id)
        version = session.get(Version, document.current_version_id) if document and document.current_version_id else None
        if not document or document.archived or not version or version.status != 'ready' or not version.generation_id or version.index_status != 'ready':
            status, reason = 'not_checked', 'Aktuellt modellunderlag saknas eller är inte färdigbearbetat.'
            break
        current.append({'versionId': version.id, 'generationId': version.generation_id})
    else:
        if status != 'not_checked' and any(snapshot not in latest['sourceSnapshots'] for snapshot in current):
            status, reason = 'reassess', 'Aktuell modellrevision eller generation har ännu inte kontrollerats för ärendet.'
    supported = all(target['findingKey'] for target in targets)
    if not supported and latest.get('baseline'):
        status, reason = 'reassess', 'Äldre fynd saknar entydig fyndidentitet. Manuell ombedömning krävs.'
    return {'status': status, 'label': LABELS[status], 'reason': reason, 'history': history,
            'canRecheck': bool(supported) and len(current) == len({s['documentId'] for t in targets for s in t['finding']['sources']}),
            'currentVersions': current}


def resolution_question(question):
    return bool(re.fullmatch(r'\s*(?:är|har)\s+(?:det här |detta |det |mitt |vårt )?(?:problemet|ärendet|felet)\s+(?:blivit |blivit åtgärdat och )?(?:löst|åtgärdat)\s*[?.!]?\s*', question, re.I))


def answer(recheck):
    if not recheck:
        return 'Kunde inte kontrolleras. Ärendet saknar ett spårbart modellfynd med återkontroll. Uteblivna sökträffar betyder inte att problemet är löst.'
    latest = recheck['history'][-1]
    previous = recheck['history'][0]
    measurements = []
    for label, item in [('Tidigare', previous), ('Senaste', latest)]:
        distances = [f"{f['distanceMetres'] * 1000:.3f} mm" for f in item['findings'] if f.get('distanceMetres') is not None]
        measurements.append(f"{label}: " + (', '.join(distances) if distances else 'inget publicerat mått') + '.')
    return (f"{recheck['label']}. {recheck['reason']}\n"
            + ' '.join(measurements) + '\n'
            f"Ursprunglig kontroll: {previous['jobId']}. Senaste körning: {latest['jobId']} ({latest['jobStatus']}).\n"
            'Bedömningen gäller sparade kontrollbelägg. Ärendets arbetsstatus och ursprungliga plats bevaras.')
