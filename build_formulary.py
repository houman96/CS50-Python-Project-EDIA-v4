"""Build the offline-capable formulary reader without including any book content."""

import base64
from pathlib import Path
from shutil import copyfile

ROOT = Path(__file__).resolve().parent


def encoded(path):
    return base64.b64encode(path.read_bytes()).decode('ascii')


def build():
    vendor = ROOT / 'vendor' / 'pdfjs'
    page = (ROOT / 'formulary.html').read_text(encoding='utf-8')
    replacements = {
        '@@PDFJS@@': encoded(vendor / 'pdf.min.mjs'),
        '@@PDFWORKER@@': encoded(vendor / 'pdf.worker.min.mjs'),
        '@@READER@@': (ROOT / 'reader.js').read_text(encoding='utf-8'),
    }
    for marker, content in replacements.items():
        if page.count(marker) != 1:
            raise ValueError(f'Expected one {marker} placeholder')
        page = page.replace(marker, content)
    destination = ROOT / 'docs'
    destination.mkdir(exist_ok=True)
    (destination / 'formulary-reader.html').write_text(page, encoding='utf-8')
    (destination / '.nojekyll').touch()
    copyfile(vendor / 'LICENSE', destination / 'PDFJS-LICENSE.txt')
    print('Built the formulary reader.')


if __name__ == '__main__':
    build()
