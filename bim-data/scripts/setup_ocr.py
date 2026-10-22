#!/usr/bin/env python3
"""Install pinned official Swedish/English OCR language data in local runtime."""
import argparse
import hashlib
import json
from pathlib import Path
import urllib.request

COMMIT = '87416418657359cb625c412a48b6e1d6d41c29bd'
LANGUAGES = {
    'swe': 'f7304988d41f833efebcc2d529df54b1903ecebbc3da1faabd19a0fddd4fe586',
    'eng': '7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2',
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory', type=Path, default=Path(__file__).resolve().parents[2] / 'bim-main/.runtime/tessdata')
    parser.add_argument('--offline', action='store_true', help='Verify existing files without downloads')
    args = parser.parse_args()
    args.directory.mkdir(parents=True, exist_ok=True)
    sources = []
    for language, expected in LANGUAGES.items():
        url = f'https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/{COMMIT}/{language}.traineddata'
        path = args.directory / f'{language}.traineddata'
        if path.exists():
            data = path.read_bytes()
        elif args.offline:
            raise SystemExit(f'Missing OCR language file: {path}')
        else:
            with urllib.request.urlopen(url, timeout=60) as response:
                data = response.read(20_000_000)
        actual = hashlib.sha256(data).hexdigest()
        if actual != expected:
            raise SystemExit(f'OCR language checksum mismatch: {language}; existing files were not changed')
        if not path.exists():
            with path.open('xb') as target:
                target.write(data)
        sources.append({'language': language, 'url': url, 'sha256': actual, 'bytes': len(data)})
    if not args.offline:
        (args.directory / 'sources.json').write_text(json.dumps(sources, indent=2) + '\n')
    print(f'Verified swe+eng OCR data: {args.directory.resolve()}')


if __name__ == '__main__':
    main()
