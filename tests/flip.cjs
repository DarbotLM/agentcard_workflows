const vm=require('node:vm');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const testCards=Array.from({length:9},(_,i)=>{
 const button={attrs:{},setAttribute(n,v){this.attrs[n]=v},addEventListener(n,f){this.click=f}};
 const face=(hidden)=>({hidden,classList:{remove(){},add(){}}});
 const map={button,h2:{textContent:"Workflow "+i},".front":face(false),".back":face(true)};
 return {map,querySelector(n){return map[n]}};
});
vm.runInNewContext(fs.readFileSync('dist/gallery.js','utf8'),{document:{querySelectorAll(){return testCards}}});
for(const {map:m} of testCards){
 const b=m.button;
 b.click();assert.equal(m['.front'].hidden,true);assert.equal(m['.back'].hidden,false);assert.equal(b.attrs['aria-pressed'],'true');
 b.click();assert.equal(m['.front'].hidden,false);assert.equal(m['.back'].hidden,true);assert.equal(b.attrs['aria-pressed'],'false');
}
console.log("All 9 controls flip to the manifest and back.");
