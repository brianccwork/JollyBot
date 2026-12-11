import test from "node:test";
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { prefixReceiver, PrefixGame } from "../lib/prefix.mjs";
import { verifyChat } from "../lib/security.mjs";
import { fixture, FakeDiscord } from "./helpers.mjs";

function setup(){
  const f=fixture(),discord=new FakeDiscord(f.settings);
  return {...f,discord,prefix:new PrefixGame(f.settings,f.game,discord)};
}
function payload(f,extra={}){
  return {action:"play",guildId:f.guild,channelId:f.settings.gameChannel,userId:f.user,userName:"Player",messageId:"888888888888888888",...extra};
}
function signed(f,p,extra={}){
  const raw=JSON.stringify(p),timestamp=String(Math.floor(f.now().getTime()/1000));
  const signature=createHmac("sha256",f.settings.token).update(timestamp+"."+raw).digest("hex");
  return new Request("https://jolly.example/.netlify/functions/chat-game",{method:"POST",body:raw,headers:{
    "content-type":"application/json","x-jolly-chat-timestamp":timestamp,"x-jolly-chat-signature":signature,...extra}});
}
function handler(f){return prefixReceiver({settingsFactory:()=>f.settings,clock:f.now,services:()=>({game:f.game,discord:f.discord})});}
test("signed prefix messages start public games in the original channel",async()=>{
  const f=setup(),response=await handler(f)(signed(f,payload(f)));
  assert.equal(response.status,200);assert.equal((await response.json()).ok,true);
  assert.equal(f.discord.sent.length,1);
  const post=f.discord.sent[0];
  assert.equal(post.channel,f.settings.gameChannel);assert.notEqual(post.data.flags,64);
  assert.equal(post.data.message_reference.message_id,"888888888888888888");
  assert.match(post.data.embeds[0].description,/Player/);
  assert.equal((await f.repo.player(f.guild,f.user)).roundsStarted,1);
});
test("tampering, stale signatures, unsigned requests and invalid snowflakes never write",async()=>{
  const f=setup(),good=signed(f,payload(f)),raw=await good.text();
  assert.equal(verifyChat(raw+" ",good.headers,f.settings.token,f.now().getTime()),false);
  assert.equal(verifyChat(raw,good.headers,f.settings.token,f.now().getTime()+301000),false);
  const unsigned=new Request("https://jolly.example",{method:"POST",body:"{}"});
  assert.equal((await handler(f)(unsigned)).status,401);
  assert.equal((await handler(f)(signed(f,payload(f,{userId:333333333333333333})))).status,400);
  assert.equal((await handler(f)(signed(f,payload(f,{guildId:"999999999999999999"})))).status,403);
  assert.equal(f.blobs.entries.size,0);assert.equal(f.discord.sent.length,0);
});
test("!guess with no word resumes the same game after an attempt",async()=>{
  const f=setup();await f.prefix.run(payload(f));const first=(await f.repo.player(f.guild,f.user)).active;
  await f.prefix.run(payload(f,{action:"guess",messageId:"888888888888888889",word:"holly"}));
  await f.prefix.run(payload(f,{action:"resume",messageId:"888888888888888890"}));
  const player=await f.repo.player(f.guild,f.user);
  assert.equal(player.active.id,first.id);assert.equal(player.active.guesses.length,1);assert.equal(player.roundsStarted,1);
  assert.equal(f.discord.sent[2].data.embeds[0].fields.find((x)=>x.name==="Guesses left").value,"4");
});
test("a duplicated command delivery posts and scores once",async()=>{
  const f=setup(),start=payload(f);await f.prefix.run(start);await f.prefix.run(start);
  const guess=payload(f,{action:"guess",messageId:"888888888888888889",word:"holly"});
  await f.prefix.run(guess);await f.prefix.run(guess);
  assert.equal(f.discord.sent.length,2);assert.equal((await f.repo.player(f.guild,f.user)).active.guesses.length,1);
});
test("a send accepted before a lost acknowledgement is recovered through its reply reference",async()=>{
  const f=setup(),send=f.discord.send.bind(f.discord);let lose=true;
  f.discord.send=async(...args)=>{const result=await send(...args);if(lose){lose=false;throw new Error("lost acknowledgement");}return result;};
  await assert.rejects(f.prefix.run(payload(f)),/lost acknowledgement/);
  await f.prefix.run(payload(f));
  assert.equal(f.discord.sent.length,1);assert.equal((await f.repo.player(f.guild,f.user)).roundsStarted,1);
});
test("plain chat trigger words are accepted as guesses without chat replies",async()=>{
  const f=setup();await f.prefix.run(payload(f));
  for(const [i,word]of ["help","jolly","rudolph"].entries())await f.prefix.run(payload(f,{action:"guess",messageId:String(888888888888888889n+BigInt(i)),word}));
  assert.equal((await f.repo.player(f.guild,f.user)).active.guesses.length,3);
  assert.equal(f.discord.sent.length,4);assert.match(f.discord.sent[1].data.embeds[0].description,/help/);
});
test("the correct guess publishes both animations and the owner's name",async()=>{
  const f=setup();await f.prefix.run(payload(f));
  await f.prefix.run(payload(f,{action:"guess",messageId:"888888888888888889",word:"mistletoe"}));
  const embeds=f.discord.sent[1].data.embeds;
  assert.match(embeds[0].title,/HOT HOT HOT/);assert.match(embeds[0].description,/Player/);
  assert.match(embeds[1].image.url,/Tsq5.gif$/);
});
test("optional channel limits reject game changes while chat remains available",async()=>{
  const f=setup();f.settings.restrict=true;
  await f.prefix.run(payload(f,{channelId:"999999999999999999"}));
  assert.match(f.discord.sent[0].data.content,/1395104693847326941/);
  assert.equal((await f.repo.player(f.guild,f.user)).active,null);
});
test("an inaccessible wrong-server channel cannot mutate or post a game",async()=>{
  const f=setup();f.discord.channel=async(id)=>({id,type:0,guild_id:"999999999999999999"});
  await assert.rejects(f.prefix.run(payload(f)),{code:"channel"});assert.equal(f.blobs.entries.size,0);
});
