import json, hashlib, zipfile
from pathlib import Path
from html import escape as e
from urllib.parse import urlparse
import argparse
import shutil
args = argparse.ArgumentParser()
args.add_argument("--pages", action="store_true")
pages = args.parse_args().pages
P = Path("pages-output" if pages else "dist")
if pages:
    P.mkdir(exist_ok=True)
    for name in ["screenshots", "ocr"]:
        shutil.copytree(Path("dist")/name, P/name, dirs_exist_ok=True)
    for name in ["adaptive-card.json", "gallery.css", "gallery.js", "feedback.js", "workflow-ocr.js", "coverage.html"]:
        shutil.copy2(Path("dist")/name, P/name)
    for license in Path("dist").glob("*-license.txt"):
        shutil.copy2(license, P/license.name)
F=P/"flipcards"
F.mkdir(exist_ok=True)
SCHEMA="https://microsoft.github.io/flipcard/schema/v0.1.json"
FEEDBACK = {
    "version": 1,
    "rating": {"values": ["up", "down"], "storage": "browser", "clearable": True},
    "downvote": {"onSelect": "showCommentForm", "onSubmit": "openGitHubIssueComposer",
                 "repository": "DarbotLM/agentcard_workflows", "maxCommentLength": 2000},
    "notes": {"storage": "browser"}
}

PIC="https://learn.microsoft.com/en-us/microsoft-copilot-studio/workflows-experience/media/flow-designer/workflow-designer.png"
GALLERY="https://microsoft.github.io/copilot-studio-gallery/solutions/"
DEMO="https://www.youtube.com/watch?v=k4V44dn_TQo&t=359s"
captures = {c["slug"]:c for c in json.loads(Path("captures.json").read_text())}
rows=json.loads(Path("workflows.json").read_text())
assert len(rows)==17 and len({r[0] for r in rows})==17
def layer_path(url):
    return "ocr/"+Path(url).stem+".json"

readers=P/"read"
readers.mkdir(exist_ok=True)
scope=json.loads(Path("gallery-scope.json").read_text())
def reader_href(url):
    return "read/"+Path(url).stem+".html"

def ocr_view(key, images, reader=False):
    panels=[]
    for i,img in enumerate(images):
        url=img["url"]
        label=img.get("label") or img["alt"]
        prefix="../" if reader else ""
        full=f'<a href="{e(prefix+url)}" download>Download original crop</a>' if reader else f'<a href="{e(reader_href(url))}">Open full-screen viewer</a>'
        zoom_options='<option value="native">100% pixels</option><option value="fit">Fit width</option><option value="1.5">150%</option><option value="2">200%</option><option value="3">300%</option>' if reader else '<option value="1">Fit</option><option value="2">2×</option><option value="3">3×</option>'
        layer=layer_path(url)
        data=json.loads((P/layer).read_text())
        o=data["ocr"]
        words=[w for line in o["lines"] for w in line["words"]]
        ww,hh=data["width"],data["height"]
        shapes=[]
        options=[]
        for n,w in enumerate(words):
            a=w["boundingBox"]["topLeft"]
            b=w["boundingBox"]["bottomRight"]
            shapes.append(f'<rect x="{a["x"]}" y="{a["y"]}" width="{b["x"]-a["x"]}" height="{b["y"]-a["y"]}"/>')
            options.append(f'<option value="{n}">{e(w["text"])} · {round(w["confidence"]*100)}%</option>')
        selector=(f'<label class="ocr-choice">Highlight a tag <select><option value="">All detected words ({len(words)})</option>{"".join(options)}</select></label>' if words else "")
        overlay=(f'<svg class="ocr-overlay" viewBox="0 0 {ww} {hh}" aria-hidden="true">{"".join(shapes)}</svg>' if words else "")
        toggle=('<input type="checkbox" class="ocr-toggle" aria-label="Show OCR boxes">' if words else "")
        legend=('<span class="ocr-toggle-label" aria-hidden="true">Show OCR boxes</span>' if words else "")
        figure=(f'<div class="ocr-scroll" tabindex="0" aria-label="Scrollable workflow screenshot"><div class="ocr-frame" style="--ocr-native:{ww}px"><img loading="lazy" src="{e(prefix+url)}" alt="{e(label)}" width="{ww}" height="{hh}">{overlay}</div></div>')
        panels.append(f'<details class="ocr-capture"{" open" if i==0 else ""}><summary>{e(label)}</summary><div class="ocr-plot">{toggle}{legend}{figure}</div>{selector}<label class="ocr-choice ocr-zoom{" reader-zoom" if reader else ""}">Zoom <select>{zoom_options}</select></label><p class="note">{e(o["message"])}</p><nav aria-label="Workflow capture files">{full}<a href="{e(prefix+layer)}" download>Download OCR JSON</a></nav></details>')
    return '<section class="ocr-review" aria-label="Workflow screenshots and OCR"><h3>Workflow screenshot · OCR</h3>'+"".join(panels)+'</section>'

def issue_form(key, composer, collapsed):
    delivery = "github" if composer else "api"
    hidden = " hidden" if collapsed else ""
    button = "Continue to GitHub" if composer else "Submit feedback"
    help_text = ("Review the populated issue on GitHub and select Create to file it." if composer else
                 "Submit your comment and this card’s link to DarbotLM/agentcard_workflows on GitHub.")
    return f'''<form class="issue-form comment-form-layout" id="{key}-issue-form" data-delivery="{delivery}"{hidden}>
<label for="{key}-issue-text">What should we improve?</label>
<textarea id="{key}-issue-text" name="feedback" aria-describedby="{key}-issue-help" rows="3" maxlength="2000" required></textarea>
<p class="note" id="{key}-issue-help">{help_text}</p>
<button type="submit">{button}</button>
<output aria-live="polite" class="issue-status"></output>
</form>'''

def back_face(key,title,data,images):
    if not pages:
        review = P/"review"
        review.mkdir(exist_ok=True)
        (review/(key+".html")).write_text(f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Feedback · {e(title)}</title><link rel="stylesheet" href="../gallery.css"><script defer src="../feedback.js"></script><main class="standalone-review back" id="{key}"><h2>{e(title)}</h2>{issue_form(key,True,False)}</main></html>''', encoding="utf-8", newline="\n")
    for img in images:
        url=img["url"]
        label=img.get("label") or img["alt"]
        (P/reader_href(url)).write_text(f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)} · Workflow screenshot</title><link rel="stylesheet" href="../gallery.css"><script src="../workflow-ocr.js" defer></script><main class="reader"><nav><a class="source" href="../index.html#{e(key)}">Back to card</a></nav><h1>{e(title)}</h1><p class="lead">Start at original pixels. Scroll to follow the workflow, zoom for detail, or turn on OCR boxes.</p>{ocr_view(key,[img],reader=True)}</main></html>''', encoding="utf-8", newline="\n")
    return f'''<div class="face back" id="{key}-back" hidden>
<div class="rating" role="group" aria-label="Rate {e(title)}">
<span>Was this useful?</span>
<button class="vote" type="button" data-vote="up" aria-label="Thumbs up" aria-pressed="false"><span aria-hidden="true">👍</span></button>
<button class="vote" type="button" data-vote="down" aria-label="Thumbs down" aria-pressed="false" aria-expanded="false" aria-controls="{key}-issue-form"><span aria-hidden="true">👎</span></button>
<output class="vote-status" aria-live="polite"></output>
</div>
{issue_form(key, True, True)}

{ocr_view(key,images)}
<div class="back-tabs" role="tablist" aria-label="{e(title)} card details">
<button type="button" id="{key}-schema-tab" role="tab" aria-selected="true" aria-controls="{key}-schema-panel">Schema</button>
<button type="button" id="{key}-comments-tab" role="tab" aria-selected="false" aria-controls="{key}-comments-panel" tabindex="-1">Comments</button>
</div>
<div class="tab-panel" id="{key}-schema-panel" role="tabpanel" aria-labelledby="{key}-schema-tab" tabindex="0"><p><a href="{e(SCHEMA)}">FlipCard manifest schema v0.1</a> · <a href="flipcards/{key}.json" download>Download manifest</a></p><pre tabindex="0" aria-label="Manifest for {e(title)}">{e(data)}</pre></div>
<div class="tab-panel" id="{key}-comments-panel" role="tabpanel" aria-labelledby="{key}-comments-tab" hidden>
<p class="note">Comments in this tab are private to this browser.</p>
<p class="comments-empty">No comments yet.</p>
<ul class="comments-list" aria-label="Saved comments"></ul>
<form class="comment-form">
<label for="{key}-comment">Add a comment</label>
<textarea id="{key}-comment" name="comment" rows="3" maxlength="2000" required placeholder="What works well, or what is missing?"></textarea>
<button type="submit">Save comment</button>
</form>
<output class="comment-status" aria-live="polite"></output>
</div>
</div>'''

cards=[]
manifests=[]
for i,(key,group,title,summary,steps,source,limit) in enumerate(rows):
    featured=i==0
    capture = None if featured else captures[source]
    source=source if featured else GALLERY+capture.get("sourceSlug",source)+"/"
    alternate=bool(capture and capture.get("captureMode")=="official-export-local-render")
    capture_label="Official export · locally rendered in Microsoft’s Gallery viewer" if alternate else "Microsoft Gallery preview capture"
    if capture:
        assert source == capture["url"] and capture["count"] >= 2
        local_pic="screenshots/"+capture["slug"]+".png"
        shot_bytes=(P/local_pic).read_bytes()
        assert shot_bytes.startswith(b"\x89PNG\r\n\x1a\n")
        image_data={"url":local_pic,"alt":f"{capture_label}: {capture['header']}"}
        proof={"capturedAt":capture["capturedAt"],"previewTitle":capture["header"],"visibleNodes":capture["count"],"sha256":hashlib.sha256(shot_bytes).hexdigest()}
        for attr in ("captureMode","graphSource","graphSha256","exportFile"):
            if attr in capture:
                proof[attr]=capture[attr]
    assert urlparse(source).scheme=="https"
    actions=[("source","Microsoft Learn" if featured else "Microsoft Gallery preview",source)]
    if alternate:
        actions += [("export","Inspect official export graph",capture["graphSource"]),("raw-export","View source workflow export",capture["exportFile"])]
    if featured:
        actions += [("demo","Watch Microsoft’s demo · 5:59",DEMO),("sample","Open Invoice Processing sample",GALLERY+"invoice-processing/")]
    doc={
        "$schema":SCHEMA,"version":"0.1","id":key,"title":title,
        "design":{"theme":"terminal-grid","category":group,**({"image":{"url":"screenshots/learn-original-designer.png","alt":"Copilot Studio workflow designer showing a published workflow"}} if featured else {"image":image_data})},
        "schema":{"summary":summary,"steps":steps},
        "workflow":{"onFlip":"show-manifest","actions":[{"id":aid,"type":"openUrl","data":{"label":label,"url":url}} for aid,label,url in actions]},
        "metadata":{"publisher":"Microsoft","source":source,"evidenceType":"official-screenshot" if featured else ("official-export-local-render" if alternate else "microsoft-gallery-preview-screenshot"),"limitations":limit,"executed":False,**({"sampleAuthor":capture["sampleAuthor"]} if capture and capture.get("sampleAuthor") else {}),**({"capture":proof} if capture else {})}
    }
    doc["metadata"]["ocrLayers"]=[layer_path(doc["design"]["image"]["url"])]
    doc["metadata"]["feedback"] = FEEDBACK
    data=json.dumps(doc,ensure_ascii=False,indent=2)
    (F/(key+".json")).write_text(data+"\n", encoding="utf-8", newline="\n")
    manifests.append(doc)
    art=(f'<a class="shot" href="read/learn-original-designer.html"><img src="screenshots/learn-original-designer.png" alt="Copilot Studio designer with a trigger and several connected actions"></a><small>Workflow crop from Microsoft’s original screenshot · open full size</small>' if featured else
         '<ol class="flow" aria-label="Workflow steps">'+''.join(f'<li><span>{n:02}</span>{e(step)}</li>' for n,step in enumerate(steps,1))+'</ol>')
    if capture:
        art=(f'<a class="shot" href="{e(reader_href(local_pic))}"><img loading="lazy" src="{e(local_pic)}" alt="{e(image_data["alt"])}"></a>'
             f'<small>{e(capture_label)} · open full size</small>'+art)
    links=''.join(f'<a class="source" href="{e(url)}">{e(label)}</a>' for _,label,url in actions)
    extras='<a href="adaptive-card.json" download>Download Adaptive Card JSON</a>' if featured else ""
    marker=' data-batch="02"' if i>=9 else ''
    marker+=' data-origin="gallery"' if capture else ' data-origin="learn"'
    cards.append(f'''<article class="card{' featured' if featured else ''}" id="{key}"{marker} aria-labelledby="{key}-title">
<div class="bar"><span>{'MICROSOFT WORKFLOW CROP' if featured else 'WORKFLOW / '+e(group.upper())}</span><button type="button" aria-pressed="false" aria-controls="{key}-front {key}-back" aria-label="Flip {e(title)} for schema and feedback">Flip card</button></div>
<h2 id="{key}-title">{e(title)}</h2>
<div class="face front" id="{key}-front"><p>{e(summary)}</p>{art}<p class="note">{e(limit)}</p><nav aria-label="Sources for {e(title)}">{links}{extras}</nav></div>
{back_face(key,title,data,[doc["design"]["image"]])}
</article>''')
all_new_cards=json.loads(Path("expansion.json").read_text())
assert scope.keys() <= {r["id"] for r in all_new_cards}
new_cards=[r for r in all_new_cards if r["id"] not in scope]
for r in all_new_cards:
    if r["id"] not in scope: continue
    (F/(r["id"]+".json")).unlink(missing_ok=True)
    for image in r["images"]:
        for asset in (image["url"],layer_path(image["url"]),reader_href(image["url"])):
            (P/asset).unlink(missing_ok=True)
labels={
    "video-preview":("video","Microsoft video preview frame"),
    "announcement-still":("video","Microsoft announcement GIF still"),
    "lab-designer":("lab","Microsoft training screenshot"),
    "lab-run":("lab","Microsoft training run capture"),
    "learn-ui":("learn","Microsoft Learn UI screenshot"),
    "gallery":("gallery","Microsoft Gallery preview capture"),
}
assert len({r["id"] for r in new_cards}|{r[0] for r in rows}) == len(rows)+len(new_cards)
release_cards=[]
december_cards=[]
daily_cards=[]
for r in new_cards:
    key=r["id"]; title=r["title"]; group=r["category"]
    origin,badge=labels[r["evidenceType"]]
    assets=r["images"]
    for image in assets:
        shot=(P/image["url"]).read_bytes()
        assert shot.startswith(bytes.fromhex("89504e470d0a1a0a"))
        image["sha256"]=hashlib.sha256(shot).hexdigest()
    links=[["Watch source" if r["evidenceType"]=="video-preview" else "Open Microsoft source",r["source"]]]+r["links"]
    assert all(urlparse(url).scheme=="https" for _,url in links)
    doc={
        "$schema":SCHEMA,"version":"0.1","id":key,"title":title,
        "design":{"theme":"terminal-grid","category":group,"image":{"url":assets[0]["url"],"alt":assets[0]["label"]}},
        "schema":{"summary":r["summary"],"steps":r["steps"]},
        "workflow":{"onFlip":"show-manifest","actions":[{"id":f"source-{i}","type":"openUrl","data":{"label":label,"url":url}} for i,(label,url) in enumerate(links,1)]},
        "metadata":{"publisher":r.get("publisher","Microsoft"),"source":r["source"],"evidenceType":r["evidenceType"],"limitations":r["limitations"],"executed":False,
                    "capture":{"capturedAt":r["capturedAt"],"sha256":assets[0]["sha256"],"images":assets},
                    **{k:r[k] for k in ("session","alternateSession","publicationDate","visibleNodes","tags","license","licenseFile","collection") if k in r}}
    }
    doc["metadata"]["ocrLayers"]=[layer_path(img["url"]) for img in assets]
    doc["metadata"]["feedback"] = FEEDBACK
    data=json.dumps(doc,ensure_ascii=False,indent=2)
    (F/(key+".json")).write_text(data+"\n", encoding="utf-8", newline="\n")
    manifests.append(doc)
    one=assets[0]
    figures=f'<a class="shot" href="{e(reader_href(one["url"]))}"><img loading="lazy" src="{e(one["url"])}" alt="{e(one["label"])}"></a><small>{e(badge)} · {e(one["label"])}</small>'
    downloads=''.join(f'<li><a href="{e(reader_href(i["url"]))}">{e(i["label"])}</a> · <a href="{e(i["url"])}" download>Save PNG</a></li>' for i in assets)
    steps=''.join(f'<li><span>{n:02}</span>{e(step)}</li>' for n,step in enumerate(r["steps"],1))
    references=''.join(f'<a class="source" href="{e(url)}">{e(label)}</a>' for label,url in links)
    bucket=daily_cards if r.get("collection", "").startswith("daily-") else december_cards if r.get("collection") in {"december-06","december-06-hooks","december-06-operations","december-07-modern"} else release_cards
    tags=" · ".join(r.get("tags",[]))
    tagged=f'<p class="note"><strong>Tags:</strong> {e(tags)}</p>' if tags else ""
    bucket.append(f'''<article class="card" id="{key}" data-origin="{origin}" aria-labelledby="{key}-title">
<div class="bar"><span>{e(group.upper())}</span><button type="button" aria-pressed="false" aria-controls="{key}-front {key}-back" aria-label="Flip {e(title)} for schema and feedback">Flip card</button></div>
<h2 id="{key}-title">{e(title)}</h2>
<div class="face front" id="{key}-front"><p>{e(r["summary"])}</p>{figures}<details><summary>Open or save captures ({len(assets)})</summary><ul>{downloads}</ul></details><ol class="flow" aria-label="Workflow steps">{steps}</ol>{tagged}<p class="note">{e(r["limitations"])}</p><nav aria-label="Sources for {e(title)}">{references}</nav></div>
{back_face(key,title,data,assets)}
</article>''')
(P/"flipcards.json").write_text(json.dumps(manifests,ensure_ascii=False,indent=2)+"\n", encoding="utf-8", newline="\n")
(P/"index.html").write_text(Path("page.html").read_text().replace("<!-- DAILY SECTION -->", ('<section id="daily-additions" aria-labelledby="daily-title"><h2 class="batch-title" id="daily-title">Daily research additions</h2><p class="batch-note">New workflow references with source evidence, captures, and tags.</p><div class="gallery">' + "\n".join(reversed(daily_cards)) + "</div></section>") if daily_cards else "").replace("<!-- TOTAL -->",str(len(manifests))).replace("<!-- ORIGINAL CARDS -->","\n".join(cards[:9])).replace("<!-- NEXT CARDS -->","\n".join(cards[9:])).replace("<!-- RELEASE CARDS -->","\n".join(release_cards)).replace("<!-- DECEMBER CARDS -->","\n".join(december_cards)), encoding="utf-8", newline="\n")

batch=manifests[9:17]
readme="""Copilot Studio Workflow Flipcards · Batch 02

Eight workflow reference cards with PNG canvas crops, OCR data, source links, steps, and FlipCard v0.1 JSON manifests.
Six PNGs are captures of the public Microsoft Gallery workflow panels. Two are alternate saved exports rendered locally in Microsoft's Gallery viewer; the individual manifests identify them and link to the exact export.
These are design references. No workflow was imported or run. The source links and sample credits are in each manifest.
"""
with zipfile.ZipFile(P/"workflows-02.zip","w") as bundle:
    def put(name, data):
        bundle.writestr(zipfile.ZipInfo(name, (1980,1,1,0,0,0)),data,compress_type=zipfile.ZIP_DEFLATED)
    put("README.txt", readme)
    put("flipcards.json", json.dumps(batch,ensure_ascii=False,indent=2)+"\n")
    for card in batch:
        image=card["design"]["image"]["url"]
        manifest="flipcards/"+card["id"]+".json"
        for file in (image,manifest,*card["metadata"]["ocrLayers"]):
            put(file,(P/file).read_bytes())

with zipfile.ZipFile(P/"workflow-library.zip","w",compression=zipfile.ZIP_DEFLATED) as bundle:
    bundle.writestr(zipfile.ZipInfo("README.txt", (1980,1,1,0,0,0)),"Copilot Studio Workflow Flipcard library. All manifests, workflow PNG crops and OCR JSON layers are included. See coverage.html for source coverage and verification limits. No tenant workflow was imported or run. Microsoft Labs, Microsoft Learning and Agent Academy attribution is in their respective license files. Video preview PNGs are cropped from small stills and do not include speculative OCR; their individual manifests link to the publisher’s recording at the source timestamp. FlipCard JSON is reference metadata, not a Copilot Studio import package.\n")
    paths={"flipcards.json","coverage.html","microsoft-labs-license.txt","microsoft-agent-academy-license.txt","microsoft-learning-license.txt","pnp-community-license.txt"}
    for doc in manifests:
        paths.add("flipcards/"+doc["id"]+".json")
        paths.add(doc["design"]["image"]["url"])
        paths.update(i["url"] for i in doc["metadata"].get("capture",{}).get("images",[]))
        paths.update(doc["metadata"]["ocrLayers"])
    for doc in manifests:
        if doc["metadata"].get("licenseFile"):
            paths.add(doc["metadata"]["licenseFile"])
    for filename in sorted(paths):
        bundle.writestr(zipfile.ZipInfo(filename, (1980,1,1,0,0,0)), (P/filename).read_bytes(), compress_type=zipfile.ZIP_DEFLATED)

(P/"pages-review.js").unlink(missing_ok=True)
manifest_bytes=(P/"flipcards.json").read_bytes()
(P/"catalog.json").write_text(json.dumps({
    "repository":"https://github.com/DarbotLM/agentcard_workflows",
    "githubPages":"https://darbotlm.github.io/agentcard_workflows/",
    "chatgptSite":"https://copilot-workflow-agentcard.cypherpunk.chatgpt.site/",
    "cards":len(manifests), "manifestSha256":hashlib.sha256(manifest_bytes).hexdigest(),
    "latestDailyBatch":max((c["metadata"].get("collection", "") for c in manifests if c["metadata"].get("collection", "").startswith("daily-")), default=None)
},indent=2)+"\n", encoding="utf-8", newline="\n")
