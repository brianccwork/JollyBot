import test from "node:test";
import assert from "node:assert/strict";
import { generateKeyPairSync, sign } from "node:crypto";
import { receiver } from "../lib/http.mjs";
import { verifyDiscord, guard, hasHostPermission } from "../lib/security.mjs";
import { plan, processInteraction } from "../lib/application.mjs";
import { commands } from "../lib/commands.mjs";
import { pack } from "../lib/config.mjs";
import { panelEmbed, shareCard, rulesEmbed, lastGameEmbed, boardCsv, ownedId } from "../lib/views.mjs";
import { register } from "../tools/register-commands.mjs";
import { fixture, FakeDiscord } from "./helpers.mjs";

const keys=generateKeyPairSync("ed25519"),publicKey=keys.publicKey.export({format:"der",type:"spki"}).subarray(-32).toString("hex");
function signed(data,now=new Date("2026-12-10T18:00:00Z"),rawOverride){
  const raw=rawOverride??JSON.stringify(data),timestamp=String(Math.floor(now.getTime()/1000));
  const signature=sign(null,Buffer.from(timestamp+raw),keys.privateKey).toString("hex");
  return new Request("https://jolly.example/.netlify/functions/discord-interactions",{method:"POST",body:raw,headers:{"content-type":"application/json","x-signature-ed25519":signature,"x-signature-timestamp":timestamp}});
}
function handler(f,extra={}){return receiver({publicKey:()=>publicKey,settingsFactory:()=>f.settings,clock:f.now,...extra});}
test("exact-body Ed25519 verification rejects tampering and stale timestamps",async()=>{
  const r=signed({type:1}),body=await r.text();
  assert.ok(verifyDiscord(body,r.headers,publicKey,Date.parse("2026-12-10T18:00:00Z")));
  assert.equal(verifyDiscord(body+" ",r.headers,publicKey,Date.parse("2026-12-10T18:00:00Z")),false);
  assert.equal(verifyDiscord(body,r.headers,publicKey,Date.parse("2026-12-10T18:06:00Z")),false);
});
test("the existing signed PING endpoint still verifies",async()=>{
  const f=fixture();assert.deepEqual(await (await handler(f)(signed({type:1}))).json(),{type:1});
});
test("unsigned requests, GETs and signed malformed JSON fail",async()=>{
  const f=fixture();
  assert.equal((await handler(f)(new Request("https://jolly.example",{method:"POST",body:"{}"}))).status,401);
  assert.equal((await handler(f)(new Request("https://jolly.example"))).status,405);
  assert.equal((await handler(f)(signed({},f.now(),"{"))).status,400);
});
test("old member slash commands cannot start or mutate a game",async()=>{
  const f=fixture();let queued=0;
  for(const name of ["play","guess","hint","jollyscore"]){
    const result=await (await handler(f,{queue:async()=>queued++})(signed(f.interaction({data:{name}})))).json();
    assert.equal(result.type,4);assert.equal(result.data.flags,64);assert.match(result.data.content,/!play/);
  }
  assert.equal(queued,0);assert.equal(f.blobs.entries.size,0);
});
test("a game owner's button opens the public-result modal immediately",async()=>{
  const f=fixture(),round=await f.start();let queued=0;
  const i=f.interaction({type:3,data:{custom_id:ownedId("guess",round)}});
  const result=await (await handler(f,{queue:async()=>queued++})(signed(i))).json();
  assert.equal(result.type,9);assert.equal(result.data.components[0].type,18);
  assert.match(result.data.components[0].description,/public/);assert.equal(queued,0);
});
test("other members cannot open, guess, restart or inspect the owner's controls",async()=>{
  const f=fixture(),round=await f.start();
  for(const action of ["guess","again","progress","share"]){
    const result=plan(f.interaction({type:3,member:{user:{id:"444444444444444444"}},data:{custom_id:ownedId(action,round)}}),f.settings);
    assert.equal(result.immediate.data.flags,64);assert.match(result.immediate.data.content,/another member/);assert.equal(result.job,undefined);
  }
  const result=plan(f.interaction({type:5,member:{user:{id:"444444444444444444"}},data:{custom_id:ownedId("guess",round)}}),f.settings);
  assert.equal(result.job,undefined);
  assert.equal((await f.repo.player(f.guild,f.user)).active.guesses.length,0);
});
test("submitted modal guesses defer publicly from the first acknowledgement",async()=>{
  const f=fixture(),round=await f.start();let queued=0;
  const i=f.interaction({type:5,data:{custom_id:ownedId("guess",round),components:[]}});
  const result=await (await handler(f,{queue:async()=>queued++})(signed(i))).json();
  assert.deepEqual(result,{type:5,data:{flags:0}});assert.equal(queued,1);
});
test("old hint and ownerless controls are retired without using guesses",()=>{
  const f=fixture();
  for(const id of ["jolly:play:v3","jolly:guess:v2","jolly:hints:v2","jolly:guess:r:00000000-0000-0000-0000-000000000000"]){
    const result=plan(f.interaction({type:3,data:{custom_id:id}}),f.settings);
    assert.equal(result.job,undefined);assert.match(result.immediate.data.content,/!guess/);
  }
});
test("DM, wrong-server and optional channel restrictions apply",()=>{
  const f=fixture();
  assert.match(guard(f.interaction({guild_id:undefined}),f.settings),/configured/);
  assert.match(guard(f.interaction({guild_id:"999999999999999999"}),f.settings),/configured/);
  const elsewhere=f.interaction({channel_id:"777777777777777777"});
  assert.equal(guard(elsewhere,f.settings),null);assert.match(guard(elsewhere,{...f.settings,restrict:true}),/1395104693847326941/);
});
test("host controls stay private and require Manage Server",async()=>{
  const f=fixture();
  assert.equal(hasHostPermission(f.interaction()),false);
  assert.ok(hasHostPermission(f.interaction({member:{permissions:"32"}})));
  const denied=plan(f.interaction({data:{name:"jollyadmin",options:[{name:"preview",options:[{name:"day",value:1}]}]}}),f.settings);
  assert.doesNotMatch(denied.immediate.data.content,/mistletoe/);
  const i=f.interaction({member:{user:{id:f.user},permissions:"32"},data:{name:"jollyadmin",options:[{name:"preview",options:[{name:"day",value:1},{name:"word",value:"holly"}]}]}});
  const result=plan(i,f.settings).immediate;
  assert.equal(result.data.flags,64);assert.match(result.data.content,/mistletoe/);assert.match(result.data.content,/94%/);
  assert.equal(f.blobs.entries.size,0);
});
test("a correct public modal guess includes the requested GIF and victory card",async()=>{
  const f=fixture(),discord=new FakeDiscord(f.settings),round=await f.start();
  const modal=plan(f.interaction({type:3,data:{custom_id:ownedId("guess",round)}}),f.settings).immediate.data;
  modal.components[0].component.value="mistletoe";
  await processInteraction(f.interaction({type:5,data:modal}),f.settings,f.game,discord);
  const embeds=discord.replies[0].data.embeds;
  assert.match(embeds[0].image.url,/guessathon_win.gif$/);assert.match(embeds[1].image.url,/Tsq5.gif$/);
  assert.match(embeds[0].description,/Player/);assert.equal((await f.repo.player(f.guild,f.user)).active.closed,true);
});
test("help has nested !guess instructions, public play and no clues or slash gameplay",()=>{
  const text=JSON.stringify(rulesEmbed());assert.match(text,/!play/);assert.match(text,/100 Christmas words/);
  assert.match(rulesEmbed().fields[0].value,/\n  - .*!guess/);
  assert.doesNotMatch(text,/hint|\/play|\/guess|private|per day/i);
});
test("unfinished panels hide each of the 100 target answers",async()=>{
  const f=fixture();for(let i=0;i<100;i++){const r=await f.start();assert.doesNotMatch(JSON.stringify(panelEmbed(r)).toLowerCase(),new RegExp("\\b"+pack.puzzles[r.puzzleId-1].answer+"\\b"));}
  const r=await f.start();await f.submit(pack.puzzles[r.puzzleId-1].answer);
  assert.match(JSON.stringify(panelEmbed((await f.repo.player(f.guild,f.user)).active)),new RegExp(pack.puzzles[r.puzzleId-1].answer.toUpperCase()));
});
test("share cards have no guessed words and finished games reveal their answer",async()=>{
  const f=fixture();await f.start();await f.submit("holly");
  assert.doesNotMatch(shareCard(await f.repo.player(f.guild,f.user)),/holly|mistletoe/i);
  await f.submit("mistletoe");assert.match(JSON.stringify(lastGameEmbed(await f.repo.player(f.guild,f.user))),/MISTLETOE/);
});
test("registration retires guild member commands and only known global commands",async()=>{
  const f=fixture(),calls=[];
  const result=await register(f.settings,{discord:new FakeDiscord(f.settings),fetcher:async(url,options)=>{
    calls.push({url,...options});
    if(options.method==="GET")return Response.json([{id:"1",type:1,name:"play"},{id:"2",type:1,name:"hint"},{id:"3",type:1,name:"unrelated"}]);
    if(options.method==="DELETE")return new Response(null,{status:204});
    return Response.json(commands);
  }});
  assert.deepEqual(result,{registered:1,removed:2});
  assert.deepEqual(JSON.parse(calls[0].body).map((c)=>c.name),["jollyadmin"]);
  assert.equal(calls.some((c)=>c.method==="DELETE"&&c.url.endsWith("/3")),false);
});
test("CSV preserves exact Discord IDs and neutralizes formulas",()=>{
  const csv=boardCsv([{rank:1,user:"1395104693847326941",name:"=FORMULA()",points:1500,solves:1,attempts:1,rounds:1}]);
  assert.match(csv,/'=FORMULA/);assert.match(csv,/1395104693847326941/);
});
