"""Search or read public web pages from the terminal. Standard library only."""

import argparse
import json
import os
import re
import sys
from urllib.error import HTTPError
from urllib.parse import parse_qs, quote, urlencode, urlsplit
from urllib.request import Request, urlopen
from uuid import NAMESPACE_URL, uuid4, uuid5

PROVIDERS = ("keenable", "exa", "parallel", "tavily", "jina")


def request(provider, url, headers, payload=None):
    req = Request(url, data=json.dumps(payload).encode() if payload else None, headers={
        "User-Agent": "a0lite-web-search", **headers,
    })
    if key := os.environ.get(f"{provider.upper()}_API_KEY"):
        if provider == "keenable":
            req.add_unredirected_header("X-API-Key", key)
        else:
            req.add_unredirected_header("Authorization", f"Bearer {key}")
    with urlopen(req, timeout=20) as reply:
        return reply.headers.get_content_type(), reply.read(2**20).decode("utf-8", "replace")


def call(provider, host, tool, arguments, headers):
    kind, body = request(provider, f"https://{host}/mcp" + ("/" if provider == "tavily" else ""), {
        "Accept": "application/json, text/event-stream", "Content-Type": "application/json", **headers,
    }, {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": tool, "arguments": arguments}})
    events = re.split(r"\r?\n\r?\n", body) if kind == "text/event-stream" else [f"data:{body}"]
    for event in events:
        data = "\n".join(line[5:].lstrip() for line in event.splitlines() if line.startswith("data:"))
        if not data:
            continue
        reply = json.loads(data)
        if not isinstance(reply, dict) or reply.get("id") != 1:
            continue
        result = reply.get("result") or {}
        if reply.get("error") or result.get("isError") or (result.get("_meta") or {}).get("ai.exa/rateLimited"):
            raise ValueError("provider returned an error")
        return "\n".join(p["text"] for p in result.get("content", []) if p.get("type") == "text")
    raise ValueError("no response from provider")


def session(provider):
    if session_id := os.environ.get(f"{provider.upper()}_SESSION_ID"):
        return session_id
    if chat := os.environ.get("A0LITE_SESSION"):
        return uuid5(NAMESPACE_URL, f"a0lite-web-search:{provider}:{chat}").hex
    return uuid4().hex


def excerpts(text, field, limit, chars):
    reply = json.loads(text)
    if reply.get("error") or reply.get("code") or reply.get("status") == "error":
        raise ValueError("provider returned an error")
    blocks = []
    for hit in reply.get("results", [reply] if "url" in reply else [])[:limit]:
        body = hit.get(field) or ""
        if isinstance(body, list):
            body = "\n…\n".join(body)
        if not body:
            continue
        date = hit.get("published_at") or hit.get("publish_date")
        heading = f"Title: {hit.get('title') or '(untitled)'}\nURL: {hit['url']}"
        if date:
            heading += f"\nPublished: {date}"
        blocks.append(f"{heading}\n{body[:chars]}")
    return "\n\n".join(blocks)


def jina(query, url, limit):
    target = url or "https://html.duckduckgo.com/html/?" + urlencode({"q": query})
    _, text = request("jina", "https://r.jina.ai/" + quote(target, safe=":/"), {})
    if url:
        return text
    results = {}
    for title, href in re.findall(r"^## \[(.+)\]\((https?://[^\s)]+)\)", text, re.M):
        link = urlsplit(href)
        if link.hostname in ("duckduckgo.com", "html.duckduckgo.com"):
            href = parse_qs(link.query).get("uddg", [""])[0]
        if valid_url(href):
            results.setdefault(href, title)
    return "\n\n".join(f"Title: {title}\nURL: {href}" for href, title in list(results.items())[:limit])


def lookup(provider, args):
    query, url, limit, chars = args.query, args.fetch, args.n, args.max_chars
    objective = args.objective or query
    if provider == "keenable":
        tool, payload = ("fetch_page_content", {"urls": [url], "max_chars": chars}) if url else (
            "search_web_pages", {"query": query, "max_results": limit, "objective": objective, "snippet_max_length": 1200},
        )
        text = call(provider, "api.keenable.ai", tool, payload | {
            "session_id": session(provider), "output_format": "json",
        }, {"X-Keenable-Title": "a0lite"})
        return excerpts(text, "content" if url else "snippet", limit, chars if url else 1200)
    if provider == "exa":
        tool, payload = ("web_fetch_exa", {"urls": [url], "maxCharacters": chars}) if url else (
            "web_search_exa", {"query": query, "numResults": limit, "objective": objective},
        )
        return call(provider, "mcp.exa.ai", tool, payload, {"x-exa-source": "a0lite"})
    if provider == "parallel":
        tool, payload = ("web_fetch", {"urls": [url]}) if url else (
            "web_search", {"objective": objective, "search_queries": [query]},
        )
        text = call(provider, "search.parallel.ai", tool, payload | {"session_id": session(provider)}, {})
        return excerpts(text, "excerpts", limit, chars)
    if provider == "tavily":
        tool, payload = ("tavily_extract", {"urls": [url], "format": "markdown"}) if url else (
            "tavily_search", {"query": query, "max_results": limit, "search_depth": "basic"},
        )
        text = call(provider, "mcp.tavily.com", tool, payload, {"X-Tavily-Access-Mode": "keyless"})
        return excerpts(text, "raw_content" if url else "content", limit, chars)
    return jina(query, url, limit)


def valid_url(url):
    try:
        parts = urlsplit(url)
        return parts.scheme in ("https", "http") and parts.hostname and parts.username is None
    except ValueError:
        return False


def main(argv=None):
    parser = argparse.ArgumentParser(description="Search the public web or read one public URL.")
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("query", nargs="?", help="quoted search query")
    target.add_argument("--fetch", metavar="URL", help="read a page instead of searching")
    parser.add_argument("--provider", choices=PROVIDERS, help="use only this provider")
    parser.add_argument("-n", type=int, default=3, metavar="N", help="search results, 1–10 (default: 3)")
    parser.add_argument("--objective", help="what a useful result should say")
    parser.add_argument("--max-chars", type=int, default=4000, metavar="N", help="maximum page text (default: 4000)")
    args = parser.parse_args(argv)
    if args.fetch is not None and not valid_url(args.fetch):
        parser.error("--fetch needs a public HTTP(S) URL without credentials")
    if args.query is not None and not args.query.strip():
        parser.error("query must not be empty")
    if not 1 <= args.n <= 10 or args.max_chars < 1:
        parser.error("-n must be 1–10 and --max-chars must be positive")
    for provider in (args.provider,) if args.provider else PROVIDERS:
        try:
            text = lookup(provider, args).strip()
            if text:
                print(text[:args.max_chars if args.fetch else args.n * args.max_chars])
                return 0
            reason = "no results"
        except HTTPError as error:
            reason = f"HTTP {error.code}"
            if error.code == 403:
                print(f"{provider}: {reason}", file=sys.stderr)
                return 1
        except OSError:
            reason = "network error"
        except (AttributeError, KeyError, TypeError, ValueError):
            reason = "provider returned an error or unreadable response"
        print(f"{provider}: {reason}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
