#!/usr/bin/env python3
"""Optional fresh browser print from the saved government HTML, independent of the crop rebuild."""
import argparse
import csv
import hashlib
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True, help='new directory for comparison prints')
    parser.add_argument('--browser', default='google-chrome', help='Chrome or Chromium executable')
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    print(subprocess.check_output([args.browser, '--version'], text=True).strip())
    with (ROOT / 'sources.tsv').open(encoding='utf-8') as f:
        rows = list(csv.DictReader(f, delimiter='\t'))
    with tempfile.TemporaryDirectory(dir=output) as profile:
        for row in rows:
            html = ROOT / row['source_file']
            if hashlib.sha256(html.read_bytes()).hexdigest() != row['source_sha256']:
                raise ValueError(f'Unexpected source bytes for {html.name}')
            pdf = output / html.with_suffix('.pdf').name
            subprocess.run([args.browser, '--headless', '--disable-gpu', '--disable-background-networking',
                            '--disable-extensions', '--no-first-run', '--no-default-browser-check',
                            '--no-pdf-header-footer', f'--user-data-dir={profile}',
                            f'--print-to-pdf={pdf}', html.as_uri()], check=True, timeout=45)
            data = pdf.read_bytes()
            if not data.startswith(b'%PDF-') or ROOT.as_posix().encode() in data:
                raise ValueError(f'Unexpected browser output for {html.name}')
            print(pdf.name, len(data), hashlib.sha256(data).hexdigest(), flush=True)


if __name__ == '__main__':
    main()
