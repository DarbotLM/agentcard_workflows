'use strict';
const fs=require('node:fs');
const vm=require('node:vm');
const assert=require('node:assert/strict');
const values=new Map();
const capture={querySelector:()=>({style:{setProperty:(k,v)=>values.set(k,v)}})};
const zoom={value:'native',closest:()=>capture,addEventListener(k,f){this[k]=f}};
vm.runInNewContext(fs.readFileSync('dist/workflow-ocr.js','utf8'),{
  document:{querySelectorAll:s=>s==='.reader-zoom select'?[zoom]:[]}
});
assert.equal(values.get('--ocr-width'),'var(--ocr-native)');
zoom.value='fit'; zoom.change(); assert.equal(values.get('--ocr-width'),'100%');
zoom.value='2'; zoom.change(); assert.equal(values.get('--ocr-width'),'calc(var(--ocr-native) * 2)');
zoom.value='invalid'; zoom.change(); assert.equal(values.get('--ocr-width'),'var(--ocr-native)');
console.log('Full-screen viewer starts at native pixels; fit, zoom and fallback verified.');
