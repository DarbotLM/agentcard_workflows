const assert=require("node:assert/strict");
const fs=require("node:fs");
const vm=require("node:vm");
const script=fs.readFileSync("dist/feedback.js","utf8");
class Node {
  constructor() {this.attrs={};this.events={};this.children=[];this.textContent="";this.value="";}
  addEventListener(n,f){this.events[n]=f}
  setAttribute(n,v){this.attrs[n]=v}
  getAttribute(n){return this.attrs[n]}
  focus(){this.focused=true}
  append(...children){this.children.push(...children)}
  replaceChildren(){this.children=[]}
  fire(n,event={}){this.events[n]({preventDefault(){},...event})}
}
const map=new Map();
let blocked=false;
const localStorage={getItem:k=>map.get(k)??null,setItem(k,v){if(blocked)throw new Error("blocked");map.set(k,v)}};
function setup(...ids){
  const panels={};
  const cards=ids.map(id=>{
    const tabs=[new Node(),new Node()];
    tabs.forEach((t,i)=>{let panel=id+"-"+i;t.setAttribute("aria-controls",panel);panels[panel]=new Node()});
    const votes=[new Node(),new Node()];
    votes.forEach((n,i)=>n.dataset={vote:i?"down":"up"});
    const comment=new Node(), form=new Node();
    form.elements={namedItem:()=>comment};
    const bindings={".vote-status":new Node(),".comment-form":form,".comment-status":new Node(),".comments-list":new Node(),".comments-empty":new Node()};
    return {id,tabs,votes,comment,form,bindings,querySelector:s=>bindings[s],querySelectorAll:s=>s==='[role="tab"]'?tabs:votes};
  });
  vm.runInNewContext(script,{document:{querySelectorAll:()=>cards,getElementById:id=>panels[id],createElement:()=>new Node()},localStorage,addEventListener(){}});
  return {cards,panels};
}
let {cards:[a,b],panels}=setup("first","second");
a.tabs[1].fire("click");assert.equal(a.tabs[1].getAttribute("aria-selected"),"true");assert.equal(panels["first-0"].hidden,true);assert.equal(panels["first-1"].hidden,false);
a.tabs[1].fire("keydown",{key:"ArrowLeft"});assert.equal(a.tabs[0].focused,true);assert.equal(a.tabs[0].getAttribute("aria-selected"),"true");
a.votes[0].fire("click"); assert.equal(a.votes[0].getAttribute("aria-pressed"),"true");
a.votes[1].fire("click"); assert.equal(a.votes[0].getAttribute("aria-pressed"),"false");assert.equal(a.votes[1].getAttribute("aria-pressed"),"true");assert.equal(b.votes[1].getAttribute("aria-pressed"),"false");
a.comment.value="  ";a.form.fire("submit");assert.match(a.bindings[".comment-status"].textContent,/Enter a comment/);
a.comment.value="<b>plain text</b>";a.form.fire("submit");assert.equal(a.comment.value,"");
assert.equal(a.bindings[".comments-list"].children[0].children[0].textContent,"<b>plain text</b>");
assert.equal(b.bindings[".comments-list"].children.length,0);
({cards:[a,b]}=setup("first","second"));
assert.equal(a.votes[1].getAttribute("aria-pressed"),"true");
assert.equal(a.bindings[".comments-list"].children[0].children[0].textContent,"<b>plain text</b>");
a.votes[1].fire("click");assert.equal(a.votes[1].getAttribute("aria-pressed"),"false");
a.bindings[".comments-list"].children[0].children[1].fire("click");assert.equal(a.bindings[".comments-list"].children.length,0);assert.equal(a.bindings[".comments-empty"].hidden,false);
blocked=true;a.comment.value="keep the draft";a.form.fire("submit");
assert.equal(a.comment.value,"keep the draft");assert.match(a.bindings[".comment-status"].textContent,/Couldn’t save/);
console.log("Feedback tabs, keyboard navigation, voting, comments, reload, isolation, and storage errors verified.");
