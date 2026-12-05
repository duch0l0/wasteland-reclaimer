"""Бой и оружие каждого вида. Оружие — только из арсенала игры (src/weapons.py), чтобы его можно было забрать.

style: природное (зубы/когти — не лут), рукопашный (кулаки или обычное холодное), стрелок, встроенное
(роботы — оружие часть корпуса; снимается деталями), особое (босс/секрет/пасхалка — допускается модификация).
"""

W = {  # id оружия → (имя, класс слоя)
    "melee": ("Лом", "дубина"), "knife": ("Боевой нож", "клинок"), "machete": ("Мачете", "клинок"),
    "fire_axe": ("Пожарный топор", "топор"), "sledge": ("Кувалда", "тяжёлое холодное"),
    "power_fist": ("Силовой кулак", "кулак"), "spear": ("Копьё", "древко"),
    "throw_knife": ("Метательные ножи", "метательное"), "pistol": ("Самопал", "пистолет"),
    "sawedoff": ("Обрез", "дробовик"), "pistol10": ("10-мм пистолет", "пистолет"),
    "smg": ("Пистолет-пулемёт", "пистолет-пулемёт"), "shotgun": ("Дробовик", "дробовик"),
    "rifle": ("Винтовка", "винтовка"), "revolver": ("Револьвер .44", "пистолет"),
    "assault": ("Автомат", "автомат"), "combat_shotgun": ("Боевой дробовик", "дробовик"),
    "sniper": ("Снайперская винтовка", "винтовка"), "flamer": ("Огнемёт", "тяжёлое"),
    "lmg": ("Ручной пулемёт", "тяжёлое"), "rocket": ("Ракетомёт", "тяжёлое"), "minigun": ("Миниган", "тяжёлое"),
    "laser_pistol": ("Лазерный пистолет", "пистолет"), "plasma_pistol": ("Плазменный пистолет", "пистолет"),
    "laser_rifle": ("Лазерная винтовка", "винтовка"), "plasma": ("Плазменная винтовка", "винтовка"),
    "mommy": ("«Мамочка»", "тяжёлое"), "alien": ("звёздный разрядник", "пистолет"),
}

N, U, M, R, B, S = "природное", "рукопашный", "рукопашный", "стрелок", "встроенное", "особое"

# id → (стиль, [оружие], примечание)
ARMS = {
    # акт I
    "rat": (N, [], "зубы"), "radroach": (N, [], "жвалы"), "mutant": (M, ["melee"], "ржавая труба-лом"),
    "beetle": (N, [], "рог"), "ratman": (M, ["spear"], "самодельное копьё"), "ratman_spitter": (N, [], "плевок ядом"),
    "ratman_boss": (M, ["machete"], "мачете"), "school_bot": (B, [], "указка-электрод"),
    "raider": (R, ["sawedoff", "throw_knife"], ""), "gang": (M, ["knife"], ""),
    "gas_firebug": (M, ["melee"], "+ коктейли Молотова (граната арсенала)"), "raider_dog": (N, [], "клыки"),
    "boss": (S, ["machete", "pistol10"], "Шрам: мачете с зазубренной кромкой (мод) и 10-мм пистолет"),
    "cultist": (M, ["knife"], "серповидный нож"), "cult_guard": (R, ["smg"], "+ щит из листа (не лут)"),
    "ascended": (U, [], "хватает руками"), "grey_netter": (M, ["knife"], "+ сеть"),
    "grey_archer": (R, ["throw_knife"], "лука в арсенале нет — метатель ножей; лук только если добавим в арсенал"),
    "crypt_keeper": (U, [], "две руки — своя и чужая"), "robot_guard": (B, ["laser_pistol"], "лазер в манипуляторе — снимается"),
    "turret": (B, [], "очередь"), "sentinel_b7": (B, ["rocket"], "ракетная установка на плече — снимается разбитой"),
    "feral": (N, [], "когти"), "ghoul_runner": (N, [], "прыжок"), "rad_mutant": (N, [], "светящаяся лапа"),
    "feral_marine": (M, ["rifle"], "армейская винтовка без патронов — бьёт прикладом; после смерти её можно забрать"),
    "feral_conductor": (M, ["melee"], "компостер-кастет"), "holt_glowing": (U, [], "удар со вспышкой"),
    "robot_skel": (B, [], "клешня"), "salt_fly": (N, [], "рой"), "spa_bot": (B, [], "пар"), "sand_golem": (N, [], "глыбы"),
    # акт II
    "river_lizard": (N, [], ""), "glow_catfish": (N, [], ""), "lizard_mother": (N, [], ""),
    "raider_elite": (R, ["combat_shotgun"], ""), "sniper": (R, ["sniper"], ""), "river_guard_e": (M, ["spear"], "багор — древко"),
    "arizona_chief": (S, ["sledge"], "кувалда с шипами (мод)"), "morrow_boss": (S, ["revolver"], "гравированный (мод)"),
    "decker_bruiser": (U, [], "кулаки в бинтах"), "decker_knife": (M, ["knife"], ""), "ratman_king": (S, ["machete"], "мачете"),
    "water_thief": (M, ["melee"], ""), "casino_guard": (M, ["melee"], "дубинка"), "rourke_merc": (R, ["assault"], ""),
    "rourke": (S, ["pistol10"], "с глушителем (мод)"), "junk_crawler": (N, [], "клешни"),
    "sewer_ghoul": (N, [], ""), "vault12_dweller": (M, ["melee"], "обрезок трубы"), "overseer_12": (R, ["pistol10"], ""),
    "set_guard": (M, ["melee"], "дубина"), "radscorpion": (N, [], "жало"), "radscorpion_queen": (N, [], "жало"),
    "khan": (M, ["fire_axe"], ""), "khan_spear": (M, ["spear"], "метает"), "tagar": (S, ["fire_axe"], "удлинённая рукоять (мод)"),
    "jackal": (R, ["sawedoff", "spear"], ""), "jackal_roper": (M, ["knife"], "+ аркан"), "griz": (M, ["knife"], ""),
    "roach_queen": (N, [], ""), "blade": (M, ["machete"], ""), "grey_blade": (M, ["machete"], ""),
    "nika": (M, ["knife"], "два ножа"), "salesbot": (B, [], "разряд"), "firstborn": (U, [], "цепи на руках"),
    "beast": (N, [], "рога"), "failed_subject": (U, [], ""), "surgeon_bot": (B, [], "скальпели"),
    "subject_40": (U, [], ""), "joined": (U, [], "три руки"),
    # акт III
    "convict": (M, ["knife"], "заточка"), "jail_bot": (B, [], "электродубинка"), "coaster_cultist": (M, ["melee"], "поручень"),
    "brother_job": (M, ["melee"], "посох"), "cave_lizard": (N, [], ""), "night_procession": (U, [], "фонари на шестах"),
    "brother_catcher": (R, ["throw_knife"], "+ сеть"), "spore_carrier": (N, [], "лозы"), "flytrap": (N, [], ""),
    "spore_crawler": (N, [], "споры"), "spore_heart": (N, [], ""), "groom": (M, ["knife"], ""),
    "groom_roper": (M, ["knife"], "+ аркан"), "mine_crawler": (N, [], ""), "kal": (R, ["pistol10"], ""),
    "miner_ghoul": (M, ["fire_axe"], "кирка — тот же класс, что топор"), "drill_bot": (B, [], "бур"),
    "sentry_bot": (B, ["minigun"], "миниган снимается разбитым"), "recruit": (R, ["rifle"], ""), "general": (B, [], ""),
    "boot_rider": (R, ["shotgun"], "с седла"), "boot_hangman": (R, ["revolver"], "+ лассо"),
    "hank_spur": (S, ["revolver"], "пара .44 с костяными рукоятками (мод)"), "slither_knife": (M, ["knife"], "смоченный ядом"),
    "slither_dicer": (R, [], "гранаты-кубики (граната арсенала в другом виде)"), "mother_snake": (R, ["throw_knife"], "дротики"),
    "white_palm": (M, ["knife"], "скальпель — класс клинка"), "palm_cook": (M, ["machete"], "тесак"),
    "palm_chef": (S, ["machete"], "тесак-секач (мод)"), "mommy_mutant": (S, ["mommy"], "миниган «Мамочка» — уникальный, боссу можно"),
    "tunnel_ratman": (M, ["spear"], ""), "tower_guardian": (B, ["laser_pistol"], "+ энергощит"), "zero_keeper": (B, [], ""),
    "cooper_boss": (S, ["revolver"], "длинноствольный (мод)"), "v11_turret": (B, [], ""), "v11_overseer_bot": (B, ["laser_pistol"], ""),
    "enclave_soldier": (R, ["plasma"], ""), "enclave_officer": (R, ["plasma_pistol"], ""), "eyebot": (B, [], ""),
    "enclave_mech": (B, ["minigun"], ""), "hollis": (S, ["plasma"], "позолоченная (мод)"),
    "enclave_tech": (R, ["laser_pistol"], "+ ремнабор (не оружие)"), "enclave_hound": (N, [], "зубы; камера — лут-деталь"),
    "enclave_turret": (B, [], "плазменная головка — часть корпуса"), "dev_subject": (U, [], "огромная рука"),
    "super_mutant": (R, ["lmg", "sledge"], ""), "mutant_flamer": (R, ["flamer"], ""), "vat_spawn": (N, [], ""),
    "vat_warden": (M, ["sledge"], "рельс — класс кувалды"), "brother_t": (R, ["pistol10"], ""), "vat_flesh": (N, [], ""),
    "shell_crab": (N, [], ""), "grotto_lizard": (N, [], ""), "fleet_marine": (R, ["plasma"], ""),
    "nova_purifier": (B, [], "скан-луч"), "neon_punk": (M, ["knife"], "с неоновой обмоткой рукояти — косметика"),
    "nova_avatar": (B, [], ""), "repconn_bot": (B, ["flamer"], ""), "adapted": (U, [], ""),
    "phobos": (B, [], "охраняет винтовку Гаусса на стенде — она лут-секрет"),
    "wild_dog": (N, [], ""), "coyote_mutant": (N, [], ""), "vulture": (N, [], ""), "rabid_brahmin": (N, [], ""),
    "gunrunner": (R, ["assault"], ""), "punisher": (R, ["sawedoff", "machete"], ""),
    "alien": (S, ["alien"], "пасхалка: звёздный разрядник"), "mech_green": (B, ["assault"], ""),
}


def arms_text(i):
    st, ws, note = ARMS.get(i, (N, [], ""))
    if st == N:
        return f"**Природное** — {note or 'зубы, когти, тело'}. Оружия нет, лута-оружия нет."
    names = ", ".join(f"{W[w][0]} (слой «{W[w][1]}»)" for w in ws)
    if st == B:
        base = "**Встроенное** — оружие часть корпуса" + (f": {names}; снимается разбитым как лут" if ws else "")
    elif st == S:
        base = f"**Особое (босс/секрет)** — {names}" if ws else "**Особое**"
    elif not ws:
        base = "**Рукопашный** — голые руки"
    elif st == R:
        base = f"**Стрелок** — {names}"
    else:
        base = f"**Рукопашный** — {names}"
    tail = (" В руках рисуется **общий слой оружия** (как у Рида); при смерти оружие падает отдельным спрайтом "
            "и остаётся лутом." if ws and st != B else "")
    return base + (f" ({note})" if note else "") + "." + tail
