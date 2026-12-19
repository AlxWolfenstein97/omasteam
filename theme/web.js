// OmaWeb's reader in Steam's web pages (store, community, help).
(() => {
  if (!/^https?:$/.test(location.protocol) || location.hostname === "steamloopback.host") return;
  if (window.__omasteamWeb) return;
  window.__omasteamWeb = true;
  const base = "https://millennium.host/v1/themes/omasteam/omarchy/web/";
  const load = (src) => new Promise((ok, no) => {
    const s = document.createElement("script");
    s.src = src; s.onload = ok; s.onerror = no;
    (document.head || document.documentElement).appendChild(s);
  });
  (async () => {
    const read = async () => (await fetch(base + "reader.json?t=" + Date.now(), {cache: "no-store"})).json();
    const cfg = await read();
    await load(base + "darkreader.js");
    // Dark Reader reads cross-origin sheets (Valve's CDN) by fetching them,
    // which a page may not. Millennium's DevTools handle may: it loads them
    // as DevTools does, for this page.
    const C = window.MILLENNIUM_API && window.MILLENNIUM_API.ChromeDevToolsProtocol;
    if (C) {
      let session = null;
      const attach = async () => {
        const {targetInfos} = await C.send("Target.getTargets", {});
        const me = targetInfos.find((t) => t.type === "page" && t.url === location.href)
          || targetInfos.find((t) => t.type === "page" && t.url.split("#")[0] === location.href.split("#")[0]);
        const {sessionId} = await C.send("Target.attachToTarget", {targetId: me.targetId, flatten: true});
        const tree = await C.send("Page.getFrameTree", {}, sessionId);
        return {sessionId, frameId: tree.frameTree.frame.id};
      };
      window.DarkReader.setFetchMethod(async (url) => {
        if (!session) session = attach();
        const {sessionId, frameId} = await session;
        const {resource} = await C.send("Network.loadNetworkResource",
          {frameId, url, options: {disableCache: false, includeCredentials: false}}, sessionId);
        if (!resource.success || !resource.stream) throw new Error("OmaSteam could not fetch " + url);
        const parts = [];
        for (let eof = false; !eof;) {
          const c = await C.send("IO.read", {handle: resource.stream, size: 1 << 20}, sessionId);
          const bin = c.base64Encoded ? atob(c.data) : c.data;
          if (c.base64Encoded) {
            const b = new Uint8Array(bin.length);
            for (let i = 0; i < bin.length; i++) b[i] = bin.charCodeAt(i);
            parts.push(b);
          } else parts.push(bin);
          eof = c.eof;
        }
        C.send("IO.close", {handle: resource.stream}, sessionId);
        const h = resource.headers || {};
        const type = h["content-type"] || h["Content-Type"] || "";
        return new Response(new Blob(parts, {type}));
      });
    }
    const paint = (cfg) => {
    const key = Object.keys(cfg.sites).filter((u) => location.href.startsWith(u)).sort((a, b) => b.length - a.length)[0];
    const site = key ? cfg.sites[key] : cfg.sites[Object.keys(cfg.sites)[0]];
    if (!site.paint) { window.DarkReader.disable(); return; }
    window.DarkReader.enable(cfg.theme, site.fix || undefined);
    document.documentElement.dataset.omasteam = cfg.theme.darkSchemeBackgroundColor + "/" + cfg.theme.mode;
    };
    paint(cfg);
    // A theme switch: omasteam sync rewrote reader.json and moved the stamp.
    window.addEventListener("omarchy-stamp", async () => { try { paint(await read()); } catch {} });
  })().catch((e) => { document.documentElement.dataset.omasteam = "error: " + e; });
})();
