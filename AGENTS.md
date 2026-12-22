# Web Search plugin

## Purpose

Standalone A0 Lite plugin for searching the public web and reading pages.

## Ownership

- `plugin.json` is the A0 Lite manifest. Keep the informational `plugin.yaml` mirror in sync; A0 Lite does not read it.
- `README.md` carries the Lite plugin badge and explains GitHub installation and use. `LICENSE` contains the MIT license.
- `skills/web-search/SKILL.md` is the short model-facing workflow. Its sibling `search.py` handles providers and formats results.
- `.gitignore` excludes Python bytecode and A0 Lite's generated installation record.

## Local Contracts

- Run through the terminal with Python 3 and the standard library. Do not modify the A0 Lite checkout or require API keys to start.
- Start with Keenable; fall back to Exa, Parallel, Tavily and Jina Reader. Keys, if configured, come from the environment and are sent only to their provider.

## Work Guidance

- Keep the skill terse. Keep provider details out of the instructions unless they change what the agent should do.

## Verification

- Link the checkout into a disposable A0 Lite home's plugin directory and check `a0lite info` with the plugin on and off. Smoke-test a keyless search and a public page read.

## Child DOX Index
