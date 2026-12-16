# Privacy and documentation rules (owner, 2026-12-16)

Naod: "always make it private for things that cannot be exposed, as much as GitHub allows, without losing the benefits of the public."
Read this before every new implementation, repo, doc, workflow or file. These rules are permanent.

## What may be public
Only what free GitHub hosting needs:
- **shelfmade-dashboard (public):** the Studio app (docs/app), its data files, workflows and code.
- **content-engine (public):** gh-pages videos for review, review cards, workflows and code.
Everything else goes in a private repo: **geary-town**, **Eri-Doodles**, **scanner-v2**, and **studio-private** for all docs (moved there 2026-12-16; code comments saying `docs/X.md` mean `studio-private/<repo>/docs/X.md`). The main work log is studio-private/shelfmade-dashboard/docs/OWNER-WORK-LOG.md.

## Never put in a public repo
- Emails, real names, Mac user paths (/Users/...), home address, phone numbers, account ids beyond public channel ids.
- Keys, tokens, passwords, refresh tokens, ntfy topic codes (scanner code), Modal or Kaggle tokens. Keys live only in GitHub Actions secrets or local .env files, never in files or logs.
- Plans, work logs, incident notes, research, money and cost notes, review decisions. These are docs, and docs go private.
- Trading or scanner details of any kind.

## Before every commit to a public repo
1. Run this check, and fix anything it finds before pushing:
   `git grep -nIE "@gmail\.com|/Users/|sk-|ghp_|github_pat_[A-Za-z0-9]|AKIA|AIza|1//0|sv2-"`
2. Write new docs in the private docs repo, never in a public repo.
3. Write logs and printouts without secrets, emails or names.

## New things
- New system or channel: a private repo. Only the finished, reviewable video goes to the public review app, through the one content-engine key.
- New doc: in the private docs repo, linked from that system's README.
- Every change gets a line in the private work log and an update to the system's own doc. This rule is unchanged.

## Known history
Old commits in the public repos still hold three channel emails and one Mac path. These were removed from the current files on 2026-12-16. The risk is low, so the history was not rewritten.
