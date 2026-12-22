"""Render a CV or cover letter markdown file to PDF.

    python build.py <input.md> <style.css|fr.css|letter.css> <output.pdf> [--pages N]

--pages applies to fr.css only: the exact page count the French CV must fill.
It defaults to 1, the target for every tailored application.

Two external programs are needed, neither of them Python:

  pandoc     converts the markdown to an HTML fragment
  a Chromium Chrome or Edge, run headless, prints that HTML to A4 pages

Both are located at runtime, so the same script works in the ChatGPT hosted
container and on the Windows desktop. Nothing here is hardcoded to one machine.
"""

import importlib.util
import pathlib
import shutil
import subprocess
import sys
import tempfile

# Tried in order, first one that exists wins. The container path stays first so
# the cloud behaviour is unchanged.
CHROME_CANDIDATES = [
    '/opt/pw-browsers/chromium-1194/chrome-linux/chrome',
    r'C:\Program Files\Google\Chrome\Application\chrome.exe',
    r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe',
    r'C:\Program Files\Microsoft\Edge\Application\msedge.exe',
    r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/Applications/Chromium.app/Contents/MacOS/Chromium',
    '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge',
]


# Windows installs pandoc per user and puts it on PATH, but a shell started
# before the install keeps the stale PATH, so look on disk as well.
PANDOC_CANDIDATES = [
    str(pathlib.Path.home() / 'AppData' / 'Local' / 'Pandoc' / 'pandoc.exe'),
    r'C:\Program Files\Pandoc\pandoc.exe',
    r'C:\ProgramData\chocolatey\bin\pandoc.exe',
    '/opt/homebrew/bin/pandoc',
    '/usr/local/bin/pandoc',
]


def find_pandoc():
    found = shutil.which('pandoc')
    if found:
        return found
    for candidate in PANDOC_CANDIDATES:
        if pathlib.Path(candidate).exists():
            return candidate
    sys.exit(
        'pandoc is not on PATH, and it is what converts the markdown to HTML.\n'
        'Install it with:  winget install --id JohnMacFarlane.Pandoc  (Windows)\n'
        '                  brew install pandoc  (macOS), or your package manager\n'
        'then open a new shell so the PATH change takes effect.'
    )


def find_chrome():
    for candidate in CHROME_CANDIDATES:
        if pathlib.Path(candidate).exists():
            return candidate
    for name in ('google-chrome', 'chromium', 'chromium-browser', 'chrome', 'msedge'):
        found = shutil.which(name)
        if found:
            return found
    sys.exit(
        'No Chrome, Chromium or Edge found. Looked in:\n  '
        + '\n  '.join(CHROME_CANDIDATES)
        + '\nInstall one, or add its path to CHROME_CANDIDATES in this file.'
    )


def render(md_arg, css_arg, out_arg, pandoc=None, chrome=None, pages=1):
    """Render one document atomically and return the resolved output path."""
    md = pathlib.Path(md_arg).resolve(strict=True)
    css = pathlib.Path(css_arg).resolve(strict=True)
    out = pathlib.Path(out_arg).resolve(strict=False)
    if not out.parent.is_dir():
        raise SystemExit(f'Output directory does not exist: {out.parent}')

    french = css.name == 'fr.css'
    if french:
        spec = importlib.util.spec_from_file_location('fr_template', pathlib.Path(__file__).with_name('fr_template.py'))
        template = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(template)
        html, source_units = template.build(md.read_text(encoding='utf-8'), css.read_text(encoding='utf-8'), pages)
    else:
        pandoc = pandoc or find_pandoc()
    chrome = chrome or find_chrome()

    # encoding='utf-8' is not optional. Pandoc emits UTF-8, while the Windows
    # locale is commonly cp1252.
    frag = '' if french else subprocess.run(
        [pandoc, str(md), '-f', 'markdown+hard_line_breaks', '-t', 'html5'],
        capture_output=True,
        text=True,
        encoding='utf-8',
        check=True,
    ).stdout
    if not french and not frag.strip():
        raise SystemExit(f'pandoc produced no HTML from {md}. Nothing to render.')

    if not french:
        html = f"""<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Source+Sans+3:wght@400;600;700&display=swap" rel="stylesheet">
<style>{css.read_text(encoding='utf-8')}</style></head><body>{frag}</body></html>"""
    tmp_html = md.with_suffix('.html')
    tmp_html.write_text(html, encoding='utf-8')

    # Chrome sometimes returns zero even when it cannot resolve a relative
    # nested output path. Render to a unique absolute file beside the final
    # artifact, then replace the canonical file only after validating it.
    handle = tempfile.NamedTemporaryFile(
        prefix=f'.{out.stem}.', suffix='.rendering.pdf', dir=out.parent, delete=False
    )
    candidate = pathlib.Path(handle.name)
    handle.close()
    candidate.unlink()

    result = subprocess.run(
        [
            chrome,
            '--headless',
            '--disable-gpu',
            '--no-sandbox',
            '--no-pdf-header-footer',
            f'--print-to-pdf={candidate}',
            tmp_html.resolve().as_uri(),
        ],
        capture_output=True,
        text=True,
        encoding='utf-8',
        errors='replace',
    )

    valid = (
        candidate.is_file()
        and candidate.stat().st_size > 4
        and candidate.read_bytes()[:5] == b'%PDF-'
    )
    if not valid:
        candidate.unlink(missing_ok=True)
        raise SystemExit(
            f'{chrome}\nproduced no valid PDF (exit code {result.returncode}).\n'
            f'Intermediate HTML kept at {tmp_html}\n'
            + (result.stderr or '').strip()[-2000:]
        )

    if french:
        try:
            if result.returncode != 0:
                raise ValueError(f'Chromium exited with code {result.returncode}')
            template.validate_pdf(candidate, source_units, pages)
        except Exception:
            candidate.unlink(missing_ok=True)
            raise
    candidate.replace(out)
    tmp_html.unlink()
    return out


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    pages = 1
    if len(argv) == 5 and argv[3] == '--pages' and argv[4].isdigit() and int(argv[4]) > 0:
        pages = int(argv[4])
        argv = argv[:3]
    if len(argv) != 3:
        raise SystemExit(__doc__)
    out = render(*argv, pages=pages)
    print(out, out.stat().st_size)


if __name__ == '__main__':
    main()
