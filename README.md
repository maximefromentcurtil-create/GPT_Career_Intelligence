# Career Intelligence

An open-source, human-supervised job search workflow for ChatGPT and Codex.
Discover opportunities, capture and screen them against verified experience,
draft English or French applications, and track follow-ups without an
autonomous application bot or a separate model API integration.

Adapted from [HaqpYc/claude-jobs-template](https://github.com/HaqpYc/claude-jobs-template),
MIT licensed. The original copyright and licence are preserved in LICENSE.
See [migration notes](docs/MIGRATION.md).

## Start here

1. **Create a separate private copy** before entering a CV, application answers,
   employer contacts or application history. This public repository contains
   generic templates only.
2. Open the private repository in Codex or a ChatGPT coding environment with
   access to its checkout. A GitHub connector by itself cannot run Python.
3. Install Python 3.10+ and the two dependencies:

   ```sh
   python -m pip install -r requirements.txt
   ```

   Install Pandoc and a working Chrome/Chromium/Edge for PDF rendering.
4. Ask the assistant to read AGENTS.md and docs/WORKFLOW.md. Fill and approve
   data/context/profile.md, preferences.md, application-data.md, and
   resume/resume.md. Remove each TEMPLATE marker only when complete. Optionally
   add target companies. Never put real information into the public template.
5. Run:

   ```sh
   python -m unittest discover -s shared/tests
   python shared/tools/check_workflow_contracts.py
   python shared/tools/sync_tracker.py --check
   ```

   Unfilled template warnings are expected for the public copy. Browser
   integration tests require a functioning local browser, not just a launcher.

## What to ask ChatGPT/Codex

| Goal | Example |
|---|---|
| Research employers and contacts | Research ten relevant organisations with accessible internship routes |
| Discover openings | Run the sweep skill for my preferences; show candidates for review |
| Capture a posting | Capture this official job URL and verify the requirements |
| Screen | Run the job-screener role on my new leads |
| Tailor | Prepare an application for this slug, without submitting |
| CV only | Use tailor-cv for this job |
| Letter only | Use cover-letter for this job |
| Handoff | Prepare the approved application for me to submit |
| Follow-up | Check my application replies and propose tracker changes |

Where supported, local Codex skill mentions use $sweep, $prepare-application,
$tailor-cv, $cover-letter, $submit-application and $follow-up. In other chat
surfaces, use the natural-language request and read the matching SKILL.md.
Native roles are optional; the Markdown role contracts also work sequentially.
See [runtime guide](docs/RUNTIME.md) for what each surface can actually do.

## How it works

```
AGENTS.md              Short repository guidance and routing
.agents/skills/        10 reusable workflows
.codex/agents/         9 optional native Codex agent definitions (TOML)
docs/roles/            Detailed portable role instructions
docs/WORKFLOW.md       Complete operating manual, state and field ownership
data/context/          Candidate profile, preferences, CV, application answers
data/jobs/             One folder per active posting
data/archive/          Closed, rejected-at-screening or submitted postings
data/companies/        Approved reusable employer-specific context
shared/tools/          Deterministic Python utilities and validators
shared/cv-render/      Markdown-to-PDF styles and renderer
shared/dashboard/      Local read-only application dashboard
shared/tests/          Regression tests
```

Discover → capture → screen → freshness check → tailor → user submits →
follow-up. The job folder's posting.md is the single source of truth. The
Excel workbook is regenerated from job folders; its designated notes/contacts
columns are the only user-maintained exceptions. Never edit its generated cells
with an AI file tool.

Run the reports and dashboard:

```sh
python shared/tools/pipeline_report.py queue
python shared/tools/pipeline_report.py outcomes
python shared/tools/sync_tracker.py --check
python shared/tools/sync_tracker.py
python shared/dashboard/server.py
```

Open http://127.0.0.1:8765/ on the machine running the dashboard. Do not expose
it publicly. The original fit rubric is preserved (role 30, skills 25, seniority
15, location 15, sector 10, compensation 5, gate 70). Accessibility and timing
notes are additional advisory evidence, not a probability of success.

## Privacy and execution limits

The assistant does not submit forms or send emails. The user selects leads,
approves documents, approves form/email data, and confirms actual submission.
A missing browser or connector is an explicit handoff, not simulated success.
Usage reporting is based on measured counts if exposed, otherwise unmeasured.
This project does not schedule itself; you can configure a recurring shortlist
later, never an unattended application submission.

Before any public release run
`python shared/tools/check_public_template.py` and inspect the staged diff and
history. Never transfer an application folder or private repo history here.

## Learn while using it

Read [learning guide](docs/LEARNING.md), then [workflow](docs/WORKFLOW.md),
[discovery skill](.agents/skills/sweep/SKILL.md) and
[capture contract](docs/roles/references/capture-contract.md). The migration
notes explain each platform substitution and the limits of the current release.

## Licence

MIT. Original work © 2026 HaqpYc; see LICENSE.
