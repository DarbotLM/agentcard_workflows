function bindIssueForm(card) {
  const issueForm = card.querySelector(".issue-form");
  const issueText = issueForm.elements.namedItem("feedback");
  const submitIssue = issueForm.querySelector("button");
  const issueStatus = issueForm.querySelector("output");
  const draftKey = "workflow-flipcard-issue:v1:" + card.id;
  let draft = {};
  try { draft = JSON.parse(sessionStorage.getItem(draftKey)) || {}; } catch {}
  issueText.value = typeof draft.text === "string" ? draft.text : "";
  let sending = false;
  function composeUrl(text) {
    const url = new URL("https://github.com/DarbotLM/agentcard_workflows/issues/new");
    url.searchParams.set("title", "[Flipcard feedback] " + card.querySelector("h2").textContent);
    const quoted = text.split(/\r\n|\r|\n/).map(line => "    " + line).join("\n");
    const base = issueForm.dataset?.delivery === "github" ? "https://darbotlm.github.io/agentcard_workflows/" :
      "https://copilot-workflow-agentcard.cypherpunk.chatgpt.site/";
    url.searchParams.set("body", "Card: " + base + "#" + card.id +
      "\nRating: 👎\n\n### Reviewer comment\n\n" + quoted);
    return url.href;
  }


  function rememberDraft() {
    try { sessionStorage.setItem(draftKey, JSON.stringify(draft)); } catch {}
  }

  function showReceipt(number) {
    const link = document.createElement("a");
    link.href = "https://github.com/DarbotLM/agentcard_workflows/issues/" + number;
    link.textContent = "View issue #" + number;
    issueStatus.replaceChildren("Feedback filed. ", link);
  }
  if (Number.isSafeInteger(draft.issue) && draft.issue > 0) showReceipt(draft.issue);
  issueText.readOnly = Boolean(draft.locked);
  if (draft.locked) submitIssue.textContent = "Check submission";

  issueText.addEventListener("input", () => {
    if (draft.locked) return;
    draft = {text:issueText.value};
    rememberDraft();
    issueStatus.textContent = "";
  });

  issueForm.addEventListener("submit", async event => {
    event.preventDefault();
    if (sending || issueForm.hidden) return;
    const text = issueText.value.trim();
    if (!text || text.length > 2000) {
      issueStatus.textContent = "Enter a comment of 1–2,000 characters.";
      issueText.focus();
      return;
    }
    if (issueForm.dataset?.delivery === "github") {
      draft = {text:issueText.value};
      rememberDraft();
      location.assign(composeUrl(text));
      return;
    }
    sending = true;
    submitIssue.disabled = true;
    issueText.readOnly = true;
    draft = {text:issueText.value, id:draft.id || crypto.randomUUID(), locked:true};
    rememberDraft();
    issueStatus.textContent = "Contacting GitHub…";
    try {
      const response = await fetch("/api/feedback", {
        method:"POST", headers:{"Content-Type":"application/json"}, credentials:"same-origin",
        body:JSON.stringify({cardId:card.id, vote:"down", comment:text, requestId:draft.id})
      });
      const result = await response.json();
      if (response.ok && Number.isSafeInteger(result.issue) && result.issue > 0) {
        draft = {issue:result.issue};
        issueText.value = "";
        showReceipt(result.issue);
      } else {
        draft.locked = result.uncertain !== false;
        issueStatus.textContent = result.message || "Couldn’t confirm submission. Check again.";
        if (result.manual && !draft.locked) {
          const link = document.createElement("a");
          link.href = composeUrl(text);
          link.textContent = "Finish filing on GitHub";
          link.target = "_blank";
          link.rel = "noopener noreferrer";
          issueStatus.append(" ", link);
        }
      }
    } catch {
      issueStatus.textContent = "Couldn’t confirm submission. Check again with this draft.";
    } finally {
      rememberDraft();
      sending = false;
      issueText.readOnly = Boolean(draft.locked);
      submitIssue.disabled = false;
      submitIssue.textContent = draft.locked ? "Check submission" : "Submit feedback";
    }
  });

  return {issueForm, issueText};
}

document.querySelectorAll(".card").forEach(card => {
  const key = "workflow-flipcard-feedback:v1:" + card.id;
  const tabs = Array.from(card.querySelectorAll('[role="tab"]'));
  const votes = Array.from(card.querySelectorAll("[data-vote]"));
  const voteStatus = card.querySelector(".vote-status");
  const form = card.querySelector(".comment-form");
  const comment = form.elements.namedItem("comment");
  const commentStatus = card.querySelector(".comment-status");
  const list = card.querySelector(".comments-list");
  const empty = card.querySelector(".comments-empty");
  const {issueForm, issueText} = bindIssueForm(card);
  let currentVote;
  const getPanel = tab => document.getElementById(tab.getAttribute("aria-controls"));
  function activate(index, focus) {
    tabs.forEach((tab, i) => {
      const selected = i === index;
      tab.setAttribute("aria-selected", String(selected));
      tab.tabIndex = selected ? 0 : -1;
      getPanel(tab).hidden = !selected;
    });
    if (focus) tabs[index].focus();
  }

  tabs.forEach((tab, i) => {
    tab.addEventListener("click", () => activate(i, false));
    tab.addEventListener("keydown", e => {
      const n = tabs.length;
      const next = {ArrowLeft:(i+n-1)%n, ArrowRight:(i+1)%n, Home:0, End:n-1}[e.key];
      if (next === undefined || typeof next !== "number") return;
      e.preventDefault();
      activate(next, true);
    });
  });

  function load() {
    try {
      const v = JSON.parse(localStorage.getItem(key));
      return {
        vote: v?.vote === "up" || v?.vote === "down" ? v.vote : null,
        comments: Array.isArray(v?.comments) ? v.comments.filter(c => c && typeof c.id === "string" && typeof c.text === "string") : []
      };
    } catch {
      return {vote:null, comments:[]};
    }
  }

  function save(state, status, success) {
    try {
      localStorage.setItem(key, JSON.stringify(state));
      status.textContent = success;
      return true;
    } catch {
      status.textContent = "Couldn’t save. Browser storage is unavailable or full.";
      return false;
    }
  }

  function render() {
    const state = load();
    const vote = currentVote === undefined ? state.vote : currentVote;
    votes.forEach(button => {
      button.setAttribute("aria-pressed", String(button.dataset.vote === vote));
      if (button.dataset.vote === "down") button.setAttribute("aria-expanded", String(vote === "down"));
    });
    issueForm.hidden = vote !== "down";
    list.replaceChildren();
    empty.hidden = state.comments.length > 0;
    state.comments.forEach(note => {
      const item = document.createElement("li");
      const body = document.createElement("p");
      body.textContent = note.text;
      const remove = document.createElement("button");
      remove.type = "button";
      remove.textContent = "Remove";
      remove.setAttribute("aria-label","Remove comment: " + note.text.slice(0,60));
      remove.addEventListener("click", () => {
        const current = load();
        current.comments = current.comments.filter(n => n.id !== note.id);
        if (save(current, commentStatus, "Comment removed.")) {
          render();
          comment.focus();
        }
      });
      item.append(body, remove);
      list.append(item);
    });
  }

  votes.forEach(button => button.addEventListener("click", () => {
    const s = load();
    const previous = currentVote === undefined ? s.vote : currentVote;
    s.vote = previous === button.dataset.vote ? null : button.dataset.vote;
    currentVote = save(s, voteStatus, s.vote ? "Rating saved." : "Rating cleared.") ? undefined : s.vote;
    render();
    if (s.vote === "down") issueText.focus();
  }));
  form.addEventListener("submit", e => {
    e.preventDefault();
    const value = comment.value.trim();
    if (!value || value.length > 2000) {
      commentStatus.textContent = "Enter a comment of 1–2,000 characters.";
      comment.focus();
      return;
    }
    const s = load();
    const id = globalThis.crypto?.randomUUID?.() ?? Date.now() + "-" + Math.random().toString(36).slice(2);
    s.comments.unshift({id,text:value});
    if (save(s, commentStatus, "Comment saved.")) {
      comment.value = "";
      render();
    }
  });
  addEventListener("storage", e => { if (e.key === key || e.key === null) render(); });
  render();
});


const review = document.querySelector?.(".standalone-review");
if (review) {
  bindIssueForm(review);
  if (window.parent !== window) {
    fetch("../api/feedback/readiness", {credentials:"same-origin"}).then(r => r.json()).then(r => {
      if (r.ready) window.parent.postMessage({type:"flipcard-review-ready", card:review.id}, "https://darbotlm.github.io");
    }).catch(() => {});
  }
}
