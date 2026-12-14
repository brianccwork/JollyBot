import { GameError } from "./config.mjs";
import { panelEmbed, progressEmbed, receiptEmbeds, shareCard, boardEmbed, lastGameEmbed, buttons } from "./views.mjs";

// Both chat commands and Discord components use the same saved games.
export async function playAction({action,guild,user,name,requestId,text,expectedRound},game,settings){
  if(action==="play"){
    if(expectedRound&&(await game.repo.player(guild,user)).active?.id!==expectedRound)throw new GameError("expired","That panel belongs to an earlier game. Type !guess to reopen your current round.");
    const round=await game.start({guild,user,name,requestId});
    return {embeds:[panelEmbed(round)],components:buttons(round)};
  }
  if(action==="resume"){
    const round=await game.resume({guild,user,name});
    return {embeds:[panelEmbed(round)],components:buttons(round)};
  }
  if(action==="hint"){
    const round=await game.hint({guild,user,name,requestId,expectedRound});
    return {embeds:[panelEmbed(round)],components:buttons(round)};
  }
  if(action==="guess"){
    const receipt=await game.submit({guild,user,name,text,requestId,expectedRound});
    const player=await game.repo.player(guild,user);
    return {embeds:receiptEmbeds(receipt,settings),components:buttons(ownedRound(player))};
  }
  if(action==="jollyscore"){
    const player=await game.repo.player(guild,user);
    return {embeds:[progressEmbed(player)],components:buttons(ownedRound(player))};
  }
  if(action==="lastgame")return {embeds:[lastGameEmbed(await game.repo.player(guild,user))]};
  if(action==="share")return {content:shareCard(await game.repo.player(guild,user))};
  if(action==="leaderboard")return {embeds:[boardEmbed(await game.board(guild))]};
  throw new GameError("command","Type !play to start a game, or !guess to reopen your current one.");
}
function ownedRound(player){
  return player.active?{...player.active,ownerId:player.user,ownerName:player.name}:null;
}
