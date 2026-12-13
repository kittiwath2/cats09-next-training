// Data Explorer page helpers. Progressive enhancement only: every table link, the switcher
// and the filter form work as plain GET links/forms without JavaScript.
(function () {
  const narrow = window.matchMedia("(max-width: 800px)");

  function initSearch() {
    const search = document.getElementById("explorer-table-search");
    if (!search) return;
    search.hidden = false;

    const items = [...document.querySelectorAll("[data-explorer-table]")];
    const groups = [...document.querySelectorAll(".explorer-table-group")];
    const status = document.getElementById("explorer-search-status");
    const initiallyOpen = new Map(groups.map((group) => [group, group.open]));

    function apply() {
      const term = search.value.trim().toLocaleLowerCase();
      let visible = 0;
      for (const item of items) {
        const match = item.dataset.explorerTable.toLocaleLowerCase().includes(term);
        item.hidden = !match;
        if (match) visible += 1;
      }
      for (const group of groups) {
        const hasMatch = [...group.querySelectorAll("[data-explorer-table]")].some((item) => !item.hidden);
        group.hidden = Boolean(term) && !hasMatch;
        // While searching, open groups with matches; restore the server's choice when cleared.
        group.open = term ? hasMatch : initiallyOpen.get(group);
      }
      if (status) status.textContent = term ? (visible ? `พบ ${visible} ตาราง` : "ไม่พบตารางที่ตรงกับคำค้น") : "";
    }

    search.addEventListener("input", apply);
    search.addEventListener("keydown", (event) => {
      if (event.key === "Enter") {
        // Enter opens the first matching table, so keyboard users can switch tables quickly.
        const first = items.find((item) => !item.hidden && item.tagName === "A");
        if (first) {
          event.preventDefault();
          window.location.href = first.href;
        }
      } else if (event.key === "Escape" && search.value) {
        search.value = "";
        apply();
      }
    });
  }

  function revealActive() {
    const active = document.querySelector(".explorer-table-link.active");
    if (!active) return;
    const sidebar = document.querySelector("[data-explorer-sidebar]");
    if (narrow.matches && sidebar) {
      // On narrow screens the list sits above the details; the switcher there replaces it.
      sidebar.open = false;
      return;
    }
    // Scroll only the sidebar (not the page, which may be jumping to #table-detail).
    const list = active.closest(".explorer-sidebar");
    if (!list || list.scrollHeight <= list.clientHeight) return;
    const offset = active.getBoundingClientRect().top - list.getBoundingClientRect().top;
    list.scrollTop += offset - list.clientHeight / 2;
  }

  function init() {
    initSearch();
    revealActive();
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
