"""Validate daily research ledgers against generated cards and screenshot evidence."""
import hashlib
import json
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def require(condition, message):
    if not condition:
        raise ValueError(message)

def validate_batch(batch, cards, prior_hashes):
    day = date.fromisoformat(batch["date"]).isoformat()
    ids = batch["cards"]
    require(batch["target"] == 16 and len(ids) <= 16, "A daily batch targets at most 16 cards")
    require(len(ids) == len(set(ids)), "Repeated card IDs in batch")
    require(len(ids) == 16 or bool(batch.get("shortfall", "").strip()), "Explain a shortfall instead of claiming 16 cards")
    sources = batch["sources"]
    require(bool(sources), "Record the sources researched, including on a zero-card day")
    for source in sources:
        require(source["url"].startswith("https://"), "Research sources must use HTTPS")
        require(datetime.fromisoformat(source["accessedAt"].replace("Z", "+00:00")).tzinfo is not None, "Source access times need timezones")
    urls = {s["url"] for s in sources}
    seen = set(prior_hashes)
    for key in ids:
        require(key in cards, f"Missing generated card: {key}")
        card = cards[key]
        metadata = card["metadata"]
        require(metadata.get("collection") == "daily-"+day, f"Wrong collection for {key}")
        require(metadata["source"] in urls, f"Missing research source for {key}")
        require(bool(metadata.get("tags")), f"Missing tags for {key}")
        require(metadata.get("license") and metadata.get("licenseFile"), f"Missing redistribution evidence for {key}")
        require(bool(metadata.get("limitations")) and metadata.get("executed") is False, f"Missing verification limits for {key}")
        images = metadata["capture"]["images"]
        require(bool(images), f"Missing capture for {key}")
        for image in images:
            require(image.get("source", "").startswith("https://"), f"Missing exact image source for {key}")
            require(image["sha256"] not in seen, f"Duplicate screenshot evidence for {key}")
            seen.add(image["sha256"])
    return seen

def main():
    docs = json.loads((ROOT/"dist/flipcards.json").read_text(encoding="utf-8"))
    cards = {c["id"]:c for c in docs}
    daily = {c["id"] for c in docs if c["metadata"].get("collection", "").startswith("daily-")}
    seen = {image["sha256"] for c in docs if c["id"] not in daily for image in c["metadata"].get("capture", {}).get("images", [])}
    # Original collection captures do not all use an images array.
    seen.update(c["metadata"]["capture"]["sha256"] for c in docs if c["id"] not in daily and c["metadata"].get("capture"))
    recorded = set()
    for path in sorted((ROOT/"research/batches").glob("*.json")):
        batch = json.loads(path.read_text(encoding="utf-8"))
        require(path.stem == batch["date"], "Batch filename must match its date")
        require(not recorded.intersection(batch["cards"]), "A card is recorded in more than one batch")
        seen = validate_batch(batch, cards, seen)
        recorded.update(batch["cards"])
    require(recorded == daily, "Every daily card must belong to exactly one research ledger")
    for key in daily:
        metadata = cards[key]["metadata"]
        require((ROOT/"dist"/metadata["licenseFile"]).is_file(), f"Missing license file for {key}")
        for image, layer in zip(metadata["capture"]["images"], metadata["ocrLayers"], strict=True):
            original = ROOT/"original-screenshots"/Path(image["url"]).name
            sidecar = json.loads((ROOT/"dist"/layer).read_text(encoding="utf-8"))
            require(hashlib.sha256(original.read_bytes()).hexdigest() == sidecar["originalSha256"], f"Original hash mismatch for {key}")
            require(image["sha256"] == sidecar["imageSha256"], f"Crop hash mismatch for {key}")
    print(f"Daily research: {len(daily)} cards with complete ledgers and capture provenance.")

if __name__ == "__main__":
    main()
