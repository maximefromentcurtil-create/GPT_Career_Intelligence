# English CV conventions

For `market: EN`, meaning anything that is not a role in France or a role
joining a French speaking team. Renders through `shared/cv-render/build.py`
with `style.css`.

The master is `data/context/resume/resume.md`. It is the full honest record and
it is never edited by this skill: it is copied into the job folder as `cv.md`
and then reworked there.

The worked exemplar is
`.agents/skills/tailor-cv/references/examples/cv-en-example.md`, a one-page CV
for a fictional candidate (Alex Martin, a robotics and control graduate)
tailored for a controls-engineer posting. It shows the header, the summary and
the subject-section regroup the rules below describe. Read it before writing,
and replace it with one of the user's own approved CVs once one exists.

It lives here, beside the rules, rather than in a job folder: retailoring a job
folder's `cv.md` can then never destroy the reference.

## Structure, literally

`style.css` selects the header **by position** after the `# NAME` heading, the
same way `letter.css` does for the cover letter:

- `h1` is the name, uppercased by the stylesheet.
- `h1 + p` is the contact line. It carries the horizontal rule underneath it,
  which is what makes the header look like a header.
- `h1 + p + p` is the professional summary. It is justified and slightly larger
  than body text.

So exactly two paragraphs stand between the heading and the first `## SECTION`.
Not one, not three.

```markdown
# ALEX MARTIN

Bristol, United Kingdom | +44 7700 900123 | alex.martin@example.com | linkedin.com/in/alex-martin-example

<summary, three or four sentences, written for this posting>

## EDUCATION

**NORTHBRIDGE UNIVERSITY**, Bristol, UK
MEng Mechatronic Engineering (2021 - 2025)
Specialisations: **Control Systems**, **Robotics**, Embedded Software.
Final-year project: a self-balancing delivery robot, from dynamic model to field test.

## <SECTION NAME>

**EMPLOYER OR PROJECT**, City, Country
Role title (Month Year - Month Year)

- Bullet.
- Bullet.
```

A bullet states what the user did and what came of it. It does not end in a
present participle clause telling the reader what to conclude. `SKILL.md` holds
that rule and the line between a tail and a real result; on this template the
practical form is that a bullet ends on a fact, and a consequence worth stating
gets a clause with a subject and a number in it.

Notes on the header:

- **The master's header does not satisfy this.** `resume.md` puts the location
  and the phone on two lines and has no summary paragraph at all, so `h1 + p`
  swallows both contact lines and `h1 + p + p` never matches. Collapsing the
  contact onto one pipe-separated line and adding the summary is the first edit
  of every tailored English CV, and it is the layout failure Step 5 item 8
  exists to catch.
- Pull the contact line from `data/context/application-data.md` rather than
  copying it from an old CV. Include the LinkedIn URL.
- Rendering uses `markdown+hard_line_breaks`, so single newlines are preserved.
  That is what holds the employer line and the role and date line together as
  one block, and it is why the blank line before the bullets is mandatory:
  without it pandoc folds the bullets into the paragraph above.

## The summary

Two or three concise sentences, no bullet list, written fresh for every posting. It is
the only part of the CV that is written rather than selected, and it is where
the reader decides whether to read the rest.

- Open with what the user is, in the vocabulary this employer uses.
- Name the two or three pieces of evidence the brief chose to lead with, in one
  clause each, with a concrete noun in every clause: a system, a standard, a
  number, a named tool.
- Close on the capability the posting asks for that the ordering of the CV does
  not make obvious on its own.

The exemplar's summary is the calibration point: the MEng specialisation, a
self-balancing robot built and tuned end to end, a controls internship with a
measured result, then the test tooling. Four facts,
no adjectives doing work a noun could do, and every one of them answers a line
in the posting.

"No adjectives doing work a noun could do" is the same rule as the banned
adverbs in `SKILL.md`, applied where it actually bites. The summary is the only
written part of the CV, so it is the only place an adverb, an inflated verb or a
participial tail can enter without a bullet's discipline to stop it. Write it as
facts in apposition, the way the exemplar's summary does, and the tells have nowhere
to attach.

## Sections

The master's order is Education, Experience, Selected Engineering Projects,
Technical Skills, Interests. Treat that as a default, not a contract.

- **Education first for a recent graduate.** The degrees are then load-bearing,
  more so on the French side but true here too. With several years of
  experience, Experience goes first.
- **A dedicated section for the posting's subject is the strongest move
  available**, and it is what the exemplar does: a "CONTROL AND ROBOTICS
  PROJECTS" section lifted out of the general projects list and placed directly
  under Education, above Experience. Use it when three or more entries share the
  posting's subject. Name it in the posting's own words.
- **Select roles by relevance.** Keep the entries that best answer the posting.
  Shorten supporting roles to one bullet or omit them when they displace
  stronger evidence. Preserve the true dates of retained entries; do not claim
  an uninterrupted history or treat a selective CV as a full application form.
- Technical Skills and Interests stay last. Reorder the skills so the posting's
  vocabulary is first in each line.

## Length

**One page by default.** Use another length only when the user explicitly
requests it, and record the requested page count in `tailoring-brief.md`.
The existing `style.css` uses A4, 14mm margins, 9.6pt body and 1.36 line height.
Keep that typography. Tighten the summary and bullets, keep the strongest
relevant experiences, and shorten or omit less relevant entries. Prioritise
education, the posting's leading evidence and relevant skills; interests and
peripheral projects are optional when space is tight.

Check the page count on the rendered PDF, not by eye on the markdown.

## Render

From the project root:

```
python shared/cv-render/build.py data/jobs/<slug>/cv.md shared/cv-render/style.css "<review-dir>/<Name>-CV.pdf"
python shared/tools/verify_application_pdf.py "<review-dir>/<Name>-CV.pdf" --kind cv-en --pages <N> --expect "<name as printed on the CV>"
python shared/tools/ats_check.py "<review-dir>/<Name>-CV.pdf" --job-dir data/jobs/<slug>
```

The last line is the ATS index, a report and never a gate (`SKILL.md`
Step 6). On this template it prints an INFO line for a section named for the
posting's subject: a parser may not file those entries as experience. That is
the known cost of the strongest move in "Sections" below, which keeps it.

`<N>` is the brief's page target, 1 unless the user asked for another length.
Copy it to `data/jobs/<slug>/<Name>-CV.pdf` once the user approves it.

`style.css`, never `letter.css`.

`build.py` needs two external programs and checks for both itself, exiting with
a plain message naming the missing one, so run it and read the error rather than
pre-checking by hand.

- **A headless Chromium**, found automatically: the cloud container path, then
  the standard Windows and macOS Chrome and Edge locations, then PATH. This is a PDF
  printer and has nothing to do with an authorised browser.
- **pandoc**, which converts the markdown to HTML. It needs a one time install
  (`winget install --id JohnMacFarlane.Pandoc` on Windows, `brew install pandoc`
  on macOS, the package manager on Linux) and is the one likely to be missing.

On success `build.py` prints the output path and the byte count, and removes the
intermediate HTML itself. If a render fails it keeps that HTML on purpose and
names it, because it is what you inspect to see what the layout did.

Then check two things on the PDF: that it is one page (or the user's explicitly
requested page count), and that the contact
line has a rule under it. A missing rule means the paragraph count in the header
is wrong, which is the one layout failure this setup produces.

## The output is real text

Chrome's `--print-to-pdf` is vector output from the layout engine, so the PDF
carries selectable text with embedded fonts. An ATS can parse it. That is
recorded in
`shared/cv-render/README.md`, which also gives the one-line `pypdf` command for
re-checking it after a stylesheet change.

## Lessons from the user's edits

Lessons the user kept after comparing a first draft with the CV they approved
(`tailor-cv` Step 8). Apply them. Where one conflicts with the rules in
`SKILL.md` or the brief's honesty limits, those win and the user is told. One
line each, at most 12:
`- <lesson>. Before: "<quote>" After: "<quote>" (<slug>, YYYY-MM-DD)`

None yet.
