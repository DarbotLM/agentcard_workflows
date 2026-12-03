import json
from pathlib import Path
from html.parser import HTMLParser
from jsonschema import Draft7Validator, FormatChecker

class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.controls = []
        self.local = set()
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            assert a["id"] not in self.ids
            self.ids.add(a["id"])
        self.controls.extend(a.get("aria-controls", "").split())
        for name in ("src", "href"):
            if name in a and not a[name].startswith("https://"):
                self.local.add(a[name])

root=Path("dist")
cards=json.loads((root/"flipcards.json").read_text())
validator=Draft7Validator(json.loads(Path("tests/flipcard-v0.1.schema.json").read_text()),format_checker=FormatChecker())
page=Page()
page.feed((root/"index.html").read_text())
assert len(cards)==9 and len(page.controls)==18
assert all(id in page.ids for id in page.controls)
assert all((root/p).is_file() for p in page.local)
for card in cards:
    validator.validate(card)
    assert card["id"] in page.ids
    assert card == json.loads((root/"flipcards"/(card["id"]+".json")).read_text())
    assert not card["metadata"]["executed"]
print("9 valid manifests; 9 cards; all local links and flip targets resolve.")
