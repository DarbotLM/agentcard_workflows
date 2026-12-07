// Keep the existing gallery generator and serve its exact output from the Worker.
import {readdir, readFile, mkdir, writeFile} from "node:fs/promises";
import {gzipSync} from "node:zlib";
import path from "node:path";

const assets = {};
const contentTypes = {".html":"text/html; charset=utf-8", ".json":"application/json", ".js":"text/javascript",
  ".css":"text/css", ".txt":"text/plain; charset=utf-8", ".png":"image/png", ".zip":"application/zip"};
async function pack(folder) {
  for (const file of await readdir(path.join("dist", folder), {withFileTypes:true})) {
    if (file.name.startsWith(".") || (!folder && file.name === "server")) continue;
    const name = path.posix.join(folder, file.name);
    if (file.isDirectory()) { await pack(name); continue; }
    const type = contentTypes[path.extname(name)];
    if (!type) throw Error("Unknown content type for " + name);
    const bytes = await readFile(path.join("dist", name));
    const compress = !["image/png", "application/zip"].includes(type);
    assets["/" + name] = [type, compress, (compress ? gzipSync(bytes) : bytes).toString("base64")];
  }
}
await pack("");
const cards = JSON.parse(await readFile("dist/flipcards.json", "utf8"));
const titles = Object.fromEntries(cards.map(card => [card.id, card.title]));
const api = await readFile("worker/feedback.mjs", "utf8");
const router = await readFile("worker/router.mjs", "utf8");
await mkdir("dist/server", {recursive:true});
await writeFile("dist/server/index.js", [api, "const titles = " + JSON.stringify(titles) + ";",
  "const assets = " + JSON.stringify(assets) + ";", router].join("\n"));
