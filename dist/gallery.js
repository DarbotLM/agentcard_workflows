document.querySelectorAll(".card").forEach(card => {
  const button = card.querySelector("button");
  const title = card.querySelector("h2").textContent;
  const front = card.querySelector(".front");
  const back = card.querySelector(".back");
  button.addEventListener("click", () => {
    const flipped = back.hidden;
    front.hidden = flipped;
    back.hidden = !flipped;
    button.setAttribute("aria-pressed", String(flipped));
    button.textContent = flipped ? "Back to workflow" : "Flip to schema";
    button.setAttribute("aria-label", flipped ? "Return to " + title : "Flip " + title + " to inspect its manifest");
    const face = flipped ? back : front;
    face.classList.remove("turn");
    void face.offsetWidth;
    face.classList.add("turn");
  });
});
