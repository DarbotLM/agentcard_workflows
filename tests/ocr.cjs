'use strict';
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const arr = JSON.parse(fs.readFileSync('dist/flipcards.json','utf8'));
const html = fs.readFileSync('dist/index.html','utf8');
const captures = new Set(arr.flatMap(c=>c.metadata.ocrLayers));
const cropPlan=JSON.parse(fs.readFileSync('tools/crops.json','utf8'));
const scope=JSON.parse(fs.readFileSync('gallery-scope.json','utf8'));
for(const row of JSON.parse(fs.readFileSync('expansion.json','utf8'))) if(scope[row.id]) for(const shot of row.images) delete cropPlan[shot.url.split('/').at(-1)];
assert.deepEqual([...captures].sort(),Object.keys(cropPlan).map(name=>'ocr/'+name.replace(/\.png$/,'.json')).sort());
assert.equal((html.match(/class="ocr-review"/g)||[]).length,arr.length);
assert.equal((html.match(/class="ocr-capture"/g)||[]).length,captures.size);
for (const layer of captures) {
  const {width,height,ocr} = JSON.parse(fs.readFileSync('dist/'+layer,'utf8'));
  const words = ocr.lines.flatMap(l=>l.words);
  assert.equal(ocr.isAvailable, words.length>0);
  if (words.length) assert(html.includes(`viewBox="0 0 ${width} ${height}"`));
  for (const {boundingBox:b,confidence} of words) {
    assert(b.topLeft.x >= 0 && b.topLeft.y >= 0);
    assert(b.bottomRight.x <= width && b.bottomRight.y <= height);
    assert(b.topLeft.x < b.bottomRight.x && b.topLeft.y < b.bottomRight.y);
    assert(confidence >= .72 && confidence <= 1);
  }
}
function buildCapture() {
  const cls = () => ({toggle(k,v){this[k]=v;}});
  const rects = [{classList:cls()}, {classList:cls()}];
  const overlay = {querySelectorAll:()=>rects,classList:cls()};
  const toggle = {checked:false};
  const capture = {querySelector:sel=>sel==='.ocr-overlay'?overlay:toggle};
  const select = {value:'',closest:()=>capture,addEventListener(name,fn){this[name]=fn;}};
  return {select,overlay,toggle,rects};
}
const a=buildCapture(),b=buildCapture();
const style = {setProperty(key,value){this[key]=value;}};
const zoom = {value:'1',closest:()=>({querySelector:()=>({style})}),addEventListener(name,fn){this[name]=fn;}};
vm.runInNewContext(fs.readFileSync('dist/workflow-ocr.js','utf8'), {document:{querySelectorAll:s=>s==='.ocr-zoom:not(.reader-zoom) select'?[zoom]:s==='.reader-zoom select'?[]:[a.select,b.select]}});
zoom.value='3';zoom.change();assert.equal(style['--ocr-width'],'300%');
zoom.value='42';zoom.change();assert.equal(style['--ocr-width'],'100%');
a.select.value='1';a.select.change();
assert.equal(a.overlay.classList['has-selection'],true);
assert.deepEqual(a.rects.map(x=>x.classList.highlighted),[false,true]);
assert.equal(a.toggle.checked,true);
assert.equal(b.rects[1].classList.highlighted,undefined);
a.select.value='';a.select.change();
assert.equal(a.overlay.classList['has-selection'],false);
assert.deepEqual(a.rects.map(x=>x.classList.highlighted),[false,false]);
console.log('Backside screenshot and layer packing verified across every card. Word-box coordinates, tag selection, and capture isolation passed.');
