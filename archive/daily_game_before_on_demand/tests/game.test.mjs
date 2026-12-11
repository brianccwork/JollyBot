import test from "node:test";
import assert from "node:assert/strict";
import { pack, currentDay, revealAt, localParts, midnight, hints, dateFor, fingerprint, config, DEFAULT_CHANNEL } from "../lib/config.mjs";
import { evaluate } from "../lib/heat.mjs";
import { Game, Repository, totals } from "../lib/repository.mjs";
import { fixture } from "./helpers.mjs";

test("all 15 answers and every accepted alias solve",()=>{
  for (const p of pack.puzzles) for (const word of [p.answer,...p.aliases]) {const r=evaluate(p.day,word);assert.equal(r.heat,100);assert.equal(r.solved,true);}
});
test("all 470 hand-tuned associations retain their explicit heat",()=>{
  let count=0;for(const p of pack.puzzles) for(const [word,heat] of Object.entries(p.neighbors)){const r=evaluate(p.day,word);assert.equal(r.heat,heat,`${p.day}:${word}`);assert.equal(r.solved,false);count++;}assert.equal(count,470);
});
test("100 feedback lines are complete and unique",()=>{assert.equal(new Set(Object.values(pack.feedback)).size,100);for(let i=1;i<=100;i++)assert.ok(pack.feedback[i]);});
test("Christmas semantics outperform unrelated spellings",()=>{
  for(const [day,near,far] of [[1,"holly","laptop"],[2,"cookie","truck"],[3,"deer","pizza"],[4,"sock","ocean"],[5,"ice crystal","guitar"],[6,"ballet","potato"],[7,"garland","cat"],[8,"greenery","robot"],[9,"sled","custard"],[10,"song","shoe"],[11,"decoration","tea"],[12,"flue","candy"],[13,"milk","tinsel"],[14,"peppermint","hearth"],[15,"reindeer","soup"]]) assert.ok(evaluate(day,near).heat>evaluate(day,far).heat);
});
test("graph handles non-curated words",()=>{assert.ok(evaluate(3,"mammal").heat>1);assert.ok(evaluate(10,"violin").heat>1);assert.ok(evaluate(14,"spearmint").heat>1);});
test("case, articles, accents, spacing and hyphens normalize",()=>{
  for(const text of [" MISTLETOE! ","the mistletoe","místletoe"])assert.equal(evaluate(1,text).solved,true);
  assert.equal(evaluate(14,"candy-cane").solved,true);assert.equal(evaluate(15,"St. Nick").solved,true);
});
test("plural neighbors and repeated scoring are deterministic",()=>{assert.equal(evaluate(2,"cookies").heat,evaluate(2,"cookie").heat);assert.deepEqual(evaluate(3,"horse"),evaluate(3,"horse"));});
test("typos can be warm without winning",()=>{const r=evaluate(1,"misteltoe");assert.ok(r.heat>60&&r.heat<100);assert.equal(r.solved,false);});
test("an answer mixed with another guess does not solve",()=>assert.equal(evaluate(1,"mistletoe santa").solved,false));
test("unknown words receive valid cold feedback",()=>assert.equal(evaluate(1,"qzxvbn").heat,1));
test("lists, URLs, mentions and malformed words are rejected",()=>{
  for(const text of ["","x","🎄","123","<@123>","@everyone","santa,reindeer","santa;reindeer","snow/elf","https://example.com","a b c d e","x".repeat(65),"=SUM(A1)"]) assert.throws(()=>evaluate(1,text),{code:"invalid"});
});
test("exactly five accepted guesses per day",async()=>{const f=fixture();for(const text of ["pizza","banana","chair","laptop","ocean"])await f.submit(text);await assert.rejects(f.submit("tiger"),{code:"limit"});assert.equal((await f.repo.player(f.guild,f.user)).days[1].guesses.length,5);});
test("invalid guesses are free",async()=>{const f=fixture();await assert.rejects(f.submit("🎅"),{code:"invalid"});assert.deepEqual((await f.repo.player(f.guild,f.user)).days,{});});
test("normalized duplicates are free",async()=>{const f=fixture();await f.submit("pine cone");await assert.rejects(f.submit("PINE-CONE!"),{code:"duplicate"});assert.equal((await f.repo.player(f.guild,f.user)).days[1].guesses.length,1);});
test("best heat only, worse guesses never remove points",async()=>{const f=fixture();assert.equal((await f.submit("pizza")).points,10);const hot=await f.submit("holly");assert.equal(hot.points,940);assert.equal(hot.delta,930);const cold=await f.submit("banana");assert.equal(cold.points,940);assert.equal(cold.delta,0);});
test("solve adds only the required difference and finishes the day",async()=>{const f=fixture();await f.submit("holly");const r=await f.submit("mistletoe");assert.equal(r.points,1500);assert.equal(r.delta,560);await assert.rejects(f.submit("kiss"),{code:"solved"});});
test("request retries never double-charge a guess",async()=>{const f=fixture();const a=await f.submit("holly",{requestId:"repeat"});const b=await f.submit("holly",{requestId:"repeat"});assert.equal(a.points,b.points);assert.equal(b.replayed,true);assert.equal((await f.repo.player(f.guild,f.user)).days[1].guesses.length,1);});
test("midnight resets to five and unused guesses do not carry over",async()=>{const f=fixture();await f.submit("pizza");f.setNow("2026-12-11T06:00:00Z");for(const text of ["pizza","banana","chair","laptop","ocean"])await f.submit(text);await assert.rejects(f.submit("tiger"),{code:"limit"});assert.equal((await f.repo.player(f.guild,f.user)).days[1].guesses.length,1);});
test("stale forms and old seasons are rejected for free",async()=>{const f=fixture();f.setNow("2026-12-11T06:00:00Z");await assert.rejects(f.submit("gingerbread",{expectedDay:1}),{code:"expired"});await assert.rejects(f.submit("gingerbread",{expectedSeason:"old-season"}),{code:"expired"});assert.deepEqual((await f.repo.player(f.guild,f.user)).days,{});});
test("guess cooldown consumes nothing",async()=>{const f=fixture();f.game.cooldown=2;await f.submit("holly");await assert.rejects(f.submit("kiss"),{code:"cooldown"});f.setNow("2026-12-10T18:00:02Z");assert.equal((await f.submit("kiss")).attempts,2);});
test("users and guilds are isolated",async()=>{const f=fixture();await f.submit("holly");assert.equal((await f.submit("holly",{user:"444444444444444444"})).attempts,1);assert.equal((await f.submit("holly",{guild:"555555555555555555"})).attempts,1);});
test("pause persists across repository instances",async()=>{const f=fixture();await f.submit("holly");await f.repo.setPaused(f.guild,true);const repo=new Repository(f.blobs,{backoff:false});assert.equal((await repo.meta(f.guild)).paused,true);await assert.rejects(f.submit("kiss"),{code:"paused"});await repo.setPaused(f.guild,false);assert.equal((await f.submit("kiss")).attempts,2);});
test("retrying an old pause does not undo a later resume",async()=>{const f=fixture();await f.repo.setPaused(f.guild,true,"pause-request");await f.repo.setPaused(f.guild,false,"resume-request");await f.repo.setPaused(f.guild,true,"pause-request");assert.equal((await f.repo.meta(f.guild)).paused,false);});
test("a cold function restart keeps saved progress",async()=>{const f=fixture();await f.submit("holly");const game=new Game(new Repository(f.blobs,{backoff:false}),{clock:f.now,cooldown:0});assert.equal((await game.submit({guild:f.guild,user:f.user,name:"Player",text:"kiss",requestId:"restart"})).attempts,2);});
test("season fingerprint blocks changed rules",async()=>{const f=fixture();await f.repo.meta(f.guild);f.blobs.entries.get(`${f.repo.prefix(f.guild)}settings`).data.fingerprint="changed";await assert.rejects(f.submit("holly"),{code:"rules_changed"});});
test("twenty concurrent requests cannot exceed five across function instances",async()=>{
  const f=fixture();const games=Array.from({length:20},()=>new Game(new Repository(f.blobs,{backoff:false}),{clock:f.now,cooldown:0}));
  const results=await Promise.allSettled(games.map((game,i)=>game.submit({guild:f.guild,user:f.user,name:"Player",text:`word${String.fromCharCode(97+i)}`,requestId:`parallel-${i}`})));
  assert.equal(results.filter((r)=>r.status==="fulfilled").length,5);assert.equal(results.filter((r)=>r.reason?.code==="limit").length,15);assert.equal((await f.repo.player(f.guild,f.user)).days[1].guesses.length,5);
});
test("concurrent duplicate words record once",async()=>{const f=fixture();const results=await Promise.allSettled(Array.from({length:12},()=>f.submit("holly")));assert.equal(results.filter((r)=>r.status==="fulfilled").length,1);assert.equal(results.filter((r)=>r.reason?.code==="duplicate").length,11);});
test("concurrent repeat interactions record once",async()=>{const f=fixture();const results=await Promise.all(Array.from({length:12},()=>f.submit("holly",{requestId:"same-request"})));assert.equal(results.filter((r)=>!r.replayed).length,1);});
test("fifteen perfect solves yield the full season maximum",async()=>{const f=fixture();for(const p of pack.puzzles){f.setNow(midnight(dateFor(p.day)));await f.submit(p.answer);}assert.deepEqual(totals(await f.repo.player(f.guild,f.user)),{points:22500,solves:15,attempts:15,days:15});});
test("opening, closing and sealed-board boundaries use Central time",async()=>{const f=fixture();f.setNow("2026-12-10T05:59:59.999Z");await assert.rejects(f.submit("mistletoe"),{code:"not_started"});f.setNow("2026-12-10T06:00:00Z");await f.submit("mistletoe");f.setNow("2026-12-25T05:59:59.999Z");assert.equal(currentDay(f.now()),15);await assert.rejects(f.game.board(f.guild),{code:"sealed"});f.setNow(revealAt());await assert.rejects(f.submit("santa"),{code:"closed"});assert.equal((await f.game.board(f.guild)).length,1);});
test("UTC host clocks and future years do not reopen the season",async()=>{assert.equal(localParts(new Date("2026-12-25T05:59:59Z")).date,"2026-12-24");const f=fixture();f.setNow("2027-12-10T18:00:00Z");await assert.rejects(f.submit("mistletoe"),{code:"closed"});});
test("shared hints unlock at 00:00, 08:00, and 16:00 Central",()=>{for(const [hour,count] of [[0,1],[7,1],[8,2],[15,2],[16,3],[23,3]])assert.equal(hints(new Date(midnight(dateFor(1)).getTime()+hour*3600000)).length,count);});
test("leaderboard paginates and shares identical ranks",async()=>{const f=fixture();for(const user of ["333333333333333333","444444444444444444"])await f.submit("mistletoe",{user});await f.submit("holly",{user:"555555555555555555"});await f.submit("mistletoe",{user:"555555555555555555"});f.setNow(revealAt());assert.deepEqual((await f.game.board(f.guild)).map((r)=>r.rank),[1,1,3]);});
test("channel IDs stay exact strings, not rounded JavaScript numbers",()=>{const f=fixture();assert.equal(f.settings.gameChannel,DEFAULT_CHANNEL);assert.equal(f.settings.gameChannel,"1395104693847326941");assert.throws(()=>config({DISCORD_TOKEN:"test",DISCORD_APPLICATION_ID:111111111111111111,GUILD_ID:"222222222222222222"}));});
test("an exhausted compare-and-swap retry fails without overwriting state",async()=>{const f=fixture();const repo=new Repository({getWithMetadata:async()=>null,setJSON:async()=>({modified:false})},{backoff:false});await assert.rejects(repo.meta(f.guild),{code:"busy"});});
test("a storage response without an ETag cannot cause an unconditional overwrite",async()=>{let writes=0;const repo=new Repository({getWithMetadata:async()=>({data:{fingerprint}}),setJSON:async()=>writes++},{backoff:false});await assert.rejects(repo.meta("222222222222222222"),/ETag/);assert.equal(writes,0);});
