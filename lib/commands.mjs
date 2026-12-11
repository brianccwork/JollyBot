const option=(type,name,description,extra={})=>({type,name,description,...extra});
export const commands=[{type:1,name:"jollyadmin",description:"Host controls. Requires Manage Server.",default_member_permissions:"32",options:[
  option(1,"panel","Post an optional invitation to use !play. Never scheduled."),
  option(1,"countdown","Post today's Christmas countdown once."),
  option(1,"status","Check channels, storage, local time and game state."),
  option(1,"pause","Pause new games and guesses without resetting progress."),
  option(1,"resume","Resume play without resetting progress."),
  option(1,"preview","HOST SPOILERS: privately test a word profile without changing scores.",{options:[
    option(4,"day","Word profile number 1–100, independent of the calendar.",{required:true,min_value:1,max_value:100}),
    option(3,"word","Optional sample word or short phrase.",{max_length:64})]}),
  option(1,"export","Export the board after December 25."),
]}];
export const retiredCommands=["play","guess","hint","jollyscore","leaderboard","share","lastgame","yesterday","jollyhelp","jolly","jollyart"];
