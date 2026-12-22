# Conventions, CV français

For `market: FR`, write French and use the local single-column template. No
design tool or manual export is needed, and the template is ATS readable.

Do not copy a design from another tool, and do not hand off for a manual
export. Preserve approved PDFs already on disk unless the user asks for a
replacement.

## Template and evidence

Use `shared/cv-render/build.py` with `shared/cv-render/fr.css`.
`fr_template.py` handles the source structure; `assets/portrait.png` is the
portrait. A neutral placeholder ships: replace it with the user's own photo, or
delete it and the header renders without one (a photo is customary on a French
CV, never required). All three live under `shared/cv-render/`.
Read `shared/cv-render/fr-example.md` for the exact input structure, not as a
current work-history or availability authority. Read the brief, screen,
`profile.md` and `application-data.md` before tailoring.

Keep the portrait (when present), charcoal/olive accent, full-width header, contact strip,
section rules and one reading column. Target one A4 page and four relevant
experiences, in antichronological order. Foreground the strongest relevant
evidence in the profile paragraph when its role falls lower on the page.
Keep distinct competence categories and per-experience skills lines.

Tighten wording before removing evidence. Propose omissions based on relevance
to the posting. Never transfer achievements between roles. Ask the user before
dropping a previously agreed experience or changing the page target. Do not
shrink type to hide overflow. Use formal, active French and established technical
acronyms. Name degrees and institutions explicitly. Use current contact details
and availability. Do not infer clearance eligibility from nationality.
No em dashes.

## Source contract

Write UTF-8 `cv.md`, without YAML frontmatter, following `fr-example.md`:

1. `# <First name> <LAST NAME>` document title.
2. `## Nom et titre`: two nonempty lines, name then tailored title.
3. `## Résumé professionnel`: one paragraph.
4. `## Coordonnées`: one field per line, including the full LinkedIn URL.
5. `## Éducation`: each block has degree, institution and dates on three
   nonempty lines. Separate blocks with a blank line.
6. `## Expérience`: each entry starts with `### <dates>`, followed by four
   nonempty lines: organisation/location, role, description, skills line.
7. `## Compétences`: one labelled category per line.
8. `## Langues`: one paragraph.
9. `## Intérêts`: one paragraph.

Headings and source order are mandatory. The visual layout places experience
before education. Do not hard-wrap descriptions across source lines.
Bold markers around fields are stripped; other Markdown is not interpreted.
HTML comments may record metadata and are excluded. Additional visible
sections are rejected rather than silently discarded. Convert a CV written in
another tool explicitly and review the content before rebuilding.

## Render, verify and approve

Use the review directory `tmp/review/<slug>/` (`<review-dir>` below; ignored by git, kept between sessions), then run:

```text
python shared/cv-render/build.py <job>/cv.md shared/cv-render/fr.css <review-dir>/<Name>-CV.pdf
python shared/tools/verify_application_pdf.py <review-dir>/<Name>-CV.pdf --kind cv-fr --pages 1 --expect "<name as printed on the CV>" --render-dir <review-dir>/pages
python shared/tools/ats_check.py <review-dir>/<Name>-CV.pdf --job-dir <job>
```

The last line is the ATS index, a report and never a gate (`SKILL.md`
Step 6). The template's fixed headings (PROFIL, EXPÉRIENCE PROFESSIONNELLE,
FORMATION, COMPÉTENCES) all parse as standard sections.

The renderer requires one page and recovers every source field/paragraph with
pypdf before replacing its requested output. Failure preserves that output.
Intermediate HTML beside the source is retained on failure for diagnosis;
remove it after resolving the error. Successful renders clean it up.

Inspect full-resolution page images for clipping, overlap, small text, accents
and hierarchy. Inspect extracted text for section order and role/employer/date
grouping. Compare Poppler default and layout extraction when available.
Extraction success is not commercial ATS certification.

Show the candidate to the user. Only after document approval install it as
`<job>/<Name>-CV.pdf`. Keep an approved canonical PDF until its replacement
passes verification and approval. There is one canonical CV PDF per job.
`tailor-cv` never changes stage; `prepare-application` owns the package approval
and transition to tailored. Cover letters still use `letter.css`.

## Lessons from the user's edits

Lessons the user kept after comparing a first draft with the CV they approved
(`tailor-cv` Step 8). Apply them. Where one conflicts with the rules in
`SKILL.md` or the brief's honesty limits, those win and the user is told. One
line each, at most 12:
`- <lesson>. Before: "<quote>" After: "<quote>" (<slug>, YYYY-MM-DD)`

None yet.
