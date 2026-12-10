const tables = [...document.querySelectorAll("table")];
const collator = new Intl.Collator(undefined, { numeric: true, sensitivity: "base" });
const status = document.querySelector("#sort-status");
const sortCore = document.querySelector("#sort-core");

function activeCore() {
  return document.body.dataset.view === "both" ? sortCore.value : document.body.dataset.view;
}

function sortedHeader(table) {
  return table.querySelector("thead th[aria-sort]");
}

function sortTable(table, header, direction, announce = true) {
  for (const cell of table.tHead.rows[0].cells) cell.removeAttribute("aria-sort");
  header.setAttribute("aria-sort", direction);
  const index = header.cellIndex;
  const factor = direction === "ascending" ? 1 : -1;
  const core = activeCore();
  const numeric = header.dataset.type === "number";
  const value = row => numeric
    ? Number(row.cells[index].dataset[core === "1" ? "one" : "two"])
    : row.cells[index].dataset.name;
  const body = table.tBodies[0];
  const rows = [...body.rows].sort((a, b) => factor * (numeric
    ? value(a) - value(b)
    : collator.compare(value(a), value(b))));
  for (const row of rows) {
    if (typeof body.moveBefore === "function") body.moveBefore(row, null);
    else body.appendChild(row);
  }
  table.dataset.leaderboard = String(index === 1 && direction === "descending");
  const label = header.querySelector("button").textContent.trim();
  table.closest(".panel").querySelector("[data-sort-hint]").textContent =
    index === 1 && direction === "descending"
      ? `Ranked by ${core} vCPU throughput`
      : `Sorted by ${label} · ${direction}`;
  if (announce) status.textContent = `${table.caption.textContent}: sorted by ${label}, ${direction}, ${core} vCPU.`;
}

for (const table of tables) {
  const activate = button => {
    const header = button.closest("th");
    const direction = header.getAttribute("aria-sort") === "ascending" ? "descending" : "ascending";
    sortTable(table, header, direction);
  };
  for (const header of table.tHead.rows[0].cells) {
    const button = document.createElement("button");
    button.type = "button";
    button.setAttribute("commandfor", table.id);
    button.setAttribute("command", "--sort");
    button.setAttribute("aria-description", "Sortable");
    button.textContent = header.textContent;
    const icon = document.createElement("span");
    icon.className = "sort-icon";
    icon.setAttribute("aria-hidden", "true");
    button.append(icon);
    header.replaceChildren(button);
    if (!("commandForElement" in HTMLButtonElement.prototype)) {
      button.addEventListener("click", () => activate(button));
    }
  }
  table.addEventListener("command", event => {
    if (event.command === "--sort") activate(event.source);
  });
}

function refreshSorting() {
  for (const table of tables) {
    const header = sortedHeader(table);
    sortTable(table, header, header.getAttribute("aria-sort"), false);
  }
  status.textContent = `Tables updated for ${activeCore()} vCPU sorting.`;
}

for (const radio of document.querySelectorAll('[name="view"]')) {
  radio.addEventListener("change", () => {
    document.body.dataset.view = radio.value;
    refreshSorting();
  });
}
sortCore.addEventListener("change", refreshSorting);
document.querySelector(".toolbar").hidden = false;
