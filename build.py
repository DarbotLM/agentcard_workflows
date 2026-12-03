import json, hashlib, zipfile
from pathlib import Path
from html import escape as e
from urllib.parse import urlparse
P=Path("dist")
F=P/"flipcards"
F.mkdir(exist_ok=True)
SCHEMA="https://microsoft.github.io/flipcard/schema/v0.1.json"
PIC="https://learn.microsoft.com/en-us/microsoft-copilot-studio/workflows-experience/media/flow-designer/workflow-designer.png"
GALLERY="https://microsoft.github.io/copilot-studio-gallery/solutions/"
DEMO="https://www.youtube.com/watch?v=k4V44dn_TQo&t=359s"
captures = {c["slug"]:c for c in json.loads(Path("captures.json").read_text())}
rows=json.loads(Path("workflows.json").read_text())
assert len(rows)==17 and len({r[0] for r in rows})==17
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
        "design":{"theme":"terminal-grid","category":group,**({"image":{"url":PIC,"alt":"Copilot Studio workflow designer showing a published workflow"}} if featured else {"image":image_data})},
        "schema":{"summary":summary,"steps":steps},
        "workflow":{"onFlip":"show-manifest","actions":[{"id":aid,"type":"openUrl","data":{"label":label,"url":url}} for aid,label,url in actions]},
        "metadata":{"publisher":"Microsoft","source":source,"evidenceType":"official-screenshot" if featured else ("official-export-local-render" if alternate else "microsoft-gallery-preview-screenshot"),"limitations":limit,"executed":False,**({"sampleAuthor":capture["sampleAuthor"]} if capture and capture.get("sampleAuthor") else {}),**({"capture":proof} if capture else {})}
    }
    data=json.dumps(doc,ensure_ascii=False,indent=2)
    (F/(key+".json")).write_text(data+"\n")
    manifests.append(doc)
    art=(f'<a class="shot" href="{e(PIC)}"><img src="{e(PIC)}" alt="Copilot Studio designer with a trigger and several connected actions"></a><small>Original screenshot © Microsoft · open full size</small>' if featured else
         '<ol class="flow" aria-label="Workflow steps">'+''.join(f'<li><span>{n:02}</span>{e(step)}</li>' for n,step in enumerate(steps,1))+'</ol>')
    if capture:
        art=(f'<a class="shot" href="{e(local_pic)}"><img loading="lazy" src="{e(local_pic)}" alt="{e(image_data["alt"])}"></a>'
             f'<small>{e(capture_label)} · open full size</small>'+art)
    links=''.join(f'<a class="source" href="{e(url)}">{e(label)}</a>' for _,label,url in actions)
    extras='<a href="adaptive-card.json" download>Download Adaptive Card JSON</a>' if featured else ""
    marker=' data-batch="02"' if i>=9 else ''
    cards.append(f'''<article class="card{' featured' if featured else ''}" id="{key}"{marker} aria-labelledby="{key}-title">
<div class="bar"><span>{'ORIGINAL SCREENSHOT' if featured else 'WORKFLOW / '+e(group.upper())}</span><button type="button" aria-pressed="false" aria-controls="{key}-front {key}-back" aria-label="Flip {e(title)} to inspect its manifest">Flip to schema</button></div>
<h2 id="{key}-title">{e(title)}</h2>
<div class="face front" id="{key}-front"><p>{e(summary)}</p>{art}<p class="note">{e(limit)}</p><nav aria-label="Sources for {e(title)}">{links}{extras}</nav></div>
<div class="face back" id="{key}-back" hidden><p><a href="{e(SCHEMA)}">FlipCard manifest schema v0.1</a> · <a href="flipcards/{key}.json" download>Download manifest</a></p><pre tabindex="0" aria-label="Manifest for {e(title)}">{e(data)}</pre></div>
</article>''')
(P/"flipcards.json").write_text(json.dumps(manifests,ensure_ascii=False,indent=2)+"\n")
(P/"index.html").write_text(Path("page.html").read_text().replace("<!-- ORIGINAL CARDS -->","\n".join(cards[:9])).replace("<!-- NEXT CARDS -->","\n".join(cards[9:])))

batch=manifests[9:]
readme="""Copilot Studio Workflow Flipcards · Batch 02

Eight workflow reference cards with full-resolution PNGs, source links, steps, and FlipCard v0.1 JSON manifests.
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
        for file in (image,manifest):
            put(file,(P/file).read_bytes())
