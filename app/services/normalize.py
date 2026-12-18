import re
from typing import Any
from app.schemas import ResearchItem

def _first(obj: dict, *keys, default=None):
    for key in keys:
        value = obj.get(key)
        if value not in (None, ""):
            return value
    return default

def _text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return re.sub(r"\s+", " ", value).strip()
    if isinstance(value, (int, float, bool)):
        return str(value)
    return ""

def _walk_dicts(value: Any):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from _walk_dicts(child)
    elif isinstance(value, list):
        for child in value:
            yield from _walk_dicts(child)

def _find_records(payload: dict) -> list[dict]:
    # ScrapeAtlas responses differ by platform. Prefer known collection keys,
    # then safely fall back to dictionaries nested in the response.
    for key in ("results", "posts", "items", "data", "threads", "launches"):
        value = payload.get(key)
        if isinstance(value, list):
            return [x for x in value if isinstance(x, dict)]
        if isinstance(value, dict):
            for nested in ("results", "posts", "items", "data"):
                if isinstance(value.get(nested), list):
                    return [x for x in value[nested] if isinstance(x, dict)]
    ignored = {"coverage", "accounting", "pagination", "meta"}
    return [d for d in _walk_dicts(payload) if d is not payload and not (set(d) & ignored)]

def normalize_reddit(payload: dict, max_chars: int) -> list[ResearchItem]:
    items = []
    for index, row in enumerate(_find_records(payload)):
        title = _text(_first(row, "title", "name", default="Reddit discussion"))
        body = _text(_first(row, "selftext", "body", "text", "content", "description"))
        permalink = _first(row, "url", "permalink", "postUrl", "link")
        if isinstance(permalink, str) and permalink.startswith("/"):
            permalink = "https://www.reddit.com" + permalink
        if not body and not title:
            continue
        metrics = {
            "score": _first(row, "score", "ups", "upvotes"),
            "comments": _first(row, "num_comments", "commentsCount", "comment_count"),
            "subreddit": _first(row, "subreddit", "subredditName"),
        }
        items.append(ResearchItem(
            source="reddit", item_type="discussion", title=title,
            text=(body or title)[:max_chars], url=permalink if isinstance(permalink, str) else None,
            author=_text(_first(row, "author", "username")) or None,
            published_at=_text(_first(row, "createdAt", "created_at", "publishedAt")) or None,
            metrics={k: v for k, v in metrics.items() if v is not None},
            raw=row
        ))
    return _dedupe(items)

def normalize_producthunt(payload: dict, max_chars: int) -> list[ResearchItem]:
    items = []
    for row in _find_records(payload):
        name = _text(_first(row, "name", "title", default="Product Hunt result"))
        tagline = _text(_first(row, "tagline", "description", "headline"))
        desc = _text(_first(row, "description", "summary", "body"))
        text = " — ".join(x for x in (tagline, desc) if x)
        url = _first(row, "url", "productUrl", "websiteUrl")
        if not name and not text:
            continue
        metrics = {
            "votes": _first(row, "votesCount", "votes", "upvotes"),
            "comments": _first(row, "commentsCount", "comments"),
            "reviews_rating": _first(row, "reviewsRating"),
            "result_type": _first(row, "type"),
        }
        items.append(ResearchItem(
            source="producthunt", item_type=_text(_first(row, "type", default="product")).lower(),
            title=name, text=(text or name)[:max_chars],
            url=url if isinstance(url, str) else None,
            author=_text((row.get("user") or {}).get("name")) or None,
            published_at=_text(_first(row, "createdAt", "featuredAt", "publishedAt")) or None,
            metrics={k: v for k, v in metrics.items() if v is not None},
            raw=row
        ))
    return _dedupe(items)

def _dedupe(items: list[ResearchItem]) -> list[ResearchItem]:
    seen, output = set(), []
    for item in items:
        key = (item.source, (item.url or item.title).lower())
        if key not in seen:
            seen.add(key)
            output.append(item)
    return output
