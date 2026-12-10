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
  replaceChildren(...children){this.children=children}
  fire(n,event={}){return this.events[n]({preventDefault(){},...event})}
}
const map=new Map();
let blocked=false;
const localStorage={getItem:k=>map.get(k)??null,setItem(k,v){if(blocked)throw new Error("blocked");map.set(k,v)}};
let requests=0;
let destination;
let reply=() => Response.json({issue:42},{status:201});
const sessionMap=new Map();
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
    bindings.h2=new Node();
    bindings.h2.textContent="Approval & review";
    const issueForm=new Node(), issueText=new Node(), issueButton=new Node(), issueStatus=new Node();
    issueForm.elements={namedItem:()=>issueText};
    issueForm.querySelector=s=>s==="button"?issueButton:issueStatus;
    bindings[".issue-form"]=issueForm;
    return {id,tabs,votes,comment,form,bindings,issueForm,issueText,issueButton,issueStatus,querySelector:s=>bindings[s],querySelectorAll:s=>s==='[role="tab"]'?tabs:votes};
  });
  vm.runInNewContext(script,{document:{querySelectorAll:()=>cards,getElementById:id=>panels[id],createElement:()=>new Node()},localStorage,
    sessionStorage:{getItem:k=>sessionMap.get(k),setItem:(k,v)=>sessionMap.set(k,v)},crypto,URL,location:{assign:url=>destination=new URL(url)},
    fetch:async(url,init)=>{assert.equal(url,"/api/feedback");requests++;return reply(JSON.parse(init.body))},addEventListener(){}});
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

(async()=>{
  blocked=false;
  assert.equal(a.issueForm.hidden,true);
  a.votes[1].fire("click");
  assert.equal(a.issueForm.hidden,false);
  assert.equal(a.votes[1].getAttribute("aria-expanded"),"true");
  assert.equal(a.issueText.focused,true);
  assert.equal(b.issueForm.hidden,true);
  a.issueText.value="   ";await a.issueForm.fire("submit");
  assert.equal(requests,0);
  a.issueText.value="  The approval step is cropped.  ";a.issueText.fire("input");
  let captured;
  reply=d=>{captured=d;throw Error("network")};
  await Promise.all([a.issueForm.fire("submit"),a.issueForm.fire("submit")]);
  assert.equal(requests,1);assert.equal(captured.cardId,"first");assert.equal(captured.vote,"down");
  assert.equal(a.issueButton.textContent,"Check submission");
  ({cards:[a,b]}=setup("first","second"));
  assert.equal(a.issueText.value.trim(),captured.comment);
  assert.equal(a.issueText.readOnly,true);
  reply=d=>{assert.equal(d.requestId,captured.requestId);return Response.json({issue:73})};
  await a.issueForm.fire("submit");
  assert.equal(a.issueText.value,"");
  assert.equal(a.issueStatus.children[1].href,"https://github.com/DarbotLM/agentcard_workflows/issues/73");
  assert.equal(requests,2);
  a.issueForm.dataset={delivery:"github"};
  a.issueText.value="Check this & verify + details.";
  a.issueText.fire("input");
  await a.issueForm.fire("submit");
  assert.equal(destination.origin,"https://github.com");
  assert.equal(destination.pathname,"/DarbotLM/agentcard_workflows/issues/new");
  assert.equal(destination.searchParams.get("title"),"[Flipcard feedback] Approval & review");
  assert.match(destination.searchParams.get("body"), /agentcard_workflows\/#first/);
  assert.ok(destination.searchParams.get("body").includes(a.issueText.value));
  assert.equal(requests,2);
  console.log("Downvote form, focus, per-card drafts, duplicate clicks, retry and confirmed issue link verified.");
})().catch(e=>{console.error(e);process.exitCode=1});
