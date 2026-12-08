import {createHash} from "node:crypto";
import {readdir, readFile, writeFile} from "node:fs/promises";
import path from "node:path";
import {setTimeout as sleep} from "node:timers/promises";

const [mode, target] = process.argv.slice(2);
const sha = process.env.GITHUB_SHA;
if (!/^[0-9a-f]{40}$/.test(sha || "")) throw Error("GITHUB_SHA must be the checked-out commit.");
const hash = bytes => createHash("sha256").update(bytes).digest("hex");
if (mode === "build") {
  const files = {};
  async function visit(folder) {
    for (const entry of await readdir(path.join(target,folder),{withFileTypes:true})) {
      const relative = path.posix.join(folder,entry.name);
      if (entry.name === "release.json") continue;
      if (entry.name.startsWith(".") || ["server","worker","drizzle"].includes(entry.name)) throw Error("Unexpected output: "+relative);
      if (entry.isDirectory()) await visit(relative);
      else if (entry.isFile()) files[relative] = hash(await readFile(path.join(target,relative)));
      else throw Error("Unexpected non-file: "+relative);
    }
  }
  await visit("");
  const cards = JSON.parse(await readFile(path.join(target,"flipcards.json"),"utf8"));
  if (!cards.length || cards.some(c => c.metadata.feedback.downvote.onSubmit !== "openGitHubIssueComposer")) throw Error("Wrong Pages profile");
  await writeFile(path.join(target,"release.json"),JSON.stringify({commit:sha,cards:cards.length,files},null,2)+"\n");
  console.log("Recorded",Object.keys(files).length,"files and",cards.length,"cards.");
} else if (mode === "verify") {
  const base = new URL(target.endsWith("/") ? target : target+"/");
  async function download(name) {
    const url = new URL(name,base);
    if (url.origin !== base.origin || !url.pathname.startsWith(base.pathname)) throw Error("Unexpected asset path");
    url.searchParams.set("rev",sha);
    const response = await fetch(url,{redirect:"error",signal:AbortSignal.timeout(20000)});
    if (!response.ok) throw Error(name+" returned HTTP "+response.status);
    return Buffer.from(await response.arrayBuffer());
  }
  let manifest;
  for (let i=0;i<12;i++) {
    try {
      manifest=JSON.parse(await download("release.json"));
      if (manifest.commit === sha) break;
    } catch (error) { console.warn(error.message); }
    if (i<11) await sleep(5000);
  }
  if (manifest?.commit !== sha) throw Error("The deployed release is not the requested commit");
  for (const key of ["index.html","pages-review.js","feedback.js","flipcards.json","workflow-library.zip"]) {
    if (!manifest.files[key]) throw Error("Missing from release: "+key);
  }
  const files=Object.entries(manifest.files);
  for (let at=0;at<files.length;at+=6) {
    await Promise.all(files.slice(at,at+6).map(async ([name,expected])=>{
      if (hash(await download(name)) !== expected) throw Error("Content mismatch: "+name);
    }));
  }
  console.log("Verified",files.length,"published files for",sha);
} else throw Error("Use build <directory> or verify <project URL>.");
