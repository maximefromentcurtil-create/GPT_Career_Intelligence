# Shared cover-letter workflow

The main session follows this file. All paths below are
relative to the project root unless they are Markdown links. This is the shared
authority for letter writing; market conventions control language and the
templates control header structure.

## 1. Resolve the job and gates

When `prepare-application` supplies a slug and confirms the gates and approved
brief are complete, accept that handoff. Otherwise resolve the named job; for
`last` or no name, propose the most recently modified eligible folder and
confirm the role and company. Never create or fetch a posting here.

Standalone, require `posting.md`, `match-analysis.md`, a readable tailored
`cv.md`, stage `screened` or `tailored`, and integer score at least 70 unless
the user explicitly overrides the score. A placeholder saying the CV source is
unreproducible does not provide CV evidence. Stop on `open: no`; offer the
appropriate posting checker for missing or stale freshness. Unknown freshness
may proceed with a visible warning. Report failed gates together and route to
the owning skill or agent. Never draft from a capture stub.

If `tailoring-brief.md` is missing, offer preparation first. Drafting directly
from the analysis requires the user to accept that downgrade; collect the missing
motivation and claim constraints in the conversation. Do not create a second
planning file. For an older brief without a letter argument or a
`### Thread`, resolve those choices with the user and ask preparation to record
them.

## 2. Read the evidence and market resources

Read the following from disk, in order. Job artifacts live under
`data/jobs/<slug>/`.

| Source | Authority |
|---|---|
| `tailoring-brief.md` | `## The role`, approved letter argument and thread, the user's own words, selected evidence, answers and hard honesty limits |
| `data/companies/<company_key>/company.md`, if present | Standing employer answers, company limits, recipient block and approved reference sentences. The brief wins where they differ; reference sentences are optional, never a fixed opening |
| `posting.md` | Actual employer facts, requirements and market |
| `match-analysis.md` | Candidate evidence, relevance, gaps and questions |
| `cv.md` | Consistency with the accompanying CV; never copy its sentences |
| `data/context/profile.md` | Detailed work-history facts and exact relationships |
| `data/context/resume/resume.md` | Master CV evidence and education wording |
| `data/context/application-data.md` | Contact details, availability and work authorisation |
| `data/context/preferences.md` | Binding application narrative preferences |
| This conversation | Confirmed motivation, corrections and voice |

If factual sources conflict, ask. Unresolved claims stay out of the draft.
Search the analysis for open questions, including older `Action:` wording, and
match them to the brief's answered questions.

The screening analysis recommends evidence; its older `Must emphasise` or
`Must address` wording does not prescribe letter coverage or paragraph order.
The approved brief decides the application argument. Do not proactively
volunteer a gap unless asked directly, the user requests it, or omission would
make a nearby claim misleading. Honesty limits remain binding.

Read only the applicable conventions and their linked template and example:

- `market: EN`: [English conventions](en-conventions.md).
- `market: FR`: [French conventions](fr-conventions.md); write in French.

If market is blank, infer from country and posting language and state the
choice. Examples calibrate voice and detail density only. Their historical
facts, dates, motivations and present-tense wording must not be reused as
current evidence. Earlier drafts and reviews are not personal-context
authorities. Do not adopt their introductions or interpretations without
approval; confirmed facts already incorporated into the profile remain
available through that source.

## 3. Draft the application argument

Use the brief to establish why the user wants this work, which experience makes
their contribution credible, and any confirmed reason for choosing this employer.
If motivation is missing, ask a focused question. Do not infer a preference
from having performed an activity, or invent enthusiasm for an employer.

Normally use two principal experiences, with a brief third example only when
it adds a distinct requirement. For each, identify the claim, its source and
the employer need it answers. The letter need not cover every requirement.

Write to the brief's `### Thread`: its thesis, its paragraph order and the
entry of each paragraph. The thesis is what the letter argues and the
paragraphs are its evidence; a paragraph the thread does not hold does not go
in. If drafting shows the thread does not work, say so to the user and propose a
new one rather than drifting from it silently.

The opening should name the position, explain the interest in the work and
connect it to the user's background, so that it arrives at the thesis. Ordinary openings such as "I am applying
for" or "Je souhaite rejoindre" are fine. Avoid specifications, quantified
hooks, prestige praise and explaining the employer's business back to them.

Give each evidence paragraph one purpose: context, personal responsibility,
action, result or engineering significance, and relevance. Describe the work
before specifications. Keep a number or tool only when it establishes scale,
ownership, a result or directly required experience. Remove details whose
absence would not reduce the reader's understanding of the user's capability.

Employer knowledge should explain the user's choice. Remove generic praise that
would work for a competitor after changing the name. An approved reusable
introduction, if later adopted, is optional reference material, never a fixed
opening. Write each language naturally; do not translate an English draft
literally into French.

### The user's words

The brief's `### In the user's words` holds three answers in the user's own
wording. Build the motivation sentence, and one sentence about the main
experience, from them. Keep that wording wherever it is correct: change
grammar, not voice. For a letter answered in another language, translate the
meaning and keep the order and plainness of what the user said. Never write a
moment they did not give.

If the section is missing (an older brief, or one written before this rule),
ask these before drafting, in the letter's language, and wait for the answers.
Before the first question, show the posting's missions and profile quoted in
full and a short account of the day-to-day work, labelled as general knowledge
rather than the posting: nobody can say what they would enjoy in a role they
have only seen summarised.

- EN: "What part of this job would you actually enjoy doing on an ordinary
  day?" / "On <main experience>, tell me one moment: something you decided, got
  wrong, or that surprised you." / "Do you know anything about <company>
  first-hand: a visit, a conversation, a product you have an opinion on?
  'Nothing' is a fine answer."
- FR: « Dans ce poste, qu'est-ce que tu aimerais vraiment faire au
  quotidien ? » / « Sur <expérience principale>, raconte-moi un moment précis :
  une décision que tu as prise, une erreur, ou quelque chose qui t'a surpris. »
  / « Connais-tu <entreprise> de première main : une visite, une discussion, un
  produit sur lequel tu as un avis ? "Rien" est une réponse valable. »

Skip the third question when the company file's `## Motivation` already holds
a reason that passes the swap test in section 4.

### Factual locks

- **Relationship:** distinguish employment, collaboration, software use,
  competition participation and a prototype built for a competition. A project
  using an organisation's software is not a project for that organisation, and
  a prototype built for a competition an agency runs is not that agency's
  prototype: name the relationship precisely.
- **Attribution:** actions and metrics must belong to the named organisation or
  project and date range. Never merge achievements from different roles.
- **Tense:** use present tense only for explicitly ongoing work. Check dates
  before saying "current", "later" or "earlier".
- **Scope:** preserve personal versus team ownership, coursework versus applied
  experience, and design versus built, tested or qualified hardware. Do not
  inflate seniority, scale, duration or outcomes.

### Voice

Write the way the user would explain their work to a colleague they respect:
what they did, what happened, why they care, then stop. The reader is checking
whether they did the work. Plain facts persuade them; commentary makes them suspect a
template. Use first person freely, ordinary verbs, and sentences as long as the
thought needs. Prefer a verb to the noun made from it: "I measured the drift",
not "the measurement of the drift"; « j'ai mesuré la dérive », pas « la mesure
de la dérive ». Technical credibility comes from the work, not from adjectives.

### Paragraph shape

- End each paragraph on the fact itself, or on what it means for the team
  reading. A last sentence that restates the paragraph as a lesson ("This gave
  me practical experience of...", « Cette expérience m'a appris... ») tells the
  reader nothing new, and readers used to AI text count it against the letter.
- Name at most three projects or roles in the body. Tell one properly: the
  context, what the user did themselves, what happened. Give the others a sentence
  or two. The CV carries the rest.
- Open each body paragraph with its entry from the thread: a first sentence
  that ties it to the thesis or to the paragraph before, by the need it
  answers, the skill it carries on, or what the previous one left open. Then
  the facts. The entry is a transition, not a summary: it says why this
  experience comes next, not what it taught. An entry that would fit any
  letter ("Building on this experience", « Fort de cette expérience », « C'est
  dans cette optique que ») is no entry: name the thing that links them.
- Vary how the entries are made, by time, place, problem or result; never a
  fixed "At X, I..." or « Chez X, j'ai... ».
- A motivation sentence approved in the company file may be reused in letters
  to that employer, provided it passes the swap test in section 4.

### Banned words and phrases

`shared/tools/check_letter_style.py` holds the literal English and French
lists of always-empty phrases and runs after every draft (section 4). Do not
draft against a list: a model told to avoid words reaches for their nearest
substitutes. Write plainly, then fix what the checker reports. Words that are
empty in one sense and fine in another ("robust", "particularly",
« véritable ») are judged in the letter review, not banned.

### Banned shapes

Read for these patterns, including equivalent constructions in French:

- Negative parallelism: "X rather than Y", "not X but Y", "X, not Y";
  « non seulement X mais aussi Y », « X plutôt que Y », « ce n'est pas X,
  c'est Y ». State the positive claim. An informative contrast can be a
  separate sentence.
- Countdown negations: "Not X. Not Y. Just Z."
- Self-answered questions: "The result? A working prototype."
- Participial tails adding unearned significance: "..., demonstrating my
  ability to...". Delete them or make a concrete sentence with a subject.
  Its standalone form, a closing "This gave me..." sentence, is covered under
  Paragraph shape.
- Repeated paragraph openings: compare the first two words of body paragraphs.
  Do not mechanically vary sentence patterns within a paragraph.
- Fragments used for emphasis and claims that inflate the stakes of the work.

### Not banned, and do not correct toward these

- Real sequences, including three stages such as modelling, tuning and
  test. The problem is empty abstraction, not the number three.
- A repeated sentence pattern that is the clearest way to say something.
- Plain preference statements such as "I prefer" or "I would rather".
- Bold in the header and signature, which serves the layout.

No em dashes in either language.

### Detectors and humanisers

Never score a letter with an AI detector or run it through a paraphrasing
"humaniser". Detectors misread plain non-native English as machine-written,
and paraphrasers do not fool experienced readers. Do not add errors,
contractions or slang to look human, and do not relax the grammar check.
Correct the user's language and keep their structure and idiom, in the spelling
the market conventions name.

### Length

For both languages, aim for around **350 body words**, with a hard maximum of
**470 words**. Extra words must contribute to the argument; do not pad a clear
shorter letter. Count only the body, excluding the header, salutation, closing
formula and signature. Take the count from the checker's `body words:` line;
do not estimate it. The letter must fit one page with the
existing typography. Cut text instead of shrinking the font or margins.

## 4. Run three checks on every draft

1. **Facts:** verify each factual clause against its source, all four factual
   locks, technical claims, availability and work authorisation, every honesty
   limit, absence of unresolved claims, and consistency with the CV. Trace each
   principal example to an actual employer need. Keep the claim/source and
   honesty-limit checks internal unless the user requests the audit.
2. **Argument:** read aloud. Check that motivation is confirmed, the argument
   is clear, each paragraph has a purpose, and every technical detail earns its
   place. Thread: state the letter's thesis in one sentence from the letter
   alone, then compare it with the brief's; they must say the same thing. Each
   body paragraph's first sentence makes its entry. Remove generic praise,
   defensive gap discussion and CV repetition.
   Swap test: put a competitor's name in place of the employer's. If the
   motivation still reads true, rewrite it from the brief's employer reason or
   the user's words; if there is no real reason, say plainly what draws the user
   to the work and claim nothing about the employer. This applies to a motivation
   sentence taken from the company file too. Then check that the letter holds
   at least one specific choice, observation or engineering judgement that
   belongs to the user, and name its source. If there is none, ask the user for one
   rather than inventing it.
3. **Language and format:** run
   `python shared/tools/check_letter_style.py <letter.md>`,
   adding `--job-dir data/jobs/<slug>` for a candidate in a review directory,
   and fix every FAIL. Then have a fresh reader apply
   [the letter review checklist](letter-review.md). When independent read-only review is available, dispatch the
   `letter-reviewer` agent with the letter path, the market, the company name,
   the brief's `## Letter argument` section copied into the dispatch as
   `argument` (the reviewer needs nothing else from the brief, which is up to
   four times longer), and up to five of the most recent other letters at the same
   `company_key` from `shared/tools/company_index.py`, plus the market's
   paragraph file once it exists. Never include this posting's own letter
   among them. A `repeat_info` quote found in the paragraph file is a copy,
   not a repeat: rewrite that sentence. A platform without that agent applies the
   checklist itself as a separate pass. Fix every FIX finding or tell the user
   why not, and read every CONSIDER. Then check the exact template header and
   remove all placeholders and comments.

Rewrite until all three pass. After every revision, re-run passes 1 and 2 and
the checker script of pass 3.

**The fresh reader runs twice at most.** Run after every revision, it is a
cold agent re-reading the checklist, the letter and the brief to judge a
change of two sentences.

- **On the first draft**, before the user sees it. This is the review that
  finds the shapes a writer cannot see in its own text.
- **On the version the user approves**, once, and only when a body paragraph
  was added or rewritten since the last fresh review. Run it when the user says
  the text is right, before recording the approval. A FIX in a sentence you
  wrote is fixed and shown to them; a FIX in their words is a question, as section 5
  says.
- **In between**, apply [the checklist](letter-review.md) yourself to the
  sentences the revision changed, and to their paragraph's first and last
  sentence. A revision that only cuts, reorders or corrects a fact needs no
  more than that.

The user can ask for a fresh review at any point, and gets one.

## 5. Write, render and verify

Write the letter source as `cover-letter.md`, without YAML frontmatter, using
the market template. The skill may write only letter source, letter PDF, the
form motivation text of section 7 and temporary letter review/render artifacts. It never changes posting frontmatter,
the brief, the company file, the profile or the tracker, and never contacts an
employer.

**Show the Markdown first.** Write the source and run the three checks of
section 4. Then show the brief's `## The role` verbatim, the full Markdown text
and a link to the source file, and
wait for the user's go or their own edits. The wait comes only before the first render: a revision they asked for is rendered once it passes the
checks. Copy the version you
showed to `<review-dir>/cover-letter.first-draft.md` the first time, and to
`<review-dir>/cover-letter.written.md` after every write. Re-read the source from disk before every render and every revision. If the user edited it, keep their text, re-run the three checks on it, and put
anything that any check of section 4 flags in their words (a FAIL, a FIX
finding, a fact) to them as a question rather than reverting or rewriting
them; section 4's "fix" applies to your sentences, not theirs. The review
directory, `<review-dir>`, is `tmp/review/<slug>/` under the project root:
ignored by git, never job data, and kept on disk between sessions until the
lessons step below has run. If
`cover-letter.written.md` is absent all the same, take the file on disk as the baseline and
say that you cannot tell what changed since your last draft. A difference from
`cover-letter.written.md` is the user's edit: say in one line what changed,
build any change they ask for in chat on top of it, never on the version in context,
and refresh `cover-letter.written.md` so the same edit is not reported again.

For a first draft, write the source in the job folder and, once the user gives
their go, render the canonical `<Name>-Cover-Letter.pdf`. If an approved letter already exists, preserve
both approved source and PDF. Write and render the revision in the review
directory; after the user approves, copy the approved pair to the
canonical paths. Review artifacts are working copies, not additional job records.
Always render to a review path when approval status is uncertain.

From the project root, using existing directories:

```text
python shared/cv-render/build.py <letter.md> shared/cv-render/letter.css <letter.pdf>
python shared/tools/verify_application_pdf.py <letter.pdf> --kind letter --pages 1 --expect "<name as printed on the letter>" --render-dir <review-pages>
```

Both languages use `letter.css`, Pandoc and headless Chromium. `fr.css` and
`fr_template.py` are only for the French CV. If rendering fails, report that the
Markdown is reviewable and the PDF is blocked; never claim a completed PDF.

Require verifier success and inspect the rendered page for header rule,
clipping, overlaps, accents and readable spacing; inspect extracted text for
reading order. The verifier checks basic extraction and page count, not facts,
word limits or full source completeness. Fix the source and re-render if any
check fails. Do not change the shared typography for one overlong letter.

## 6. Present and revise

Open with the brief's `## The role`, verbatim. If the brief has none, give a
five-line summary from `posting.md`, labelled as not from the brief, and say
that `prepare-application` should add the section; this workflow does not edit
the brief. Then show the full letter, body word count, main evidence choices, unresolved points,
PDF verification result, the review's CONSIDER findings kept and why, and any
repeated sentences it reported, and links to the source and PDF. Mention a deliberate
omission only when it is useful for the user's decision. Keep the detailed audit
available on request. Ask for changes in emphasis, evidence, tone or length.

After revisions, re-read the source from disk, repeat the checks as section 4
sets them out for a revision, then render and verify again without waiting. New confirmed
facts may be used; offer to persist them through the profile owner. New claim
restrictions belong in the brief through `prepare-application`. Do not silently
edit those authorities. Stop when the user approves; preparation owns the stage
transition and submission owns employer contact.

### After approval: what this letter teaches

Each approved letter improves the next one. Nothing below is written without
the user's yes.

1. **Compare.** Run
   `git diff --no-index --word-diff <review-dir>/cover-letter.first-draft.md <approved cover-letter.md>`.
   Approval in a later session is the normal case and changes nothing: the
   first draft is still in `tmp/review/<slug>/`. Skip the rest of this
   subsection when the two are identical, or when
   `cover-letter.first-draft.md` is missing: then say that there is no first
   draft to learn from. Never use a mid-iteration version as the baseline.
   Once the lessons and the paragraph stock below have been settled, or the user
   has declined them, delete the letter's files from the review directory.
2. **Lessons.** From the user's changes, propose at most three lessons, each one
   sentence with a before and after quote. Propose only lessons that would hold
   for another letter: a change to this posting's facts is not a lesson. The
   user keeps, rewords or drops each. A kept lesson goes under
   `## Lessons from the user's edits` in the market conventions file. A lesson
   that contradicts a rule already there or in this workflow is proposed as an
   edit of that rule instead. At 12 lessons, propose a merge before adding one.
3. **Paragraph stock.** Once `shared/writing/examples/paragraphs-<en|fr>.md`
   exists, propose at most two paragraphs of the approved letter for it.
   Paragraphs the user wrote or rewrote themselves come first. Each must have no
   checker FAIL, no `summary_closer`, `banned_shape` or `catalogue` FIX, at
   most two named projects, and one concrete action or moment. Label each with
   its `role:` (opening, main experience, complementary or close) and its
   source slug. At four paragraphs for that role in that market, the user picks
   the one that goes. The stock is for shape and voice: no sentence in it is
   reused in a letter.

## 7. Form motivation text

Some routes take no letter, only a motivation field with a character limit:
a referral platform, for instance, may take 2000 characters. The brief's `Documents:` line
says when, and gives the limit. The text is `motivation.md` in the job folder:
one artifact per folder, like the letter.

- **Source.** When a letter is also wanted, cut the text from the approved
  letter. Otherwise write it from the approved brief, under every rule of
  sections 3 and 4: the user's words, the factual locks, the voice, the swap
  test, the banned words and shapes.
- **Shape.** Plain text, ready to paste: the body only, with no header, object
  line, salutation, closing formula or signature, and no Markdown emphasis,
  since a form field shows the asterisks. Short paragraphs separated by a blank
  line. The same argument as a letter in fewer words: the post and why this
  work, the main experience, the complementary one, a one-line close.
- **Check.** Run
  `python shared/tools/check_letter_style.py <motivation.md> --form-text <limit>`
  and fix every FAIL. It counts every character of the stripped text, spaces
  and line breaks included, which is what a form field counts; take the number
  from its `characters:` line and never estimate it. Leave about 5% of the
  limit spare, since some fields count a line break as two characters. Then run
  the letter review as in section 4, pass 3.
- **Present.** Show the full text, the character count, and what was cut from
  the letter if there was one. Iterate until the user approves it, as for a
  letter. There is no PDF. Re-read `motivation.md` from disk before each
  revision; the copies are `motivation.first-draft.md` and
  `motivation.written.md`.
