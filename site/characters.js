const table = document.querySelector(".matrix table");
const buttons = document.querySelectorAll(".styles button");

for (const button of buttons) {
  button.addEventListener("click", () => {
    for (const other of buttons) other.setAttribute("aria-pressed", other === button);
    table.dataset.style = button.dataset.style;
  });
}
