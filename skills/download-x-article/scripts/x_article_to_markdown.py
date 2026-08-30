#!/usr/bin/env python3
"""Download a public X/Twitter post or Article and save Markdown + images.

Stdlib only. Works from any agent, CLI, or LLM that can run Python 3.9+.

Usage:
  python3 x_article_to_markdown.py URL [--out DIR] [--keep-json]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

API = "https://api.fxtwitter.com/status/{id}"
STATUS_RE = re.compile(r"(?:/status/|/i/web/status/)(\d+)")
ARTICLE_RE = re.compile(r"/i/article/(\d+)")
ID_RE = re.compile(r"^\d+$")
UNSAFE_FS = re.compile(r'[\\/:*?"<>|\n\r\t]+')
USER_AGENT = "x-article-to-markdown/1.0"


class ConvertError(Exception):
    pass


def parse_id(source: str) -> str:
    text = source.strip()
    if ID_RE.fullmatch(text):
        return text
    match = STATUS_RE.search(text)
    if match:
        return match.group(1)
    match = ARTICLE_RE.search(text)
    if match:
        return match.group(1)
    raise ConvertError(
        "Could not find a tweet/article id. Pass a status URL like "
        "https://x.com/user/status/123, an article URL, or a numeric id."
    )


def http_get(url: str, timeout: int = 30) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read()
    except urllib.error.HTTPError as exc:
        raise ConvertError(f"HTTP {exc.code} fetching {url}") from exc
    except urllib.error.URLError as exc:
        raise ConvertError(f"Network error fetching {url}: {exc.reason}") from exc


def fetch_tweet(tweet_id: str) -> dict:
    payload = json.loads(http_get(API.format(id=tweet_id)).decode("utf-8"))
    if payload.get("code") != 200 or "tweet" not in payload:
        raise ConvertError(f"API did not return a tweet: {payload.get('message', payload)}")
    return payload


def slugify(title: str, fallback: str) -> str:
    slug = UNSAFE_FS.sub("-", title).strip(" .-")
    slug = re.sub(r"\s+", "-", slug)
    return slug[:80] or fallback


def apply_inline_styles(text: str, ranges: list[dict]) -> str:
    if not ranges:
        return text
    chars = list(text)
    for item in sorted(ranges, key=lambda r: r["offset"], reverse=True):
        if item.get("style") != "Bold":
            continue
        start = item["offset"]
        end = start + item["length"]
        if start < 0 or end > len(chars) or start >= end:
            continue
        chars.insert(end, "**")
        chars.insert(start, "**")
    return "".join(chars)


def is_heading_like(text: str, ranges: list[dict]) -> bool:
    bold = [r for r in ranges if r.get("style") == "Bold" and r.get("offset") == 0]
    if not bold:
        return False
    length = bold[0]["length"]
    if length == len(text):
        return True
    return length >= 8 and length / max(len(text), 1) >= 0.85


def entity_lookup(entity_map) -> dict[str, dict]:
    if isinstance(entity_map, dict):
        return {str(k): v for k, v in entity_map.items()}
    return {str(item["key"]): item["value"] for item in entity_map or []}


def media_lookup(media_entities: list[dict]) -> dict[str, dict]:
    return {str(item["media_id"]): item for item in media_entities or []}


def image_filename(url: str, media_id: str) -> str:
    suffix = Path(url.split("?")[0]).suffix or ".jpg"
    return f"{media_id}{suffix}"


def download_image(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        return
    dest.write_bytes(http_get(url))


def render_atomic(entity: dict, media_by_id: dict[str, dict], img_dir: Path) -> str:
    etype = entity.get("type")
    data = entity.get("data") or {}
    if etype == "MARKDOWN":
        return (data.get("markdown") or "").strip()
    if etype != "MEDIA":
        return ""
    lines: list[str] = []
    for item in data.get("mediaItems") or []:
        media_id = str(item.get("mediaId", ""))
        media = media_by_id.get(media_id)
        if media is None:
            continue
        url = media["media_info"]["original_img_url"]
        name = image_filename(url, media_id)
        download_image(url, img_dir / name)
        lines.append(f"![](images/{name})")
    return "\n\n".join(lines)


def save_cover(article: dict, img_dir: Path) -> str:
    cover = article.get("cover_media") or {}
    info = cover.get("media_info") or {}
    url = info.get("original_img_url")
    if not url:
        return ""
    media_id = str(cover.get("media_id") or "cover")
    name = image_filename(url, media_id)
    download_image(url, img_dir / name)
    return f"![](images/{name})"


def convert_article(tweet: dict, img_dir: Path) -> str:
    article = tweet["article"]
    content = article["content"]
    entities = entity_lookup(content.get("entityMap"))
    media_by_id = media_lookup(article.get("media_entities") or [])
    author = tweet["author"]

    lines = [
        f"# {article['title']}",
        "",
        f"> 作者：{author['name']} ([@{author['screen_name']}]({author['url']}))  ",
        f"> 原文：[X Article](https://x.com/i/article/{article['id']}) · [推文]({tweet['url']})  ",
        f"> 发布：{(article.get('created_at') or '')[:10]}",
        "",
    ]
    cover = save_cover(article, img_dir)
    if cover:
        lines.extend([cover, ""])

    list_buffer: list[str] = []
    list_kind: str | None = None
    ordered_index = 0

    def flush_list() -> None:
        nonlocal list_buffer, list_kind, ordered_index
        if list_buffer:
            lines.extend(list_buffer)
            lines.append("")
        list_buffer = []
        list_kind = None
        ordered_index = 0

    for block in content.get("blocks") or []:
        btype = block.get("type")
        text = block.get("text") or ""
        styles = block.get("inlineStyleRanges") or []
        ranges = block.get("entityRanges") or []

        if btype in {"unordered-list-item", "ordered-list-item"}:
            if list_kind != btype:
                flush_list()
                list_kind = btype
            styled = apply_inline_styles(text, styles)
            if btype == "unordered-list-item":
                list_buffer.append(f"- {styled}")
            else:
                ordered_index += 1
                list_buffer.append(f"{ordered_index}. {styled}")
            continue

        flush_list()

        if btype == "atomic":
            parts = []
            for er in ranges:
                entity = entities.get(str(er["key"]))
                if entity is None:
                    continue
                part = render_atomic(entity, media_by_id, img_dir)
                if part:
                    parts.append(part)
            if parts:
                lines.append("\n\n".join(parts))
                lines.append("")
            continue

        if btype == "header-two":
            lines.extend([f"## {text.strip()}", ""])
            continue

        if btype == "blockquote":
            lines.extend([f"> {apply_inline_styles(text, styles)}", ""])
            continue

        if btype == "unstyled":
            if text.strip() == "":
                continue
            if is_heading_like(text, styles):
                lines.extend([f"### {text.strip()}", ""])
            else:
                lines.extend([apply_inline_styles(text, styles), ""])
            continue

        if text.strip():
            lines.extend([apply_inline_styles(text, styles), ""])

    flush_list()
    while lines and lines[-1] == "":
        lines.pop()
    lines.append("")
    return "\n".join(lines)


def iter_tweet_media(tweet: dict) -> list[dict]:
    raw = tweet.get("media")
    if raw is None:
        raw = tweet.get("media_extended")
    items: list = []
    if isinstance(raw, dict):
        items = list(raw.get("all") or raw.get("photos") or [])
        videos = raw.get("videos") or []
        items.extend(videos)
    elif isinstance(raw, list):
        items = raw
    result: list[dict] = []
    for item in items:
        if isinstance(item, str):
            result.append({"url": item, "id": Path(item.split("?")[0]).stem})
            continue
        if isinstance(item, dict) is False:
            continue
        url = item.get("url") or item.get("original_url") or ""
        if url == "":
            continue
        result.append({"url": url, "id": str(item.get("id") or Path(url.split("?")[0]).stem)})
    return result


def convert_tweet_only(tweet: dict, img_dir: Path) -> str:
    author = tweet["author"]
    text = tweet.get("text") or ""
    heading = text.split("\n", 1)[0].strip() or "推文"
    lines = [
        f"# {heading}",
        "",
        f"> 作者：{author['name']} ([@{author['screen_name']}]({author['url']}))  ",
        f"> 原文：[{tweet['url']}]({tweet['url']})  ",
        f"> 发布：{tweet.get('created_at', '')}",
        "",
        text,
        "",
    ]
    for media in iter_tweet_media(tweet):
        url = media["url"]
        name = image_filename(url, media["id"])
        download_image(url, img_dir / name)
        lines.extend([f"![](images/{name})", ""])
    return "\n".join(lines)


def convert(source: str, out_dir: Path, keep_json: bool) -> Path:
    tweet_id = parse_id(source)
    payload = fetch_tweet(tweet_id)
    tweet = payload["tweet"]
    article = tweet.get("article")
    title = (article or {}).get("title") or (tweet.get("text") or tweet_id).split("\n", 1)[0]
    slug = slugify(title, tweet_id)
    dest = out_dir / slug
    img_dir = dest / "images"
    dest.mkdir(parents=True, exist_ok=True)

    if article:
        markdown = convert_article(tweet, img_dir)
        md_name = f"{slug}.md"
    else:
        markdown = convert_tweet_only(tweet, img_dir)
        md_name = f"{slug}.md"

    md_path = dest / md_name
    md_path.write_text(markdown, encoding="utf-8")
    if keep_json:
        (dest / "source.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    return md_path


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Download a public X Article or tweet to Markdown."
    )
    parser.add_argument("url", help="Status URL, article URL, or numeric id")
    parser.add_argument(
        "--out",
        default="articles",
        help="Parent output directory (default: ./articles)",
    )
    parser.add_argument(
        "--keep-json",
        action="store_true",
        help="Also save the raw API JSON",
    )
    args = parser.parse_args()
    try:
        path = convert(args.url, Path(args.out).expanduser().resolve(), args.keep_json)
    except ConvertError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
