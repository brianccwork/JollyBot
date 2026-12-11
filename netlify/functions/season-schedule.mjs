import { config } from "../../lib/config.mjs";
import { productionRepository } from "../../lib/blobs.mjs";
import { Game } from "../../lib/repository.mjs";
import { Discord } from "../../lib/discord.mjs";
import { Publisher } from "../../lib/publisher.mjs";

export default async function() {
  const settings=config();
  if (!settings.schedule) return new Response(null,{status:204});
  try {
    const game=new Game(productionRepository(settings),{cooldown:settings.cooldown});
    await new Publisher(settings,game,new Discord(settings)).publishCountdown();
  } catch (error) {
    console.error("Christmas countdown failed:",error.name,error.status||"");
    throw new Error("Countdown post failed; the next scheduled run will retry.");
  }
  return new Response(null,{status:204});
}
