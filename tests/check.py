import hashlib, json, zipfile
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

root=Path("dist")
cards=json.loads((root/"flipcards.json").read_text())
validator=Draft7Validator(json.loads(Path("tests/flipcard-v0.1.schema.json").read_text()),format_checker=FormatChecker())
page=Page()
page.feed((root/"index.html").read_text())
assert len(cards)==17+len(json.loads(Path("expansion.json").read_text())) and len(page.controls)==4*len(cards)
assert all(a[1:] in page.ids for a in page.anchors)
assert all(id in page.ids for id in page.controls)
assert all((root/p).is_file() for p in page.local)
for card in cards:
    validator.validate(card)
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
print(f"{len(cards)} valid manifests and cards. Image hashes, local links, and both archives verified.")
