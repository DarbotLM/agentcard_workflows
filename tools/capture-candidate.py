"""Prepare a real local screenshot for a research card; never invent OCR text."""
import argparse
import csv
import hashlib
import io
import json
import re
import shutil
import subprocess
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Original PNG from an inspected source")
    parser.add_argument("--name", required=True, help="Unique lowercase asset slug")
    parser.add_argument("--source", required=True, help="Exact HTTPS source or pinned asset URL")
    parser.add_argument("--crop", type=int, nargs=4, required=True, metavar=("LEFT", "TOP", "RIGHT", "BOTTOM"))
    parser.add_argument("--ocr", action="store_true", help="Run local Tesseract when installed")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", args.name):
        parser.error("Use a lowercase, hyphenated asset slug")
    if not args.source.startswith("https://"):
        parser.error("Use an HTTPS source URL")
    original = ROOT / "original-screenshots" / f"{args.name}.png"
    output = ROOT / "dist/screenshots" / f"{args.name}.png"
    sidecar = ROOT / "dist/ocr" / f"{args.name}.json"
    if any(p.exists() for p in (original, output, sidecar)):
        parser.error("Asset already exists; use a new name or review the existing capture")
    raw = args.input.read_bytes()
    if not raw.startswith(bytes.fromhex("89504e470d0a1a0a")):
        parser.error("The original must be a PNG screenshot")
    with Image.open(args.input) as image:
        width, height = image.size
        left, top, right, bottom = args.crop
        if not (0 <= left < right <= width and 0 <= top < bottom <= height):
            parser.error("Crop must lie within the original image")
        for p in (original, output, sidecar):
            p.parent.mkdir(parents=True, exist_ok=True)
        original.write_bytes(raw)
        # Encode pixels only, excluding source metadata and without resizing.
        cropped = image.crop(tuple(args.crop)).convert("RGBA")
        Image.frombytes("RGBA", cropped.size, cropped.tobytes()).save(output)
    lines = defaultdict(list)
    available = args.ocr and shutil.which("tesseract")
    if available:
        result = subprocess.run(["tesseract", str(output), "stdout", "-l", "eng", "--psm", "11", "tsv"], check=True, capture_output=True, text=True, timeout=60)
        for row in csv.DictReader(io.StringIO(result.stdout), delimiter="\t"):
            word = row.get("text", "").strip()
            if row["level"] != "5" or not word or float(row["conf"]) < 72:
                continue
            x, y, w, h = (int(row[k]) for k in ("left", "top", "width", "height"))
            if not (0 <= x < x+w <= right-left and 0 <= y < y+h <= bottom-top):
                continue
            points = dict(zip(("topLeft", "topRight", "bottomRight", "bottomLeft"),
                              ({"x":x,"y":y}, {"x":x+w,"y":y}, {"x":x+w,"y":y+h}, {"x":x,"y":y+h})))
            lines[tuple(row[k] for k in ("block_num", "par_num", "line_num"))].append({"text":word,"confidence":float(row["conf"])/100,"boundingBox":points})
    rows = [{"text":" ".join(w["text"] for w in words),"words":words} for words in lines.values()]
    provenance = {"width":right-left,"height":bottom-top,"crop":dict(zip(("left","top","right","bottom"),args.crop)),
                  "excludedChromePixels":[],"sourceSize":{"width":width,"height":height},
                  "originalSha256":hashlib.sha256(raw).hexdigest(),"imageSha256":hashlib.sha256(output.read_bytes()).hexdigest(),
                  "source":args.source,"capturedAt":datetime.now(timezone.utc).isoformat(),
                  "ocr":{"provider":"tesseract" if available else "none","isAvailable":bool(rows),
                         "message":"OCR tags are suggestions; verify against the screenshot." if rows else "No verified OCR text is available. Inspect the source screenshot; card topic tags are curated separately.",
                         "text":"\n".join(r["text"] for r in rows),"lines":rows}}
    sidecar.write_text(json.dumps(provenance, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
    plan_path = ROOT / "tools/crops.json"
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    plan[output.name] = args.crop
    plan_path.write_text(json.dumps(plan, indent=2)+"\n", encoding="utf-8")
    print(json.dumps({"image":str(output.relative_to(ROOT)),"ocr":str(sidecar.relative_to(ROOT)),"source":args.source,"sha256":provenance["imageSha256"]}))

if __name__ == "__main__":
    main()
