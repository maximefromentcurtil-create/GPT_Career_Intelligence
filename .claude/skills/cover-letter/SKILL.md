---
name: cover-letter
description: "Write or revise an English cover letter or French lettre de motivation for an existing screened job, or the character-limited motivation text (motivation.md) a form takes instead, using the shared writing workflow. Runs drafting, PDF verification and revisions in the main session; never submits."
model: opus
effort: high
---

# Cover letter

Write or revise the letter in the main session using the shared
[cover-letter workflow](../../../shared/writing/cover-letter-rules.md).
Read it before proceeding; all source paths in that workflow are project-root
relative. It owns the gates, evidence hierarchy, market routing, writing rules,
three review passes, candidate rendering, verification and revision sequence.

Both platforms use the same shared files. Do not introduce local writing rules
or copies of conventions, templates or examples in this skill directory.

## Ownership

- Accept preparation's completed gates and approved brief when supplied.
- Write only letter source, letter PDF and temporary letter review artifacts.
- Preserve an approved source and PDF until the user approves their replacements.
- Do not fetch postings, edit job frontmatter, the brief or profile, change
  stages, touch the tracker, or run its sync.
- Do not fill forms, create email drafts, send or submit anything.
- `prepare-application` owns `screened -> tailored`; `submit-application` owns
  `tailored -> submitted` after the user confirms.
