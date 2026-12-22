# ATS navigation patterns

Browser automation patterns for the three ATSs this project can drive. These are
findings from live testing on real application forms.

## Read the dates first

**Copied from the `proficiently` plugin's `shared/references/ats-patterns.md` on
2026-09-03. Every row below carries the same provenance:**

> last verified: 2026-09-03 (inherited from the plugin, not independently
> confirmed by this project)

That wording is deliberate. The date says when this project took the file, not
when anyone watched these selectors work. Until a section carries a
"confirmed on this project" date, treat it as a hypothesis.

This kind of table decays: a route that works on every tenant one week can
answer HTTP 403 on one tenant the next, which is why every row in
`data/capture-routes.md` carries a date. A row with no date is a hypothesis
presented as a fact.

**So: when a section here turns out to be wrong on a real run, fix it and set
its own date to that day, with "confirmed on this project" in place of
"inherited".** The first real application through each ATS is worth the extra
minute that takes.

---

## Greenhouse

> last verified: 2026-09-03 (inherited from the plugin, not independently confirmed)

**Embedding**: cross-origin iframe (`id="grnhse_iframe"`) hosted at
`job-boards.greenhouse.io`.

**Tool access**: `read_page`, `find` and `form_input` **cannot see inside the
cross-origin iframe**. Only `javascript_tool` can extract information from the
host page. This is the whole difficulty of Greenhouse, and the workaround below
removes it entirely.

**URL patterns**:

- Iframe src: `https://boards.greenhouse.io/embed/job_app?for={boardToken}&token={jobId}`
- Direct form URL: `https://job-boards.greenhouse.io/embed/job_app?for={boardToken}&token={jobId}`

**Workaround, and the recommended approach**: extract the two tokens, then
navigate directly to the form URL. That loads the form as a top-level page where
`read_page` and `form_input` work normally.

**Token extraction.** A security filter blocks returning the full URL, so
extract the parameters individually:

```javascript
const iframe = document.getElementById('grnhse_iframe');
const url = new URL(iframe.src);
JSON.stringify({
  boardToken: url.searchParams.get('for'),
  jobToken: url.searchParams.get('token')
});
```

**Standard fields**: First Name*, Last Name*, Email*, Phone*, Resume/CV* (file
upload), Cover Letter (file upload), Location (City)*, Country Code* (dropdown),
LinkedIn Profile, How did you hear?* (dropdown), EEO section, work authorisation
questions, privacy policy checkbox, Submit.

**Apply button text**: "Apply for this job", on the posting page, outside the
iframe.

---

## Lever

> last verified: 2026-09-03 (inherited from the plugin, not independently confirmed)

**Embedding**: no iframe. The form renders natively on `jobs.lever.co`.

**Tool access**: `read_page`, `find` and `form_input` all work directly. This is
the most automation-friendly of the three.

**URL patterns**:

- Job posting: `https://jobs.lever.co/{company}/{jobUUID}`
- Application form: `https://jobs.lever.co/{company}/{jobUUID}/apply`

Appending `/apply` is more reliable than clicking the button.

**Standard fields**: Location* (combobox with GUID values), Resume/CV* (file
upload, via an "ATTACH RESUME/CV" button), Full name*, Pronouns (checkboxes),
Email*, Phone, Current location*, Current company, LinkedIn URL, Twitter URL,
GitHub URL, Portfolio URL, Other website, company-specific custom sections
(visa sponsorship, acknowledgements), an Additional Information textarea that
often serves as the cover letter, EEO survey, Submit.

**Apply button text**: "APPLY FOR THIS JOB", all caps, on the posting page.

**Note for this project**: the Pronouns checkbox group has no cached answer in
`application-data.md`. Leave it blank rather than guessing, and ask the user if
the form requires it.

---

## Workday

> last verified: 2026-09-03 (inherited from the plugin, not independently confirmed)

**Embedding**: no iframe. Redirects to a separate Workday-hosted domain.

**Tool access**: `read_page` works, and buttons, textboxes and dropdown buttons
come back with refs. Two limitations dominate everything else:

- **`read_page` returns only elements in the current viewport.** You must scroll
  to discover all fields on a page.
- **Radio buttons are not returned by the interactive filter at all**, even when
  they are visible on screen. Locate them with `find` and click by coordinate.

**URL patterns**:

- Company careers page: `https://jobs.{company}.com/jobs/job/{jobId}-{slug}/`
- Workday application: `https://{company}.wd{N}.myworkdayjobs.com/en-US/EXT/job/{location}/{title}_{jobId}/apply`
- Apply manually: append `/applyManually`
- Autofill from resume: append `/autofillWithResume`

**Landing page**: "Apply Now" opens a new tab on `*.myworkdayjobs.com` offering
Autofill with Resume, Apply Manually, and Use My Last Application.

**Authentication is the hard blocker.** Workday requires an account and a
sign-in before the wizard starts. **Account creation is prohibited** for this
project's browser lane, as is signing in on the user's behalf. The user signs
in themselves, in their own browser, and the fill only begins on a page that is already
past auth. If a run arrives at a sign-in screen, stop and say so.

**Multi-step wizard**, six pages after auth:

1. My Information
2. My Experience
3. Application Questions
4. Voluntary Disclosures
5. Self Identify
6. Review

**Navigation**: a "Save and Continue" button at the bottom of each page.
Clicking it with empty required fields produces an "Errors Found" box listing
every missing field with clickable links, and the button greys out during
validation. That is a legitimate way to discover the required fields on a page,
but note that it is an advance control: only the main session presses it, and
only with the user's approval, per the agent's prohibitions.

**Page 1, My Information, top to bottom**:

1. How Did You Hear About Us?* Hierarchical dropdown with categories ("Job
   Board/Job Posting", "Social Media/Internet") and sub-options. Opens as a
   popup list with a Search textbox, which appears as `textbox "Search"` in
   `read_page`. The answer is the cached one in `application-data.md`.
2. Have you previously worked for this organization?* Yes/No radios. **Not
   visible to `read_page`**; use `find` or a coordinate click. The answer is in
   `application-data.md`.
3. Country* Button dropdown, **pre-filled "United States of America"**. This
   must be changed on every application unless the user lives there. It
   appears as `button "Country United States of America Required"`.
4. Name: First Name* (textbox with a suggestions button), Last Name*.
5. Address: Address Line 1, City, State (dropdown "Select One"), Postal Code.
   Optional on some tenants, required on others.
6. Email Address, read-only, pre-filled from the Workday account.
7. Phone: Phone Device Type* (dropdown "Select One Required"), Phone Number*.
   Choose the device type that matches the number in `application-data.md`.

**Dropdown interaction**: Workday dropdowns are `button` elements that open
popup panels, not `select` elements. Click the button, wait for the popup, then
click the option. For hierarchical ones, use the Search textbox to filter first.

---

## Summary

| | Greenhouse | Lever | Workday |
|---|---|---|---|
| Iframe | Yes, cross-origin | No | No |
| `read_page` works | No, needs the token workaround | Yes | Yes, viewport only |
| `form_input` works | After the workaround | Yes | Yes, after auth |
| Auth required | No | No | **Yes, an account** |
| Form type | Single page | Single page | Six-page wizard |
| Difficulty | Medium | Easy | Hard |

Recommended approach by ATS:

- **Lever**: read the page, fill with `form_input` against the refs. Nothing
  special.
- **Greenhouse**: extract the iframe tokens, navigate to the direct form URL,
  then treat it like Lever.
- **Workday**: The user signs in first. Then scroll each wizard page to discover
  every field, use `find` and coordinate clicks for radios, and drive the
  dropdowns as popup panels. Expect this one to need the user at the keyboard.

## What is missing from this file

Everything that is not Greenhouse, Lever or Workday. SmartRecruiters, iCIMS,
Ashby, Teamtailor, SuccessFactors and LinkedIn Easy Apply are common and have
no patterns here, which is why they route to the
hand-off pack in `.claude/skills/apply/references/answer-sheet.md` instead.

Adding a section here is how one of them stops being a hand-off. Do that from an
observed run, with a real date, not from a guess.
