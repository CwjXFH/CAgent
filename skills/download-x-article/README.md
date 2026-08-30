# download-x-article

Open [Agent Skill](https://agentskills.io/specification) for saving public X/Twitter Articles as Markdown. Same folder works in Cursor, Codex, Claude Code, Gemini CLI, and any LLM that can run a Python script.

This copy lives in the CAgent repo at `skills/download-x-article/`.

## Use without an agent

```bash
python3 scripts/x_article_to_markdown.py "https://x.com/user/status/123" --out ./articles
```

Requires Python 3.9+ and network access. No pip packages.

## Install for agents

This project already contains the skill. Point your agent at this folder, or copy it:

| Agent | Personal | Project |
| --- | --- | --- |
| Cursor | `~/.cursor/skills/download-x-article/` | `.cursor/skills/download-x-article/` |
| Claude Code | `~/.claude/skills/download-x-article/` | `.claude/skills/download-x-article/` |
| Codex | `~/.codex/skills/download-x-article/` | `.codex/skills/download-x-article/` |
| Gemini CLI | `~/.gemini/skills/download-x-article/` | `.gemini/skills/download-x-article/` |
| Copilot | `~/.copilot/skills/download-x-article/` | `.github/skills/download-x-article/` |

Directory name must stay `download-x-article` (matches `name` in `SKILL.md`).

## Use in a chat LLM

Paste `SKILL.md` into the system prompt or as a file attachment, and either:

- let the model run `scripts/x_article_to_markdown.py`, or
- run the script yourself and attach the generated Markdown.

## Notes

Public posts only. Output is for personal reading/archive unless you have rights to redistribute.
