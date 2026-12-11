# 2026-12-10 source captures

Eight alternate workflows were rendered locally with the unchanged Microsoft Copilot Studio Gallery GraphCanvas component and its graph JSON, pinned at `96879de2f0e02269d7ede8909700e33f4f9c414e`. These are source exports, not live tenant screenshots or executed tests. Node names, positions, edges and details were not edited.

The JPEG files are original screenshots captured using the supported browser tool. They were decoded to PNG without resizing; the PNG originals live in `original-screenshots/`. Only empty canvas and toolbar chrome were cropped. Crop coordinates and hashes are in `dist/ocr/` and the batch ledger. Tesseract was unavailable, so no OCR text is claimed. Tags and steps were curated from the definitions and READMEs.

For reproduction, fetch the pinned repository's `src/lib/`, `src/components/graph/` and `src/styles/`. The supplied wrapper imports the unchanged renderer, its normal light-theme CSS variables, and `@xyflow/react` styles. Build `candidates.json` in ledger order using the four pinned solution JSON files and each recorded workflow ID, with `{slug, workflow, solution}` per entry. Install the locked dependencies and bundle `viewer.tsx` with esbuild using JSX automatic mode. Serve this directory and open `?candidate=0` through `?candidate=7` using supported browser tools. The wrapper gives the two large graphs a wider document to retain readable source labels; the browser viewport was not overridden.

Upstream code and graph data are MIT licensed; retain `dist/microsoft-gallery-license.txt`. No accounts, connections, or tenant resources were provisioned. The simulated ticket and hook demonstrations retain their source limitations.
