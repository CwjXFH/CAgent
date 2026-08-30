---
name: download-x-article
description: Download public X/Twitter Articles and tweets to local Markdown with images. Use when the user pastes an x.com or twitter.com status/article URL, asks to save, archive, export, or convert a tweet thread or X Article into Markdown.
license: MIT
compatibility: Requires Python 3.9+ and network access. No third-party packages.
metadata:
  version: "1.0"
  format: agentskills.io
---

# Download X Article

Save a **public** X/Twitter Article or tweet as Markdown plus images. Do not rewrite the article by hand.

## When to use

- User pastes `x.com/.../status/...`, `twitter.com/.../status/...`, or `x.com/i/article/...`
- User asks to 下载 / 保存 / 导出 / 转成 Markdown an X article or tweet

Private, login-only, or paywalled posts are out of scope.

## Procedure

1. Prefer the **status URL** (`/status/<id>`). An `/i/article/<id>` URL is the article id, not always the tweet id; if the script fails, ask for the sharing tweet URL.
2. Run the bundled script. Do not reimplement the converter unless the script is missing.

```bash
python3 scripts/x_article_to_markdown.py "URL" --out ./articles
```

If the current working directory is not this skill folder, use the absolute path to `scripts/x_article_to_markdown.py`.

3. The script prints the Markdown path. Tell the user that path. Default layout:

```
articles/<title-slug>/
├── <title-slug>.md
└── images/
```

4. Keep original wording. Only add the source header the script already writes (author, links, date).
5. Treat the result as a personal archive. Do not republish unless the user has the right to do so.

## CLI

```bash
python3 scripts/x_article_to_markdown.py URL [--out DIR] [--keep-json]
```

`URL` may be a status URL, article URL, or numeric id.

Exit code `0` prints the Markdown file path. Non-zero prints `error: ...` on stderr.

## If the script cannot run

Fetch `https://api.fxtwitter.com/status/<id>` and convert `tweet.article` the same way the script does: `content.blocks` → Markdown, `entityMap` MEDIA/MARKDOWN → images/code, `media_entities` → image files. Regular tweets (no `article`) save tweet text and media only.

## Limits

- Public posts only. The helper API may lag or fail; retry once, then report the error.
- Images are downloaded from `pbs.twimg.com` URLs in the payload.
- This is not an official X API client.
