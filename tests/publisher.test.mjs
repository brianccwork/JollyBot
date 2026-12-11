import test from "node:test";
import assert from "node:assert/strict";
import { Publisher } from "../lib/publisher.mjs";
import { Discord, DiscordError } from "../lib/discord.mjs";
import { fixture, FakeDiscord } from "./helpers.mjs";

function setup(){const f=fixture(),discord=new FakeDiscord(f.settings);return {...f,discord,publisher:new Publisher(f.settings,f.game,discord)};}
test("the only scheduled content is a Christmas countdown in the requested channel",async()=>{const f=setup();f.setNow("2026-12-11T18:00:00Z");await f.publisher.publishCountdown();const posted=f.discord.sent[0];assert.equal(posted.channel,"1395104693847326941");assert.match(posted.data.embeds[0].title,/14 days until Christmas/);assert.deepEqual(posted.data.components,[]);assert.equal(posted.data.embeds[0].footer,undefined);assert.doesNotMatch(JSON.stringify(posted.data),/Jolly Bot ·|christmas-2026 ·/);assert.doesNotMatch(JSON.stringify(posted.data),/guess|puzzle|leaderboard|word|@everyone/i);});
test("repeated five-minute checks post the countdown only once per Central date",async()=>{const f=setup();await f.publisher.publishCountdown();await f.publisher.publishCountdown();assert.equal(f.discord.sent.length,1);f.setNow("2026-12-11T06:00:00Z");await f.publisher.publishCountdown();assert.equal(f.discord.sent.length,2);});
test("December 25 posts Merry Christmas, not an automatic game board",async()=>{const f=setup();await f.start();await f.submit("mistletoe");f.setNow("2026-12-25T18:00:00Z");await f.publisher.publishCountdown();assert.match(f.discord.sent[0].data.embeds[0].title,/MERRY CHRISTMAS/);assert.doesNotMatch(JSON.stringify(f.discord.sent[0].data),/BOARD|1500|1,500/);});
test("countdowns stop outside December 1-25 of the configured year",async()=>{for(const date of ["2026-11-30","2026-12-26","2027-12-10"]){const f=setup();f.setNow(date+"T18:00:00Z");await f.publisher.publishCountdown();assert.equal(f.discord.sent.length,0);}});
test("missed countdown days do not flood a backlog",async()=>{const f=setup();f.setNow("2026-12-20T18:00:00Z");await f.publisher.publishCountdown();assert.equal(f.discord.sent.length,1);assert.match(f.discord.sent[0].data.embeds[0].title,/5 days/);});
test("concurrent scheduler instances cannot double-post",async()=>{const f=setup();await Promise.all([f.publisher.publishCountdown(),new Publisher(f.settings,f.game,f.discord).publishCountdown(),f.publisher.publishCountdown()]);assert.equal(f.discord.sent.length,1);});
test("a lost countdown acknowledgement is recovered without a visible marker",async()=>{const f=setup();await f.publisher.publishCountdown();f.blobs.entries.delete(`${f.repo.prefix(f.guild)}posts/countdown-2026-12-10`);await f.publisher.publishCountdown();assert.equal(f.discord.sent.length,1);});
test("a manual game invitation is static, optional and contains no daily target",async()=>{const f=setup();await f.publisher.publishInvite();assert.match(f.discord.sent[0].data.embeds[0].description,/whenever/);assert.deepEqual(f.discord.sent[0].data.components,[]);assert.match(f.discord.sent[0].data.embeds[0].description,/!play/);assert.doesNotMatch(JSON.stringify(f.discord.sent[0].data),/mistletoe|DAY 1/);});
test("manual invitations refresh once and can restore a deleted message",async()=>{const f=setup();await f.publisher.publishInvite();await f.publisher.publishInvite();assert.equal(f.discord.sent.length,1);f.discord.messages.clear();await f.publisher.publishInvite();assert.equal(f.discord.sent.length,2);});
test("wrong-server channels and permission failures fail safely",async()=>{const f=setup(),original=f.discord.channel;f.discord.channel=async(id)=>({id,guild_id:"999999999999999999",type:0});await assert.rejects(f.publisher.publishCountdown(),/GUILD_ID/);f.discord.channel=async()=>{throw new DiscordError(403,50013);};await assert.rejects(f.publisher.publishCountdown(),{status:403});f.discord.channel=original;await f.publisher.publishCountdown();assert.equal(f.discord.sent.length,1);});
test("webhook replies disable mentions and never use bot authorization headers",async()=>{const f=fixture(),calls=[];const client=new Discord(f.settings,{fetcher:async(url,options)=>{calls.push(options);return Response.json({id:"ok"});},wait:async()=>{}});await client.editOriginal({token:"interaction-secret"},{content:"@everyone"});assert.equal(calls[0].headers.authorization,undefined);assert.deepEqual(JSON.parse(calls[0].body).allowed_mentions,{parse:[]});});
test("Discord retries respect rate limits and the deferred-response race",async()=>{const f=fixture();for(const status of [429,404]){let count=0;const client=new Discord(f.settings,{fetcher:async()=>++count===1?Response.json({retry_after:.001},{status}):Response.json({id:"ok"}),wait:async()=>{}});await client.editOriginal({token:"test"},{content:"saved"});assert.equal(count,2);}});
test("today's existing old countdown is edited to remove its footer",async()=>{
  const f=setup();await f.publisher.publishCountdown();
  const message=[...f.discord.messages.values()][0];
  message.embeds[0].footer={text:"America/Chicago\nJolly Bot · christmas-2026 · countdown-2026-12-10"};
  f.blobs.entries.delete(f.repo.prefix(f.guild)+"posts/countdown-2026-12-10");
  await f.publisher.publishCountdown();
  assert.equal(f.discord.sent.length,1);
  assert.equal(f.discord.edits.at(-1).data.embeds[0].footer,undefined);
});
