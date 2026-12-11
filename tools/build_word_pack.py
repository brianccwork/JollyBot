"""Reproduce the 100-word host-only pack. Do not post this file in Discord."""

from pathlib import Path
import json
import unicodedata

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
BASE = ROOT / "archive" / "v3_2_before_public" / "data"

# Answer, accepted aliases, primary concept, and ordered hot-to-cold associations.
EXTRA = [
    ("snowman", "snowmen|snow man|snow men", "snow", "frosty|snow sculpture|snowball|carrot|coal|snow|top hat|winter|scarf|ice|blizzard|sleigh"),
    ("present", "presents|gift|gifts|christmas present", "gifts", "wrapped gift|gift box|package|parcel|surprise|wrapping paper|ribbon|bow|giving|birthday|box|santa"),
    ("elf", "elves|christmas elf", "santa_team", "santa helper|workshop helper|pointed ears|toy maker|north pole|workshop|santa|toy|tiny|helper|green|magic"),
    ("angel", "angels|christmas angel", "nativity_story", "heavenly messenger|guardian angel|wings|halo|heaven|gabriel|tree topper|nativity|choir|star|gold|decoration"),
    ("star", "stars|christmas star", "tree_decor", "star of bethlehem|north star|shooting star|tree topper|twinkle|pointed|sky|sparkle|light|angel|gold|moon"),
    ("bell", "bells|christmas bell", "music", "jingle bell|sleigh bell|ringing|chime|ding|clapper|jingle|sound|church|carol|music|sleigh"),
    ("candle", "candles|christmas candle", "heat", "wax|wick|candlelight|flame|lantern|glow|light|scent|fire|warmth|advent|decoration"),
    ("holly", "hollies", "holiday_plants", "holly bush|red berries|prickly leaves|evergreen shrub|berries|leaf|greenery|mistletoe|wreath|ivy|plant|decoration"),
    ("garland", "garlands|christmas garland", "decorations", "festoon|swag|greenery|evergreen branches|draped decoration|wreath|tinsel|ribbon|pine|mantel|decorations|tree"),
    ("snow globe", "snow globes|snowglobe|snowglobes", "tree_decor", "glass dome|water globe|shaking|miniature scene|glass|snow|souvenir|ornament|glitter|snowman|winter|toy"),
    ("icicle", "icicles", "ice", "hanging ice|frozen drip|ice spike|dripping|ice|frost|roof|frozen|winter|snowflake|cold|water"),
    ("fireplace", "fireplaces|fire place", "fireplace", "hearth|wood stove|fire grate|firewood|embers|chimney|mantel|log|fire|warmth|stocking|house"),
    ("ribbon", "ribbons|christmas ribbon", "decorations", "gift ribbon|satin|strip of fabric|bow|curling|wrapping paper|gift wrap|silk|decoration|present|tinsel|craft"),
    ("bow", "bows|gift bow|christmas bow", "gifts", "ribbon knot|ribbon loops|tied ribbon|knot|ribbon|wrapping paper|gift wrap|present|red|decoration|wreath|parcel"),
    ("wrapping paper", "gift wrap|gift wrapping|christmas wrapping paper", "gifts", "gift paper|patterned paper|wrapping|tissue paper|paper|tape|scissors|ribbon|bow|present|package|box"),
    ("christmas tree", "christmas trees|christmastree|christmastrees", "tree_decor", "decorated tree|fir tree|evergreen tree|pine tree|spruce|fir|pine|tree topper|ornaments|lights|tinsel|presents"),
    ("christmas lights", "christmas light|christmaslights|fairy lights|string lights", "shiny", "twinkle lights|light string|bulbs|glowing|illuminations|twinkling|electric|colorful|tree|decoration|star|tinsel"),
    ("advent calendar", "advent calendars", "traditions", "countdown calendar|calendar doors|chocolate calendar|countdown|december|calendar|little doors|surprises|chocolate|christmas eve|gift|tradition"),
    ("nativity", "nativity scene|nativity scenes|creche", "nativity_story", "birth of jesus|holy family|manger scene|stable|manger|mary|joseph|baby jesus|shepherd|bethlehem|angel|christmas"),
    ("manger", "mangers", "nativity_story", "feeding trough|trough|crib|hay|stable|baby jesus|nativity|bethlehem|straw|mary|joseph|barn"),
    ("wise men", "three wise men|magi|three kings", "nativity_story", "visitors from the east|gold frankincense myrrh|gifts for jesus|kings|bethlehem star|frankincense|myrrh|gold|nativity|camel|bethlehem|journey"),
    ("shepherd", "shepherds", "nativity_story", "sheep keeper|flock keeper|sheep|flock|crook|pasture|lamb|nativity|angel|field|staff|bethlehem"),
    ("frankincense", "olibanum", "nativity_story", "incense resin|incense|resin|aromatic|boswellia|wise men|myrrh|gold|nativity|scent|church|gift"),
    ("myrrh", "myrrhs", "nativity_story", "aromatic resin|commiphora|resin|incense|perfume|wise men|frankincense|gold|nativity|spice|gift|scent"),
    ("bethlehem", "beth lehem", "nativity_story", "birthplace of jesus|city of david|nativity town|manger|stable|jesus|mary|joseph|wise men|star|town|christmas"),
    ("north pole", "northpole", "santa_team", "santa home|arctic workshop|arctic|santa workshop|santa|elves|reindeer|snow|ice|lapland|workshop|winter"),
    ("workshop", "workshops|santa workshop|santas workshop", "santa_team", "toy factory|toy workshop|toy making|workbench|elves|tools|north pole|santa|toy|factory|wood|gifts"),
    ("toy", "toys|plaything|playthings", "toys", "toy box|playtime|doll|teddy bear|action figure|building blocks|toy train|game|child|gift|workshop|fun"),
    ("teddy bear", "teddy bears|teddybear|teddybears|teddy", "toys", "stuffed bear|plush bear|cuddly toy|stuffed animal|plush|bear|cuddle|soft|toy|gift|child|doll"),
    ("toy train", "toy trains|train set|model train", "toys", "model railway|toy railway|electric train|railroad set|tracks|locomotive|carriages|train|toy|christmas tree|gift|child"),
    ("rocking horse", "rocking horses", "toys", "wooden rocking horse|ride on horse|rockers|wooden horse|saddle|pony|horse|toy|wood|nursery|gift|child"),
    ("doll", "dolls|baby doll|toy doll", "toys", "dollhouse|rag doll|porcelain doll|barbie|miniature person|puppet|toy|dress|plaything|gift|child|teddy bear"),
    ("drum", "drums|christmas drum", "music", "snare drum|little drummer boy|drumstick|percussion|drumming|rhythm|beat|marching|instrument|music|toy soldier|carol"),
    ("trumpet", "trumpets", "music", "brass horn|bugle|brass instrument|fanfare|horn|mouthpiece|valve|orchestra|music|instrument|carol|angel"),
    ("choir", "choirs|chorus", "voices", "singing group|choral ensemble|choral|singers|harmony|singing|voices|carol|church|music|hymn|concert"),
    ("snowball", "snowballs|snow ball|snow balls", "snow", "packed snow|snow fight|snowball fight|snow sphere|snow|throwing|round|snowman|winter|ice|cold|glove"),
    ("blizzard", "blizzards", "weather", "severe snowstorm|snow storm|snowstorm|whiteout|blowing snow|heavy snowfall|strong wind|winter storm|snow|cold|ice|weather"),
    ("frost", "frosts|hoarfrost", "ice", "frozen dew|rime|ice coating|frost crystals|frosty window|freezing|ice|cold|winter|snowflake|weather|white"),
    ("snow angel", "snow angels|snowangel|snowangels", "snow", "angel in snow|snow imprint|arm and leg|snow shape|lying in snow|wings|snow|winter|playing|angel|cold|outdoors"),
    ("earmuffs", "earmuff|ear muffs|ear muff", "winter_wear", "ear warmers|warm ears|ear covers|fluffy band|winter headwear|hat|cold|fur|warm|scarf|snow|coat"),
    ("mittens", "mitten", "winter_wear", "fingerless divisions|hand warmers|winter gloves|gloves|knitted gloves|thumb|wool|hands|warm|scarf|snow|coat"),
    ("scarf", "scarves|scarfs", "winter_wear", "neck warmer|muffler|knitted scarf|neckwear|wool|wrap|warm|coat|snowman|mitten|winter|clothing"),
    ("boots", "boot|winter boots|snow boots", "winter_wear", "winter footwear|snow footwear|bootlace|waterproof shoes|footwear|shoe|leather|snow|feet|warm|winter|stocking"),
    ("pajamas", "pyjamas|pajama|pyjama|pjs", "clothing", "sleepwear|nightclothes|bedtime clothes|matching family|flannel|sleeping|cozy|christmas eve|bed|blanket|clothing|warm"),
    ("sweater", "sweaters|jumper|christmas sweater", "winter_wear", "ugly christmas sweater|knitted jumper|knitwear|pullover|wool|knitting|warm|clothing|pattern|snowflake|coat|winter"),
    ("blanket", "blankets|throw blanket", "fabric", "warm cover|fleece throw|quilt|comforter|throw|fleece|cozy|bed|warmth|sofa|winter|fabric"),
    ("hot chocolate", "hot cocoa|hotchocolate", "holiday_drinks", "warm chocolate drink|chocolate drink|cocoa|marshmallows|cocoa powder|whipped cream|warm milk|mug|chocolate|drink|eggnog|winter"),
    ("marshmallow", "marshmallows", "sweets", "fluffy candy|soft white sweet|toasted marshmallow|smores|sugar foam|hot chocolate|cocoa|sweet|white|soft|dessert|candy"),
    ("peppermint", "peppermints|pepper mint", "peppermint", "mint flavor|mint leaf|mint oil|mint|mint candy|candy cane|menthol|spearmint|red and white|sweet|fresh|candy"),
    ("chestnut", "chestnuts", "nuts", "roasted chestnuts|roasting chestnut|chestnut shell|open fire|nut|shell|roasted|fireplace|winter snack|brown|food|carol"),
    ("cranberry", "cranberries", "christmas_dinner", "cranberry sauce|cranberry juice|red berry|tart berry|berry|sauce|turkey|christmas dinner|fruit|red|food|juice"),
    ("fruitcake", "fruitcakes|fruit cake|fruit cakes", "baking", "christmas cake|candied fruit cake|dense cake|dried fruit|raisins|currants|cake|nuts|baking|dessert|spice|food"),
    ("christmas pudding", "christmas puddings|plum pudding|figgy pudding", "baking", "steamed pudding|christmas dessert|suet pudding|dried fruit|brandy sauce|raisins|pudding|dessert|fruitcake|spice|food|christmas dinner"),
    ("mince pie", "mince pies|mincepie|mincepies", "baking", "mincemeat pie|mincemeat|spiced fruit pie|small pastry|dried fruit|pastry|pie|raisins|dessert|baking|sweet|christmas"),
    ("shortbread", "shortbreads|short bread", "baking", "butter biscuit|scottish biscuit|buttery cookie|butter|biscuit|cookie|flour|sugar|baking|dessert|gingerbread|sweet"),
    ("sugar cookie", "sugar cookies|sugarcookie|sugarcookies", "baking", "iced cookie|decorated cookie|cutout cookie|frosted cookie|cookie|icing|frosting|sprinkles|sugar|baking|sweet|gingerbread"),
    ("cinnamon", "cinnamons", "spices", "cinnamon stick|cinnamon bark|sweet spice|spice bark|ground spice|gingerbread|mulled cider|spice|nutmeg|baking|warm|food"),
    ("nutmeg", "nutmegs", "spices", "grated nutmeg|warm spice|spice seed|ground spice|eggnog|pudding|cinnamon|clove|baking|spice|food|aromatic"),
    ("clove", "cloves", "spices", "clove bud|dried flower bud|aromatic spice|whole spice|spiced orange|mulled cider|cinnamon|nutmeg|spice|baking|scent|food"),
    ("mulled cider", "mulled apple cider|spiced cider|warm cider", "holiday_drinks", "hot apple cider|heated cider|spiced apple drink|apple cider|cider|apple|cinnamon|clove|warm drink|wassail|beverage|christmas"),
    ("turkey", "turkeys|roast turkey", "christmas_dinner", "roasted bird|holiday bird|turkey dinner|poultry|drumstick|stuffing|gravy|cranberry sauce|roast|christmas dinner|bird|food"),
    ("ham", "hams|christmas ham|roast ham", "christmas_dinner", "glazed ham|honey baked ham|pork roast|cured pork|gammon|pork|roast|christmas dinner|meat|clove|turkey|food"),
    ("stuffing", "dressings|bread stuffing", "christmas_dinner", "savory bread mixture|sage stuffing|turkey filling|dressing|bread cubes|sage|turkey|herbs|gravy|christmas dinner|side dish|food"),
    ("gravy", "gravies", "christmas_dinner", "roast drippings|meat sauce|brown sauce|pan sauce|sauce|roast|turkey|potato|stuffing|christmas dinner|dinner|food"),
    ("brussels sprouts", "brussel sprouts|brussels sprout|brussel sprout", "christmas_dinner", "miniature cabbages|small cabbages|roasted sprouts|sprouts|green vegetable|cabbage|vegetable|christmas dinner|side dish|green|roast|food"),
    ("cookie cutter", "cookie cutters|biscuit cutter", "baking_tools", "shaped baking cutter|biscuit mold|cookie mold|cutout shape|baking shape|gingerbread man|dough|cookie|metal|baking|star|kitchen"),
    ("baking tray", "baking trays|baking sheet|cookie sheet", "baking_tools", "oven tray|sheet pan|metal baking pan|baking pan|tray|oven|cookies|baking|metal|kitchen|gingerbread|food"),
    ("rolling pin", "rolling pins|rollingpin", "baking_tools", "dough roller|pastry roller|wooden roller|rolling dough|pastry tool|dough|wood|baking|cookie|flour|kitchen|gingerbread"),
    ("wish list", "wishlist|wish lists|wishlists|christmas list", "santa_post", "list for santa|gift wishes|wanted presents|gift list|wishes|santa letter|presents|paper|santa|toy|writing|gift"),
    ("letter", "letters|letter to santa|santa letter", "santa_post", "written message|dear santa|handwritten note|note|envelope|wish list|writing|mail|paper|stamp|santa|gift"),
    ("stamp", "stamps|postage stamp", "santa_post", "postage|mail stamp|sticky postage|postal label|postmark|envelope|letter|mail|post office|paper|delivery|santa"),
    ("mailbox", "mailboxes|mail box|letterbox", "santa_post", "post box|letter box|mail container|postal box|mail slot|mail|letter|post office|delivery|stamp|santa|house"),
    ("sack", "sacks|santa sack|santas sack", "gifts", "gift sack|toy sack|large bag|cloth bag|bag|presents|santa|toys|carrying|fabric|stocking|delivery"),
    ("coal", "coals|lump of coal", "fireplace", "black coal|coal lump|black fuel|naughty stocking|charcoal|fuel|black|fire|stocking|naughty list|santa|winter"),
    ("naughty list", "naughty lists|naughtylist", "santa_team", "bad list|santa naughty list|misbehaving|naughty|bad behavior|coal|santa|nice list|checking twice|list|children|christmas"),
    ("nice list", "nice lists|nicelist", "santa_team", "good list|santa nice list|good behavior|well behaved|nice|kindness|santa|presents|naughty list|checking twice|children|christmas"),
    ("snowshoe", "snowshoes|snow shoe|snow shoes", "winter_transport", "walking on snow|snow footwear|snow walking|snow trekking|winter hiking|snow|shoe|winter|outdoors|ski|cold|footwear"),
    ("ice skate", "ice skates|iceskate|iceskates", "winter_transport", "skating boot|figure skate|skate blade|ice skating|skating|ice rink|frozen lake|blade|winter|ice|boot|sport"),
    ("toboggan", "toboggans|sled|sleds", "winter_transport", "wooden sled|downhill sled|snow sled|sledding|sliding|snow hill|runners|sledge|sleigh|snow|winter|ride"),
    ("pinecone", "pinecones|pine cone|pine cones", "holiday_plants", "conifer cone|pine seed cone|fir cone|woody cone|cone|pine|fir|scales|forest|wreath|decoration|tree"),
    ("poinsettia", "poinsettias", "holiday_plants", "christmas flower|red christmas plant|red bracts|festive plant|red leaves|flower|plant|holly|greenery|decoration|red|christmas"),
    ("jingle bells", "jinglebells", "holiday_music", "jingle all the way|one horse open sleigh|sleighing song|dashing through snow|christmas song|sleigh bells|carol|bells|sleigh|music|singing|winter"),
    ("silent night", "silentnight", "holiday_music", "holy night|stille nacht|peaceful christmas carol|all is calm|christmas hymn|christmas song|carol|nativity|choir|music|singing|peace"),
    ("yule log", "yule logs|yulelog|buche de noel", "fireplace", "christmas log|burning log|chocolate log|log cake|firewood|hearth|log|fireplace|chocolate|christmas tradition|warmth|dessert"),
    ("christmas cracker", "christmas crackers|party cracker", "traditions", "pull cracker|table cracker|cracker snap|paper crown|party snap|christmas joke|small prize|cracker|christmas dinner|paper|celebration|gift"),
]

NEW_GROUPS = {
    "nativity_story": {"related":["traditions","people","gifts"],"words":"nativity|manger|wise men|shepherd|frankincense|myrrh|bethlehem|angel|mary|joseph|jesus|baby jesus|stable|gold|camel|magi|kings|holy family|straw|hay|incense|heaven|halo|gabriel".split("|")},
    "winter_wear": {"related":["clothing","fabric","snow"],"words":"earmuffs|ear warmers|mittens|mitten|scarf|scarves|boots|sweater|jumper|coat|gloves|winter gloves|wool|knitted|hat|beanie|neck warmer|warm clothing|winter footwear|snow boots".split("|")},
    "christmas_dinner": {"related":["food","baking","nuts"],"words":"turkey|ham|stuffing|gravy|brussels sprouts|cranberry|cranberries|cranberry sauce|christmas dinner|roast|roasted|pork|poultry|drumstick|potato|dinner|feast|side dish|cabbage|sprouts|gammon|sage|roast drippings".split("|")},
    "baking_tools": {"related":["baking","crafts","food"],"words":"cookie cutter|baking tray|rolling pin|baking sheet|cookie sheet|sheet pan|oven tray|dough roller|pastry roller|biscuit cutter|whisk|mixing bowl|spatula|baking pan|cookie mold|kitchen|oven|flour|dough".split("|")},
    "santa_post": {"related":["gifts","santa_team","crafts"],"words":"wish list|letter|stamp|mailbox|letterbox|post box|postage|mail|envelope|post office|dear santa|santa letter|writing|paper|note|handwritten|list|wishes|gift list|postal|delivery|postmark".split("|")},
}


def key(text):
    return "".join(c for c in unicodedata.normalize("NFKD", text.lower()) if c.isalpha())


def main():
    original=json.loads((BASE/"puzzles.json").read_text())
    puzzles=[{k:v for k,v in p.items() if k!="hints"} for p in original]
    lexicon=json.loads((BASE/"semantic_lexicon.json").read_text())
    lexicon.update(NEW_GROUPS)
    for answer,aliases,group,near in EXTRA:
        number=len(puzzles)+1
        accepted=[answer,*aliases.split("|")]
        accepted_keys={key(a) for a in accepted}
        words=[w for w in near.split("|") if key(w) not in accepted_keys]
        puzzles.append({"day":number,"title":f"Christmas Word {number:03d}","answer":answer,
                        "aliases":aliases.split("|"),"groups":{group:84,"traditions":24},
                        "neighbors":{word:max(35,98-3*i) for i,word in enumerate(words)}})
    assert len(puzzles)==100,len(puzzles)
    owners={}
    for p in puzzles:
        for word in [p["answer"],*p["aliases"]]:
            k=key(word)
            assert k not in owners or owners[k]==p["day"],(word,owners.get(k),p["day"])
            owners[k]=p["day"]
    for name,data in [("puzzles.json",puzzles),("semantic_lexicon.json",lexicon)]:
        (DATA/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")
    print(f"Built {len(puzzles)} Christmas words and {sum(len(p['neighbors']) for p in puzzles)} curated associations. No clues are included.")


if __name__=="__main__":
    main()
