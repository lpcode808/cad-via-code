#!/usr/bin/env python3
"""Re-render assets/diagrams/*.mmd to SVG with Mermaid CLI. Skips quietly when mmdc is not installed.
The rendered SVGs are committed, so the site build never needs this. Run it only after editing a .mmd file.
Install: npm install @mermaid-js/mermaid-cli   (then put node_modules/.bin on PATH, or set MMDC)
Set CHROME_PATH to a Chrome or Chromium binary if Mermaid CLI has none of its own.
Usage: python3 render_diagrams.py"""
import json, os, pathlib, shutil, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent / 'draft' if (HERE.parent / 'draft').is_dir() else HERE.parent
DIAGRAMS = ROOT / 'assets' / 'diagrams'
BACKGROUND = '#0f1722'

def main():
    mmdc = os.environ.get('MMDC') or shutil.which('mmdc')
    if not mmdc:
        print('mmdc not found: keeping the committed SVG files. See the docstring to install it.')
        return 0
    cmd_base = [mmdc, '-c', str(DIAGRAMS / 'mermaid-config.json'), '-b', BACKGROUND]
    chrome = os.environ.get('CHROME_PATH')
    if chrome:
        cfg = pathlib.Path(tempfile.mkdtemp()) / 'puppeteer.json'
        cfg.write_text(json.dumps({'executablePath': chrome, 'args': ['--no-sandbox']}))
        cmd_base += ['-p', str(cfg)]
    failed = 0
    for src in sorted(DIAGRAMS.glob('*.mmd')):
        out = src.with_suffix('.svg')
        r = subprocess.run(cmd_base + ['-i', str(src), '-o', str(out), '-I', 'diagram-' + src.stem.replace('_', '-')], capture_output=True, text=True)
        if r.returncode:
            failed += 1
            print('FAILED', src.name, r.stderr.strip()[-300:])
        else:
            print('rendered', out.name, out.stat().st_size, 'bytes')
    return 1 if failed else 0

if __name__ == '__main__':
    sys.exit(main())
