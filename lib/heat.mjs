import { GameError, pack } from "./config.mjs";

export function normalize(value) {
  return value.toLowerCase().normalize("NFKD").replace(/\p{M}/gu, "")
    .replace(/[’']/g, "").replace(/[–—-]/g," ").replace(/\bst\.(?=\s|$)/g,"st")
    .replace(/\s+/g," ").replace(/^[.!? ]+|[.!? ]+$/g, "").replace(/^(a|an|the)\s+/, "");
}
export const compact = (value) => normalize(value).replaceAll(" ", "");
export function validateGuess(value) {
  if (typeof value !== "string" || value.length > 64 || value.replaceAll("-"," ").trim().split(/\s+/).length > 4) throw new GameError("invalid", "Use one word or a short phrase, up to four words and 64 characters. No guess was used.");
  const word = normalize(value);
  if (word.length < 2 || !/^[a-z]+(?: [a-z]+){0,3}$/.test(word)) throw new GameError("invalid", "Enter one English word or short phrase. No lists, links, numbers or mentions. No guess was used.");
  return word;
}
function variants(word) {
  const result = new Set([word]);
  if (word.endsWith("ies") && word.length > 4) result.add(word.slice(0,-3)+"y");
  if (word.endsWith("es") && word.length > 4) result.add(word.slice(0,-2));
  if (word.endsWith("s") && !word.endsWith("ss") && word.length > 3) result.add(word.slice(0,-1));
  return [...result];
}
const groupsByWord = new Map();
for (const [group, {words}] of Object.entries(pack.lexicon)) for (const raw of words) {
  const word = normalize(raw);
  if (!groupsByWord.has(word)) groupsByWord.set(word,new Set());
  groupsByWord.get(word).add(group);
}
function concepts(word) { return new Set(variants(word).flatMap((v)=>[...(groupsByWord.get(v)||[])])); }
function ontology(p, word) {
  const found = concepts(word);
  let best = 0;
  for (const [target,weight] of Object.entries(p.groups)) {
    if (found.has(target)) best = Math.max(best,weight);
    for (const neighbor of pack.lexicon[target].related) if (found.has(neighbor)) best = Math.max(best,Math.round(weight*.56));
  }
  if (!found.size && word.includes(" ")) for (const token of word.split(" ")) best = Math.max(best,Math.round(ontology(p,token)*.55));
  return best;
}
// Normalized edit distance supplies a conservative typo fallback, never a win.
export function similarity(a,b) {
  let row = Array.from({length:b.length+1},(_,i)=>i);
  for (let i=1;i<=a.length;i++) {
    const next=[i];
    for (let j=1;j<=b.length;j++) next[j]=Math.min(row[j]+1,next[j-1]+1,row[j-1]+(a[i-1]===b[j-1]?0:1));
    row=next;
  }
  return 1-row[b.length]/Math.max(a.length,b.length,1);
}
export function evaluate(day, text) {
  const p=pack.puzzles[day-1];
  if (!p) throw new GameError("day","Invalid word profile.");
  const word=validateGuess(text), key=compact(word);
  if ([p.answer,...p.aliases].some((alias)=>compact(alias)===key)) return {heat:100,solved:true,normalized:key,feedback:pack.feedback["100"],method:"accepted answer"};
  let heat,method;
  if (Object.hasOwn(p.neighbors,word)) { heat=p.neighbors[word]; method="curated association"; }
  else {
    const explicit=variants(word).filter((v)=>Object.hasOwn(p.neighbors,v)).map((v)=>p.neighbors[v]);
    if (explicit.length) { heat=Math.max(...explicit); method="curated association"; }
    else {
      const semantic=ontology(p,word);
      let typo=0;
      if (key.length>=4) for (const candidate of [p.answer,...p.aliases]) {
        const ratio=similarity(key,compact(candidate));
        if (ratio>=.75) typo=Math.max(typo,Math.min(96,Math.round(65+(ratio-.75)*124)));
      }
      heat=Math.max(1,Math.min(99,Math.max(semantic,typo)));
      method=typo>semantic?"spelling proximity":semantic?"semantic concepts":"unmapped word";
    }
  }
  return {heat,solved:false,normalized:key,feedback:pack.feedback[String(heat)],method};
}
