# Application portal patterns

These are generic patterns, not a promise of accessibility or current site
behaviour. Verify the employer-provided link and visible page. Use only supported
browser interactions, never hidden APIs or token extraction.

| Portal | Typical interaction | Fallback |
|---|---|---|
| Greenhouse | Follow the visible Apply link or inspect an embedded form with supported frame tools | User opens/fills the form if frame is inaccessible |
| Lever | Follow the employer application link, fill labelled text fields and visible dropdowns | Manual answer sheet |
| Workday | The user may need to authenticate; read one wizard page at a time | User authenticates, advances and uploads documents |
| Other | Inspect fields and requirements without guessing; leave unsupported answers for user | Manual answer sheet |

Before transmitting any personal data, present the recipient/site, fields and
values and wait for approval. User personally handles legal agreements,
authentication, CAPTCHAs, PDF uploads, page advancement, and final submission.
Do not retry a blocked site or fabricate a submission, draft or confirmation.
Use the answer sheet in .agents/skills/apply/references/answer-sheet.md for
unsupported forms.
