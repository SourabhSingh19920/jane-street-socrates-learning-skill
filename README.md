# Socrates Planner

A Streamlit app that turns a skill, usually a computer science one, into a teaching plan. It uses
the [`socratic-tutor`](https://github.com/janestreet/agent_skills) skill published by Jane Street
and the OpenAI Python SDK, pointed at an Ollama server. It searches learning sites in
Chrome through the Playwright MCP server, and uses no paid API.

Each plan contains a skill map, an ordered content list with web citations, Socratic questions,
exercises, mastery checks, a weekly schedule with spaced review, a diagnostic and a final assessment.

## Run

You need Python 3.14, [Node.js](https://nodejs.org), Google Chrome and Ollama.

```
uv sync
npm install
copy .env.example .env
uv run streamlit run app.py
```

Set these in `.env`:

| Variable | Meaning |
| --- | --- |
| `OLLAMA_BASE_URL` | Address of the Ollama server. `/v1` is added if missing |
| `OLLAMA_MODEL` | Any chat model shown by `ollama list` |
| `SOCRATES_MAX_WORKERS` | Subskills handled at once. Keep 1 unless Ollama runs parallel requests |

### Context length

Ollama's default context can be as small as 4096 tokens, which is too small for this app, and the
OpenAI SDK cannot change it. On Windows, run this once, then quit Ollama from the system tray and
start it again:

```
setx OLLAMA_CONTEXT_LENGTH 16384
```

This applies to every model on that server and uses more memory. `ollama ps` shows the active value.

## How it works

```
request -> SkillMapper -> Researcher (parallel) -> ModuleDesigner (parallel) -> Assessor
                                                                                   |
                              saved plan <- rule audit <- scheduler <--------------+
```

| Folder | Responsibility |
| --- | --- |
| `skills/socratic-tutor` | Unmodified skill file and its MIT licence |
| `socrates/core` | Data models, skill rules, prerequisite ordering, scheduler, source registry |
| `socrates/llm` | Skill loader and the only module that calls the model |
| `socrates/research` | Web search in Chrome through the Playwright MCP server |
| `socrates/agents` | One class per planning step |
| `socrates/services` | Pipeline, saved plans, Markdown export |
| `socrates/ui` | Streamlit views |

- References come from the search pages of freeCodeCamp, MIT OpenCourseWare, MDN and the Python
  docs, opened in a hidden Chrome window with a temporary profile. Your own Chrome
  profile and logins are not used. Change the list in `SEARCH_PAGES` in `socrates/research/browser.py`.
- If a subskill's own phrase finds nothing, pages about the whole topic are used instead.
- Google, Bing, DuckDuckGo and Brave are not used. They answer automated browsers with a CAPTCHA or
  unrelated results.
- Only the search phrases leave your machine.
- Source ids the model invents are rejected and sent back for correction. Only cited sources are listed.
- Drafts that break a skill rule are retried up to three times. Anything still unresolved appears in
  the Rule check tab.
- Plans are saved in `data/plans`, which Git ignores.

## Test

```
uv run pytest
```

The tests use the real OpenAI SDK with a simulated server, so they need neither Ollama nor a network.

## Skill source

`skills/socratic-tutor` was copied from `janestreet/agent_skills` at commit `45a7e47`.
Copyright (c) 2026 Jane Street Group, LLC, MIT licence.
