# CV and cover letter render pipeline

Turns the markdown in `data/jobs/<slug>/` into a formatted PDF.

## Usage

    python build.py <input.md> <style.css|fr.css|letter.css> <output.pdf>

`style.css` is the two-column-free CV layout (A4, tight leading, aims at one page by default).
`letter.css` is the one-page cover letter layout.

Cover-letter authoring resources live under `shared/writing/`:
`cover-letter-rules.md`, market conventions, layout templates in `templates/`,
and voice examples for a fictional candidate in `examples/`. Start from the
applicable layout template and replace every placeholder before rendering. The
renderer reads the supplied Markdown; it does not load a letter template
automatically. Both languages use `letter.css`. The shared workflow defines the
body-word limit and approval process.

`fr.css` is the French single-column template. It uses `fr_template.py` and,
when present, `assets/portrait.png`, with no network font dependency. The
portrait that ships is a neutral placeholder: replace it with the user's own
photo, or delete it and the header renders without one. Copy the structure of
`fr-example.md` (a fictional candidate) when writing a new French `cv.md`, but
choose content from the job brief and profile.

French builds do not require pandoc. They reject malformed source, page overflow
and missing source text before replacing their requested output. Render to a
review path first; inspect the page and reading order and obtain approval before
installing a replacement canonical PDF. See
`.claude/skills/tailor-cv/references/cv-fr.md`.

Input, stylesheet and output paths are resolved absolutely. Rendering happens
to a unique candidate beside the requested output; only a valid `%PDF-` file is
atomically moved over the canonical artifact. A stale output can therefore
never make a failed Chrome run look successful.

## Requirements

Two external programs, neither of them Python. The verifier also needs `pypdf`,
from the repository's `requirements.txt`.

**pandoc** converts the markdown to HTML. It is not bundled with anything, so it
has to be installed once: `winget install --id JohnMacFarlane.Pandoc` on
Windows, `brew install pandoc` on macOS, or the package manager on Linux, then
open a new shell. `build.py` checks for it and says this if it is missing.

**A headless Chromium** prints that HTML to A4 pages. Chrome, Chromium and Edge
all work, and `build.py` finds one itself: it tries the cloud container path
(`/opt/pw-browsers/chromium-1194/chrome-linux/chrome`) first, then the standard
Windows and macOS Chrome and Edge locations, then anything named like a
Chromium on PATH. If a machine keeps its browser somewhere unusual, add the
path to `CHROME_CANDIDATES` rather than replacing the list.

## Verify every output

Chrome's `--print-to-pdf` is vector output from the layout engine, the same path
as Ctrl+P in the browser, so the PDF carries selectable text with embedded fonts
and ToUnicode maps. Verify actual extraction; this does not certify any ATS.

Run the repository verifier after every render:

    python ../tools/verify_application_pdf.py out.pdf --kind letter --pages 1 --expect "<name as printed>"

Pass `--render-dir ../../../tmp/pdfs/<slug>` to produce 160 dpi page images for
visual review (needs `pdftoppm`, from poppler). The verifier rejects empty
text, broken Unicode maps, suspicious single-character token spacing, missing
markers and the wrong page count. A CV that fails must be corrected at source
and verified again. There is no secondary CV generation path.

## Markdown conventions the CSS expects

- `# NAME` first, then a single contact line, then the summary paragraph.
- `## SECTION` headings in caps.
- Each entry: a bold employer line, a role/date line, a blank line, then bullets.
  The blank line before bullets is required, otherwise pandoc folds them into
  the paragraph.
- Rendering uses `markdown+hard_line_breaks` so single newlines are kept.
