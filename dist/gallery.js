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

const filters = document.querySelector("#filters");
if (filters) {
  const fields = [document.querySelector("#find"), document.querySelector("#origin")];
  const cards = [...document.querySelectorAll(".card")];
  const sections = [...document.querySelectorAll("main > section")];
  const indexed = cards.map(card => [card, Array.from(card.querySelectorAll(".bar span, h2, .front"), el => el.textContent.toLowerCase()).join(" ")]);
  function filter() {
    const words = fields[0].value.trim().toLowerCase().split(/\s+/).filter(Boolean);
    let count = 0;
    for (const [card, text] of indexed) {
      card.hidden = !((!fields[1].value || card.dataset.origin === fields[1].value) && words.every(word => text.includes(word)));
      if (!card.hidden) count++;
    }
    for (const section of sections) section.hidden = !section.querySelector(".card:not([hidden])");
    document.querySelector("#result-count").textContent = count ? count + " of " + cards.length + " cards" : "No matching workflows";
  }
  filters.addEventListener("submit", e => e.preventDefault());
  for (const field of fields) field.addEventListener("input", filter);
  filters.hidden = false;
  filter();
}
