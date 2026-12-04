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
    votes.forEach(button => button.setAttribute("aria-pressed", String(button.dataset.vote === state.vote)));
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
    s.vote = s.vote === button.dataset.vote ? null : button.dataset.vote;
    if (save(s, voteStatus, s.vote ? "Rating saved." : "Rating cleared.")) render();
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
