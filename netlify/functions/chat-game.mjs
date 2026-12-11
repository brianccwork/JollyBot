import { prefixReceiver } from "../../lib/prefix.mjs";
import { productionRepository } from "../../lib/blobs.mjs";
import { Game } from "../../lib/repository.mjs";
import { Discord } from "../../lib/discord.mjs";

export default prefixReceiver({services:(settings)=>({
  game:new Game(productionRepository(settings),{cooldown:settings.cooldown}),
  discord:new Discord(settings),
})});
