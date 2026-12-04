# Crop and tag workflow screenshots locally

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
