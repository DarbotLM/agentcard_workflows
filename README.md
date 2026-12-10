# AgentCard Workflows

Source for the [Copilot Studio Workflow · AgentCard gallery](https://copilot-workflow-agentcard.cypherpunk.chatgpt.site/): workflow reference cards, screenshot crops, OCR layers, source evidence, and downloadable FlipCard JSON bundles.

This repository was imported from the site's source history at `871dc42f76dde7e95046ddb55f9a36a770f41b0e`. Repository and feedback links now target [DarbotLM/agentcard_workflows](https://github.com/DarbotLM/agentcard_workflows). GitHub `main` is the source of truth. GitHub Actions publishes the Pages build; the daily Codex automation publishes the same source commit through Sites. See [the publishing and research runbook](research/DAILY.md).

The cards are design references. The JSON files are not Copilot Studio import packages, and the referenced workflows have not been imported into or executed in a tenant. See `dist/coverage.html` and each card's metadata for evidence and verification limits.

## Local setup

Use Python 3.12 or newer and Node.js 24 or newer. The JavaScript build and tests use Node's built-in modules; no npm install is needed.

```sh
python -m venv .venv
# Windows PowerShell:
.venv/Scripts/Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -X utf8 build.py
python -X utf8 build.py --pages
node tools/build-worker.mjs
python -X utf8 tests/check.py
python -X utf8 tests/check.py pages-output
node --test tests/*.cjs tests/*.mjs
python -X utf8 -m unittest discover -s tests -p "test_*.py"
python -X utf8 tools/check-daily.py
```

Preview the static gallery with `python -m http.server 8000 --bind 127.0.0.1 --directory pages-output`, then open `http://localhost:8000`. Its feedback form opens GitHub's issue composer. Direct issue submission requires the hosted Worker, authenticated site context, and configuration below.

## Project layout

| Path | Purpose |
| --- | --- |
| `page.html`, `build.py` | Gallery template and generator for the hosted and static delivery modes |
| `workflows.json`, `expansion.json`, `gallery-scope.json`, `captures.json` | Workflow catalog, scope decisions, and screenshot provenance |
| `dist/` | Tracked gallery assets, card manifests, cropped screenshots, OCR, readers, and ZIP downloads |
| `original-screenshots/` | Original source images, retained for provenance and checks |
| `worker/`, `db/`, `drizzle/` | Hosted feedback API, routing, database schema, and migration |
| `tests/` | Card schema, asset integrity, UI behavior, and mocked feedback API checks |
| `tools/` | Worker build, screenshot preparation, and optional Pages release utilities |
| `.openai/hosting.json` | Existing ChatGPT Site identity and D1 binding |

Some files in `dist/`, including gallery JavaScript, CSS, screenshots, and OCR, are source inputs. Keep them in version control. `dist/server/` and `pages-output/` are generated and ignored. Screenshot preparation is documented in [tools/README.md](tools/README.md).

## Publishing to both sites

Pull requests and pushes to `main` build both delivery modes and check manifests, screenshot hashes, OCR layers, archives, forms, and feedback behavior. Pages publication is disabled unless the repository variable `PUBLISH_GITHUB_PAGES` is set to `true`.

GitHub Pages is configured to use **GitHub Actions**, with `PUBLISH_GITHUB_PAGES=true`. The gallery is published at [darbotlm.github.io/agentcard_workflows](https://darbotlm.github.io/agentcard_workflows/). Do not select the legacy `/docs` source: this repository builds `pages-output/` instead.

The [ChatGPT gallery](https://copilot-workflow-agentcard.cypherpunk.chatgpt.site/) uses the same Git source and catalog. Its existing access policy is preserved. Site publication uses the authenticated Sites plugin and fresh short-lived source access; no Sites token belongs in GitHub secrets. Manual GitHub edits reach Pages on push and are reconciled to the ChatGPT Site by the next automation run.

Each build emits `catalog.json` with the card count, both site URLs, and a SHA-256 fingerprint of the manifest. The Pages release pipeline verifies all published files. ZIP output is deterministic so rebuilding the same catalog produces the same archive content.

## Feedback

Both galleries open a populated issue form in [this repository](https://github.com/DarbotLM/agentcard_workflows/issues). The reviewer confirms **Create** on GitHub. No GitHub token is needed in either site. Comments remain private to the reviewer's browser. The optional Worker API and its mocked tests remain available for a future authenticated direct-submit configuration; the current UI uses the issue composer.

## Daily research

The Codex automation in the owning chat runs every 24 hours and targets **16 new, distinct modern Copilot Studio workflow cards** per run. It researches sources, inspects and captures readable workflow canvases, records provenance and license notices, adds topic tags and available OCR, validates both builds, then publishes both sites. A shortage of qualifying sources is recorded explicitly; duplicates and fabricated evidence do not fill a quota.

Install capture dependencies with `python -m pip install -r requirements-research.txt`. See [research/DAILY.md](research/DAILY.md) for capture commands, the batch ledger format, and the publication sequence. `python -X utf8 tools/check-daily.py` validates batch counts, provenance, and deduplication. Local scheduled work requires the computer and Codex app to remain running.

## Attribution

Upstream Microsoft and community assets retain their source links and license metadata. Bundled notices are in `dist/*-license.txt` and the workflow library archive. Preserve these notices when redistributing those assets.
