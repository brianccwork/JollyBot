import { DEFAULT_CHANNEL, pack } from "../../lib/config.mjs";

export default async function() {
  const required=["DISCORD_TOKEN","DISCORD_APPLICATION_ID","DISCORD_PUBLIC_KEY","GUILD_ID"];
  const missing=required.filter((name)=>!process.env[name]);
  return Response.json({service:"Jolly Bot Classic + Public Game",version:"3.3.0",configured:missing.length===0,missing,
    season:pack.event.event_id,announcement_channel:process.env.ANNOUNCEMENT_CHANNEL_ID||DEFAULT_CHANNEL,
    interaction_path:"/.netlify/functions/discord-interactions",game_mode:"on_demand",visibility:"public",word_count:pack.puzzles.length,game_commands:["!play","!guess"],scheduled_posts:"christmas_countdown_only",chat_worker:"python main.py"},
    {status:missing.length?503:200,headers:{"cache-control":"no-store"}});
}
