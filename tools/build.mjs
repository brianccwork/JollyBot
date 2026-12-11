import { copyFile, mkdir, readdir, readFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { assertPack } from "../lib/config.mjs";

assertPack();
const root=fileURLToPath(new URL("../",import.meta.url));
await mkdir(`${root}public/assets`,{recursive:true});
let count=0;
for (const name of await readdir(`${root}images`)) {
  if (/^\d+\.(jpg|jpeg|gif|png)$/.test(name)||["guessathon_win.gif","user_celebration.png"].includes(name)) {
    await copyFile(`${root}images/${name}`,`${root}public/assets/${name}`);count++;
  }
}
const forbidden=["data","lib","archive",".env","puzzles.json","semantic_lexicon.json"];
const published=await readdir(`${root}public`);
if (forbidden.some((name)=>published.includes(name))) throw new Error("Private source/data must not be inside public/.");
const gif=await readFile(`${root}public/assets/guessathon_win.gif`);
if (gif.subarray(0,3).toString()!=="GIF") throw new Error("Missing real victory GIF.");
console.log(`Built public site and ${count} assets. Answer pack remains server-side.`);
