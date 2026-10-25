"""Workspace jobs status."""


def job_json(row, report_details=True):
    result = row.result
    if not report_details and row.type == 'report-analysis' and result and result.get('reportAnalysis'):
        report = result['reportAnalysis']
        # Workspace polling must not repeatedly transfer every report's full text.
        result = {**result, 'reportAnalysis': {**report, 'detailsOmitted': True,
                  'coverage': {**report['coverage'], 'documents': []}}}
    return {'id': row.id, 'type': row.type, 'status': row.status, 'step': row.step,
            'attempts': row.attempts, 'error': row.error, 'result': result, 'createdAt': row.created_at}
