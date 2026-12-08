"""Редизайн врагов акта I «чтобы запоминались» — Tripo image-to-image на banana_pro (Gemini 3 Pro), 15 кр. за лист.

  python3 tools/foes_design.py cultist holt_glowing ... [--try N]

Исходник — лист из «Бестиария по городам» (foes_redraw.source): от него берутся только раскладка и общий
стиль, персонажа модель вправе переделать целиком по брифу DESIGN. Выход: art_source/bestiary15/design/<ключ>_<N>.png —
смотреть глазами; принятый кладётся в art_source/bestiary15/<ключ>.png (по нему потом строится 3D).
Отличие от foes_redraw.py (seedream, 5 кр.): та модель держится за исходник и меняет только мелочи.
"""
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent / "sprite3d"))
import tripo_hero as T  # noqa: E402
from foes_redraw import source  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "art_source/bestiary15/design"
STYLE = ("Turnaround sheet, late-1990s isometric post-apocalyptic RPG like Fallout 2: retro 1950s America after "
         "nuclear war, scavenged pre-war gear, desert dust. Render like the reference: realistic painterly, heavy grime, "
         "wear, rust; not cartoon. Four full-body views (front, back, left, right), same size, white background, no "
         "text, no real insignia. REDESIGN the character: memorable silhouette readable when small, one bold signature "
         "colour, strong personality, telling details. Design: ")
DESIGN = {
    "cultist": "a Unity cult novice — an eerily radiant young convert with a fixed blissful smile and glassy calm eyes, "
               "shaved head with a sky-blue circle painted on the forehead, a strangely clean pristine WHITE hooded linen "
               "robe (spotless in the dusty wasteland — that is what is creepy) with a huge sky-blue circle painted across "
               "the chest, white bandages wrapped around bare ankles, a garland of dried desert flowers, carries a glass "
               "jug of faintly glowing blue 'holy water' offered forward in both hands, a tin cup on a cord. Gentle, "
               "welcoming and deeply unsettling. Signature colour: sky-blue on white.",
    # ——— Пятнадцатая: школа «Солнечная долина» (горчичный + бордовый) ———
    "fizruk": "a mutated high-school gym teacher: hugely swollen hunched shoulders and arms, tiny head, a tight faded "
              "mustard-and-maroon 'Sunny Valley' coach tracksuit top torn at the seams over the swollen muscles, short "
              "gym shorts, knee socks, a whistle on a lanyard he still blows, a clipboard with a yellowed roll-call list "
              "jammed under one arm, a crooked comb-over, furious red face. Tragic, comic and dangerous. Signature: "
              "mustard-and-maroon tracksuit + whistle.",
    "school_bot": "boss 'Miss Pointer', a pre-war school monitor robot: a tall slim 1950s robot shaped like a strict "
                  "schoolteacher — a chrome dome with a neat grey bun of steel wool, cat-eye glasses over two glowing "
                  "green lenses, a maroon pleated skirt-shaped lower body on a single wheel, a chalk-dusted blackboard "
                  "chest panel with 'LESSON 1' half-erased, one arm ends in a crackling electric pointer, the other holds "
                  "a red grading stamp. Funny and terrifying. Signature: maroon skirt + electric pointer.",
    # ——— Бензо-банда (заправка: красный + жёлтый) ———
    "gang": "a Gas Gang thug: a wiry man in a red-and-yellow pre-war gas station attendant uniform shirt with an oval "
            "name patch, sleeves ripped off, black oil smeared like war paint across his eyes, a bandolier of spark plugs, "
            "a gas pump nozzle worn as a holster ornament, one pipe grenade on the belt, slicked-back hair, cocky grin. "
            "Signature: red-and-yellow attendant shirt + oil war paint.",
    "gas_firebug": "a Gas Gang firebug zealot: a gaunt grinning man with burn-scarred bare arms he proudly shows off, a "
                   "red jerrycan strapped on his back with a hose to a hand pump, a belt of molotov bottles with rag wicks, a "
                   "welding apron, singed eyebrows, a lit lighter always in hand, goggles on the forehead. Signature: red "
                   "jerrycan + burn scars + fire.",
    "raider_dog": "a starved Gas Gang chain dog: rust-red mangy mastiff-like dog, ribs showing, a heavy chain and a "
                  "spiked collar made of a car fan belt, a yellow-painted gas station number tag, foam at the jaws, scars, "
                  "one ear torn. Pitiful and dangerous. Signature: heavy chain + yellow tag.",
    # ——— крысолюды ливнёвки ———
    "ratman": "a sewer ratman scavenger: a hunched bipedal giant rat with patchy fur and a long naked tail, wearing "
              "stolen human things — a child's yellow raincoat with the sleeves cut off, a backpack stuffed with cans, "
              "a spoon necklace, carries a sharpened umbrella as a spear. Hungry, curious, not evil. Signature: stolen "
              "yellow raincoat.",
    "ratman_spitter": "a bloated ratman spitter: a fat ratman with huge swollen cheek pouches full of glowing green "
                      "sewage, drooling, sickly bulging eyes, wearing a stolen rubber sewer-worker apron and a cracked "
                      "diving mask pushed up on the head. Signature: swollen glowing-green cheeks.",
    "ratman_boss": "boss, the ratman king: the biggest oldest grey ratman with a torn ear and a scarred muzzle, wearing a "
                   "dented red motorcycle helmet like a crown with bottle caps glued on, a cape made of a stolen picnic "
                   "tablecloth, a necklace of children's toys and cartridges, holds a car antenna like a scepter. Greedy, "
                   "regal, absurd. Signature: red helmet crown + checkered cape.",
    # ——— твари ———
    "rat": "a 'rat-lizard': a dog-sized mix of rat and lizard — rat head with yellow incisors, rows of small scales along "
           "the spine, a long naked scaly tail, pink clawed paws, a crest of spines when angry, beady red eyes. "
           "Signature: scaly spine crest.",
    "beetle": "a giant dung beetle of the junkyards: a huge glossy domed shell with iridescent oil-slick sheen, a crushed "
              "pre-war hubcap and bottle caps stuck to its shell in dried dung, thick spiked legs, clawed forelimbs, tiny "
              "white eyes, pushing a ball of junk. Signature: oil-slick iridescent dome with junk stuck to it.",
    "radroach": "a giant irradiated cockroach the size of a cat: glossy rust-orange chitin, seams between the plates "
                "glowing faint green, long twitching antennae, jaws like little pliers. Signature: green-glowing seams.",
    "rad_mutant": "a glowing mutant: a heavy slow hulking mutant whose grey skin is stretched thin so that bright "
                  "radioactive green light shines through from inside — glowing veins, glowing eyes and mouth, rags of a "
                  "pre-war gas station coverall, drips of glowing ooze. Readable from far away at night. Signature: inner "
                  "green glow.",
    # ——— Бейкер: культ Единства (белый + голубой), серые (серый + белые ладони) ———
    "ascended": "an 'Ascended' cult member after too much holy water: emaciated, skin grey and translucent with "
                "faint blue veins, completely hairless, eyes blank pale blue, the white robe hanging in rags, arms reaching "
                "forward, mouth slightly open, a blue circle burned into the forehead, walks barefoot on bleeding feet "
                "without noticing. Still visibly a person — that is the horror. Signature: translucent skin with blue veins.",
    "cult_guard": "a Unity cult guard: a former caravan mercenary, broad and armored — black scavenged riot-police armor "
                  "and shin guards UNDER a white sleeveless tabard with a big sky-blue circle on the chest, leather straps "
                  "visible, a white-painted motorcycle helmet with visor up, calm stern face, a hunting rifle on a sling. "
                  "Signature: white tabard over black armor.",
    "crypt_keeper": "boss 'Keeper of the Font': a hunched cult brother who came out of the mutagenic baptismal font "
                    "half-fused — the left half a gaunt monk in a soaked white robe still talking kindly, the right half a "
                    "swollen mass of fused flesh with two extra arms and a second partial face on the shoulder, glowing teal "
                    "water dripping from him, a brass ladle and a lantern with teal light. Bigger than a man, asymmetric "
                    "silhouette. Signature: teal glow + asymmetry.",
    "joined": "'The Joined': three cult parishioners fused together in the font into one lumbering body — three heads at "
              "different heights (an old man, a woman, a young man) each with its own expression, three arms, scraps of "
              "three white robes stitched by flesh, a shared blue circle stretched across the torso. Signature: three heads.",
    "grey_netter": "a 'Grey Catcher' slaver: a river raider in a long grey rain poncho, a grey-painted gas mask with "
                   "two round glass lenses, white painted handprints on the poncho, a weighted fishing cast-net over one "
                   "shoulder, a bolas of chained steel balls, rope coils, rubber waders. Signature: grey poncho + gas mask + net.",
    "grey_archer": "a 'Grey Archer': tall and lanky, grey hooded poncho, the same grey gas mask with round lenses, a big "
                   "recurve bow made from car leaf springs, a quiver from a plastic drain pipe with dark feathered arrows, "
                   "arm guard cut from a tire. Taller and thinner than the catcher. Signature: grey hood + leaf-spring bow.",
    "sentinel_b7": "boss, army sentry robot 'Baker-7': a massive squat 1950s military robot in olive drab with faded "
                   "white stencils 'BAKER-7' and 'AUTHORIZED PERSONNEL ONLY', one huge round blue retina-scanner eye, a "
                   "speaker grille mouth, a twin machine-gun arm and a clamp arm, tank treads, a clipboard of names welded "
                   "on its chest — loyal to an order from 2077. Signature: giant blue scanner eye + stencils.",
    "robot_guard": "a pre-war security robot: a compact boxy olive robot on tank treads, a domed head with a single red "
                   "camera eye and a rotating warning light, a stenciled 'SEC-7', a turret arm with a riot gun, a "
                   "loudspeaker repeating 'SHOW YOUR CLEARANCE'. Signature: red rotating beacon on the head.",
    # ——— Барстоу: гули и гарнизон Холта ———
    "feral": "a classic feral ghoul: rotting peeling skin, lipless grin, milky eyes, hunched, the shredded remains of a "
             "pre-war office suit — a tattered white shirt, a loosened necktie, one shoe missing, a cracked wristwatch. "
             "Signature: the necktie and office-suit rags.",
    "ghoul_runner": 'a ghoul sprinter: very lean long-legged ghoul in a tattered 1950s track-and-field singlet and shorts, a race number bib with ONLY the big number 7 and no other text, cracked running shoes, a stopwatch on a cord around the neck still ticking, ropy muscles, leaning forward like at the start line, wild eyes, a torn finish-line ribbon trailing from the waist. Signature: number 7 bib + finish ribbon.',
    "feral_conductor": "a ghoul train conductor: tattered navy railroad conductor uniform with tarnished brass buttons "
                       "and a peaked cap, a brass whistle on a chain at his lips, a glowing red railway signal lantern, a "
                       "ticket punch on the belt (no real company logos). Signature: red lantern + whistle.",
    "feral_marine": "a ghoul marine of Holt's garrison, NOT a modern soldier: a ghoul in a 1950s-retro pre-war marine uniform with a rounded steel helmet hand-painted with a crude green skull, a heavy canvas flak vest stuffed with yellowed letters from home, one empty sleeve pinned up, a long bolt-action rifle with a bayonet held at port arms, rotting gums showing a frozen salute-grimace, faded made-up unit number 43 stenciled on the vest, no real insignia, no modern camo. Stiff parade posture even in decay. Signature: painted skull helmet + bayonet + letters.",
    "holt_glowing": "boss Sergeant Holt, the ghoul who locked himself in with his men forty-three years ago: tall, "
                    "standing perfectly UPRIGHT at attention, proud and grim — not hunched. A battered pre-war marine "
                    "field uniform with a flak vest and a dented steel helmet with a made-up eagle-and-star emblem (NOT a "
                    "real insignia, NOT power armor), sergeant chevrons on the sleeves. INTENSE bright radioactive green "
                    "light pours out through every crack of his skin, his eye sockets, his open mouth and the torn seams of "
                    "the uniform, a soft green halo around the whole body — readable from across the map. A big ring of "
                    "hangar keys on his belt, dog tags, a holstered service pistol. Signature: blazing green inner glow.",
    # ——— Зайзикс: курорт «чудо-воды» (пастельная бирюза + розовый) ———
    "sand_golem": "boss, the salt golem: a towering walking dune of clay, salt crystals and sand, roughly man-shaped, "
                  "glittering white salt crust plates, a pulsing orange living core visible through cracks in the chest, "
                  "bones, a rusty prospector's pan and a pair of binoculars embedded in its body. Signature: glowing orange core.",
    "spa_bot": "a resort spa robot: a round friendly 1950s service robot painted pastel turquoise and pink, a smiling "
               "painted face screen, a white terrycloth bathrobe and a towel turban, a rubber duck on the shoulder, two "
               "strong grabber arms, a loofah brush and a hose, a sign 'TREATMENT IS MANDATORY'. Cheerful and menacing. "
               "Signature: pastel turquoise + bathrobe.",
    "robot_skel": "a skeleton robot: a service robot stripped of all its plating — a bare rusty humanoid frame of steel "
                  "struts, cables and pistons, a lonely camera head, one leftover pastel-pink panel on the shoulder with a "
                  "resort logo, a price tag string still hanging. Pathetic and eerie. Signature: bare frame + pink panel.",
    "salt_fly": "a salt-lake fly swarm creature: a single giant mutant fly the size of a dog with crusted white salt on "
                "its hairy body, iridescent wings, huge red compound eyes, a proboscis, surrounded by a few smaller flies. "
                "Signature: salt-crusted body + red eyes.",
    # ——— Нидлс: аризонцы (жжёный оранжевый), речная стража Эрли (жёлто-чёрный знак) ———
    "raider_elite": 'an Arizona raider sergeant: a scarred veteran in a full-face black riot helmet with a cracked mirrored visor and NO text or badges on it, a sleeveless burnt-orange painted leather jacket, a breastplate cut from a car door with the window frame still on it, three painted orange flame stripes on one shoulder pad, grenades on a bandolier, a sawn-off rifle, knuckle-duster gloves. No flags, no police words, no real insignia. Signature: mirrored visor + car-door breastplate + burnt orange.',
    "sniper": "an Arizona raider sniper: a lean figure in a long hooded ghillie cloak made of desert rags and burlap, "
              "burnt-orange scarf over the face, a long scoped hunting rifle with a rag-wrapped barrel, a spent-cartridge "
              "necklace counting kills. Signature: rag ghillie hood + orange scarf.",
    "arizona_chief": "boss 'Three Fires', the cold disciplined warlord of the Arizona raiders, charismatic and dangerous: tall, gaunt, shaved head with three burn-scar stripes on the scalp, mirrored aviator sunglasses, a long BURNT-ORANGE duster coat (not camo) with sleeves torn off, over it a polished car-hood chest plate with three painted flames, a war-belt of trophy dog tags, a strangely sleek pre-war energy pistol in a hand-tooled holster, a field radio handset clipped on the shoulder. Proud upright stance. Signature: burnt-orange duster + three flames + scalp scars.",
    "river_guard_e": "a river guard of Captain Earley: a young tired guard in armor cut from yellow-and-black road signs "
                     "(a chevron sign as breastplate, a 'SLOW' sign as shoulder plate), a helmet from a traffic cone "
                     "painted with a stripe, a shield from a 'RIVER GUARD' painted sign, a pump shotgun. Signature: road-sign "
                     "yellow-and-black chevrons.",
    "morrow_boss": "boss Captain Earley, stubborn keeper of the bridge: a huge shaven-headed weathered man with a grey walrus moustache, standing feet apart like a pillar, heavy armor of layered yellow-and-black road signs with a big yellow arrow sign on the chest pointing up, an old steel army helmet, a captain's peaked cap hanging on his belt, a heavy machine gun on a sling, a rusty bridge padlock and chain worn as a necklace. STRICT LAYOUT: exactly four full-body views side by side in one row (front, back, left, right), all the same size, nothing else. Signature: yellow arrow chest + padlock necklace.",
    "river_lizard": "a Colorado river lizard: a long muscular amphibious lizard the size of a man, olive-green with "
                    "orange throat, river weeds and fishing line tangled on it, broken fish hooks in its lips, cold yellow "
                    "eyes. Signature: orange throat + fishing line.",
    "lizard_mother": "boss, Mother of Lizards: a huge Colorado river lizard broodmother twice the size of the others, a "
                     "bright orange throat frill and dorsal crest, a clutch of pale eggs in a nest of torn 1950s suitcases "
                     "and a postal mail bag tangled across her back by straps, scars and a broken harpoon in her side. "
                     "Signature: orange frill + suitcase nest.",
    "glow_catfish": "the 'Barge Catfish' mini-boss: a monstrous mutant river catfish as long as a boat, slimy dark olive "
                    "skin with sickly yellow-green glowing spots and veins, whiskers like ropes, rusty barge chains and "
                    "fish hooks stuck in its lips, cloudy eyes, crawling half out of the water on stubby fins. "
                    "Signature: yellow-green glow + chains in the mouth.",
}


def one(key, n):
    out = OUT / f"{key}_{n}.png"
    if out.exists():
        return key, n, "уже есть"
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = OUT / f"_{key}_{n}"
    res = T.run(["generate", "image-to-image", "--model", "banana_pro", str(source(key)),
                 "--prompt", STYLE + DESIGN[key]], out=tmp)
    files = list(tmp.rglob("generated_image.png")) or list(tmp.rglob("*.png"))
    if not files:
        return key, n, f"ОШИБКА {res}"
    shutil.copy(files[0], out)
    shutil.rmtree(tmp, ignore_errors=True)
    return key, n, res.get("credits_consumed")


if __name__ == "__main__":
    n = int(sys.argv[sys.argv.index("--try") + 1]) if "--try" in sys.argv else 0
    keys = [a for a in sys.argv[1:] if not a.startswith("--") and a != str(n)] or list(DESIGN)
    for k in keys:   # по одному: лимит параллельных задач Tripo общий с портретами
        try:
            print(*one(k, n), flush=True)
        except SystemExit as e:
            print(k, n, "ОШИБКА", str(e)[:300], flush=True)
