const repo = "DarbotLM/workflow_agentcards";
const cardUrl = "https://copilot-workflow-agentcard.cypherpunk.chatgpt.site/";
const uuid = /^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/i;
const json = (status, data) => Response.json(data, {status, headers:{"Cache-Control":"no-store"}});
const fail = (status, message, uncertain = false) => json(status, {message, uncertain});
const unavailable = message => json(503, {message, uncertain:false, manual:true});

async function digest(value) {
  const bytes = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(value));
  return Array.from(new Uint8Array(bytes), n => n.toString(16).padStart(2, "0")).join("");
}

async function readInput(request) {
  if (!request.body) return null;
  const reader = request.body.getReader();
  let size = 0;
  const chunks = [];
  for (;;) {
    const {done, value} = await reader.read();
    if (done) break;
    size += value.length;
    if (size > 16384) { await reader.cancel(); return null; }
    chunks.push(value);
  }
  return JSON.parse(await new Blob(chunks).text());
}

export async function feedback(request, env, titles, send = fetch) {
  if (request.method !== "POST") return fail(405, "Submit the form using POST.");
  if (request.headers.get("Origin") !== new URL(request.url).origin) return fail(403, "Open the card on the gallery to submit feedback.");
  const user = request.headers.get("oai-authenticated-user-id");
  if (!user) return fail(401, "Sign in to the gallery to submit feedback.");
  if (request.headers.get("Content-Type")?.split(";")[0].trim() !== "application/json") return fail(415, "Use the card’s feedback form.");
  let data;
  try { data = await readInput(request); } catch { return fail(400, "The submission could not be read."); }
  const {requestId, cardId, comment, vote} = data || {};
  if (typeof cardId !== "string" || !Object.hasOwn(titles, cardId) || vote !== "down" ||
      typeof requestId !== "string" || !uuid.test(requestId) || typeof comment !== "string" ||
      !comment.trim() || comment.length > 2000) return fail(400, "Choose a card and enter 1–2,000 characters.");

  const text = comment.trim();
  const visitor = await digest(user);
  const fingerprint = await digest(JSON.stringify([cardId, text]));
  const marker = "flipcard-feedback-" + await digest(visitor + "/" + requestId);
  const read = () => env.DB.prepare("SELECT * FROM feedback_receipts WHERE visitor=? AND request_id=?").bind(visitor, requestId).first();
  const numberOk = n => Number.isSafeInteger(n) && n > 0;
  const record = async (number, status) => {
    await env.DB.prepare("UPDATE feedback_receipts SET issue_number=? WHERE visitor=? AND request_id=?").bind(number, visitor, requestId).run();
    return json(status, {issue:number});
  };
  const headers = {Accept:"application/vnd.github+json", "User-Agent":"workflow-agentcards-feedback",
    Authorization:"Bearer " + env.GITHUB_ISSUES_TOKEN, "Content-Type":"application/json"};
  const github = (url, init = {}) => send(url, {...init, headers, redirect:"error", signal:AbortSignal.timeout(15000)});
  const pending = () => fail(409, "GitHub hasn’t confirmed this submission yet. Check again in a moment.", true);
  const recover = async row => {
    if (row.fingerprint !== fingerprint || row.card_id !== cardId) return fail(409, "This request already belongs to another draft.");
    if (numberOk(row.issue_number)) return json(200, {issue:row.issue_number});
    // Only look up an ambiguous submission. Replaying the POST could duplicate an issue.
    if (!env.GITHUB_ISSUES_TOKEN) return pending();
    const search = new URL("https://api.github.com/search/issues");
    search.searchParams.set("q", "repo:" + repo + " is:issue in:body " + marker);
    const response = await github(search);
    if (response.ok) {
      const {items} = await response.json();
      const hit = items?.find(i => i.repository_url?.toLowerCase() === ("https://api.github.com/repos/" + repo).toLowerCase() &&
        i.body?.endsWith("<!-- " + marker + " -->") && numberOk(i.number));
      if (hit) return record(hit.number, 200);
    }
    return pending();
  };
  try {
    const prior = await read();
    if (prior) return await recover(prior);
    if (!env.GITHUB_ISSUES_TOKEN) return unavailable("Automatic filing is awaiting setup. Your draft is still here.");
    const now = Math.floor(Date.now() / 1000);
    const recent = await env.DB.prepare("SELECT count(*) AS n FROM feedback_receipts WHERE visitor=? AND created_at>=?").bind(visitor, now - 3600).first();
    if (recent.n >= 30) return fail(429, "You’ve submitted 30 reports in the past hour. Try again later.");
    const reservation = await env.DB.prepare("INSERT INTO feedback_receipts(visitor,request_id,card_id,fingerprint,created_at) VALUES(?,?,?,?,?) ON CONFLICT DO NOTHING")
      .bind(visitor, requestId, cardId, fingerprint, now).run();
    if (!reservation.meta.changes) {
      const row = await read();
      return row ? await recover(row) : pending();
    }
    const body = [
      "Card: [" + cardId + "](" + cardUrl + "#" + cardId + ")", "Rating: 👎", "",
      "### Reviewer comment", "", ...text.split(/\r\n|\r|\n/).map(line => "    " + line),
      "", "<!-- " + marker + " -->"
    ].join("\n");
    const response = await github("https://api.github.com/repos/" + repo + "/issues", {
      method:"POST", body:JSON.stringify({title:"[Flipcard feedback] " + titles[cardId], body})
    });
    if (response.status === 201) {
      const issue = await response.json();
      if (numberOk(issue.number)) return await record(issue.number, 201);
    }
    if ([400, 401, 403, 404, 410, 422, 429].includes(response.status)) {
      await env.DB.prepare("DELETE FROM feedback_receipts WHERE visitor=? AND request_id=? AND issue_number IS NULL").bind(visitor, requestId).run();
      return unavailable("GitHub declined the issue. Your draft is still here.");
    }
    return pending();
  } catch {
    return fail(503, "Couldn’t confirm filing with GitHub. Check again with this draft.", true);
  }
}
