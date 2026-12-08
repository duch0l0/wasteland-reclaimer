"""Перерисовка листов врагов (четыре ракурса) под постапокалипсис Fallout 2 — Tripo image-to-image, 5 кр.

  python3 tools/foes_redraw.py raider boss mutant [--try N]
Исходник: art_source/bestiary15/<key>.png (лист «спереди · сзади · слева · справа»).
Выход: art_source/bestiary15/redraw/<key>_<N>.png — смотреть глазами; принятый копируется поверх исходника.
"""
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "sprite3d"))
import tripo_hero as T  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "art_source/bestiary15"
OUT = SRC / "redraw"
KEEP = ("Keep EXACTLY the same character turnaround layout: four full-body views in one row on a plain white "
        "background — front, back, left profile, right profile — same pose, same scale, same painterly realistic "
        "game-art style and lighting. Post-apocalyptic retro-futuristic 1950s American wasteland, like the classic "
        "isometric RPGs of the late 1990s: gear scavenged from pre-war America (car parts, road signs, sports gear, "
        "tires, leather), sun-bleached, dusty, desert grime. NOT a peasant, NOT a villager, NOT medieval, no fur hats, "
        "no padded quilted jackets, no felt boots. ")
PROMPTS = {
    "raider": "Redesign this man into a desert raider: wiry lean young man about 25, upright aggressive stance, tall "
              "dyed mohawk with shaved sides, sunburnt skin, crude armor made of stitched leather scraps, one american "
              "football shoulder pad on the left shoulder, a dented metal road-sign plate strapped on the chest as a "
              "breastplate, old driving goggles on the forehead, fingerless gloves, ripped jeans, worn combat boots, "
              "a pipe pistol holstered on the hip. Lean athletic build, not fat, not old, not hunched.",
    "boss": "Redesign this man into the leader of a gasoline-worshipping raider gang at an abandoned gas station: tall, "
            "broad-shouldered but NOT an ogre, normal human face around 40, greased black pompadour hair, the RIGHT eye "
            "is missing — an empty scarred socket with old claw-like scars, no eyepatch. Sleeveless black leather biker "
            "vest over an oil-stained gas station attendant coverall tied at the waist by its sleeves, bare muscular "
            "arms covered in faded tattoos, a sawed-off double barrel shotgun on a leather strap, a gas can key chain, "
            "heavy motorcycle boots. Menacing, confident, upright.",
    "mutant": "Redesign this creature into the complete opposite body type: an emaciated, gaunt, long-armed hunched "
              "mutant scavenger, skinny as a skeleton with a bloated belly, grey-green blotchy skin covered with "
              "tumor-like growths, completely hairless lumpy skull, a wide lipless mouth with broken teeth, small "
              "milky eyes. Wears a torn faded grey school janitor coverall with a stitched name patch, a big ring of "
              "keys hanging on the belt, bare feet with long toenails. Animalistic, pitiful and creepy — not muscular, "
              "not fat, does not look like a bodybuilder.",
    # --- акт I, 07.12: «враги должны запоминаться» — у каждого свой силуэт и один яркий цвет-примета ---
    "cultist": "Redesign into a Unity cult novice: a gentle brainwashed believer, shaved head, serene empty smile, a "
               "long bleached-white linen robe with a big hand-painted sky-blue circle symbol on the chest, a rope belt, "
               "a dented tin cup of 'holy water' on a cord around the neck, bare dusty feet with bandaged ankles, "
               "a simple wooden staff. Signature colour: white robe with sky-blue circle.",
    "cult_guard": "Redesign into a Unity cult guard: a former caravan mercenary, broad and armored — scavenged black "
                  "riot-police body armor and shin guards worn UNDER a white sleeveless tabard with a big sky-blue circle "
                  "painted on the chest, leather straps visible, a white-painted motorcycle helmet with the visor up, "
                  "a hunting rifle slung on the shoulder. Signature: white tabard over black armor, blue circle.",
    "crypt_keeper": "Redesign into the boss 'Keeper of the Font': a hunched cult brother who came out of the mutagenic "
                    "baptismal font half-fused — the left half a gaunt monk in a soaked white robe, the right half a swollen "
                    "mass of fused flesh with two extra arms and a second partial face on the shoulder, sickly glowing "
                    "teal water dripping from him, carries a brass ladle and a lantern with teal light. Bigger than a man, "
                    "unforgettable asymmetric silhouette. Signature: teal glow.",
    "grey_netter": "Redesign into a 'Grey Catcher' slaver of the cult: a river raider in a long grey rain poncho, face "
                   "hidden by a grey-painted gas mask with two round glass lenses, white paint handprints on the poncho, "
                   "a weighted fishing cast-net bundled over one shoulder, a bolas of chained steel balls at the belt, coils "
                   "of rope, rubber waders. Signature: grey poncho + gas mask + net.",
    "grey_archer": "Redesign into a 'Grey Archer' of the cult: tall and lanky, a grey hooded rain poncho, the same grey "
                   "gas mask with round lenses, a big recurve bow made from car leaf springs, a quiver made from a plastic "
                   "drain pipe with crow-feather arrows, arm guard from a cut tire. Silhouette taller and thinner than the "
                   "catcher. Signature: grey hood + leaf-spring bow.",
    "feral": "Redesign into a classic feral ghoul: rotting peeling skin, lipless grin, milky eyes, hunched, the shredded "
             "remains of a pre-war office suit — a tattered white shirt, a loosened necktie, one shoe missing, a cracked "
             "wristwatch. Signature: the necktie and office-suit rags.",
    "ghoul_runner": "Redesign into a ghoul sprinter: very lean long-legged ghoul in a tattered pre-war running singlet and "
                    "shorts with a faded marathon race number bib pinned on the chest, cracked running shoes, ropy muscles, "
                    "leaning forward ready to sprint, wild eyes. Signature: race number bib.",
    "feral_conductor": "Redesign into a ghoul train conductor: tattered navy railroad conductor uniform with tarnished brass "
                       "buttons and a peaked cap, a brass whistle on a chain in his teeth, a glowing red railway signal "
                       "lantern in hand, a ticket punch on the belt. Signature: red lantern + whistle.",
    "holt_glowing": "Redesign into the boss Sergeant Holt: a towering glowing ghoul in battered pre-war marine combat armor "
                    "with sergeant chevrons, bright radioactive green light shining THROUGH the cracks of his skin, his eye "
                    "sockets and the seams of the armor, a faint green aura around him, an old service pistol, a dog tag. "
                    "Commanding upright posture, clearly a boss. Signature: strong green inner glow.",
    "lizard_mother": "Redesign into the boss Mother of Lizards: a huge Colorado river lizard broodmother, twice the size of a "
                     "normal one, a bright orange throat frill and dorsal crest, a clutch of pale eggs glued in a nest of "
                     "torn suitcases and a postal mail bag strapped across her back by tangled straps, old scars and a "
                     "harpoon broken off in her side. Signature: orange frill + suitcase nest.",
    "arizona_chief": "Redesign into the boss 'Three Fires', chief of the Arizona raiders, a disciplined warlord: tall, scarred, "
                     "close-cropped hair, mirrored aviator sunglasses, a patched pre-war desert-camo officer's long coat over "
                     "a chest plate made from a car hood with three painted orange flames, a bright burnt-orange scarf, a "
                     "suspiciously modern energy pistol on the hip. Signature: orange scarf + three flames.",
    "glow_catfish": "Redesign into the 'Barge Catfish': a monstrous mutant river catfish as long as a boat, slimy dark "
                    "olive skin with sickly yellow-green glowing spots and veins, long whiskers like ropes, a huge mouth with "
                    "rusty barge chains and broken fish hooks stuck in its lips, cloudy eyes, crawling half out of the water "
                    "on stubby fins. Signature: yellow-green glow + chains in the mouth.",
}
SOURCES = Path("~/Загрузки/Бестиарий по городам/Акт 1").expanduser()


def source(key):
    """Лист: принятый в art_source/bestiary15, иначе из «Бестиария по городам» (любой город, и «Резерв»)."""
    own = SRC / f"{key}.png"
    if own.exists():
        return own
    return next(iter(SOURCES.glob(f"*/* — {key}.png")), None) or next(iter(SOURCES.glob(f"*/*/* — {key}.png")))


def one(key, n):
    out = OUT / f"{key}_{n}.png"
    if out.exists():
        return key, n, "уже есть"
    tmp = OUT / f"_{key}_{n}"
    res = T.run(["generate", "image-to-image", str(source(key)), "--prompt", KEEP + PROMPTS[key]], out=tmp)
    files = list(tmp.rglob("generated_image.png"))
    if not files:
        return key, n, f"ОШИБКА {res}"
    shutil.copy(files[0], out)
    return key, n, res.get("credits_consumed")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    n = int(sys.argv[sys.argv.index("--try") + 1]) if "--try" in sys.argv else 0
    args = [a for a in args if a != str(n)]
    OUT.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(1) as ex:   # один поток: второй занят очередью моделей
        for r in ex.map(lambda k: one(k, n), args):
            print(*r)
