const tr = (key, fallback) => (window.gemriftT ? window.gemriftT(key, fallback) : fallback);

const themeToggle = document.querySelector(".theme-toggle");

function updateThemeLabel() {
  const dark = document.documentElement.dataset.theme !== "light";
  const label = dark ? tr("js.themeLight", "Switch to light theme") : tr("js.themeDark", "Switch to dark theme");
  themeToggle.setAttribute("aria-label", label);
  themeToggle.title = label;
  document.querySelector('meta[name="theme-color"]')?.setAttribute(
    "content",
    getComputedStyle(document.documentElement).getPropertyValue("--cp-bg").trim()
  );
}

if (themeToggle) {
  themeToggle.addEventListener("click", () => {
    document.documentElement.dataset.theme =
      document.documentElement.dataset.theme === "light" ? "dark" : "light";
    updateThemeLabel();
  });
  document.addEventListener("gemrift:lang", updateThemeLabel);
  updateThemeLabel();
}

const navToggle = document.querySelector(".nav-toggle");
const siteNav = document.getElementById("site-nav");

if (navToggle && siteNav) {
  const compact = window.matchMedia("(max-width: 72rem)");
  const setMenu = (open) => navToggle.setAttribute("aria-expanded", String(open));
  navToggle.hidden = false;
  navToggle.addEventListener("click", () => setMenu(navToggle.getAttribute("aria-expanded") === "false"));
  siteNav.addEventListener("click", (event) => {
    if (compact.matches && event.target.closest("a")) setMenu(false);
  });
  navToggle.closest("header").addEventListener("keydown", (event) => {
    if (event.key === "Escape" && compact.matches && navToggle.getAttribute("aria-expanded") === "true") {
      setMenu(false);
      navToggle.focus();
    }
  });
  compact.addEventListener("change", () => {
    if (compact.matches && siteNav.contains(document.activeElement)) navToggle.focus();
    setMenu(false);
  });
}

const dialog = document.getElementById("gameplay-dialog");

if (dialog && typeof dialog.showModal === "function") {
  const video = dialog.querySelector("video");
  const closeButton = dialog.querySelector(".close-dialog");
  const errorMessage = document.getElementById("video-error");
  let trigger;

  document.querySelectorAll("[data-watch]").forEach((button) => {
    button.setAttribute("aria-haspopup", "dialog");
    button.addEventListener("click", (event) => {
      if (event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      trigger = button;
      errorMessage.hidden = true;
      dialog.showModal();
      video.load();
    });
  });

  closeButton.addEventListener("click", () => dialog.close());
  dialog.addEventListener("click", (event) => {
    if (event.target !== dialog) return;
    const { left, right, top, bottom } = dialog.getBoundingClientRect();
    if (event.clientX < left || event.clientX > right || event.clientY < top || event.clientY > bottom) {
      dialog.close();
    }
  });
  dialog.addEventListener("close", () => {
    video.pause();
    trigger?.focus({ preventScroll: true });
  });
  const showVideoError = () => { errorMessage.hidden = false; };
  video.addEventListener("error", showVideoError);
  video.querySelector("source").addEventListener("error", showVideoError);
}
