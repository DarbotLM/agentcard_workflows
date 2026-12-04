const vm=require('node:vm');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const manifest = JSON.parse(fs.readFileSync('dist/flipcards.json','utf8'));
const testCards=Array.from({length:manifest.length},(_,i)=>{
 const button={attrs:{},setAttribute(n,v){this.attrs[n]=v},addEventListener(n,f){this.click=f}};
 const face=(hidden)=>({hidden,classList:{remove(){},add(){}}});
 const map={button,h2:{textContent:"Workflow "+i},".front":face(false),".back":face(true)};
 return {map,querySelector(n){return map[n]}};
});
vm.runInNewContext(fs.readFileSync('dist/gallery.js','utf8'),{document:{querySelector(){return null},querySelectorAll(){return testCards}}});
for(const {map:m} of testCards){
 const b=m.button;
 b.click();assert.equal(m['.front'].hidden,true);assert.equal(m['.back'].hidden,false);assert.equal(b.attrs['aria-pressed'],'true');
 b.click();assert.equal(m['.front'].hidden,false);assert.equal(m['.back'].hidden,true);assert.equal(b.attrs['aria-pressed'],'false');
}
console.log(`All ${testCards.length} controls flip to the manifest and back.`);
