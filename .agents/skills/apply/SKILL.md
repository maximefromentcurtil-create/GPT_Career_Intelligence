---
name: apply
description: "Run the complete application workflow for one captured job. Use when the user says to apply to a job and wants preparation followed by submission. This is a compatibility wrapper: prepare-application owns the package and screened-to-tailored, while submit-application owns employer routing and tailored-to-submitted."
---

# Apply

This skill routes between two independently resumable phases. It owns no files
and no stage transition itself.

## Route by current state

1. Resolve the named job folder and read `posting.md`.
2. `lead` or `dropped`: stop. A lead needs screening; a dropped job needs an
   explicit score/dealbreaker override before preparation.
3. `screened`: invoke `prepare-application`. Continue to submission only after
   preparation returns with `stage: tailored` and the user still wants to apply.
4. `tailored`: invoke `submit-application` directly.
5. `submitted`: stop and report that it was already submitted. Never create a
   duplicate application.
6. `closed`: stop and offer to look for a live equivalent.

## Invariants

- Preparation never contacts the employer.
- Submission never rewrites approved application documents.
- A PDF, a design file, form state, email draft, or `applied.md` never proves a
  submission.
- Only `prepare-application` writes `screened -> tailored`.
- Only `submit-application`, after the user confirms, writes
  `tailored -> submitted` and the submission fields.
- The tracker is updated only through `shared/tools/sync_tracker.py`.

If either phase stops for approval, a failed render, an unavailable
browser, or missing evidence, stop the wrapper at the same point. The next
`apply` invocation resumes from the folder rather than restarting.
