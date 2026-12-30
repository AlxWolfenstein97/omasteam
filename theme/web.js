// OmaWeb's reader in Steam's web pages (store, community, help).
(() => {
  // What a page can make this download is limited, as in OmaWeb: https only,
  // 5 MiB and 15 seconds a file, 6 at once, 400 waiting. Streams get closed.
  function limitLoad(session, send, limits) {
    const {maxBytes = 5 * 1024 * 1024, maxMs = 15000, atOnce = 6, maxWaiting = 400} = limits || {};
    const waiting = [];
    let running = 0;
    const read = async (url) => {
      if (new URL(url, location.href).protocol !== "https:") throw new Error("OmaSteam only loads https: " + url);
      const {sessionId, frameId} = await session();
      let over = false, handle = null, timer;
      const close = () => {
        if (handle) Promise.resolve(send("IO.close", {handle}, sessionId)).catch(() => {});
        handle = null;
      };
      const work = async () => {
        const {resource} = await send("Network.loadNetworkResource",
          {frameId, url, options: {disableCache: false, includeCredentials: false}}, sessionId);
        handle = resource.stream || null;
        if (over) { close(); return null; } // too late: only its stream is left to close
        if (!resource.success || !handle) throw new Error("OmaSteam could not fetch " + url);
        const h = resource.headers || {};
        if (+(h["content-length"] || h["Content-Length"]) > maxBytes) throw new Error("too big: " + url);
        const parts = [];
        let size = 0;
        for (let eof = false; !eof && !over;) {
          const c = await send("IO.read", {handle, size: 1 << 18}, sessionId);
          const part = c.base64Encoded ? Uint8Array.from(atob(c.data), (x) => x.charCodeAt(0)) : new TextEncoder().encode(c.data);
          size += part.length;
          if (size > maxBytes) throw new Error("too big: " + url);
          parts.push(part);
          eof = c.eof;
        }
        return new Response(new Blob(parts, {type: h["content-type"] || h["Content-Type"] || ""}));
      };
      try {
        return await Promise.race([work(), new Promise((_, no) => {
          timer = setTimeout(() => no(new Error("too slow: " + url)), maxMs);
        })]);
      } finally {
        over = true;
        clearTimeout(timer);
        close();
      }
    };
    const next = () => {
      while (running < atOnce && waiting.length) {
        const {url, resolve, reject} = waiting.shift();
        running++;
        read(url).then(resolve, reject).finally(() => { running--; next(); });
      }
    };
    return (url) => new Promise((resolve, reject) => {
      if (waiting.length >= maxWaiting) return reject(new Error("too many downloads"));
      waiting.push({url, resolve, reject});
      next();
    });
  }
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
      window.DarkReader.setFetchMethod(limitLoad(async () => {
        if (!session) session = attach().catch((e) => { session = null; throw e; });
        return session;
      }, (...a) => C.send(...a)));
    }
    const paint = (cfg) => {
    const key = Object.keys(cfg.sites).filter((u) => location.href.startsWith(u)).sort((a, b) => b.length - a.length)[0];
    const site = key && cfg.sites[key];
    if (!site || !site.paint) { window.DarkReader.disable(); return; }
    window.DarkReader.enable(cfg.theme, site.fix || undefined);
    document.documentElement.dataset.omasteam = cfg.theme.darkSchemeBackgroundColor + "/" + cfg.theme.mode;
    };
    paint(cfg);
    // A theme switch: omasteam sync rewrote reader.json and moved the stamp.
    window.addEventListener("omarchy-stamp", async () => { try { paint(await read()); } catch {} });
  })().catch((e) => { document.documentElement.dataset.omasteam = "error: " + e; });
})();
