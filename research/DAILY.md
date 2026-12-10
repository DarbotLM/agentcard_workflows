# Daily research and publication

## Ownership and schedule

The daily Codex automation in the owning chat coordinates research and both deployments, once every 24 hours. GitHub `DarbotLM/agentcard_workflows` branch `main` is the canonical source. GitHub Actions builds and publishes Pages. The Sites plugin publishes the same commit to project `appgprj_6b114f54f47c819184856615891001c1` at `https://copilot-workflow-agentcard.cypherpunk.chatgpt.site/` with its existing audience. There is no reverse website trigger or second research scheduler.

The scheduled task lives in Codex, not this repository. Keep the local computer and Codex app running. Renew Sites credentials through the plugin on each run. Never write credentials to files, Git config, logs, command arguments, or GitHub Actions secrets. Use the installed Sites skill's stdin-only source helper.

## Start and resume

1. Inspect the worktree and preserve uncommitted user work. Fetch GitHub `main` and fast-forward. Open the existing Site with `get_site`, `create_source_repository_write_credential`, and the Sites source helper from this checkout; retain the complete opening result. If histories diverge, reconcile them explicitly without force-pushing either remote.
2. Read `workflows.json`, `expansion.json`, `gallery-scope.json`, `captures.json`, and every `research/batches/*.json`. Use the current date in America/Los_Angeles for a new batch. On a retry, resume that batch; do not add a second set of 16. Repair an incomplete deployment before starting more research.
3. Research until 16 distinct qualifying workflows are ready, or the credible source pool is exhausted. A run with fewer qualifying cards must record the actual count and concrete shortfall. Never relabel existing cards or split one unchanged screenshot into nominally different cards to hit the target.

## Research scope and evidence

Find modern Microsoft Copilot Studio Workflows canvas examples and materially distinct workflow paths. Exclude classic Power Automate/legacy agent flows already covered by `gallery-scope.json`. Prioritize official Microsoft docs, source repositories, labs, Agent Academy, Gallery samples, and licensed community walkthroughs. Existing sources are starting points, not proof that unseen cards exist:

- https://learn.microsoft.com/en-us/microsoft-copilot-studio/workflows-experience/
- https://microsoft.github.io/agent-academy/operative-nextgen/
- https://microsoft.github.io/mcs-labs/
- https://microsoft.github.io/copilot-studio-gallery/solutions/
- https://microsoftlearning.github.io/mslearn-copilotstudio/
- https://pnp.github.io/blog/

Search the live web and inspect each source. Record exact URLs, access timestamps, publication dates when known, publisher, distinct behavior, and limitations. Prefer readable original workflow screenshots or reproducible source exports with pinned commits. Use supported browser capture for rendered canvases. Do not bypass access restrictions or download media to bypass display restrictions. Do not fabricate screenshots, node labels, captures, citations, OCR, or successful tenant execution.

Before adding a public asset, verify its redistribution terms, retain the appropriate notice in `dist/*-license.txt`, and inspect for private data or account chrome. Capture the complete relevant canvas at readable resolution. Preserve the original PNG under `original-screenshots/`, and crop only irrelevant chrome without changing workflow content. When a source lacks usable or redistributable evidence, record why it was skipped.

## Capture and create cards

Install `requirements-research.txt` in the checkout's ignored `.venv`. Use `tools/capture-candidate.py` to save a unique crop, hashes, crop coordinates, source URL, and OCR JSON. Pass `--ocr` if Tesseract is available; unavailable OCR must stay explicitly unavailable. Add curated topic tags separately after reading the source and inspecting the capture.

Append records to `expansion.json` using the existing shape. Each daily record needs a unique slug, title, supported `evidenceType`, category, evidence-backed summary and steps, exact source, source links, `capturedAt`, `images` with exact source URLs, tags, limitations, `license`, `licenseFile`, and `collection: daily-YYYY-MM-DD`. Never claim execution. Preserve Git blob IDs when the upstream repository provides them. Do not change existing captures merely to avoid duplicate detection.

Add `research/batches/YYYY-MM-DD.json`:

```json
{
  "date": "2026-12-10",
  "target": 16,
  "cards": ["unique-new-workflow-id"],
  "sources": [
    {"url": "https://example.org/workflow", "accessedAt": "2026-12-10T18:00:00Z"}
  ],
  "rejected": [
    {"url": "https://example.org/other", "reason": "Already represented by an existing card"}
  ],
  "shortfall": "Explain why fewer than 16 qualified; omit this field for a complete batch."
}
```

This is a format example, not research evidence. Use real inspected sources. Include the canonical source URL of every new card in `sources`. The validator rejects undocumented shortfalls, reused screenshots, missing tags, and incomplete provenance.

## Validate, commit, and publish

1. Run `python -X utf8 build.py`, `python -X utf8 build.py --pages`, and `node tools/build-worker.mjs`.
2. Run `python -X utf8 tests/check.py`, `python -X utf8 tests/check.py pages-output`, `node --test tests/*.cjs tests/*.mjs`, `python -X utf8 -m unittest discover -s tests -p "test_*.py"`, and `python -X utf8 tools/check-daily.py`. Inspect representative new cards, images, tags, search, and feedback with the supported browser tools. Correct failures before publishing.
3. Check the diff, commit only intended source and assets, and push the canonical branch to GitHub `main` without force. The `PUBLISH_GITHUB_PAGES=true` variable and Actions publishing source must remain enabled. Wait for the matching Pages workflow, including `verify-live`, to succeed.
4. Use the Sites source helper to push the exact same commit and package the Worker. Supply fresh `credential`, the complete opening `source` result, `commands: []` when checks/builds already passed on unchanged source, and an absolute archive path outside the checkout. If the helper creates a new source commit, reconcile it back to GitHub and verify Pages at that SHA before proceeding.
5. Pass the helper's exact `project_id`, `commit_sha`, and `archive` to the native Sites save/deploy flow appropriate for the current audience. For confirmed owner-only access use `save_version_and_deploy_private`; otherwise use `save_site_version` then `deploy_site_version`. Poll the specific deployment to a terminal state. Never change the Site audience as a side effect.
6. Compare the published `catalog.json` manifest fingerprint and card count on both sites when authenticated access is available. Native Sites deployment success and its source SHA are the minimum publication evidence; report if live content could not be checked. GitHub Actions verifies the Pages release manifest and every published asset.
7. Report actual additions out of 16, research/shortfall evidence, GitHub commit and Actions URL, Sites version/deployment result, and both gallery URLs. If one destination fails, retain the valid commit and retry that destination on the next run. Do not claim both are published until both are verified. Continue the recurring task until the user pauses or cancels it.

Publications are not atomic across two providers. The common Git SHA and catalog fingerprint make partial deployments detectable and recoverable.
