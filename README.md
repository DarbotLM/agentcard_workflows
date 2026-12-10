# AgentCard Workflows

Source for the [Copilot Studio Workflow · AgentCard gallery](https://copilot-workflow-agentcard.cypherpunk.chatgpt.site/): workflow reference cards, screenshot crops, OCR layers, source evidence, and downloadable FlipCard JSON bundles.

This repository was imported from the site's source history at `871dc42f76dde7e95046ddb55f9a36a770f41b0e`. Repository and feedback links now target [DarbotLM/agentcard_workflows](https://github.com/DarbotLM/agentcard_workflows). GitHub pushes do not update the existing ChatGPT Site; publishing it is a separate operation.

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

## Continuous integration and optional GitHub Pages

Pull requests and pushes to `main` build both delivery modes and check manifests, screenshot hashes, OCR layers, archives, forms, and feedback behavior. Pages publication is disabled unless the repository variable `PUBLISH_GITHUB_PAGES` is set to `true`.

To publish Pages, enable **Settings → Pages → Source → GitHub Actions**, set that repository variable, and run the workflow. The optional `tools/Publish-Gallery.ps1` helper performs this setup, pushes the committed `main` branch, and starts a publication run. Pages visibility is configured separately from repository visibility; confirm the intended audience before enabling it.

The expected Pages address is `https://darbotlm.github.io/agentcard_workflows/`. The release job verifies published files against a SHA-256 manifest. No Pages deployment is enabled by this import.

## Hosted feedback configuration

Downvotes in the signed-in gallery submit the card ID and review comment to the Worker, which files an issue in `DarbotLM/agentcard_workflows`. The reviewer's name and email are omitted. The Comments tab stores private notes in the browser.

1. Enable Issues in this repository.
2. Create a fine-grained GitHub token scoped to this repository with **Issues → Read and write**, completing organization approval if required.
3. Configure `GITHUB_ISSUES_TOKEN` as a secret in the existing site's environment. Do not commit it.
4. Bind D1 as `DB` and apply the migration in `drizzle/` when provisioning a new environment.
5. Build and publish through the Sites workflow, preserving the existing site's audience, then verify feedback from a signed-in session.

The D1 table stores receipts to prevent duplicate submissions. If GitHub's response is lost, retrying the original draft looks up its unique issue marker. The form retains the draft until issue creation is confirmed and offers GitHub's issue composer after a definitive access failure. The automated API tests mock GitHub and do not create real issues.

## Attribution

Upstream Microsoft and community assets retain their source links and license metadata. Bundled notices are in `dist/*-license.txt` and the workflow library archive. Preserve these notices when redistributing those assets.
