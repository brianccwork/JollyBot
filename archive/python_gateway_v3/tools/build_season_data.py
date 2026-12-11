"""Reproduce the bundled, host-only 15-puzzle pack and semantic vocabulary.

Run only while preparing a new season, before any real guesses exist.
This file contains answers. Do not post it in Discord.
"""

from pathlib import Path
import json

DATA = Path(__file__).resolve().parent.parent / "data"


def write(name, value):
    (DATA / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def neighbors(*bands):
    return {word.strip(): score for score, words in bands for word in words.split("|") if word.strip()}


def puzzle(day, answer, aliases, groups, hints, associations):
    return dict(day=day, title=f"North Pole Case File {day:02d}", answer=answer,
                aliases=aliases.split("|") if aliases else [], groups=groups,
                hints=hints, neighbors=neighbors(*associations))


PUZZLES = [
    puzzle(1, "mistletoe", "mistletoes", {"holiday_plants": 82, "romance": 72, "plants": 46, "decorations": 48},
           ["A Christmas tradition with roots in the natural world.", "It is often suspended above a doorway.", "Stand beneath this plant and someone might ask for a kiss."],
           [(98,"kissing plant|kissing bough"),(94,"holly"),(91,"kiss|kissing"),(87,"berries|berry"),(83,"hanging plant|doorway"),(78,"ivy|evergreen|plant"),(72,"romance|love|couple"),(66,"wreath|garland|greenery"),(58,"poinsettia|bouquet|leaves|leaf"),(47,"ornament|ribbon|decoration"),(36,"tree|christmas tree|santa"),(20,"snow|winter|gift")]),
    puzzle(2, "gingerbread", "ginger bread|gingerbreads", {"baking": 85, "spices": 78, "sweets": 65, "food": 38},
           ["Something festive that is made rather than grown.", "It can become an edible little building.", "A spiced baked treat, often shaped like a person or built into a house."],
           [(98,"gingerbread man|gingerbread house|gingerbread cookie"),(94,"ginger snap|gingersnap"),(90,"ginger|molasses"),(86,"cookie|biscuit"),(82,"cinnamon|spiced cookie|bakery"),(76,"icing|frosting|baking"),(70,"sugar|dough|spice|nutmeg"),(63,"candy|cake|dessert|shortbread"),(55,"house|pastry|bread|snickerdoodle"),(45,"chocolate|peppermint|candy cane|eggnog"),(30,"kitchen|oven|christmas")]),
    puzzle(3, "reindeer", "reindeers", {"deer": 87, "animals": 62, "santa_team": 70, "transport": 34},
           ["An important member of a very seasonal team.", "This animal is often pictured with antlers and a harness.", "Dasher, Dancer and Rudolph are examples of this animal."],
           [(98,"caribou"),(96,"rudolph|dasher|dancer|prancer|vixen|comet|cupid|donner|blitzen"),(90,"deer"),(86,"antler|antlers"),(79,"sleigh|harness|hoof|hooves"),(73,"elk|moose"),(66,"santa|santa claus|north pole"),(60,"animal|mammal|herd|flying"),(51,"horse|arctic|tundra"),(40,"snow|christmas eve|elf"),(27,"gift|ornament|stocking")]),
    puzzle(4, "stocking", "stockings|christmas stocking|christmas stockings", {"clothing": 82, "gifts": 70, "fireplace": 64, "fabric": 52},
           ["It can hold a small Christmas surprise.", "A festive version is hung up rather than worn.", "A large decorative sock that Santa fills beside the fireplace."],
           [(97,"sock|socks"),(93,"stocking stuffer|stocking filler"),(88,"hosiery|christmas sock"),(83,"mantel|mantle"),(77,"fireplace|hanging|knit|knitted"),(71,"coal|candy|small gifts"),(65,"gift|present|wool|fabric"),(56,"boot|slipper|mitten"),(48,"chimney|santa|red|felt"),(35,"tree|ribbon|ornament"),(20,"snow|carol|winter")]),
    puzzle(5, "snowflake", "snowflakes|snow flake|snow flakes", {"snow": 85, "weather": 70, "ice": 75, "shapes": 53},
           ["Nature makes this winter decoration.", "It starts as a tiny crystal high in the air.", "A delicate, usually six-sided piece of falling snow."],
           [(98,"snow crystal|ice crystal"),(95,"snow"),(90,"flake|flurry"),(87,"crystal|hexagon|six sided"),(82,"frost|ice|snowfall"),(76,"blizzard|sleet|snowstorm"),(70,"frozen|winter|cold"),(61,"icicle|snowball|snowman"),(52,"paper snowflake|glitter|white"),(40,"weather|cloud|rain|hail"),(28,"ornament|sleigh|christmas")]),
    puzzle(6, "nutcracker", "nutcrackers|nut cracker|nut crackers", {"nutcrackers": 89, "ballet": 76, "toys": 58, "nuts": 60},
           ["A festive figure with a practical name.", "It often looks like a wooden soldier with a moving jaw.", "This Christmas ballet shares its name with a tool for opening nuts."],
           [(98,"nutcracker soldier|nutcracker doll"),(94,"wooden soldier"),(89,"ballet|tchaikovsky"),(85,"soldier|jaw|cracker"),(79,"walnut|nut|nuts|cracking"),(74,"sugar plum fairy|clara|mouse king"),(67,"toy soldier|doll|wooden toy"),(57,"dance|theater|wood|uniform"),(46,"ornament|decoration|toy"),(32,"drum|carol|santa"),(21,"snow|candy cane|winter")]),
    puzzle(7, "tinsel", "tinsels", {"shiny": 86, "decorations": 71, "tree_decor": 80, "fabric": 35},
           ["A decoration that loves to catch the light.", "It is usually long, thin, shiny and draped over branches.", "Metallic strands that make a Christmas tree shimmer."],
           [(97,"icicle tinsel|lametta"),(93,"metallic garland"),(88,"garland|foil"),(84,"silver|shimmer|sparkle|shiny"),(79,"glitter|metallic|strands"),(73,"christmas tree|tree decoration"),(67,"ribbon|streamer|gold"),(58,"ornament|bauble|lights|decoration"),(48,"icicle|festoon|wreath"),(36,"tree|pine|star"),(20,"snow|sleigh|stocking")]),
    puzzle(8, "wreath", "wreaths|christmas wreath", {"holiday_plants": 77, "door_decor": 90, "decorations": 72, "shapes": 42},
           ["A welcoming Christmas decoration.", "It often brings evergreen branches to the front door.", "A circular arrangement of greenery, sometimes finished with a bow."],
           [(98,"door wreath|evergreen wreath|christmas ring"),(92,"garland"),(88,"circle|ring|circular"),(84,"evergreen|greenery|front door"),(79,"holly|pine|fir|branches"),(72,"bow|ribbon|door|pinecone"),(66,"ivy|mistletoe|laurel"),(58,"decoration|festive|berries"),(45,"christmas tree|ornament|tinsel"),(31,"welcome|home|porch"),(19,"santa|snow|gift")]),
    puzzle(9, "sleigh", "sleighs|santa sleigh|santas sleigh", {"winter_transport": 90, "transport": 65, "santa_team": 79, "snow": 44},
           ["This festive ride needs no ordinary tires.", "It glides on runners and can be pulled through snow.", "Santa's flying vehicle, pulled by reindeer."],
           [(98,"santa sledge"),(95,"sledge"),(92,"sled"),(88,"toboggan|runners"),(83,"reindeer|harness"),(78,"santa|santa claus|jingle bells"),(71,"ride|carriage|snow vehicle"),(64,"snow|north pole|christmas eve"),(55,"wagon|transport|ski|skis"),(43,"gift|flying|chimney"),(29,"car|train|truck"),(15,"bicycle|boat|airplane")]),
    puzzle(10, "carol", "carols|christmas carol|christmas carols", {"holiday_music": 91, "music": 78, "voices": 72, "traditions": 43},
           ["A tradition that travels through the air.", "Friends may gather to share it door to door.", "A Christmas song, like Silent Night, shared by a group of singers."],
           [(98,"caroling|carolling"),(94,"christmas song|christmas hymn"),(90,"silent night|deck the halls|o holy night"),(86,"song|hymn|caroler|caroller"),(81,"singing|choir|singer"),(76,"music|jingle bells|noel"),(69,"melody|chorus|lyrics|verse"),(58,"bells|concert|harmony"),(47,"church|tradition|celebration"),(32,"santa|snow|christmas tree"),(16,"gift|sock|cookie")]),
    puzzle(11, "ornament", "ornaments|christmas ornament|christmas ornaments|bauble|baubles", {"tree_decor": 91, "decorations": 78, "shiny": 61, "crafts": 48},
           ["A small object with a festive job.", "It often hangs from a branch by a hook or loop.", "A bauble or other decorative object hung on a Christmas tree."],
           [(98,"tree ornament|christmas bauble"),(94,"decoration"),(90,"christmas ball|glass ball"),(85,"tree decoration|hanging decoration"),(80,"hook|bauble hook|glass|sphere"),(74,"christmas tree|tinsel|star"),(66,"snow globe|angel|bell|keepsake"),(58,"glitter|ribbon|lights|garland"),(46,"wreath|craft|sparkle"),(31,"gift|santa|pine"),(17,"snow|eggnog|carol")]),
    puzzle(12, "chimney", "chimneys", {"fireplace": 90, "buildings": 69, "santa_team": 55, "smoke": 82},
           ["A part of a house that has a special Christmas reputation.", "It leads upward from the fireplace.", "The brick passage Santa famously climbs down."],
           [(98,"flue"),(95,"smokestack"),(90,"fireplace"),(87,"soot|smoke"),(81,"brick|bricks|rooftop"),(75,"roof|hearth|mantel"),(68,"santa|santa claus|fire"),(59,"house|cottage|coal"),(48,"stocking|christmas eve|ash"),(35,"window|door|building"),(22,"sleigh|reindeer|gift")]),
    puzzle(13, "eggnog", "egg nog|eggnogs", {"holiday_drinks": 92, "drinks": 79, "dairy": 83, "spices": 47, "food": 40},
           ["A Christmas treat served in a cup.", "It is creamy, rich and often topped with nutmeg.", "A festive drink traditionally made with eggs, milk, cream and sugar."],
           [(98,"egg punch"),(94,"nog"),(89,"custard|milk punch"),(84,"cream|egg|eggs"),(80,"milk|nutmeg"),(75,"holiday drink|christmas drink|creamy"),(67,"cinnamon|punch|vanilla"),(59,"hot chocolate|cocoa|cider"),(52,"drink|beverage|dairy|sugar"),(41,"gingerbread|cookie|dessert"),(27,"coffee|tea|water"),(14,"snow|wreath|sleigh")]),
    puzzle(14, "candy cane", "candy canes|candycane|candycanes", {"peppermint": 94, "sweets": 83, "striped": 84, "food": 40},
           ["A Christmas treat with a recognizable shape.", "It usually wears red and white stripes.", "A hook-shaped peppermint sweet you might hang on a tree."],
           [(98,"peppermint cane"),(95,"peppermint stick"),(92,"peppermint"),(88,"candy stick|mint candy"),(84,"candy|mint|red and white"),(79,"stripes|striped|hook"),(73,"sweet|sugar|cane"),(65,"lollipop|sweets|confectionery"),(56,"stocking stuffer|chocolate|gingerbread"),(45,"ornament|christmas tree|red|white"),(29,"eggnog|gift|ribbon"),(15,"snow|carol|sleigh")]),
    puzzle(15, "santa", "santa claus|santa clause|father christmas|saint nick|st nick|saint nicholas|st nicholas|kris kringle|santaclaus", {"santa_team": 90, "people": 70, "gifts": 73, "clothing": 40},
           ["Tonight is someone's busiest night of the year.", "A red suit, a white beard, and a very long delivery route.", "The North Pole gift-giver who says HO HO HO."],
           [(98,"saint nicolas|st nicolas"),(94,"saint|kringle"),(90,"north pole|ho ho ho"),(86,"mrs claus|mrs santa"),(82,"beard|red suit|sack"),(78,"reindeer|sleigh|elf|elves"),(72,"gifts|presents|chimney"),(65,"christmas eve|workshop|naughty|nice"),(56,"rudolph|stocking|toy"),(44,"christmas|jolly|snow"),(30,"carol|cookie|tree"),(17,"winter|bell|wreath")]),
]

# A compact semantic graph rather than a network call or an enormous model.
GROUP_DATA = {
    "holiday_plants": ("plants decorations door_decor", "mistletoe|holly|ivy|poinsettia|evergreen|greenery|laurel|pinecone|fir|spruce|bough|juniper|cedar|pine|berries|berry"),
    "plants": ("holiday_plants outdoors", "plant|plants|flower|flowers|bush|shrub|tree|branch|branches|leaf|leaves|root|roots|botanical|forest|garden|oak|maple|grass|rose|bouquet|stem|petal|herb|fern|foliage"),
    "romance": ("people traditions", "kiss|kissing|romance|romantic|love|loving|couple|sweetheart|date|hug|embrace|affection|heart|partner|wedding|marriage|cuddle"),
    "decorations": ("tree_decor door_decor shiny crafts", "decoration|decorations|decor|ornament|bauble|tinsel|wreath|garland|ribbon|bow|bows|festoon|festive|streamer|bunting|trimming|adornment|baubles"),
    "baking": ("sweets food spices", "gingerbread|cookie|cookies|biscuit|biscuits|gingersnap|shortbread|snickerdoodle|dough|bake|baking|bakery|oven|flour|icing|frosting|pastry|pastries|cake|cakes|pie|brownie|muffin|bread|butter|rolling pin|whisk"),
    "spices": ("baking food holiday_drinks", "ginger|cinnamon|nutmeg|clove|cloves|allspice|spice|spices|vanilla|molasses|anise|cardamom|spiced|seasoning|cocoa"),
    "sweets": ("baking peppermint food", "candy|sweet|sweets|sugar|dessert|chocolate|marshmallow|fudge|toffee|caramel|confectionery|lollipop|bonbon|gumdrop|gumdrops|jellybean|chocolates|truffle|praline|sugary|syrup|honey"),
    "food": ("baking sweets drinks nuts", "food|eat|eating|meal|snack|dinner|breakfast|lunch|feast|roast|turkey|ham|potato|stuffing|fruit|apple|orange|cranberry|cranberries|pudding|soup|pizza|sandwich|pasta|rice|cheese|toast|sausage|gravy|yummy|delicious|treat|tasty"),
    "deer": ("animals santa_team", "reindeer|caribou|deer|elk|moose|antler|antlers|stag|doe|fawn|buck|herd|hoof|hooves|rudolph|dasher|dancer|prancer|vixen|comet|cupid|donner|blitzen"),
    "animals": ("deer outdoors", "animal|animals|mammal|wildlife|horse|pony|dog|cat|wolf|bear|polar bear|penguin|fox|arctic fox|rabbit|hare|squirrel|bird|robin|owl|goose|duck|mouse|rat|lion|tiger|elephant|cow|sheep|goat|fish|seal|walrus|pet|beaver|otter"),
    "santa_team": ("gifts people deer winter_transport", "santa|santa claus|father christmas|saint nick|saint nicholas|kris kringle|mrs claus|mrs santa|elf|elves|north pole|workshop|sleigh|reindeer|rudolph|harness|sack|ho ho ho|naughty|nice|delivery|lapland"),
    "transport": ("winter_transport outdoors", "transport|vehicle|ride|riding|carriage|wagon|car|truck|train|bus|bicycle|bike|motorcycle|boat|ship|airplane|plane|helicopter|rocket|wheel|wheels|tire|tires|journey|trip|travel|flying|flight|driver|engine"),
    "winter_transport": ("transport snow santa_team", "sleigh|sledge|sled|toboggan|ski|skis|skiing|snowmobile|snowboard|snowboarding|runners|sledding|sleigh ride|dogsled|ice skate|ice skating|snowshoe|snowshoes"),
    "clothing": ("fabric people", "stocking|sock|socks|hosiery|hat|scarf|glove|gloves|mitten|mittens|boot|boots|slipper|slippers|coat|jacket|sweater|jumper|pajamas|pyjamas|shirt|pants|trousers|shoe|shoes|suit|red suit|uniform|belt|cap|beanie|dress|vest"),
    "fabric": ("clothing crafts", "fabric|felt|wool|knit|knitted|yarn|thread|textile|cotton|silk|velvet|sew|sewing|stitch|crochet|woven|flannel|fleece"),
    "gifts": ("santa_team toys traditions", "gift|gifts|present|presents|surprise|box|package|parcel|wrapping|wrapping paper|gift wrap|stocking stuffer|stocking filler|giving|generosity|charity|donation|wishlist|wish list|bow|ribbon|gift tag|gift bag|unwrapping|secret santa"),
    "fireplace": ("buildings smoke heat", "fireplace|chimney|flue|hearth|mantel|mantle|log|logs|firewood|coal|embers|ash|ashes|soot|grate|poker|kindling|fire|wood stove|yule log"),
    "snow": ("weather ice winter_transport", "snow|snowflake|flake|flurry|snowfall|snowstorm|blizzard|snowball|snowman|snow angel|snowdrift|powder|sleet|white|frozen|snowy|snowing|frosty|winter|cold|chilly|arctic|tundra"),
    "weather": ("snow ice outdoors", "weather|cloud|clouds|rain|rainy|hail|storm|wind|windy|fog|mist|temperature|precipitation|freezing|cold|winter|breeze|sun|sunshine|summer|autumn|spring|season|seasons|frost|sky"),
    "ice": ("snow weather", "ice|icy|icicle|frost|frozen|crystal|snow crystal|ice crystal|glacier|iceberg|freezer|freeze|freezing|frostbite|slush|permafrost|snowflake|sleet"),
    "shapes": ("crafts shiny", "hexagon|six sided|circle|circular|ring|sphere|round|star|triangle|square|heart|spiral|pattern|symmetry|symmetric|geometric|shape|ball|loop|curved|hook|straight|line|diamond"),
    "nutcrackers": ("ballet toys nuts", "nutcracker|nut cracker|wooden soldier|toy soldier|soldier|jaw|cracker|nutcracker doll|nutcracker soldier|cracking|lever|wooden toy|wood|uniform|king|crown"),
    "ballet": ("music voices traditions", "ballet|dance|dancing|dancer|tchaikovsky|clara|mouse king|sugar plum fairy|sugarplum fairy|theater|theatre|stage|performance|choreography|orchestra|ballerina|pointe|tutu|swan lake|dance of the sugar plum fairy"),
    "toys": ("gifts crafts nutcrackers", "toy|toys|doll|teddy bear|teddy|puppet|wooden toy|toy soldier|train set|toy train|building block|blocks|puzzle|game|board game|action figure|plush|robot|marble|ball|kite|yo yo|drum|toy shop"),
    "nuts": ("food baking", "nut|nuts|walnut|walnuts|almond|almonds|hazelnut|pecan|chestnut|chestnuts|peanut|shell|shells|crack|cracking|cashew|pistachio|roasted|roasting"),
    "shiny": ("tree_decor decorations shapes", "shiny|shine|sparkle|sparkly|shimmer|glitter|metallic|foil|silver|gold|golden|reflective|reflection|twinkle|twinkling|glow|glowing|glimmer|lametta|strands|tinsel|sequins|glossy|jewel|beads|bright"),
    "tree_decor": ("decorations shiny holiday_plants", "ornament|bauble|christmas ball|glass ball|tree ornament|tree decoration|christmas tree|tinsel|garland|angel|star|tree topper|fairy lights|christmas lights|lights|hook|glass|keepsake|bauble hook|hanging decoration|baubles|tree skirt|candle"),
    "door_decor": ("holiday_plants decorations buildings", "wreath|door wreath|evergreen wreath|door|doorway|front door|porch|welcome|ring|circle|circular|bow|greenery|branches|doorbell|doormat|entry|entrance|door knocker"),
    "holiday_music": ("music voices traditions", "carol|carols|caroling|carolling|christmas carol|christmas song|christmas hymn|silent night|deck the halls|o holy night|jingle bells|noel|caroler|caroller|hark the herald angels sing|joy to the world|we wish you a merry christmas|o come all ye faithful|winter wonderland|white christmas"),
    "music": ("holiday_music voices ballet", "music|song|hymn|melody|chorus|lyrics|verse|harmony|tune|rhythm|beat|concert|instrument|piano|guitar|violin|trumpet|flute|drum|bell|bells|orchestra|musical|jingle|jingles|chime|chimes|playlist|radio|record|symphony"),
    "voices": ("music holiday_music people", "singing|sing|singer|choir|choral|voice|vocal|vocalist|humming|harmonize|caroler|caroller|chorus|chant|solo|duet|ensemble|caroling|carolling"),
    "crafts": ("decorations fabric toys", "craft|crafts|handmade|paper|card|cardboard|scissors|glue|paint|painting|bead|beads|fold|folding|origami|cutout|drawing|glitter|ribbon|hook|string|wood|ceramic|glass|clay|porcelain|homemade|needle"),
    "buildings": ("fireplace door_decor people", "building|house|home|cottage|cabin|roof|rooftop|brick|bricks|wall|window|door|ceiling|attic|room|kitchen|church|cathedral|tower|hall|castle|apartment|porch|floor|staircase|stairs|village|town|street|city"),
    "smoke": ("fireplace heat buildings", "smoke|smoky|soot|smokestack|chimney|flue|ash|ashes|fumes|exhaust|charcoal|coal|burning|fire|flame|steam|vent|ventilation|blackened"),
    "heat": ("fireplace smoke holiday_drinks", "heat|hot|warm|warmth|cozy|cosy|fire|flame|flames|burn|burning|heater|radiator|candle|candlelight|ember|embers|glowing|blazing|toasty"),
    "holiday_drinks": ("drinks dairy spices", "eggnog|egg nog|nog|egg punch|milk punch|hot chocolate|cocoa|hot cocoa|cider|apple cider|mulled cider|punch|wassail|christmas drink|holiday drink|nutmeg|creamy"),
    "drinks": ("holiday_drinks dairy food", "drink|drinks|beverage|cup|mug|glass|bottle|milk|water|juice|tea|coffee|cocoa|chocolate milk|lemonade|soda|punch|smoothie|milkshake|cider|latte|espresso|sip|sipping|thirsty|liquid"),
    "dairy": ("drinks food baking", "milk|cream|creamy|custard|dairy|butter|yogurt|yoghurt|cheese|egg|eggs|egg yolk|yolk|whipped cream|condensed milk|heavy cream|half and half|ice cream|rich|frothy|foam"),
    "peppermint": ("sweets striped spices", "candy cane|peppermint|peppermint stick|mint|minty|mint candy|spearmint|menthol|candy stick|peppermint cane|candycanes|candycane|red and white|hook shaped|cane|hook"),
    "striped": ("shapes decorations peppermint", "striped|stripe|stripes|red and white|red|white|twisted|twist|swirl|swirled|spiral|stripy|cane|hook|curved|crook|crooked|walking stick|candy cane"),
    "people": ("traditions santa_team romance", "person|people|man|woman|child|children|kid|kids|family|friend|friends|parent|mother|father|grandma|grandpa|sister|brother|neighbor|neighbour|beard|grandfather|grandmother|baby|santa|saint|kringle"),
    "traditions": ("gifts holiday_music people", "christmas|christmas eve|holiday|holidays|tradition|traditional|celebration|celebrate|festive|merry|jolly|noel|yule|yuletide|december|advent|christmas day|festival|church|kindness|peace|joy|cheer|jolliness|merry christmas"),
    "outdoors": ("weather plants animals", "outdoors|outside|forest|woods|mountain|hill|valley|field|park|garden|trail|path|landscape|nature|earth|river|lake|ocean|beach|countryside|night|stars|moon|northern lights|aurora"),
}

LEXICON = {k: dict(related=related.split(), words=words.split("|")) for k, (related, words) in GROUP_DATA.items()}

# Ten complete lines per band, selected by the exact integer heat (not randomly).
BANDS = [
    ["Deep-freeze territory. The elves packed you an emergency scarf.", "Your guess just got a postcard from Antarctica.", "Santa's thermometer has turned into an icicle.", "The cocoa froze before we could sip it.", "A polar bear just offered you its coat.", "The North Pole called this one chilly.", "Even the snowman is shivering at this guess.", "Your sleigh is parked on the wrong iceberg.", "One tiny spark in a very large snowbank.", "Cold as the last cookie left outside overnight."],
    ["The elves have located a faint festive signal.", "Still frosty, but the compass has stopped spinning.", "A snowflake of possibility just appeared.", "The cocoa is technically no longer a solid.", "You're in the winter woods; find the festive path.", "The thermometer twitched. We all saw it.", "A distant jingle, mostly carried away by the wind.", "A little less iceberg, a little more Christmas.", "The snowman has removed one of his seven scarves.", "A chilly start with the tiniest hint of cheer."],
    ["A match has been struck in the elf workshop.", "There's a little festive warmth behind that idea.", "Your guess has found the edge of the holiday map.", "The cocoa is beginning to thaw.", "A reindeer glanced in your direction. Progress.", "Somewhere nearby, one Christmas light switched on.", "Your festive radio is picking up a signal.", "A small spark in the Christmas fireplace.", "The elves are cautiously nodding.", "Cool, but no longer lost in a blizzard."],
    ["That idea has a little holiday glow.", "The festive trail is beginning to look familiar.", "You've entered the general Christmas neighborhood.", "The workshop windows are glowing in the distance.", "A tiny warm breeze just crossed the North Pole.", "The elves have put down their ice scrapers.", "There is something festive in that direction.", "A jingle bell rang once. Listen carefully.", "Your sleigh is approaching a promising street.", "Cool to lukewarm. Keep following the holiday feeling."],
    ["Now the cocoa can actually be poured.", "A respectable little Christmas ember.", "Your festive instincts are starting to wake up.", "The snow around your guess is softening.", "The workshop thermostat clicked upward.", "A few more bulbs on the Christmas lights just lit up.", "The elves are leaning forward in their chairs.", "Your sleigh has found a warmer current.", "Nearly halfway up the festive thermometer.", "Halfway to the fireplace. Something is connecting."],
    ["The holiday radar likes that direction.", "Your guess has a cozy little glow.", "Santa has raised one very interested eyebrow.", "A warm trail is forming through the snow.", "The elves have started a quiet drumroll.", "There's definitely some Christmas heat here.", "Your cocoa is warm enough for marshmallows.", "The workshop windows are fogging up.", "You're circling a very festive neighborhood.", "Warm! The Christmas compass is paying attention."],
    ["The fireplace is crackling at that idea.", "That guess has serious cozy potential.", "Your festive radar has stopped whispering.", "The elves have moved closer to the thermometer.", "Santa is checking that guess twice.", "A whole row of Christmas lights just flashed.", "Your sleigh runners are getting toasty.", "The cocoa is steaming now.", "A strong Christmas connection is coming through.", "Very warm! You're giving the workshop something to discuss."],
    ["The festive trail is glowing bright.", "Santa has set down his cookie to investigate.", "The elves are making excited clipboard noises.", "Your guess is standing near a very good fireplace.", "A hot little holiday hunch.", "That thought is roasting chestnuts.", "The festive thermometer is climbing fast.", "Your sleigh just picked up a trail of sparks.", "The workshop is getting noticeably toasty.", "Hot! The North Pole is paying close attention."],
    ["The cocoa is bubbling at that idea.", "The elves have switched to excited whispers.", "Your guess just fogged up Santa's glasses.", "A very hot trail through the Christmas snow.", "The workshop thermostat has given up.", "Santa's eyebrow has officially left the building.", "Your holiday intuition is throwing sparks.", "The reindeer are doing an anticipatory little dance.", "The Christmas lights are practically applauding.", "Super hot! You're right beside something festive."],
    ["The elves are reaching for the victory confetti.", "Santa is hovering over the celebration button.", "The festive thermometer is almost off the chart.", "That guess is roasting in the Christmas fireplace.", "Blazing! There's barely any snow left around this idea.", "So close the elves can hear the victory bells warming up.", "The workshop has entered maximum festive suspense.", "Almost there! The confetti cannon is visibly shaking.", "Scorching! A near neighbor, but we still need the exact word.", "HOT HOT HOT! You got it! 🎄🔥"],
]


if __name__ == "__main__":
    write("puzzles.json", PUZZLES)
    write("semantic_lexicon.json", LEXICON)
    write("heat_messages.json", {str(i + 1): msg for i, msg in enumerate(sum(BANDS, []))})
    print(f"Built {len(PUZZLES)} puzzles, {sum(len(v['words']) for v in LEXICON.values())} concept entries, 100 feedback lines.")
