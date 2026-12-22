---
name: research-router
description: "Use when a question needs outside facts. Triage then route."
version: 0.4.2
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [research, routing, triage, workflows]
    related_skills: [community-research, grounded-citations, blocked-page-recovery, competitor-news-monitor]
---

# Research router

Decides whether a question needs research, which kind, and how much, before
any search runs. The research itself is done by the route's own skill.

## When to Use

The user asks something he does not know and the answer is not in his own
files: "what is the best X", "how do people do X", "where do I start with X",
"is X worth it", "what exists in the market", or asks for research. Also when
a plan depends on a tool, model, price or platform rule that may have changed.

Not for: bugs, edits and questions answered by his repo, files or the current
conversation (work there directly), or a round already approved inside
`community-research`.

## Step 0: Sharpen the question

Before triage, rewrite the question from its goal when it has one of these
shapes:

- it names tools ("X vs Y", "should I add X"): the answer is locked to those
  options, and a better one outside them is never found;
- it asks for "the best X": this returns marketing lists and affiliate
  roundups, the weakest evidence;
- it asks for "everything about X": it has no stop point.

Show what was understood instead of assuming it: a model that misreads the
goal is as confident as one that reads it right, and a sharper question about
the wrong goal wastes the whole round.

1. **Goal in his words.** Quote the sentence of his that states the goal
   (from the message, the conversation or his files). Nothing to quote: ask.
2. **Ask or assume.** An unknown that would change what gets researched or
   answered: ask up to 3 concrete questions and stop, with no proposed
   wording. A small judgment call (who uses the output, for example) is not
   asked: write it in a visible `Assumptions:` line he can correct. Read his
   words before assuming: an agent or tool he says will do the work is a
   user of the output, so plan the rules file from the start and not a
   report alone.
3. **Parts.** List the parts of his original question and mark each one
   kept, changed or dropped in the proposed wording. Dropping or narrowing a
   part is his call; a recommendation alone never closes it. Check the final
   answer against these original parts, not against the proposed wording.
4. **"Ask me".** When he writes «اسألني» or asks to be asked, interview him
   first, up to 3 questions, before any wording.

Then rewrite as: the goal, what must be known to reach it, and which way gives
that with the least work. Named tools become candidate answers, not the
question. The rewrite may widen the options, never replace what he wants with
what seems better.

Show both wordings, one line each (original, proposed), and let the user pick
with one word. His original stays a valid choice, and no search starts on the
proposed wording before he picks it. Leave a question that is already
specific as it is.

## Step 1: Triage line (always visible)

Open the reply or proposal with one line, in the user's language:

`Triage: <type> -> <route> | size: <scout/medium/full> | output for: <user/executing agent> | feeds: <decision or action>`

Pick the type from the table, never from a feeling that the answer is already
known: a model answers stale facts from memory with full confidence and cannot
flag what it never learned. In a sample of the user's real questions, stable
knowledge was rare; most needed practitioner experience or fresh facts.

| Type | Tell | Route | First sources |
|---|---|---|---|
| WORK | answer is in his code, files, logs or analytics | no research | the files themselves |
| FRESH | versions, models, prices, limits, API or platform rules, bank and payment procedures | official first | official docs, changelogs, pricing and status pages; forum threads only as leads |
| PRACTICE | what actually works: growth, ads, SEO, design process, pricing strategy, using AI tools | community | `community-research`, weighted by credibility |
| MARKET | what exists, who sells it, at what price | collect data | a table built and counted by code; `competitor-news-monitor` for an ongoing watch |
| MEASURE | only his own data or a test can answer | propose the test | his analytics, a small A/B, a benchmark on his machine |
| STABLE | textbook knowledge that changes slowly | answer directly | say it is from memory |

- Mixed question: split it and give each part its own type.
- Ask the user only what only he knows and that changes the route (his
  constraints, the decision it feeds); smaller unknowns go in the Step 0
  `Assumptions:` line. Look up facts yourself.

## Step 2: What we already have

Before any search, check for earlier work on the same subject in two places:

- `Documents`: `*-research.md` reports, `*-rules.md` files, their `-raw` dirs
  and `research-runs-log.md`. Limit `search_files` to those files by
  `file_glob`, not all of `Documents`: the repos and worktrees under it repeat
  the same docs and bury the result.
- When the question is about one of his projects: that project's `docs/`, in
  the main worktree only (`git grep` there). Decisions and analyses already
  made live in the repo, not in research reports, and the question may
  describe a state that has since changed.

Read only the matching sections: a whole report loaded into the session is
re-sent on every later call.

Show the user a short summary before searching: what is already known, from
which file and how old, and what is still open. Then:

- the files answer the question: answer from them, give their date, stop;
- they cover part of it: research only the gap, and build the exclusion list
  (thread ids, URLs) from those files in code, so the round does not re-read
  what an earlier one covered and re-find its conclusions;
- nothing on the subject: say so in one line and continue.

## Step 3: Size

- **scout** (default): 5-8 pages, no subagents, read in the main session.
  Question: "what do practitioners do now, and what do they warn against?"
- **medium**: 15-20 pages in one round, for a specific decision the scout
  surfaced.
- **full**: about 40 pages with reader subagents and the independent review
  (the `community-research` procedure). Only for a costly or hard-to-reverse
  decision, a domain full of scams or marketing, or knowledge that will become
  a lasting skill.

Before every step up ask: "would the answer change what we do next?" If not,
stop and act. Above scout, state pages, subagent count, model and cost first.

Estimate the cost from the session, not from the pages: input is about the
context size per call times the number of calls, because every call re-sends
the whole session, and output includes thinking tokens. Page text is the
small part of a scout.

## Step 4: Run the route

- **FRESH**: fetch the official page. Record the date checked and the page's
  own last-updated date; a recent page can cite old data, so check the 2-3
  claims the decision rests on. Docs published from a public git repo: fetch
  the raw file from the repo and take the last-updated date from the last
  commit on its path
  (`api.github.com/repos/<org>/<repo>/commits?path=<file>&per_page=1`); the
  commit date is the page's real last-updated date, which the rendered page
  may not show. No official answer: say so, then treat the rest as PRACTICE.
- **PRACTICE**: load `community-research` and follow it at the chosen size.
- **MARKET**: fix the columns first, collect by code, count in code.
- **MEASURE**: write the test, the metric and the stop rule. Running it on
  anything live or customer-facing needs the user's yes.

## Step 5: Deliverables

1. **Report** for the user: verdict first, checked-now vs reported, what is
   not covered.
2. **Rules file** when the output is for an executing agent:
   `Documents/<topic>-rules.md`, about 60 lines at most, one rule per line:
   `do or avoid | when it applies | source id | verdict (checked-now / official / poster-reported / inferred) | date checked`.
   Only rules that change an action, no background. The executing session
   gets this file, not the report: a long report buries the rules that matter,
   and a rule without source and date goes stale silently.
3. **Later topics** at the end of the report: side topics found on the way
   are listed there and not opened in the same round.
4. **Run-log entry** appended to `Documents/research-runs-log.md`: date,
   question, triage line, size, cost (from `state.db` `session_model_usage`),
   unread pages, check results, and problems as
   what happened / cause / consequence / proposed rule. A proposed rule enters
   a skill only after it shows up in two runs, and always with the user's
   approval.

## Pitfalls

- A skill is text, not enforcement: nothing forces the triage line. If
  answers go out without it twice, propose moving it down a layer (checklist,
  then hook).
- Research can replace doing: reopening settled decisions and widening scope
  are the pattern. Planning talk belongs in one session and the run in a
  fresh one seeded by the report; a session holding both plus one full round
  reached about 6M input tokens.
- Forum numbers are the poster's. Claims about ads, pricing and design end in
  a small test on his own setup, not in more reading.
- Keep each claim as narrow as its quote: who said it (poster or commenter),
  about what, in what scope. Write your own inference as `inferred`.
