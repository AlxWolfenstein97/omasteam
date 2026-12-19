// Repaints Steam when the Omarchy theme changes: omasteam sync bumps omarchy/stamp,
// every Steam window swaps in the new colors.css without a restart.
(() => {
  if (window.__omarchyLive) return;
  window.__omarchyLive = true;
  const base = "https://millennium.host/v1/themes/omasteam/omarchy/";
  let last = null;
  setInterval(async () => {
    try {
      const r = await fetch(base + "stamp?t=" + Date.now(), { cache: "no-store" });
      const stamp = (await r.text()).trim();
      if (last === null || stamp === last) { last = stamp; return; }
      last = stamp;
      window.dispatchEvent(new CustomEvent("omarchy-stamp", {detail: stamp}));
      for (const old of document.querySelectorAll('link[href*="/omarchy/colors.css"]')) {
        const link = old.cloneNode();
        link.href = base + "colors.css?v=" + stamp;
        link.onload = () => old.remove();
        old.after(link);
      }
    } catch {}
  }, 2000);
})();
// Steam's web pages get OmaWeb's reader too.
if (/^https?:$/.test(location.protocol) && location.hostname !== "steamloopback.host") {
  const s = document.createElement("script");
  s.src = "https://millennium.host/v1/themes/omasteam/omarchy/web.js";
  (document.head || document.documentElement).appendChild(s);
}
