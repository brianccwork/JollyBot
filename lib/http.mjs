import { config } from "./config.mjs";
import { plan } from "./application.mjs";
import { verifyDiscord } from "./security.mjs";

const json=(data,status=200)=>Response.json(data,{status,headers:{"cache-control":"no-store"}});

export async function enqueue(raw,headers,settings) {
  if (!settings.site) throw new Error("Netlify's site URL is missing.");
  const response=await fetch(`${settings.site}/.netlify/functions/discord-worker-background`,{
    method:"POST",body:raw,headers:{"content-type":"application/json",
      "x-signature-ed25519":headers.get("x-signature-ed25519"),"x-signature-timestamp":headers.get("x-signature-timestamp")},
    signal:AbortSignal.timeout(1800),
  });
  if (response.status!==202) throw new Error(`Background queue returned HTTP ${response.status}.`);
}

export function receiver({publicKey=()=>process.env.DISCORD_PUBLIC_KEY,settingsFactory=config,queue=enqueue,clock=()=>new Date()}={}) {
  return async(request)=>{
    if (request.method!=="POST") return new Response("Discord sends signed POST requests here.",{status:405,headers:{allow:"POST"}});
    const raw=await request.text();
    if (raw.length>200000) return new Response("Payload too large.",{status:413});
    const key=publicKey();
    if (!key) return new Response("Set DISCORD_PUBLIC_KEY in Netlify environment variables and redeploy.",{status:503});
    if (!verifyDiscord(raw,request.headers,key,clock().getTime())) return new Response("Invalid signature.",{status:401});
    let interaction;
    try { interaction=JSON.parse(raw); } catch { return new Response("Invalid JSON.",{status:400}); }
    if (interaction.type===1) return json({type:1});
    try {
      const settings=settingsFactory(),decision=plan(interaction,settings,clock());
      if (decision.immediate) return json(decision.immediate);
      await queue(raw,request.headers,settings);
      return json({type:5,data:{flags:decision.public?0:64}});
    } catch (error) {
      // No request body, token, guessed word or private result goes into logs.
      console.error("Interaction setup/queue failed:",error.name);
      return json({type:4,data:{flags:64,allowed_mentions:{parse:[]},content:"The workshop could not confirm processing. Type !guess to reopen your game before resubmitting. The host should check Netlify function logs, environment variables and Background Functions support."}});
    }
  };
}
