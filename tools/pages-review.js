const hosted = "https://copilot-workflow-agentcard.cypherpunk.chatgpt.site";
const reviewFrames = new Map();

function prepareReview(card) {
  const form = card.querySelector(".issue-form");
  const down = card.querySelector('[data-vote="down"]');
  let frame, ready = false;
  const link = document.createElement("a");
  link.href = hosted + "/review/" + encodeURIComponent(card.id) + ".html";
  link.target = "_blank";
  link.rel = "noopener noreferrer";
  link.textContent = "Open signed-in feedback form";
  form.append(link);

  function update() {
    const selected = down.getAttribute("aria-pressed") === "true";
    if (selected && !frame) {
      frame = document.createElement("iframe");
      frame.title = "Submit feedback for " + card.querySelector("h2").textContent;
      frame.hidden = true;
      frame.className = "signed-review";
      frame.src = link.href;
      form.after(frame);
      reviewFrames.set(frame.contentWindow, {id:card.id, activate() { ready = true; update(); }});
    }
    if (!frame) return;
    const useFrame = ready && selected && !form.elements.feedback.value;
    frame.hidden = !useFrame;
    form.hidden = !selected || useFrame;
    if (useFrame && form.contains(document.activeElement)) frame.focus();
  }
  new MutationObserver(update).observe(down, {attributes:true, attributeFilter:["aria-pressed"]});
  update();
}

window.addEventListener("message", e => {
  if (e.origin !== hosted || e.data?.type !== "flipcard-review-ready") return;
  const source = reviewFrames.get(e.source);
  if (source?.id === e.data.card) source.activate();
});
document.querySelectorAll(".card").forEach(prepareReview);
