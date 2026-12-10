# Capture new research cards

For daily research, use `capture-candidate.py` with Pillow from `requirements-research.txt`. It accepts an inspected local PNG, an explicit canvas crop, and the exact source URL; it saves the original, strips metadata from the crop, records SHA-256 hashes, and emits an OCR sidecar. `--ocr` uses Tesseract when installed; otherwise the sidecar explicitly records that no verified OCR is available. Curated topic tags belong in `expansion.json` and must not be presented as OCR.

```sh
python tools/capture-candidate.py /path/to/inspected-original.png --name unique-workflow-slug --source https://example.org/pinned/source.png --crop 0 0 1200 800 --ocr
```

Choose real crop coordinates after inspecting the image. The command refuses to overwrite existing captures. Read [the daily runbook](../research/DAILY.md) for the complete evidence and publication requirements.

## Legacy Yumshot capture adapter

Yumshot 0.2.0 is the installed portable component from DarbotLM/yumlog revision
`285297ab4a9b1b358a0b02ff89dddfc317a75e36`. Its stock CLI captures windows; it
does not expose file crop or OCR. Native Yumlog OCR is Windows-only. The local
adapter `crop-and-tag.py` crops with ImageMagick, saves each result via Yumshot's
existing capture-library API, and maps local Tesseract TSV into the camel-case
Yumlog Native OCR word and four-corner bounding box format. It does not call a
hosted provider or modify the upstream repository.

Use a Python environment with Yumshot installed from that specific checkout,
plus ImageMagick and Tesseract (English), then set YUMSHOT_HOME to a writable
private staging folder. Run `python tools/crop-and-tag.py` from that environment,
followed by `python build.py`, `python tests/check.py` and `node tests/ocr.cjs`.
Originals are retained separately in source, never served by this site. Crop
coordinates and any overlapping toolbar exclusions are recorded in the JSON
sidecars. OCR decisions (including low resolution or no high-confidence text)
are recorded per screenshot; machine tags are not verified transcription.
