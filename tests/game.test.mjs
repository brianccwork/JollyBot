import test from "node:test";
import assert from "node:assert/strict";
import { pack, fingerprint, revealAt, config, DEFAULT_CHANNEL } from "../lib/config.mjs";
import { evaluate } from "../lib/heat.mjs";
import { Game, Repository, totals } from "../lib/repository.mjs";
import { fixture } from "./helpers.mjs";

test("all 100 answers and aliases still solve",()=>{for(const p of pack.puzzles)for(const word of [p.answer,...p.aliases]){assert.equal(evaluate(p.day,word).heat,100);assert.equal(evaluate(p.day,word).solved,true);}});
test("all curated associations keep their specified heat",()=>{let count=0;for(const p of pack.puzzles)for(const [word,heat]of Object.entries(p.neighbors)){assert.equal(evaluate(p.day,word).heat,heat,word);assert.equal(evaluate(p.day,word).solved,false);count++;}assert.equal(count,1489);});
test("all 100 feedback lines are distinct and complete",()=>{assert.equal(new Set(Object.values(pack.feedback)).size,100);for(let i=1;i<=100;i++)assert.ok(pack.feedback[i]);});
test("semantic neighbors, plurals and typo handling remain useful",()=>{assert.ok(evaluate(3,"deer").heat>evaluate(3,"pizza").heat);assert.ok(evaluate(10,"violin").heat>1);assert.equal(evaluate(2,"cookies").heat,evaluate(2,"cookie").heat);const r=evaluate(1,"misteltoe");assert.ok(r.heat>60&&r.heat<100);assert.equal(r.solved,false);});
test("normalization preserves valid aliases",()=>{for(const word of [" MISTLETOE! ","the mistletoe","místletoe"])assert.ok(evaluate(1,word).solved);assert.ok(evaluate(14,"candy-cane").solved);assert.ok(evaluate(15,"St. Nick").solved);});
test("malformed guesses and lists are rejected",()=>{for(const value of ["","🎄","123","@everyone","santa,reindeer","snow/elf","https://example.com","a b c d e","x".repeat(65)])assert.throws(()=>evaluate(1,value),{code:"invalid"});});
test("play starts a game without any calendar restrictions",async()=>{for(const date of ["2026-07-01","2026-12-11","2026-12-25","2027-05-01"]){const f=fixture();f.setNow(date+"T18:00:00Z");assert.equal((await f.start()).guesses.length,0);assert.equal((await f.submit("mistletoe")).solved,true);}});
test("each play starts a fresh round with five fresh guesses",async()=>{const f=fixture();const a=await f.start();await f.submit("holly");const b=await f.start();assert.notEqual(a.id,b.id);assert.notEqual(a.puzzleId,b.puzzleId);assert.equal(b.guesses.length,0);assert.equal((await f.repo.player(f.guild,f.user)).roundsStarted,2);});
test("the word pool cycles without repeats until all 100 have appeared",async()=>{const f=fixture(),ids=[];for(let i=0;i<100;i++)ids.push((await f.start()).puzzleId);assert.equal(new Set(ids).size,100);assert.notEqual((await f.start()).puzzleId,ids.at(-1));});
test("a duplicate start interaction does not start twice",async()=>{const f=fixture();const a=await f.start({requestId:"same-start"}),b=await f.start({requestId:"same-start"});assert.equal(a.id,b.id);assert.equal((await f.repo.player(f.guild,f.user)).roundsStarted,1);});
test("a round accepts exactly five guesses then closes",async()=>{const f=fixture();await f.start();for(const text of ["pizza","banana","chair","laptop","ocean"])await f.submit(text);await assert.rejects(f.submit("tiger"),{code:"finished"});assert.equal((await f.repo.player(f.guild,f.user)).active.guesses.length,5);});
test("members can start and finish multiple rounds on the same day",async()=>{const f=fixture();for(let i=0;i<3;i++){const round=await f.start();const r=await f.submit(pack.puzzles[round.puzzleId-1].answer);assert.ok(r.solved);}assert.equal((await f.repo.player(f.guild,f.user)).roundsStarted,3);});
test("a guess needs an active round and invalid guesses cost nothing",async()=>{const f=fixture();await assert.rejects(f.submit("holly"),{code:"no_round"});await f.start();await assert.rejects(f.submit("@everyone"),{code:"invalid"});assert.equal((await f.repo.player(f.guild,f.user)).active.guesses.length,0);});
test("duplicates are free within each round",async()=>{const f=fixture();await f.start();await f.submit("pine cone");await assert.rejects(f.submit("PINE-CONE!"),{code:"duplicate"});assert.equal((await f.repo.player(f.guild,f.user)).active.guesses.length,1);});
test("a solve closes the round",async()=>{const f=fixture();await f.start();const r=await f.submit("mistletoe");assert.equal(r.points,1500);await assert.rejects(f.submit("holly"),{code:"finished"});});
test("best-only points keep worse guesses from reducing scores",async()=>{const f=fixture();await f.start();await f.submit("pizza");const warm=await f.submit("holly"),cold=await f.submit("banana");assert.equal(warm.points,940);assert.equal(cold.points,940);assert.equal(cold.delta,0);assert.equal(totals(await f.repo.player(f.guild,f.user)).points,940);});
test("improving a word adds only the difference",async()=>{const f=fixture();await f.start();await f.submit("holly");const r=await f.submit("mistletoe");assert.equal(r.delta,560);assert.equal(r.seasonPoints,1500);});
test("repeat rounds are fun practice without point farming",async()=>{const f=fixture();await f.start();await f.submit("mistletoe");for(let i=0;i<99;i++)await f.start();await f.start();const r=await f.submit("mistletoe");assert.ok(r.solved);assert.equal(r.delta,0);assert.equal(r.seasonPoints,1500);});
test("100 perfect words retain the 150,000 point ceiling",async()=>{const f=fixture();for(let i=0;i<105;i++){const round=await f.start();await f.submit(pack.puzzles[round.puzzleId-1].answer);}assert.equal(totals(await f.repo.player(f.guild,f.user)).points,150000);});
test("guess delivery retries are idempotent even after a new game starts",async()=>{const f=fixture();await f.start();await f.submit("holly",{requestId:"repeat"});await f.start();const r=await f.submit("holly",{requestId:"repeat"});assert.ok(r.replayed);assert.equal((await f.repo.player(f.guild,f.user)).active.guesses.length,0);});
test("forms from previous rounds never consume the new game's guesses",async()=>{const f=fixture();const old=await f.start();await f.start();await assert.rejects(f.submit("holly",{expectedRound:old.id}),{code:"expired"});assert.equal((await f.repo.player(f.guild,f.user)).active.guesses.length,0);});
test("midnight does not reset or invalidate an ongoing game",async()=>{const f=fixture();const r=await f.start();f.setNow("2026-12-11T06:00:01Z");const receipt=await f.submit("holly",{expectedRound:r.id});assert.equal(receipt.attempts,1);});
test("cooldowns persist across new games and do not cost guesses",async()=>{const f=fixture();f.game.cooldown=2;await f.start();await f.submit("holly");await f.start();await assert.rejects(f.submit("cookie"),{code:"cooldown"});f.setNow("2026-12-10T18:00:02Z");assert.equal((await f.submit("cookie")).attempts,1);});
test("pause and resume keep progress and retries cannot undo a resume",async()=>{const f=fixture();await f.start();await f.submit("holly");await f.repo.setPaused(f.guild,true,"pause");await assert.rejects(f.submit("kiss"),{code:"paused"});await assert.rejects(f.start(),{code:"paused"});await f.repo.setPaused(f.guild,false,"resume");await f.repo.setPaused(f.guild,true,"pause");assert.equal((await f.submit("kiss")).attempts,2);});
test("cold function instances reopen saved rounds",async()=>{const f=fixture();await f.start();await f.submit("holly");const game=new Game(new Repository(f.blobs,{backoff:false}),{clock:f.now,cooldown:0});assert.equal((await game.submit({guild:f.guild,user:f.user,name:"Player",text:"kiss",requestId:"cold"})).attempts,2);});
test("twenty concurrent requests from separate instances still record only five",async()=>{const f=fixture();await f.start();const requests=Array.from({length:20},(_,i)=>new Game(new Repository(f.blobs,{backoff:false}),{clock:f.now,cooldown:0}).submit({guild:f.guild,user:f.user,name:"Player",text:`word${String.fromCharCode(97+i)}`,requestId:`parallel-${i}`}));const results=await Promise.allSettled(requests);assert.equal(results.filter((r)=>r.status==="fulfilled").length,5);assert.equal(results.filter((r)=>r.reason?.code==="finished").length,15);});
test("concurrent duplicate words record once",async()=>{const f=fixture();await f.start();const results=await Promise.allSettled(Array.from({length:12},()=>f.submit("holly")));assert.equal(results.filter((r)=>r.status==="fulfilled").length,1);});
test("users and guilds remain isolated",async()=>{const f=fixture();await f.start();await f.submit("mistletoe");const other="444444444444444444";await f.start({user:other});assert.equal(totals(await f.repo.player(f.guild,other)).points,0);assert.equal((await f.repo.player("555555555555555555",f.user)).active,null);});
test("legacy daily-game points carry into the new mode without modifying old data",async()=>{const f=fixture(),legacy={user:f.user,name:"Old player",fingerprint,days:{1:{points:940,bestHeat:94,solved:false,guesses:[{},{}]},2:{points:1500,bestHeat:100,solved:true,guesses:[{}]}}};const key=`${f.repo.legacyPrefix(f.guild)}players/${f.user}`;await f.blobs.setJSON(key,legacy);assert.equal(totals(await f.repo.player(f.guild,f.user)).points,2440);await f.start();const r=await f.submit("mistletoe");assert.equal(r.delta,560);assert.equal(totals(await f.repo.player(f.guild,f.user)).points,3000);assert.deepEqual((await f.repo.read(key)).data,legacy);});
test("leaderboard includes legacy-only members and merges rather than double-counts",async()=>{const f=fixture(),other="444444444444444444";await f.blobs.setJSON(`${f.repo.legacyPrefix(f.guild)}players/${other}`,{user:other,name:"Legacy",days:{1:{points:1500,bestHeat:100,solved:true,guesses:[{}]}}});await f.start();await f.submit("mistletoe");await assert.rejects(f.game.board(f.guild),{code:"sealed"});f.setNow(revealAt());const rows=await f.game.board(f.guild);assert.equal(rows.length,2);assert.deepEqual(rows.map((r)=>r.rank),[1,1]);});
test("word pack changes and missing ETags fail safely",async()=>{const f=fixture();await f.repo.meta(f.guild);f.blobs.entries.get(`${f.repo.prefix(f.guild)}settings`).data.fingerprint="changed";await assert.rejects(f.start(),{code:"rules_changed"});let writes=0;const repo=new Repository({getWithMetadata:async()=>({data:{fingerprint}}),setJSON:async()=>writes++},{backoff:false});await assert.rejects(repo.meta(f.guild),/ETag/);assert.equal(writes,0);});
test("Discord IDs keep their exact string values",()=>{const f=fixture();assert.equal(f.settings.gameChannel,DEFAULT_CHANNEL);assert.equal(DEFAULT_CHANNEL,"1395104693847326941");assert.throws(()=>config({DISCORD_TOKEN:"test",DISCORD_APPLICATION_ID:111111111111111111,GUILD_ID:f.guild}));});

test("reopening after a restart keeps the exact word, guesses and points",async()=>{
  const f=fixture(),round=await f.start();await f.submit("holly");
  const before=await f.repo.player(f.guild,f.user);
  const cold=new Game(new Repository(f.blobs,{backoff:false}),{clock:f.now,cooldown:0});
  const resumed=await cold.resume({guild:f.guild,user:f.user,name:"Player"});
  assert.equal(resumed.id,round.id);assert.equal(resumed.puzzleId,round.puzzleId);assert.equal(resumed.guesses.length,1);
  assert.equal(totals(await f.repo.player(f.guild,f.user)).points,totals(before).points);
  assert.equal((await f.repo.player(f.guild,f.user)).roundsStarted,1);
});
test("simultaneous players receive different active words",async()=>{
  const f=fixture(),users=Array.from({length:20},(_,i)=>String(400000000000000000n+BigInt(i)));
  const rounds=await Promise.all(users.map((user)=>f.start({user})));
  assert.equal(new Set(rounds.map((r)=>r.puzzleId)).size,users.length);
  for(let i=0;i<users.length;i++)assert.equal(rounds[i].ownerId,users[i]);
});
test("100 active words stay exclusive; a completed game frees its word",async()=>{
  const f=fixture(),users=Array.from({length:101},(_,i)=>String(400000000000000000n+BigInt(i))),rounds=[];
  for(const user of users.slice(0,100))rounds.push(await f.start({user}));
  await assert.rejects(f.start({user:users[100]}),{code:"full"});
  await f.submit(pack.puzzles[rounds[0].puzzleId-1].answer,{user:users[0]});
  const freed=await f.start({user:users[100]});assert.equal(freed.puzzleId,rounds[0].puzzleId);
});
test("a delayed old completion cannot release a newer game's word",async()=>{
  const f=fixture(),old=await f.start();await f.submit("mistletoe",{requestId:"finish"});
  const next=await f.start();await f.submit("mistletoe",{requestId:"finish"});
  assert.equal((await f.repo.assignment(f.guild,f.user)).round.id,next.id);
  assert.notEqual(next.id,old.id);
});
test("resume repairs a start interrupted after reservation",async()=>{
  const f=fixture(),seed=await f.game.seed(f.guild,f.user);
  const allocation=await f.repo.reserveWord({guild:f.guild,user:f.user,name:"Player",requestId:"interrupted",seed,pick:()=>0,now:f.now()});
  const resumed=await f.game.resume({guild:f.guild,user:f.user,name:"Player"});
  assert.equal(resumed.id,allocation.round.id);assert.equal(resumed.guesses.length,0);
  assert.equal((await f.repo.player(f.guild,f.user)).roundsStarted,1);
});
test("the previous 3.2 fingerprint migrates a paused round and preserves its ledger",async()=>{
  const f=fixture(),previous=(await import("../data/compatible_fingerprints.json",{with:{type:"json"}})).default[0];
  const old=await f.start();await f.submit("holly");
  const key=f.repo.playerKey(f.guild,f.user),saved=(await f.repo.read(key)).data;
  saved.fingerprint=previous;saved.active.hintCount=2;
  await f.blobs.setJSON(key,saved);
  await f.blobs.setJSON(f.repo.prefix(f.guild)+"settings",{fingerprint:previous,paused:false});
  await f.blobs.setJSON(f.repo.prefix(f.guild)+"active-words",{sequence:0,assignments:{}});
  const resumed=await f.game.resume({guild:f.guild,user:f.user,name:"Player"});
  assert.equal(resumed.id,old.id);assert.equal(resumed.puzzleId,old.puzzleId);
  assert.equal(resumed.guesses.length,1);assert.equal(totals(await f.repo.player(f.guild,f.user)).points,940);
  await f.submit("mistletoe");assert.equal(totals(await f.repo.player(f.guild,f.user)).points,1500);
});
test("a guess can recover an interrupted start without requiring a new game",async()=>{
  const f=fixture(),seed=await f.game.seed(f.guild,f.user);
  const allocation=await f.repo.reserveWord({guild:f.guild,user:f.user,name:"Player",requestId:"pending-start",seed,pick:()=>0,now:f.now()});
  const receipt=await f.submit("holly");
  assert.equal(receipt.roundId,allocation.round.id);assert.equal(receipt.attempts,1);
  assert.equal((await f.repo.player(f.guild,f.user)).roundsStarted,1);
});
