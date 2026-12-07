# Workflow flipcard feedback

Downvotes open a per-card form. Submitting sends the card ID and the reviewer's comment to the gallery Worker. The Worker looks up the card title and files an issue in `DarbotLM/workflow_agentcards`. The reviewer's name and email are omitted. The Comments tab keeps private notes in the browser.

## Enable issue filing

1. Enable Issues in `DarbotLM/workflow_agentcards`.
2. Create a fine-grained GitHub token with DarbotLM as its resource owner, select only this repository, and grant **Issues → Read and write**. Complete organization approval if required.
3. Set the site's secret environment variable `GITHUB_ISSUES_TOKEN` to that token.
4. Submit feedback from a signed-in gallery session. The success link opens the issue number returned by GitHub.

The D1 binding `DB` stores submission receipts for duplicate prevention. When GitHub's response is lost, retrying the original draft looks up its unique issue marker. The form keeps the draft until creation is confirmed. A definitive access failure also offers GitHub's issue composer.

## Build and check

```sh
python -X utf8 build.py
node tools/build-worker.mjs
node --test tests/*.cjs tests/issue-api.mjs
python -X utf8 tests/check.py
```

Use Node 24 or newer and Python with `jsonschema` installed for the test suite. The Worker build embeds gallery assets so screenshots, manifests, viewers, and ZIP downloads retain their existing URLs. The database migration is in `drizzle/`.
