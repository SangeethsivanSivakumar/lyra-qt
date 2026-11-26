const systemTheme = matchMedia("(prefers-color-scheme: dark)");
const modeButton = document.querySelector(".mode");
let preference;
try { preference = localStorage.getItem("lyra-theme"); } catch {}
function applyTheme() {
  const mode = preference || (systemTheme.matches ? "dark" : "light");
  document.documentElement.dataset.theme = mode;
  modeButton.textContent = mode === "light" ? "Dark mode" : "Light mode";
  modeButton.setAttribute("aria-label", "Switch to " + modeButton.textContent.toLowerCase());
  document.querySelectorAll("picture source").forEach(source => {
    source.media = mode === "dark" ? "all" : "not all";
    const link = source.closest(".zoom");
    if (link) link.href = mode === "dark" ? source.srcset : link.querySelector("img").src;
  });
}
modeButton.hidden = false;
modeButton.addEventListener("click", () => {
  preference = document.documentElement.dataset.theme === "light" ? "dark" : "light";
  try { localStorage.setItem("lyra-theme", preference); } catch {}
  applyTheme();
});
systemTheme.addEventListener("change", applyTheme);
applyTheme();

document.querySelectorAll(".copy").forEach(button => {
  button.hidden = !navigator.clipboard;
  button.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(button.closest(".code").querySelector("code").textContent);
      button.textContent = "Copied";
    } catch {
      button.textContent = "Select and copy the code";
    }
    setTimeout(() => { button.textContent = "Copy"; }, 1800);
  });
});

const sidebar = document.querySelector("aside details");
if (sidebar) {
  const small = matchMedia("(max-width: 640px)");
  const setSidebar = () => { sidebar.open = !small.matches; };
  setSidebar();
  small.addEventListener("change", setSidebar);
}

const tools = document.querySelector(".tools");
if (tools) {
  tools.hidden = false;
  const input = tools.querySelector("input");
  const buttons = Array.from(tools.querySelectorAll("[data-filter]"));
  const cards = Array.from(document.querySelectorAll(".card"));
  const status = document.querySelector(".results");
  const params = new URLSearchParams(location.search);
  let group = buttons.some(b => b.dataset.filter === params.get("collection"))
    ? params.get("collection") : "All";
  input.value = params.get("q") || "";
  function filter() {
    const words = input.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
    let total = 0;
    cards.forEach(card => {
      const match = (group === "All" || group === card.dataset.group)
        && words.every(word => card.dataset.search.includes(word));
      card.hidden = !match;
      if (match) total++;
    });
    buttons.forEach(b => b.setAttribute("aria-pressed", String(b.dataset.filter === group)));
    status.textContent = words.length ? (total ? total + (total === 1 ? " result" : " results") : "No matches. Try another search or collection.") : "";
    const url = new URL(location.href);
    if (group === "All") url.searchParams.delete("collection");
    else url.searchParams.set("collection", group);
    if (input.value) url.searchParams.set("q", input.value);
    else url.searchParams.delete("q");
    history.replaceState(null, "", url);
  }
  input.addEventListener("input", filter);
  buttons.forEach(b => b.addEventListener("click", () => {
    group = b.dataset.filter;
    filter();
  }));
  document.addEventListener("keydown", event => {
    if (event.key === "/" && !event.metaKey && !event.ctrlKey && !event.altKey && document.activeElement !== input) {
      event.preventDefault();
      input.focus();
    }
  });
  filter();
}
