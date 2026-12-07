"""Local Yumshot adapter: import existing workflow stills, save crops, and emit Yumlog-shaped OCR metadata.
No desktop capture, remote OCR, or upstream changes. Requires installed Yumshot, ImageMagick, Tesseract.
"""
import csv, hashlib, io, json, os, shutil, subprocess, sys, tempfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image
from yumshot.core import Shot, save, attachment_dir

root=Path(__file__).resolve().parent.parent
raw=root/'original-screenshots'
dest=root/'dist/screenshots'
ocr=root/'dist/ocr'
raw.mkdir(exist_ok=True)
ocr.mkdir(exist_ok=True)
if not os.environ.get('YUMSHOT_HOME'):
    sys.exit('Set YUMSHOT_HOME to a private local staging library first.')
spec=json.loads((root/'tools/crops.json').read_text())
# Some Gallery controls overlap empty canvas near the first node in the source.
# Exclude that small corner without inventing pixels or shifting the diagram.
trim={name:([[0,0,427,233]] if name in {"invoice-processing-original.png","meeting-coordinator.png"} else [[0,0,215,117]]) for name in ("invoice-processing-original.png","meeting-coordinator.png","agent-dlp-security-guard.png","it-service-desk-assistant.png","presentation-deck-generator.png")}
upscale={"agent-coe-decision.png","agent-coe-inventory.png","ai-model-lifecycle-notify-agent-owners.png","blastbox-omega.png","meeting-coordinator.png","learn-original-designer.png"}
excluded=set(json.loads((root/"gallery-scope.json").read_text())) if (root/"gallery-scope.json").is_file() else set()
if excluded:
    for row in json.loads((root/"expansion.json").read_text()):
        if row["id"] in excluded:
            for shot in row["images"]: spec.pop(Path(shot["url"]).name,None)
if set(spec)!={p.name for p in dest.glob('*.png')}:
    sys.exit('Crop plan must cover the exact set of published workflow screenshots.')
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def handle(entry):
    name,box=entry
    original=raw/name
    output=dest/name
    if not original.exists():
        shutil.copyfile(output,original)
    with Image.open(original) as src: w,h=src.size
    x,y,r,b=box
    assert 0<=x<r<=w and 0<=y<b<=h
    with tempfile.TemporaryDirectory() as td:
        png=Path(td)/'work.png'
        subprocess.run(['magick',str(original),'-crop',f'{r-x}x{b-y}+{x}+{y}','+repage','-strip',str(png)],check=True)
        cutouts=[]
        for l,t,rr,bb in trim.get(name,[]):
            l,t,rr,bb=max(l,x)-x,max(t,y)-y,min(rr,r)-x,min(bb,b)-y
            if l<rr and t<bb:
                step=Path(td)/'trim.png'
                subprocess.run(['magick',str(png),'-alpha','set','-region',f'{rr-l}x{bb-t}+{l}+{t}','-channel','A','-evaluate','set','0','+channel','+region',str(step)],check=True)
                step.replace(png)
                cutouts.append([l,t,rr,bb])
        # Upsample only for OCR on moderate-size stills. Never publish enlarged pixels.
        scale=2 if r-x<850 or name in upscale else 1
        q=png
        if scale>1:
            q=Path(td)/'ocr.png'
            subprocess.run(['magick',str(png),'-resize','200%',str(q)],check=True)
        lines=defaultdict(list)
        # Video storyboards do not reliably resolve letter shapes. Do not invent tags.
        video=w==320 and h==180
        if not video:
            result=subprocess.run(['tesseract',str(q),'stdout','-l','eng','--psm','11','tsv'],check=True,capture_output=True,text=True,timeout=60)
            for row in csv.DictReader(io.StringIO(result.stdout),delimiter='\t'):
                t=row.get('text','').strip()
                if row['level']!='5' or len(t)<2 or not any(z.isalnum() for z in t): continue
                conf=float(row['conf'])
                if conf<72: continue
                x0,y0,ww,hh=(int(row[k])/scale for k in ['left','top','width','height'])
                x1,y1=min(r-x,x0+ww),min(b-y,y0+hh)
                if not (0<=x0<x1<=r-x and 0<=y0<y1<=b-y): continue
                def pt(xx,yy): return {'x':xx,'y':yy}
                lines[tuple(row[k] for k in ('block_num','par_num','line_num'))].append({'text':t,'confidence':round(conf/100,4),'boundingBox':{'topLeft':pt(x0,y0),'topRight':pt(x1,y0),'bottomRight':pt(x1,y1),'bottomLeft':pt(x0,y1)}})
        rows=[{'text':' '.join(i['text'] for i in words),'words':words} for words in lines.values()]
        otext='\n'.join(l['text'] for l in rows)
        with Image.open(png) as im:
            shot=save(Shot(im,name,otext,'local-tesseract' if not video else 'none'))
        assert attachment_dir(shot.name)==shot
        shutil.copyfile(shot/'window.png',output)
    details={'width':r-x,'height':b-y,'crop':dict(zip(('left','top','right','bottom'),box)),'excludedChromePixels':cutouts,'sourceSize':{'width':w,'height':h},'originalSha256':digest(original),'imageSha256':digest(output),'ocr':{'provider':'tesseract' if not video else 'none','isAvailable':bool(rows),'message':('Storyboard resolution too low for dependable OCR. Open the source recording for legible text.' if video else ('OCR tags are suggestions. Check the screenshot before relying on them.' if rows else 'No text met the OCR confidence threshold.')),'text':otext,'lines':rows}}
    (ocr/(Path(name).stem+'.json')).write_text(json.dumps(details,indent=2,ensure_ascii=False)+'\n')
    return name,sum(len(l['words']) for l in rows)
os.environ.setdefault('OMP_THREAD_LIMIT','1')
selected=set(sys.argv[1:])
if selected-spec.keys():
    sys.exit('Unknown screenshot names: '+', '.join(sorted(selected-spec.keys())))
entries=[(name, box) for name,box in sorted(spec.items()) if not selected or name in selected]
with ThreadPoolExecutor(max_workers=4) as pool:
    for name,count in pool.map(handle,entries): print(count,name)
