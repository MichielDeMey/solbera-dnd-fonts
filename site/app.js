const words = document.getElementById("words");
const buttons = document.querySelectorAll("#fonts button");

words.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.isComposing) event.preventDefault();
});
words.addEventListener("input", () => {
  if (/[\r\n]/.test(words.value)) words.value = words.value.replace(/\s*[\r\n]+\s*/g, " ");
});

for (const button of buttons) {
  button.addEventListener("click", () => {
    for (const other of buttons) other.setAttribute("aria-pressed", other === button);
    words.style.fontFamily = `"${button.dataset.font}", serif`;
    words.style.fontSize = `max(26px, ${button.dataset.size}cqw)`;
  });
}
