/* Theme toggle, language menu close, and a highlight for the current section in the nav. */
(function () {
  var root = document.documentElement;
  var btn = document.querySelector(".theme-toggle");
  var mq = window.matchMedia ? window.matchMedia("(prefers-color-scheme: light)") : null;

  function current() {
    return root.getAttribute("data-theme") || (mq && mq.matches ? "light" : "dark");
  }
  function sync() {
    if (!btn) return;
    var dark = current() === "dark";
    var label = btn.getAttribute(dark ? "data-light" : "data-dark");
    btn.setAttribute("aria-pressed", dark);
    btn.title = label;
    btn.setAttribute("aria-label", label);
  }
  if (btn) {
    btn.addEventListener("click", function () {
      var next = current() === "dark" ? "light" : "dark";
      root.setAttribute("data-theme", next);
      try { localStorage.setItem("theme", next); } catch (e) {}
      sync();
    });
    sync();
  }

  var d = document.querySelector("details.lang");
  if (d) {
    document.addEventListener("click", function (e) { if (d.open && !d.contains(e.target)) d.open = false; });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && d.open) { d.open = false; d.querySelector("summary").focus(); }
    });
  }

  if (!("IntersectionObserver" in window)) return;
  var links = {};
  document.querySelectorAll('.top nav a[href^="#"]').forEach(function (a) { links[a.getAttribute("href").slice(1)] = a; });
  function set(id) {
    for (var k in links) {
      var on = k === id;
      links[k].classList.toggle("is-active", on);
      if (on) links[k].setAttribute("aria-current", "true"); else links[k].removeAttribute("aria-current");
    }
  }
  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (e) { if (e.isIntersecting) set(e.target.id); });
  }, { rootMargin: "-35% 0px -55% 0px" });
  document.querySelectorAll("#content section[id]").forEach(function (s) { io.observe(s); });
})();
