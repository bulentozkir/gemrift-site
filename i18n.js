(() => {
  const payload = document.getElementById("locale-ui");
  const messages = payload ? JSON.parse(payload.textContent) : {};
  window.gemriftT = (key, fallback) => messages[key] ?? fallback ?? key;

  const select = document.getElementById("lang-select");
  if (!select || !payload) return; // The source templates can still be opened as English previews.
  const options = [...select.options];

  function destination(option) {
    const url = new URL(option.dataset.url, location.href);
    url.search = location.search;
    url.searchParams.delete("lang");
    url.hash = location.hash;
    return url;
  }

  const legacy = new URLSearchParams(location.search).get("lang")?.toLowerCase();
  if (legacy) {
    const base = legacy.split("-")[0];
    const fallback = { no: "nb", zh: "zh-cn" }[base] ?? base;
    const option = options.find((o) => o.value.toLowerCase() === legacy)
      ?? options.find((o) => o.value.toLowerCase() === fallback);
    if (option) {
      location.replace(destination(option));
      return;
    }
  }

  select.addEventListener("change", () => {
    const url = destination(select.selectedOptions[0]);
    // Keep the old page's picker in sync if the browser restores its form state on Back.
    select.value = document.documentElement.lang;
    location.assign(url);
  });
  document.addEventListener("DOMContentLoaded", () => {
    document.dispatchEvent(new CustomEvent("gemrift:lang", { detail: document.documentElement.lang }));
  }, { once: true });
})();
