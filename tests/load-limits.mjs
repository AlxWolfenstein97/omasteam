// The limits on what a Steam web page can make OmaSteam download
// (theme/web.js limitLoad), against a stand-in for Millennium's DevTools.
//   node tests/load-limits.mjs theme/web.js
import {readFileSync} from "node:fs";

const src = readFileSync(process.argv[2], "utf8");
const start = src.indexOf("function limitLoad(");
let end = src.indexOf(") {", start) + 2;
for (let depth = 0; ; end++) {
  if (src[end] === "{") depth++;
  else if (src[end] === "}" && --depth === 0) break;
}
globalThis.location = {href: "https://store.steampowered.com/"};
const limitLoad = (0, eval)("(" + src.slice(start, end + 1) + ")");
let failed = 0;
const check = (ok, name) => { console.log((ok ? "ok   " : "FAIL ") + name); if (!ok) failed++; };
const refused = (p) => p.then(() => false, () => true);
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

const open = new Set();
let n = 0, busy = 0, most = 0, reads = 0, asked = 0;
const send = async (method, args) => {
  if (method === "Network.loadNetworkResource") {
    asked++; busy++; most = Math.max(most, busy);
    const kind = new URL(args.url).pathname.slice(1);
    if (kind === "late") await wait(150);
    if (kind === "missing") { busy--; return {resource: {success: false}}; }
    const stream = kind + ":" + ++n;
    open.add(stream);
    return {resource: {success: true, stream, headers: kind === "declared" ? {"Content-Length": "99999999"} : {"content-type": "text/css"}}};
  }
  if (method === "IO.close") { if (open.delete(args.handle)) busy--; return {}; }
  reads++;
  const kind = args.handle.split(":")[0];
  if (kind === "stalled") return new Promise(() => {});
  if (kind === "slow") await wait(20);
  if (kind === "endless") return {data: btoa("x".repeat(65536)), base64Encoded: true, eof: false};
  if (kind === "binary") return {data: btoa("\u00ff\u0000a"), base64Encoded: true, eof: true};
  return {data: "a{content:'\u00e9'}", eof: true};
};
const at = "https://cdn.example/";
const get = limitLoad(async () => ({sessionId: "s", frameId: "f"}), send, {maxBytes: 1 << 20, maxMs: 100, atOnce: 3, maxWaiting: 10});

const r = await get(at + "small");
check(await r.text() === "a{content:'\u00e9'}" && r.headers.get("content-type") === "text/css", "a stylesheet comes through whole");
check([...new Uint8Array(await (await get(at + "binary")).arrayBuffer())].join() === "255,0,97", "so does a picture");
check(await refused(get(at + "missing")), "a missing file is an error");
check(await refused(get(at + "declared")), "a file that says it's too big is refused");
reads = 0;
check(await refused(get(at + "endless")) && reads <= 17, "an endless file is cut off");
check(await refused(get(at + "stalled")), "a stalled download ends");
check(await refused(get(at + "late")), "so does one that never starts in time");
await wait(120);
check(open.size === 0, "every stream is closed, the late one too");
const before = asked;
for (const url of ["http://127.0.0.1:8080/", "file:///etc/passwd", "data:text/css,a"]) await refused(get(url));
check(asked === before, "only https is loaded");
most = 0; busy = 0;
const all = await Promise.all(Array.from({length: 9}, () => get(at + "slow")));
check(all.length === 9 && most <= 3, "only so many at once, and all of them finish");
const flood = await Promise.allSettled(Array.from({length: 40}, () => get(at + "slow")));
check(flood.filter((x) => x.status === "fulfilled").length === 13, "a flood past the queue is refused");
process.exit(failed ? 1 : 0);
