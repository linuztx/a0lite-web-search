# Web Search for A0 Lite

[![A0 Lite Plugin](https://api.agent-zero.ai/lite/plugins/badge.svg?repo=linuztx/a0lite-web-search)](https://www.agent-zero.ai/p/lite/plugins/?repo=linuztx/a0lite-web-search)

Search the public web and fetch readable page content in [A0 Lite](https://github.com/agent0ai/a0lite). Use it to find current facts, look up official documentation, or read a page you already have a link to. Requires `python3` on `PATH`; no extra Python packages or API keys are needed to start.

## Install

```sh
a0lite plugins install linuztx/a0lite-web-search
```

Start A0 Lite or run `/reload`. The `web-search` skill appears under **Skills** in `/info`.

## What it can do

| Capability | What you get |
| --- | --- |
| **Search the web** | Find relevant pages by topic. Results include titles and source URLs, with snippets or dates when the provider returns them. |
| **Fetch a page** | Read text or Markdown from one public HTTP(S) URL without searching first. A0 Lite can summarize a page, extract a specific detail, or check what the source actually says. |
| **Search, then fetch** | Find candidate sources, open the relevant pages to check the snippets, and ask A0 Lite to cite the original URLs. |

## Use

Ask A0 Lite in plain language:

- **Search:** “Find the latest stable Python release and link to the official release notes.”
- **Fetch:** “Read https://docs.python.org/3/library/pathlib.html and explain how `Path.glob()` differs from `Path.rglob()`.”
- **Search and verify:** “Find the official instructions for installing uv on Linux. Open the source and cite it.”

### From a shell

From a clone of this repository, run the helper directly:

```sh
python3 skills/web-search/search.py -n 3 --objective 'Find the official docs' 'uv installation Linux'
python3 skills/web-search/search.py --fetch 'https://docs.astral.sh/uv/getting-started/installation/'
```

Search defaults to 3 results (`-n` accepts 1–10). Fetch output defaults to 4,000 characters; use `--max-chars` to change the limit. Use `--provider exa` to query only Exa instead of trying providers in order.

## Providers and limits

Keenable is first, followed by Exa, Parallel, Tavily, and Jina Reader. The helper tries the next provider when a request fails or returns no results, but stops on an HTTP 403. Keyless limits vary, and a fetch may return only an excerpt or fail if the page is inaccessible.

Optional environment keys: `KEENABLE_API_KEY`, `EXA_API_KEY`, `PARALLEL_API_KEY`, `TAVILY_API_KEY`, and `JINA_API_KEY`. Each key goes only to its provider.

Queries and URLs go to the providers. Jina Reader search queries also go to DuckDuckGo. Don’t submit private data, internal URLs, or links containing access tokens.

To disable the skill, run `/plugins off linuztx/a0lite_web_search` and `/reload`.

## License

[MIT](LICENSE).
