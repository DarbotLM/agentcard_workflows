import json, hashlib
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
assert len(rows)==9 and len({r[0] for r in rows})==9
cards=[]
manifests=[]
for i,(key,group,title,summary,steps,source,limit) in enumerate(rows):
    featured=i==0
    capture = None if featured else captures[source]
    source=source if featured else GALLERY+source+"/"
    if capture:
        assert source == capture["url"] and capture["count"] >= 2
        local_pic="screenshots/"+capture["slug"]+".png"
        shot_bytes=(P/local_pic).read_bytes()
        assert shot_bytes.startswith(b"\x89PNG\r\n\x1a\n")
        image_data={"url":local_pic,"alt":f"Microsoft Gallery workflow preview for {capture['header']}"}
        proof={"capturedAt":capture["capturedAt"],"previewTitle":capture["header"],"visibleNodes":capture["count"],"sha256":hashlib.sha256(shot_bytes).hexdigest()}
    assert urlparse(source).scheme=="https"
    actions=[("source","Microsoft Learn" if featured else "Microsoft Gallery preview",source)]
    if featured:
        actions += [("demo","Watch Microsoft’s demo · 5:59",DEMO),("sample","Open Invoice Processing sample",GALLERY+"invoice-processing/")]
    doc={
        "$schema":SCHEMA,"version":"0.1","id":key,"title":title,
        "design":{"theme":"terminal-grid","category":group,**({"image":{"url":PIC,"alt":"Copilot Studio workflow designer showing a published workflow"}} if featured else {"image":image_data})},
        "schema":{"summary":summary,"steps":steps},
        "workflow":{"onFlip":"show-manifest","actions":[{"id":aid,"type":"openUrl","data":{"label":label,"url":url}} for aid,label,url in actions]},
        "metadata":{"publisher":"Microsoft","source":source,"evidenceType":"official-screenshot" if featured else "microsoft-gallery-preview-screenshot","limitations":limit,"executed":False,**({"capture":proof} if capture else {})}
    }
    data=json.dumps(doc,ensure_ascii=False,indent=2)
    (F/(key+".json")).write_text(data+"\n")
    manifests.append(doc)
    art=(f'<a class="shot" href="{e(PIC)}"><img src="{e(PIC)}" alt="Copilot Studio designer with a trigger and several connected actions"></a><small>Original screenshot © Microsoft · open full size</small>' if featured else
         '<ol class="flow" aria-label="Workflow steps">'+''.join(f'<li><span>{n:02}</span>{e(step)}</li>' for n,step in enumerate(steps,1))+'</ol>')
    if capture:
        art=(f'<a class="shot" href="{e(local_pic)}"><img loading="lazy" src="{e(local_pic)}" alt="{e(image_data["alt"])}"></a>'
             f'<small>Microsoft Gallery preview capture · open full size</small>'+art)
    links=''.join(f'<a class="source" href="{e(url)}">{e(label)}</a>' for _,label,url in actions)
    extras='<a href="adaptive-card.json" download>Download Adaptive Card JSON</a>' if featured else ""
    cards.append(f'''<article class="card{' featured' if featured else ''}" id="{key}" aria-labelledby="{key}-title">
<div class="bar"><span>{'ORIGINAL SCREENSHOT' if featured else 'WORKFLOW / '+e(group.upper())}</span><button type="button" aria-pressed="false" aria-controls="{key}-front {key}-back" aria-label="Flip {e(title)} to inspect its manifest">Flip to schema</button></div>
<h2 id="{key}-title">{e(title)}</h2>
<div class="face front" id="{key}-front"><p>{e(summary)}</p>{art}<p class="note">{e(limit)}</p><nav aria-label="Sources for {e(title)}">{links}{extras}</nav></div>
<div class="face back" id="{key}-back" hidden><p><a href="{e(SCHEMA)}">FlipCard manifest schema v0.1</a> · <a href="flipcards/{key}.json" download>Download manifest</a></p><pre tabindex="0" aria-label="Manifest for {e(title)}">{e(data)}</pre></div>
</article>''')
(P/"flipcards.json").write_text(json.dumps(manifests,ensure_ascii=False,indent=2)+"\n")
(P/"index.html").write_text(Path("page.html").read_text().replace("<!-- CARDS -->","\n".join(cards)))
