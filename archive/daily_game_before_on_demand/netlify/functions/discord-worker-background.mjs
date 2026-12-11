import { config as loadConfig } from "../../lib/config.mjs";
import { productionRepository } from "../../lib/blobs.mjs";
import { Game } from "../../lib/repository.mjs";
import { verifyDiscord } from "../../lib/security.mjs";
import { Discord } from "../../lib/discord.mjs";
import { processInteraction } from "../../lib/application.mjs";

export default async function(request) {
  if (request.method!=="POST") return new Response(null,{status:405});
  const raw=await request.text();
  if (raw.length>200000||!verifyDiscord(raw,request.headers,process.env.DISCORD_PUBLIC_KEY)) return new Response(null,{status:401});
  const settings=loadConfig(),repo=productionRepository(settings),game=new Game(repo,{cooldown:settings.cooldown}),discord=new Discord(settings);
  const interaction=JSON.parse(raw);
  try {
    await processInteraction(interaction,settings,game,discord,{signedAt:new Date(Number(request.headers.get("x-signature-timestamp"))*1000)});
  } catch (error) {
    console.error("Background interaction failed:",error.name,error.status||"");
    // Throwing activates Netlify's retry. Recorded interaction IDs prevent double scoring.
    throw new Error("Background processing failed; check channel access and service status.");
  }
  return new Response(null,{status:204});
}

export const config = { background: true };
