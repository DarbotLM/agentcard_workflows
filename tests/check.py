import hashlib, json, zipfile, re, struct
from pathlib import Path
from html.parser import HTMLParser
from jsonschema import Draft7Validator, FormatChecker

class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.controls = []
        self.local = set()
        self.anchors = set()
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            assert a["id"] not in self.ids
            self.ids.add(a["id"])
        self.controls.extend(a.get("aria-controls", "").split())
        for name in ("src", "href"):
            if name in a and not a[name].startswith("https://"):
                (self.anchors if a[name].startswith("#") else self.local).add(a[name])

import sys
root=Path(sys.argv[1]) if len(sys.argv) > 1 else Path("dist")
manifest_bytes=(root/"flipcards.json").read_bytes()
assert b"\r\n" not in manifest_bytes, "Manifest bytes must use LF on every build platform"
catalog=json.loads((root/"catalog.json").read_text())
assert catalog["manifestSha256"]==hashlib.sha256(manifest_bytes).hexdigest()
cards=json.loads((root/"flipcards.json").read_text())
assert catalog["cards"]==len(cards)
validator=Draft7Validator(json.loads(Path("tests/flipcard-v0.1.schema.json").read_text()),format_checker=FormatChecker())
page=Page()
page.feed((root/"index.html").read_text())
scope=json.loads(Path("gallery-scope.json").read_text())
assert not scope.keys() & {c["id"] for c in cards}
assert len(cards)==17+len(json.loads(Path("expansion.json").read_text()))-len(scope) and len(page.controls)==5*len(cards)
assert all(a[1:] in page.ids for a in page.anchors)
assert all(id in page.ids for id in page.controls)
assert all((root/p).is_file() for p in page.local)
for card in cards:
    validator.validate(card)
    assert card["metadata"]["feedback"]["downvote"]["repository"] == "DarbotLM/agentcard_workflows"
    assert card["id"] in page.ids
    assert card == json.loads((root/"flipcards"/(card["id"]+".json")).read_text())
    assert not card["metadata"]["executed"]
    capture=card["metadata"].get("capture")
    if capture:
        bytez=(root/card["design"]["image"]["url"]).read_bytes()
        assert bytez[:8]==bytes.fromhex("89504e470d0a1a0a")
        assert hashlib.sha256(bytez).hexdigest()==capture["sha256"]
assert len([c for c in cards[9:17] if c["metadata"]["evidenceType"]=="official-export-local-render"])==2
assert len([c for c in cards[9:17] if c["metadata"]["evidenceType"]=="microsoft-gallery-preview-screenshot"])==6
with zipfile.ZipFile(root/"workflows-02.zip") as z:
    assert len(z.namelist())==26 and z.testzip() is None
    assert json.loads(z.read("flipcards.json"))==cards[9:17]
    for c in cards[9:17]:
        img=c["design"]["image"]["url"]
        assert z.read(img)==(root/img).read_bytes()
with zipfile.ZipFile(root/"workflow-library.zip") as z:
    assert z.testzip() is None
    assert json.loads(z.read("flipcards.json")) == cards
    for c in cards:
        img=c["design"]["image"]["url"]
        assert z.read(img)==(root/img).read_bytes()
        assert json.loads(z.read("flipcards/"+c["id"]+".json")) == c
        for shot in c["metadata"].get("capture",{}).get("images",[]):
            assert hashlib.sha256(z.read(shot["url"])).hexdigest()==shot["sha256"]
        for layer in c["metadata"]["ocrLayers"]:
            assert z.read(layer)==(root/layer).read_bytes()
    assert "MIT License" in z.read("microsoft-labs-license.txt").decode()
coverage=Page()
coverage.feed((root/"coverage.html").read_text())
for target in coverage.local:
    filename, _, anchor=target.partition("#")
    assert (root/filename).is_file()
    if filename=="index.html" and anchor:
        assert anchor in page.ids
batch=[c for c in cards if c["metadata"].get("collection")=="december-06"]
assert len(batch)==4
batch_images=[(c,shot) for c in batch for shot in c["metadata"]["capture"]["images"]]
assert len(batch_images)==7
for c,shot in batch_images:
    name=Path(shot["url"]).name
    raw=(Path("original-screenshots")/name).read_bytes()
    assert hashlib.sha1(f"blob {len(raw)}".encode()+bytes([0])+raw).hexdigest()==shot["sourceGitBlob"]
    layer=json.loads((root/"ocr"/(Path(name).stem+".json")).read_text())
    assert layer["ocr"]["isAvailable"] and hashlib.sha256(raw).hexdigest()==layer["originalSha256"]
    assert layer["sourceSize"]["width"]>layer["width"] and layer["sourceSize"]["height"]>layer["height"]
    png=(root/shot["url"]).read_bytes()
    assert struct.unpack(">II",png[16:24])==(layer["width"],layer["height"])
    assert all(k not in png for k in (b"tEXt",b"zTXt",b"iTXt"))
    assert c["metadata"]["tags"] and c["metadata"]["license"]=="MIT"
    assert (root/c["metadata"]["licenseFile"]).is_file()
    assert not re.search(r"[^\s]+@[^\s]+\.[^\s]+",layer["ocr"]["text"])
print("New batch: seven licensed, de-chromed captures with source hashes and OCR.")
print(f"{len(cards)} valid manifests and cards. Image hashes, local links, and both archives verified.")
hooks=[c for c in cards if c["metadata"].get("collection")=="december-06-hooks"]
assert len(hooks)==2
for c, size in zip(hooks, [(1135,270),(855,220)]):
    m=c["metadata"]; shot,=m["capture"]["images"]
    ref=(Path("original-screenshots")/Path(shot["url"]).name).read_bytes()
    assert hashlib.sha1(f"blob {len(ref)}".encode()+bytes([0])+ref).hexdigest()==shot["sourceGitBlob"]
    layer=json.loads((root / m["ocrLayers"][0]).read_text())
    assert (layer["width"], layer["height"])==size
    assert layer["crop"]==dict(left=0,top=0,right=size[0],bottom=size[1])
    assert layer["ocr"]["isAvailable"] and layer["excludedChromePixels"]==[]
    assert m["license"]=="MIT" and m["tags"]
    assert layer["imageSha256"]==shot["sha256"]
    assert hashlib.sha256(ref).hexdigest()==layer["originalSha256"]
    assert not re.search(r"[^\s]+@[^\s]+\.[^\s]+",layer["ocr"]["text"])
print("Two Travel Policy hook cards: exact source blobs, canvas-only dimensions, tags and OCR verified.")

readers=list((root/"read").glob("*.html"))
assert len(readers)==len({p for c in cards for p in c["metadata"]["ocrLayers"]})
for r in readers:
    h=r.read_text()
    assert "100% pixels" in h and 'class="reader"' in h
    assert "ocr-toggle\" checked" not in h
    assert (root/"screenshots"/(r.stem+".png")).is_file()
    assert (root/"ocr"/(r.stem+".json")).is_file()
print(f"{len(readers)} full-screen original-pixel viewers; {len(scope)} legacy or low-resolution cards excluded.")

refresh=[c for c in cards if c["metadata"].get("collection")=="december-07-modern"]
assert len(refresh)>=2
for c in refresh:
    m=c["metadata"]; assert m["tags"] and "Microsoft Copilot harness" in m["tags"]
    for shot,sidecar in zip(m["capture"]["images"],m["ocrLayers"],strict=True):
        raw=(Path("original-screenshots")/Path(shot["url"]).name).read_bytes()
        assert hashlib.sha1(f"blob {len(raw)}".encode()+bytes([0])+raw).hexdigest()==shot["sourceGitBlob"]
        layer=json.loads((root/sidecar).read_text())
        assert layer["ocr"]["isAvailable"] and layer["imageSha256"]==shot["sha256"]
        assert layer["sourceSize"]["width"]>=layer["width"]
        assert not re.search(r"[^\s]+@[^\s]+\.[^\s]+",layer["ocr"]["text"])
    with zipfile.ZipFile(root/"workflow-library.zip") as z:
        assert "MIT License" in z.read(m["licenseFile"]).decode()
print("Modern additions: source hashes, tags, OCR and MIT notices verified.")
