# Learn by building

1. **Git and GitHub.** A repository holds files and a commit history. GitHub hosts
   the repository; Git is the version-control program. Run git status,
   git log --oneline -5 and git diff to see changes. A branch isolates changes
   before merging; a fork preserves the upstream relationship, whereas a
   repository created from a template starts a new history. Never push personal
   data to the public template.
2. **Instructions vs code.** AGENTS.md is durable guidance. A SKILL.md is a
   reusable procedure the model reads when relevant. An agent is a specialised
   model session; the Markdown role describes its job and TOML registers it in
   Codex. Python deterministically validates and synchronises data. Prompt
   boundaries are not security controls.
3. **State machine.** Read the manual's stage transition table. Inspect a
   posting.md in a synthetic job folder; YAML-like frontmatter stores machine
   fields, Markdown body stores evidence. An approved PDF is not proof of
   submission. Run the tracker check to see consistency.
4. **Context engineering.** Fill your private profile with accurate evidence;
   the screener reads the profile and preferences, not claims it invented.
   A well-designed skill gives the model only the context it needs.
5. **Connectors.** Web search finds leads; a browser reads dynamic pages; a mail
   connector accesses authorised messages. Each has a different capability and
   approval boundary. Test unavailable-tool handoffs before giving real access.
6. **Testing.** Run the unit suite, contract check, tracker check and public
   release guard. Integration tests exercise actual PDF rendering only when a
   real browser is available. Tests are evidence, not a prediction of success on
   every employer's website.
7. **Iterate safely.** Start with a synthetic opportunity, then capture one
   genuine opening after the profile is approved. Inspect score and evidence,
   prepare the Markdown, review the PDF, then decide whether to apply. Keep
   changes in private commits. Only then scale to a small weekly sweep.
