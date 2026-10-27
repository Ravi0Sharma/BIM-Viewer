"""Bounded document/model conversion in a disposable child process."""
import json
import os
from pathlib import Path
import signal
import subprocess
import sys


def run_bounded(kind, source, output_dir):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    result_file = output_dir / 'processing-result.json'
    timeout = max(1, min(3600, int(os.getenv('WORKSPACE_JOB_TIMEOUT_SECONDS', '180'))))
    process = subprocess.Popen([sys.executable, '-m', 'workspace.cli.processing', kind,
                                str(source), str(output_dir), str(result_file)],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               start_new_session=True)
    try:
        _, error = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.communicate()
        raise ValueError(f'Bearbetningen överskred tidsgränsen {timeout} sekunder.')
    except BaseException:
        if process.poll() is None:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        process.communicate()
        raise
    if process.returncode:
        # Do not include source content, credentials, or an unbounded traceback.
        message = error.decode('utf-8', errors='replace').splitlines()
        raise ValueError(message[-1][:1000] if message else 'Bearbetningen misslyckades.')
    if not result_file.is_file():
        raise ValueError('Bearbetningen avslutades utan validerbart resultat.')
    return json.loads(result_file.read_text())


def main():
    kind, source, output_dir, result_file = sys.argv[1:]
    if kind == 'pdf':
        from workspace.documents.pdf_extract import extract_pdf
        pages, chunks = extract_pdf(source)
        result = {'pages': pages, 'chunks': chunks}
    elif kind == 'model':
        from workspace.models.conversion import convert_model
        result = convert_model(source, output_dir)
    elif kind == 'model-analysis':
        from workspace.models.analysis import analyze_models
        request = json.loads(Path(source).read_text())
        result = analyze_models(request['inputs'], request['parameters'], request.get('recheckTargets'))
    else:
        raise ValueError('Unknown processing kind')
    with Path(result_file).open('w') as target:
        json.dump(result, target, ensure_ascii=False, allow_nan=False)
        target.flush()
        os.fsync(target.fileno())


if __name__ == '__main__':
    # This disposable process has closed all source/output files on return.
    # Native ONNX/MuPDF atexit hooks can hang after a completed conversion;
    # let the OS reclaim native resources after the durable result is written.
    try:
        main()
    except BaseException:
        import traceback
        traceback.print_exc(file=sys.stderr)
        sys.stderr.flush()
        os._exit(1)
    os._exit(0)
