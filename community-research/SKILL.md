---
name: community-research
description: "Use when researching user opinions on Reddit/forums."
version: 1.5.1
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [research, reddit, forums, community, sentiment, workflows]
    related_skills: [blocked-page-recovery, grounded-citations]
---

# Community research (Reddit / forums)

## When to Use

"How do people use X", "what do people recommend", "experiences with X vs Y",
answered from community threads, usually across several follow-up rounds.

## Always-on rules

- **Method before topic.** On a new research topic, first offer a short pass
  on how practitioners research it (tools, prompts, verification), then apply
  that method. The user asked why this was skipped once: jumping straight to
  threads built the method from mistakes instead of from others' experience.
- **Inventory existing tools before building any.** Check `skills_list`, the
  installed research skills (`grounded-citations` keeps a source ledger and
  rejects quotes not literally on the fetched page) and the bundled/optional
  research skills in the Hermes docs (`user-guide/skills/.../research-*`).
  Write a script only for what none covers: hand-built checks otherwise
  duplicate an installed skill the user already has.
- **Propose before running.** List candidate topic angles as numbered items
  (mark the recommended ones), plus page count, read depth (full threads vs
  excerpts) and rough token cost. Estimate that cost as context size per call
  times the number of calls, with thinking tokens counted in the output:
  every call re-sends the whole session, so the pages are the small part.
  The user answers with numbers. Default
  ~40 pages per round, not 100: opinion threads repeat the same question.
  A repeat round on an already-researched topic targets its gaps, adds
  primary sources (official docs, installed skills) and ends with one trial
  on a real question of the user's: a second broad sweep re-finds the first
  round's conclusions.
- **Brief before searching.** Put a short brief in that proposal: the
  question restated sharply, 4-6 sub-questions ordered from basic facts to
  synthesis, for each the evidence that would settle it, and a stop rule
  (what answer changes the decision; minimum sources). Ask the user only what
  only he knows (his constraints, decisions); look up facts yourself and
  mark what stays unknown as UNKNOWN.
- **Evidence table for claims that drive a recommendation.** Columns: claim |
  thread id | verbatim quote from the raw file | verdict = checked-now (you
  verified it on his setup) / poster-reported / inferred (your own
  inference, say so) / unknown. Build it with the `grounded-citations`
  ledger where it fits. Check relationships, not just presence: who did it,
  when, where, which scope; otherwise your own inference gets written up as
  the thread's lesson. Word each claim as narrowly as its quote (poster or
  commenter, about what, in what scope) and put what you conclude from it in
  its own row marked inferred: claims worded as general rules are what the
  independent review sends back most.
- **Independent review before a decision** (approved by the user as a
  standing step; still state count/model/cost before each spawn): one `fast`
  subagent (gpt on Codex, a different family from the writer) gets the
  report, the raw dir and the evidence table, checks each row against the raw
  text only (no web search), and returns KEEP / FIX / REMOVE with the passage.
  Apply its fixes, then tell the user what changed.
- **Cap fan-out.** At most 5 reader subagents per round, about 10 pages
  each with `char_limit` 8000, saving their own raw files. Nesting is set by
  `delegation.max_spawn_depth` (default 1 = every child is a leaf);
  `delegate_task` has no `role` parameter. Total spawned = what you told
  the user.
- **Verify what actually ran.** Check `logs/agent.log` for the model and
  tool each step used, and give reviewers the raw text: agents have silently
  run a cloud model instead of the local one, Hermes' built-in search instead
  of the requested tool, and Codex has claimed to read links it never
  fetched. A model's own "I read it" is not evidence. Token and cost numbers
  come from `state.db`, table `session_model_usage` (one row per session,
  model and task; sum the rows), not from the log.
- **Weight by credibility.** Count concrete setups, measured numbers, failure
  reports, and people with real business/dev workloads. Discount hobbyist
  one-liners, generic praise ("changed my life"), AI-written posts, and authors
  promoting their own repo/plugin (keep their lessons, not their tool). Report
  strong vs weak counts; never base a recommendation on the weak group.
- **Tie findings to the user's own setup.** Before advising, check the live
  config/files the finding touches and say what was checked now vs what is a
  forum claim. Numbers in posts are the poster's: label them unverified.
- **The report file carries the findings, not just links.** One cumulative
  markdown file in Documents (never scratch: it is pruned when idle). It must
  stand alone for another AI to analyze, so keep it at the depth of the chat
  reports:
  - header: unique thread count, read mode per round, pointers to the raw
    data dir and the corpus file;
  - Findings: verdict, strongest lessons with their numbers (marked
    unverified), the user's setup as checked now, ranked recommendations with
    the ones that need the user's yes marked. Put the thread ids on every
    findings line (sub-bullets inherit the parent's): `check_numbers.py`
    cannot attribute numbers on uncited lines;
  - user context (who they are, subscriptions, machines, approval rules,
    decisions already taken) and open questions;
  - per-round details (numbers, failure stories, config names), then the
    grouped link lists, one `- [Title](url) — read status` per thread.
- **Keep raw data next to the report.** Save round files in the shapes below
  and copy them to `Documents/<report>-raw/` after every round. Only thread
  files (search, selected, full, excerpts) sit at the top of that dir. Reader
  notes, evidence ledgers and anything taken from the user's own data go in
  subfolders, and private data never enters the corpus: the scripts read
  every top-level JSON as threads.

## Procedure

1. **Test reading once.** `web_extract` one thread URL. Full thread with
   comments → full-read mode. If it errors that the backend is search-only, the
   fix is `hermes config set web.extract_backend firecrawl` (keyless; the
   user's config, so ask). If nothing can read the host → excerpt mode:
   the search-excerpt-harvest reference of the `blocked-page-recovery` skill. Test
   curl / `.json` / old.reddit / browser at most once each, never per page.
2. **Discover.** 20-40 `web_search` queries in ONE `execute_code` call
   (`reddit <sub> <angle>`, plus neighbouring subs for the same angle). Parse
   `reddit\.com/r/(\w+)/comments/(\w+)`, dedupe against a `seen` set built
   from ALL earlier round files, save `reddit_<round>_search.json` as
   `[{"id","sub","title","txt":[excerpt,...]}]`.
3. **Select by title**, ~8-10 per angle; skip announcements, banned/deleted
   threads and obvious promos. Save the selection file.
4. **Full-read.** `web_extract` takes ≤5 URLs per call; use
   `char_limit≈8000` (post + top comments). ~20 pages per `execute_code` call
   (~100-140 s). Clean: drop images/links, cut the TRUNCATED footer, collapse
   whitespace; save `{id: {"title","url","text"}}` after every batch. A page
   over the limit comes back as head+tail, and its footer names the file
   holding the full text: when the middle matters, read that file instead of
   raising `char_limit` for every page. Print
   ~1.5-3K chars per page in a separate call. Stick to these shapes:
   `build_corpus.py` counts a `[title, text]` list as excerpts and skips
   nested dicts (`{"full_extra": {...}}`) silently; check its counts.
4b. **Check the OP is on each page:** `python scripts/check_op.py RAW_DIR`.
   Read every NONE/LATER opening and skim the TOP ones; a page that opens
   with a reply is `full-noOP` (the OP then comes from the excerpts, which
   `build_corpus.py` appends as full+excerpts). Do not trust subagents'
   own "full" labels: they missed 2 of 13 in one round. TOP does not prove
   the OP is there: when the search excerpt is itself a reply, or the post
   is an image, a page that opens with that reply still scores TOP. Compare
   each TOP opening with the thread title.
4c. **Coverage line per round** in the report header: queries, candidates,
   selected, read status counts (full / full-noOP / excerpt / none), errors
   (403, timeouts), search and extract backends.
5. **Append the round to the report**: its findings at chat-report depth
   plus its link list; update the Findings / context sections when the round
   changes them; copy the round files to the raw dir.
5b. **Check numbers before reporting:**
   `python scripts/check_numbers.py REPORT.md RAW_DIR --cited-only` checks
   every number on a line that names thread ids (sub-bullets inherit the
   parent's ids) against those threads' title, text and excerpts. Each
   unmatched number is either your own measurement (fine) or a mistake: fix
   it. Without --cited-only it also checks uncited lines against all threads
   (numbers > 10 only, weak). Then build the evidence table and, before a
   decision, run the independent review. With the `grounded-citations`
   ledger, attach quotes only from pages that were read (`quote --from` the
   saved page text) and render the Sources block from it; quotes taken from
   search excerpts go in their own table in the report, checked by code
   against the raw search file: an excerpt is not a read page. Keep ledger
   `[n]` numbers off lines that name a thread id: `check_numbers.py` reads
   the citation number as a claim and reports it unmatched.
6. **Report in chat:** verdict first; per angle 3-5 findings with their
   numbers; opinion mapped to the user's setup; report file link; one
   next-step decision; what is not covered (unread pages, read depth, which
   backend served search).
7. **Hand-off** (user will have another AI analyze it, or research is done):
   `python scripts/build_corpus.py REPORT.md RAW_DIR Documents/<name>-corpus.md`
   merges full texts over excerpts per thread and labels each read mode. Tell
   the user both file sizes in tokens (~bytes/4) and to give the analyst the
   report first: the corpus usually exceeds a chat context.

## Pitfalls

- The `execute_code` kernel is reaped after idle and loses variables: start
  each call by reloading the round files and redefining helpers. Its cwd can
  also move (a `terminal` `cd` elsewhere): `os.chdir()` to the round-file dir
  first, and never reuse a list name like `ids` from an earlier cell.
- A page under ~500 chars is unread only if it starts with `ERR`; otherwise
  the thread is genuinely short — mark it read. Banned subreddits return
  "r/X is banned": content is gone, say so.
- Firecrawl on Reddit often returns the comments without the original post:
  13 of 44 full reads in one round, 17 of 116 in another, plus one page that
  held a different thread's text. Run step 4b; never label such a page
  plain `full`. Lessons taken from replies are fine; just don't attribute
  them to the poster.
- Have reader subagents save their raw files themselves, and run merge or
  verify code in the dispatch turn or the next user turn: a turn started by a
  background delegation result runs unattended and may block `execute_code`
  (terminal and file tools still work). Readers also harvest and save the
  search excerpts for their own failed pages. Never retype excerpts from tool
  output by hand: a quote check against a hand-typed file checks your typing,
  not the source.
- Measured fan-out: 5 `fast` subagents (gpt-6.3-astra on Codex) read 50
  threads in ~4.5 min with 42 calls, ~0.88M input tokens (89% cache); 3
  subagents (2 Reddit axes of ~10 pages + one local-docs mapper) took ~8 min,
  26 calls, ~0.84M input (86% cache). The main session costs far more than
  the readers: one long Opus session spent ~25M input tokens (98% cache)
  across research, audits and setup work, ~29x the readers. Keep the main
  session short.
- One thread 403s or times out while others read fine: retry it once via
  old.reddit, then harvest its excerpts (per-page fallback in
  `blocked-page-recovery` → search-excerpt-harvest) and label it
  excerpt-read.
- Count threads by unique id parsed from the report file in code; summing
  round counts double-counts re-read pages.
- After rounds done from excerpts, re-read the strongest ~15 pages in full
  once an extractor works; excerpts miss the best replies.
- Search may be served by a rescue backend even after changing
  `web.search_backend`; it is harmless unless pages start failing.
- Reading is cheap per round, but a long multi-round session is not: every
  tool call re-sends the whole history (7 rounds in one Opus session reached
  ~275K tokens per call, ~22.6M input tokens over ~135 calls, mostly cache).
  Past ~2 rounds, run each round in a fresh session seeded by the report
  file, or have `fast` subagents read pages and return short per-page notes
  (state count/model/cost first). Keep the main model for credibility
  weighting and mapping to the user's setup, at high, not xhigh.
