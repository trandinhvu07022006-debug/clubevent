(function () {
  "use strict";

  const menu = document.getElementById("portalLinks");
  if (!menu || !window.bootstrap?.Collapse) return;

  menu.addEventListener("click", event => {
    if (event.defaultPrevented || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    const link = event.target.closest('a[href^="#"]');
    const destination = link && document.getElementById(link.hash.slice(1));
    if (!destination || !menu.classList.contains("show")) return;

    event.preventDefault();
    menu.addEventListener("hidden.bs.collapse", () => {
      const headerHeight = menu.closest("header").offsetHeight;
      document.documentElement.style.setProperty("--portal-anchor-offset", headerHeight + 12 + "px");
      destination.tabIndex = -1;
      destination.focus({ preventScroll: true });
      if (location.hash === link.hash) destination.scrollIntoView();
      else location.hash = link.hash;
    }, { once: true });
    bootstrap.Collapse.getOrCreateInstance(menu, { toggle: false }).hide();
  });
})();
