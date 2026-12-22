# Hermes research skills

Two skills for [Hermes Agent](https://hermes-agent.nousresearch.com/docs) that turn "look into X for me" into a checked, sized piece of research instead of a long unfocused one.

| Skill | Version | What it does |
|---|---|---|
| `research-router` | 0.4.2 | Decides whether a question needs research, which kind and how much, before any search runs. |
| `community-research` | 1.5.1 | The procedure for research from Reddit and forum threads, with scripts that check quotes, numbers and missing original posts. |

## research-router

- **Sharpens the question without replacing it.** It quotes the goal in your own words or asks for it, asks up to 3 questions only when an unknown would change the result, writes smaller guesses in a visible `Assumptions:` line, and lists every part of your original question as kept, changed or dropped. You pick between your wording and the proposed one before anything is searched.
- **Triage line.** Every answer opens with the question type and its route: your own files (no research), official docs first, community experience, market data, a test on your own data, or stable knowledge.
- **Checks what you already have** in earlier reports and in the project's own docs before searching.
- **Three sizes.** Scout (5-8 pages, no subagents) by default, then medium and full, with a "would the answer change what we do next?" check before each step up.
- **Deliverables.** A report, a short rules file when another agent will do the work, a list of later topics that are not opened in the same round, and a run-log entry with cost and problems.

Write `ask me` (or `اسألني`) and it interviews you first.

## community-research

Propose before running, discover threads, read them in full, check that the original post is really on the page, check every cited number against the raw text, build an evidence table with verbatim quotes, and have a different model review it before a decision. Three small Python scripts do the mechanical checks:

- `scripts/check_op.py`: finds pages that came back as comments without the original post.
- `scripts/check_numbers.py`: checks numbers in the report against the cited threads.
- `scripts/build_corpus.py`: merges the raw data into one file for another model to analyse.

## Requirements

- Hermes Agent. Developed on v1.0.8 (canary) on Windows.
- Working `web_search` and `web_extract` (developed with the Firecrawl extract backend).
- The built-in skills `grounded-citations`, `blocked-page-recovery` and `competitor-news-monitor`, which these skills refer to.
- Python 3 for the scripts.
- Optional: subagents (`delegate_task`) for the full size and the independent review.

## Install

```bash
hermes skills install MrKrisps/hermes-research-skills/research-router --category research
hermes skills install MrKrisps/hermes-research-skills/community-research --category research
```

Or copy the two folders into the `skills/research/` folder of your Hermes home.

## Use

Ask normally, for example "I want to build a Roblox map, look into it", or name the skill: "load research-router and follow it". The router writes its files to `Documents`: `<topic>-research.md`, `<topic>-rules.md`, `<report>-raw/` and `research-runs-log.md`.

## Status and limits

- Early. Both skills were built and tuned in one person's setup over a few days. The router has run on three real questions: a forum scout, a question answered from local files with no research, and an official-docs plus forum scout that produced a rules file.
- Not yet exercised through the router: the market-data and own-data routes, and the medium and full sizes.
- A skill is text, not enforcement. The model can still skip a step; the visible triage line, assumptions line and parts list exist so you can see when it does.
- The model names, token counts and timings inside the skills are measurements from that one setup. Yours will differ.
- Reddit pages are sometimes blocked. The skill then works from search excerpts and labels them as excerpts, not as read pages.
- The skills assume a user who wants the count, model and cost stated before subagents are spawned.

## بالعربي

مهارتين لـ Hermes Agent للبحث. الأولى `research-router` تفرز السؤال قبل أي بحث: تسألك لو فيه غموض يغيّر النتيجة، وتكتب افتراضاتها ظاهرة، وما تشيل جزء من سؤالك من عندها، وتبدأ باستطلاع صغير. والثانية `community-research` طريقة بحث في Reddit والمنتديات مع فحص الاقتباسات والأرقام بالكود. التركيب بالأمرين اللي فوق، أو انسخ المجلدين إلى `skills/research`.

## License

MIT
