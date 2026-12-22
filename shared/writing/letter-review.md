# Letter review checklist

A fresh reader's pass over one drafted cover letter or lettre de motivation,
after the writer's own three checks and the letter checker script. Used by
the `letter-reviewer` agent, or by the writer as a separate pass on a platform
without one. Number body paragraphs from 1, starting after the salutation.

Out of scope: facts and attributions, the word count, em dashes, the
template header. Those belong to the writer and the script. Never propose
replacement wording: quote, name the check, give the reason in one line.

## Checks

| Check | Level | Look for | Do not flag |
|---|---|---|---|
| `summary_closer` | FIX | The last sentence of a middle paragraph restates it as a lesson or significance: "This gave me practical experience of...", "These projects are the experience behind...", « Cette expérience m'a appris... », « Ces expériences me donnent une base... » | A paragraph ending on a fact ("The team reached the finals.") or on a concrete observation. The first and last paragraphs. |
| `thread` | FIX | A middle body paragraph whose first sentence opens on a new project, date or place with no link to the thesis in the brief's `### Thread` (or, without one, to the opening) or to the paragraph before. An entry that would fit any letter: "Building on this experience", « Fort de cette expérience », « C'est dans cette optique que ». | A first sentence that names the post's need, the thesis's subject, or what the paragraph before left open. A paragraph that continues the previous one's project. The first and last paragraphs. |
| `catalogue` | FIX | More than three projects or roles named in the body. | Named employers or schools that only date a sentence. |
| `swap_test` | FIX | The motivation still reads true with a competitor's name in place of the employer's. This applies to a sentence taken from the company file too. | A plain statement of what draws the user to the work that claims nothing about the employer. |
| `only_user` | FIX if none | No sentence holds a specific choice, observation or engineering judgement of the user's. When one exists, report it as INFO with its quote. | |
| `banned_shape` | FIX | "Not X but Y", "X rather than Y", "not only... but also"; « non seulement... mais aussi », « plutôt que », « ce n'est pas X, c'est Y »; countdown negations; self-answered questions; ", demonstrating..." tails; fragments for emphasis. | A real contrast stated as its own sentence. A real sequence of three stages. |
| `contextual_word` | CONSIDER | A word carrying weight a fact should carry. EN: deeply, fundamentally, remarkably, uniquely, genuinely, particularly, serves as, stands as, represents, constitutes, utilise, certainly, crucial, enhance, highlighting, valuable, robust. FR: véritable, profondément, particulièrement, réellement, pleinement, s'inscrit, représente, constitue, riche, dynamique, rigoureux, rigoureuse. | "robust" in its control-theory sense; a word doing literal work. |
| `opener_pattern` | CONSIDER | Two or more body paragraphs opening the same way ("At X, I...", « Chez X, j'ai... »). | |
| `spec_density` | CONSIDER | CV-level figures or tool lists that show no scale, ownership or result. | A number that is the result. |
| `register_fr` | CONSIDER | French only: a literal English construction, an anglicism where a French term exists (`essais`, `mise en service`), flattery. | Established technical terms with no French equivalent. |
| `repeat_info` | INFO | A sentence of 8 words or more that appears verbatim in a supplied sibling letter. Repeating is allowed; this is information for the user. | |

## Return format

One line per finding, then a summary line, and nothing else:

```text
<FIX|CONSIDER|INFO> <check> p<N>: "<exact quote, at most 25 words>" | <reason, one line>
summary: <n> FIX, <n> CONSIDER, <n> INFO
```
