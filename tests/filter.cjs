const vm=require('node:vm');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const listeners={}; const controls={};
const opts=()=>({value:"",addEventListener(n,f){this[n]=f}});
controls["#filters"]={hidden:true,addEventListener(n,f){listeners[n]=f}};
controls["#find"]=opts();controls["#origin"]=opts();controls["#result-count"]={};
function copy(origin,title) {
  const nodes={button:{addEventListener(){}},h2:{textContent:title}};
  return {hidden:false,dataset:{origin},querySelector:s=>nodes[s],querySelectorAll(){return [nodes.h2]}};
}
const first=copy("video","BRK258 email approvals"),second=copy("lab","Order management Outlook");
const cards=[first,second], sections=cards.map(c=>({querySelector(){return c.hidden?null:c}}));
vm.runInNewContext(fs.readFileSync('dist/gallery.js','utf8'),{document:{querySelector:s=>controls[s],querySelectorAll:s=>s===".card"?cards:sections}});
assert.equal(controls["#filters"].hidden,false);
assert.equal(controls["#result-count"].textContent,"2 of 2 cards");
controls["#find"].value="BRK258 approvals";controls["#find"].input();assert.deepEqual(cards.map(c=>c.hidden),[false,true]);assert.equal(sections[1].hidden,true);
controls["#origin"].value="lab";controls["#origin"].input();assert.equal(controls["#result-count"].textContent,"No matching workflows");
controls["#find"].value="outlook";controls["#find"].input();assert.deepEqual(cards.map(c=>c.hidden),[true,false]);
console.log("Workflow search, evidence filter, empty state, and group visibility verified.");
