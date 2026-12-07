import test from "node:test";
import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import {readFile} from "node:fs/promises";
import {feedback} from "../worker/feedback.mjs";

const origin = "https://gallery.example";
const repo = "DarbotLM/workflow_agentcards";
const titles = {sample:"Example workflow"};
const schema = await readFile(new URL("../drizzle/0000_feedback.sql", import.meta.url), "utf8");
function fixture() {
  const db = new DatabaseSync(":memory:");
  db.exec(schema);
  const env = {
    GITHUB_ISSUES_TOKEN:"test-only",
    DB:{prepare(sql) {
      const statement = db.prepare(sql);
      return {bind(...args) { return {
        first:()=>statement.get(...args),
        run:()=>({meta:statement.run(...args)})
      }; }};
    }}
  };
  const payload = {cardId:"sample", vote:"down", comment:"The final step is clipped.", requestId:crypto.randomUUID()};
  const request = (overrides={}, user="reviewer", source=origin) => new Request(origin+"/api/feedback", {
    method:"POST", headers:{"Content-Type":"application/json", Origin:source, "oai-authenticated-user-id":user},
    body:JSON.stringify({...payload, ...overrides})
  });
  return {env, payload, request};
}

test("only explicit authenticated card submissions can create an issue", async () => {
  const {request, env} = fixture();
  const send = () => assert.fail("Invalid request reached GitHub");
  for (const [req, status] of [
    [new Request(origin+"/api/feedback"),405], [request({},""),401], [request({},"x","https://other.example"),403],
    [request({comment:"  "}),400], [request({vote:"up"}),400], [request({cardId:"unknown"}),400],
    [request({comment:"x".repeat(2001)}),400], [request({cardId:"__proto__"}),400]
  ]) assert.equal((await feedback(req,env,titles,send)).status,status);
  delete env.GITHUB_ISSUES_TOKEN;
  const res = await feedback(request(),env,titles,send);
  assert.equal(res.status,503);assert.equal((await res.json()).uncertain,false);
});

test("GitHub 201 produces a reusable receipt, one POST across concurrent attempts", async () => {
  const {request, env} = fixture();
  let posts = 0;
  const send = async (url, opts) => {
    if (opts.method !== "POST") return Response.json({items:[]});
    posts++;
    assert.equal(url,"https://api.github.com/repos/"+repo+"/issues");
    const body=JSON.parse(opts.body);
    assert.equal(body.title,"[Flipcard feedback] Example workflow");
    assert.match(body.body,/site\/#sample/);
    assert.ok(body.body.includes("    The final step is clipped."));
    assert.ok(!body.body.includes("reviewer"));
    return Response.json({number:17},{status:201});
  };
  const results=await Promise.all([feedback(request(),env,titles,send),feedback(request(),env,titles,send)]);
  assert.ok(results.some(r=>r.status===201));
  assert.deepEqual(await (await feedback(request(),env,titles,send)).json(),{issue:17});
  assert.equal((await feedback(request({comment:"Different draft"}),env,titles,send)).status,409);
  assert.equal(posts,1);
});

test("an uncertain response reconciles by marker without creating a second issue", async () => {
  const {request, env}=fixture();
  let body;
  const failed=await feedback(request(),env,titles,async (_,opts)=>{
    body=JSON.parse(opts.body).body;throw Error("Connection closed after creation");
  });
  assert.equal((await failed.json()).uncertain,true);
  const found=await feedback(request(),env,titles,async (url,opts)=>{
    assert.equal(opts.method,undefined);
    assert.equal(url.pathname,"/search/issues");
    return Response.json({items:[{repository_url:"https://api.github.com/repos/"+repo,number:19,body}]});
  });
  assert.deepEqual(await found.json(),{issue:19});
});

test("definitive rejection can be retried", async () => {
  const {request,env}=fixture();
  const failed=await feedback(request(),env,titles,async()=>new Response(null,{status:403}));
  assert.equal((await failed.json()).uncertain,false);
  const success=await feedback(request(),env,titles,async()=>Response.json({number:20},{status:201}));
  assert.deepEqual(await success.json(),{issue:20});
});
