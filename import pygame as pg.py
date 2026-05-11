import pygame as pg
import sys
import textwrap
import os
import random
import re

pg.init()

# --- Script directory (må være først før audio-loading) ---
script_dir = os.path.dirname(os.path.abspath(__file__))

audio_path = os.path.join(script_dir, "audio", "videoplayback.mp3")
try:
    pg.mixer.music.load(audio_path)
    pg.mixer.music.set_volume(0.5)
    pg.mixer.music.play(-1)
except pg.error as e:
    print(f"Kunne ikke indlæse lyd: {e}")


def load_sound(name):
    path = os.path.join(script_dir, "audio", name)
    try:
        return pg.mixer.Sound(path)
    except (pg.error, FileNotFoundError) as e:
        print(f"Kunne ikke indlæse lydeffekt '{name}': {e}")
        return None

player_attack_sounds = [
    load_sound("swordslash1.mp3"),
    load_sound("swordslash2.mp3"),
    load_sound("swordslash3.mp3"),
]
player_attack_sounds = [s for s in player_attack_sounds if s]

enemy_attack_sounds = [load_sound("enemy_attack.wav")]
enemy_attack_sounds = [s for s in enemy_attack_sounds if s]

shadow_miss_sound = load_sound("swordmiss.mp3")
hurt_sound = load_sound("hurt.mp3")
death_sound = load_sound("die.mp3")


def play_random_sound(sounds):
    if sounds:
        random.choice(sounds).play()


def play_sound(sound):
    if sound:
        sound.play()


# --- Billedstier ---
player_img_path = os.path.join(script_dir, "images", "sejHelt.png")
enemy_img_path  = os.path.join(script_dir, "images", "ondRotte.png")
shadow_img_path = os.path.join(script_dir, "images", "OndSkygge.png")

try:
    player_img = pg.image.load(player_img_path)
    player_img = pg.transform.scale(player_img, (180, 220))
except pg.error as e:
    print(f"Kunne ikke indlæse spiller-billede: {e}")
    player_img = None

try:
    enemy_img = pg.image.load(enemy_img_path)
    enemy_img = pg.transform.scale(enemy_img, (220, 220))
except pg.error as e:
    print(f"Kunne ikke indlæse rotte-billede: {e}")
    enemy_img = None

try:
    shadow_img = pg.image.load(shadow_img_path)
    shadow_img = pg.transform.scale(shadow_img, (220, 220))
except pg.error as e:
    print(f"Kunne ikke indlæse skygge-billede: {e}")
    shadow_img = None

# --- Farver ---
BG       = (10,  8,  20)
LOG_BG   = (18, 14,  35)
INPUT_BG = (25, 20,  45)
BORDER   = (80, 50, 120)
TEXT     = (210, 190, 255)
DIM_TEXT = (120, 100, 160)
ACCENT   = (180, 120, 255)
RED      = (220,  80,  80)
GREEN    = ( 80, 220, 130)
GOLD     = (220, 180,  60)

# --- Skærm ---
info = pg.display.Info()
W, H = info.current_w, info.current_h
screen = pg.display.set_mode((W, H), pg.FULLSCREEN)
pg.display.set_caption("Text Dungeon")
clock = pg.time.Clock()

# --- Skrifttyper (rettet: var None i den nye version) ---
FONT       = pg.font.SysFont("Courier New", 17)
FONT_BOLD  = pg.font.SysFont("Courier New", 17, bold=True)
TITLE_FONT = pg.font.SysFont("Courier New", 22, bold=True)

# --- Layout ---
SIDEBAR_W = int(W * 0.25)
LOG_X     = 10
LOG_Y     = 55
LOG_W     = W - SIDEBAR_W - 20
LOG_H     = H - LOG_Y - 60
INPUT_Y   = H - 55
INPUT_H   = 42
SIDE_X    = W - SIDEBAR_W + 10

# --- Rum ---
rooms = {
    "start": {
        "name": "???",
        "description": (
            "Skovens tilstedeværelse er overvældende."
            " Uendelig stilhed hænger tungt mellem stammerne."
            " En usyndelig uro vibrerer gennem skoven."
            " Mod syd forsætter skovens mørke."
        ),
        "exits": {"syd": "busken"},
        "items": [],
        "enemy": None,
        "puzzle": None,
    },
    "busken": {
        "name": "???",
        "description": (
            "Træerne forsætter stadig omkring dig, omfagnende. "
            "Skovbunden suger om fødderne som en levende, fugtig svamp, og den tunge lugt af muld hænger i luften. "
            "Mellem de krogede rødder står en busk, hvis bær glimter svagt som om de opsuger det sparsomme lys. "
            "Stilheden omkring dig føles ikke naturlig, men afventende, som om noget lytter."
        ),
        "exits": {"nord": "start", "syd": "søen", "øst": "kirke"},
        "items": ["pulsende bær"],
        "enemy": None,
        "puzzle": None,
    },
    "søen": {
        "name": "???",
        "description": (
            "Søen lå foran dig som et sort, stille sår i landskabet, uden krusninger, uden liv. "
            "Vandet var uklart, tykt, og lige under overfladen drev døde dyr og andre forvredne rester, som om søen nægtede at give slip på dem. "
            "En rådden lugt hang i luften, tung nok til at klistre sig til huden. Og et øjeblik virkede det, som om noget nede i dybet trak vejret. "
            "Der er ikke meget at se."
        ),
        "exits": {"nord": "busken"},
        "items": [],
        "enemy": None,
        "puzzle": None,
    },
    "kirke": {
        "name": "Kirke?",
        "description": (
            "Kirken rejste sig som en stenfast gigant, mørk og ubevægelig mod den døde himmel. "
            "Spirene rakte op i himlen, som om de famlede efter noget skjult bag skyerne. Ingen lyd, ingen fugle, kun en trykkende stilhed, der føltes som et blik rettet mod dig. "
            "Udgangen mod vest fører tilbage til busken. "
            "Der er en åbning i træerne mod nord, der følger langs kirkens side."
        ),
        "exits": {"vest": "busken", "nord": "våben", "øst": "indgang"},
        "items": [],
        "enemy": None,
        "puzzle": None,
    },
    "våben": {
        "name": "Langs kirken?",
        "description": (
            "Rustningen stod udenfor kirken som en tavs vogter, stivnet i en positur, der ikke længere gav mening. "
            "Sværdet hang i dens greb, som om hånden stadig nægtede at give slip. "
            "Kulden omkring den var forkert, tung som et åndedrag der ikke kom fra dig. "
            "På rustningens bryst er ridset en indskrift. "
            "Du kan vende mod syd for at se kirken igen."
        ),
        "exits": {"syd": "kirke"},
        "items": ["Rusten Sværd"],
        "enemy": None,
        "puzzle": {
            "id": "sværd_puzzle",
            "løst": False,
            "hint": (
                "Indskriften lyder: 'Jeg er en ridder uden sværd og uden skjold, selvom jeg selv bliver kaldt for en ganger. "
                "Jeg går aldrig lige ud som mine bønder, men hopper i vinkler, som ingen andre kender. "
                "Jeg kan springe over mure og hære, og lande på et felt af en anden farve. Jeg er sort eller hvid, men bløder aldrig.'"
            ),
            "svar": ["en springer", "springer", "hest", "en hest"],
            "belønning": "Rustningens greb løsner sig. Sværdet er dit at tage!",
            "blokerer_item": "Rusten Sværd",
        },
    },
    "indgang": {
        "name": "Indgang til kirke?",
        "description": (
            "Indgangen gabede som en mørk sprække i den stenfaste gigant, en åbning der ikke burde være der. "
            "Trinnene foran døren var slidte, som om utallige fødder var forsvundet ind — men ingen var kommet ud igen. "
            "Den tunge portal stod på klem, som om nogen lige havde passeret, og kulden derfra føltes levende. "
            "Åbingen kalder dig."
        ),
        "exits": {"vest": "kirke", "øst": "indenfor"},
        "items": [],
        "enemy": None,
        "puzzle": None,
    },
    "indenfor": {
        "name": "Inde i kirken.",
        "description": (
            "Mørket slugte dig i det øjeblik, du trådte ind. Luften var tung og kold, som om den havde stået stille i århundreder. "
            "De høje hvælvinger forsvandt op i et sort rum, hvor intet lys nåede, og hvert skridt sendte en hul genlyd gennem tomheden. "
            "Et sted dybt inde i kirken lød en svag raslen, som om noget gammelt var begyndt at røre på sig. "
            "Små trapper fører op af, mod syd. "
            "Der er en massiv trædør mod øst. "
            "En mindre korridor fører mod nord."
        ),
        "exits": {"syd": "vindue", "øst": "rotte", "vest": "indgang", "nord": "kiste"},
        "items": [],
        "enemy": None,
        "puzzle": None,
    },
    "vindue": {
        "name": "Sten trapperne",
        "description": (
            "Rummet åbnede sig med en smal stentrappe, der snoede sig opad som en kold, grå slange. "
            "Øverst ventede et enormt vindue, hvor lyset faldt ind i skarpe striber. "
            "Udenfor lå skoven og den mørke sø, stille som om de lyttede. "
            "Et svagt vindpust fik støvet til at danse, som om nogen lige var gået forbi dig. "
            "Du kan vende ned af trapperne mod nord."
        ),
        "exits": {"nord": "indenfor"},
        "items": [],
        "enemy": None,
        "puzzle": None,
    },
    "kiste": {
        "name": "Tomt lager-rum",
        "description": (
            "Rummet var lavt og klaustrofobisk, og midt på gulvet stod en tung kiste dækket af et tyndt lag aske. "
            "Låget var en anelse på klem, som om nogen havde åbnet det i hast. "
            "Bag kisten førte en smal, mørk gang videre ind i kirken, og kulden derfra føltes som en advarsel. "
            "Noget derinde trak sig langsomt tilbage. "
            "Der er en hul trappe der fører langt, langt ned af. Gå mod øst."
        ),
        "exits": {"syd": "indenfor", "øst": "trappe ned"},
        "items": ["Sølv Amulet"],
        "enemy": None,
        "puzzle": None,
    },
    "rotte": {
        "name": "Kirkesalen",
        "description": (
            "Kirkesalen åbnede sig i et enormt rum, bænkerækkerne strakte sig ud i mørket som forladte ribben. "
            "Alteret stod badet i et blegt, unaturligt lys, og der var mærker i gulvet, som om noget tungt var blevet trukket hen over stenene. "
            "Luften var tyk af røgelse, men du kunne ikke finde kilden. "
            "Noget derinde trak sig langsomt tilbage. "
            "Og selvom rummet var tomt, føltes det, som om nogen sad og betragtede dig fra et sted, du ikke kunne se."
        ),
        "exits": {"vest": "indenfor"},
        "items": [],
        "enemy": {
            "navn": "en kæmpe rotte",
            "hp": 20,
            "max_hp": 20,
            "angreb": 10,
            "alive": True,
        },
        "puzzle": None,
    },
    "trappe ned": {
        "name": "Trappe ned",
        "description": (
            "Trapperne snoede sig ned i mørket, hvor lyset var blevet et blegt, unaturligt skær. "
            "Hvert skridt sendte en hul genlyd gennem tomheden, og kulden derfra føltes som en advarsel. "
            "Et sted dybt nede lød en svag raslen, som om noget gammelt var begyndt at røre på sig. "
            "Vejen videre fører mod øst. Du kan vende tilbage mod vest."
        ),
        "exits": {"øst": "slut", "vest": "kiste"},
        "items": [],
        "enemy": None,
        "puzzle": None,
    },
    "slut": {
        "name": "???",
        "description": (
            "Rummet åbnede sig i et enormt kammer. Der lå døde soldater spredt over gulvet, deres rustninger og våben dækket af støv og aske. "
            "Alteret stod badet i et blegt, unaturligt mørke, og der var mærker i gulvet, som om noget tungt var blevet trukket hen over stenene. "
            "Luften var tyk af røg, og en følelse af fortvivlelse hang tungt i atmosfæren. "
        ),
        "exits": {},
        "items": [],
        "enemy": {
            "navn": "en ukendt skikkelse",
            "hp": 999,
            "max_hp": 999,
            "angreb": 999,
            "alive": True,
        },
        "puzzle": None,
    },
}

# --- Spiller ---
player = {
    "rum": "start",
    "hp": 50,
    "max_hp": 50,
    "angreb": 6,
    "inventory": [],
}

# --- Kampstatus ---
combat_state = {
    "active": False,
    "turn": "player",
    "last_action": None,
    "message": "",
    "message_timer": 0,
    "message_queue": [],
    "player_defending": False,
    "enemy_defending": False,
    "selected_button": 0,
    "animation_timer": 0,
    "damage_dealt": 0,
    # Skade-visning
    "player_damage_flash": 0,   # ms tilbage at vise spillers skade-tal
    "player_damage_value": 0,
    "enemy_damage_flash": 0,    # ms tilbage at vise fjendens skade-tal
    "enemy_damage_value": 0,
    "last_enemy_name": "",      # bruges på sejr-skærmen
    "shadow_has_struck": False, # Skyggens første slag er faldet
    "amulet_phase": False,      # Amuletten er ved at skinne
}

# --- Minikortspositioner (alle rum inkluderet) ---
ROOM_POSITIONS = {
    "start":      (0, 1),
    "busken":     (0, 2),
    "søen":       (0, 3),
    "kirke":      (1, 2),
    "våben":      (1, 1),
    "indgang":    (2, 2),
    "indenfor":   (3, 2),
    "kiste":      (3, 1),
    "vindue":     (3, 3),
    "rotte":      (4, 2),
    "trappe ned": (4, 1),
    "slut":       (5, 1),
}
visited_rooms = set()

# ─── Hjælpefunktioner ────────────────────────────────────────────────────────

def current_room():
    return rooms[player["rum"]]

def wrap(text, width=62):
    return textwrap.wrap(text, width) or [""]


def make_short_description(text, width=120):
    text = text.strip()
    if not text:
        return ""
    sentences = re.split(r'(?<=[.!?])\s+', text)
    if sentences:
        first = sentences[0].strip()
        if len(first) <= width:
            return first
    return textwrap.shorten(text, width=width, placeholder="...")


def get_room_description(room, detail=False, revisit=False):
    if detail:
        return room.get("detail", room["description"])
    if revisit:
        if "revisit_description" in room:
            return room["revisit_description"]
        short = room.get("short_description") or make_short_description(room["description"])
        return f"Du er tilbage. {short}"
    return room.get("short_description") or make_short_description(room["description"])


log_lines = []

def log(text, color=TEXT):
    for line in wrap(text):
        log_lines.append((line, color))

def log_sep():
    log_lines.append(("─" * 62, BORDER))

def describe_room():
    r = current_room()
    first_visit = player["rum"] not in visited_rooms
    visited_rooms.add(player["rum"])
    log_sep()
    log(f"[ {r['name']} ]", ACCENT)
    log(get_room_description(r, detail=False, revisit=not first_visit))
    if r["items"]:
        log("Du ser: " + ", ".join(r["items"]), GOLD)
    if r["enemy"] and r["enemy"]["alive"]:
        log(f"⚠  En {r['enemy']['navn']} er her!", RED)
    exits = ", ".join(r["exits"].keys())
    log(f"Udgange: {exits}", DIM_TEXT)

# ─── Kommandoer ──────────────────────────────────────────────────────────────

def cmd_gå(args):
    if not args:
        log("Gå hvor? (nord/syd/øst/vest)", DIM_TEXT)
        return
    retning = args[0]
    r = current_room()
    if r["enemy"] and r["enemy"]["alive"]:
        log(f"{r['enemy']['navn']} blokerer vejen! Du må slås først.", RED)
        return
    if r["puzzle"] and not r["puzzle"]["løst"] and r["puzzle"].get("blokerer") == retning:
        log("Vejen er spærret.", RED)
        log(r["puzzle"]["hint"], GOLD)
        return
    if retning in r["exits"]:
        player["rum"] = r["exits"][retning]
        describe_room()
    else:
        log("Du kan ikke gå den vej.", DIM_TEXT)

def cmd_tag(args):
    if not args:
        log("Tag hvad?", DIM_TEXT)
        return
    item = " ".join(args)
    r = current_room()
    if not r["items"]:
        log(f"Der er ingen '{item}' her.", DIM_TEXT)
        return
    matches = [i for i in r["items"] if item.lower() in i.lower()]
    if matches:
        picked = matches[0]
        p = r.get("puzzle")
        if p and not p["løst"] and p.get("blokerer_item", "").lower() == picked.lower():
            log("Du kan ikke tage det endnu.", RED)
            log(p["hint"], GOLD)
            return
        if "bær" in picked.lower():
            for _ in range(3):
                player["inventory"].append(picked)
            log(f"Du tager 3x {picked}.", GREEN)
        else:
            player["inventory"].append(picked)
            log(f"Du tager {picked}.", GREEN)
        r["items"].remove(picked)
    else:
        log(f"Der er ingen '{item}' her.", DIM_TEXT)

def cmd_drop(args):
    if not args:
        log("Drop hvad?", DIM_TEXT)
        return
    item = " ".join(args)
    matches = [i for i in player["inventory"] if item.lower() in i.lower()]
    if matches:
        dropped = matches[0]
        player["inventory"].remove(dropped)
        current_room()["items"].append(dropped)
        log(f"Du smider {dropped}.", DIM_TEXT)
    else:
        log(f"Du har ingen '{item}'.", DIM_TEXT)

def cmd_inventory(_):
    if player["inventory"]:
        log("Du bærer: " + ", ".join(player["inventory"]), GOLD)
    else:
        log("Din rygsæk er tom.", DIM_TEXT)

def cmd_brug(args):
    if not args:
        log("Brug hvad?", DIM_TEXT)
        return
    item = " ".join(args)
    matches = [i for i in player["inventory"] if item.lower() in i.lower()]
    if matches:
        used_item = matches[0]
        if "bær" in used_item.lower():
            if player["hp"] >= player["max_hp"]:
                log("Du har allerede fuld liv. Du kan ikke spise flere bær.", DIM_TEXT)
                return
            heal_amount = 20
            old_hp = player["hp"]
            player["hp"] = min(player["hp"] + heal_amount, player["max_hp"])
            actual_heal = player["hp"] - old_hp
            player["inventory"].remove(used_item)
            log(f"Du spiser {used_item} og genopfrisker {actual_heal} HP!", GREEN)
        else:
            log(f"Du kan ikke bruge {used_item} på den måde.", DIM_TEXT)
    else:
        log(f"Du har ingen '{item}'.", DIM_TEXT)

def cmd_kig(_):
    r = current_room()
    log_sep()
    log(f"[ {r['name']} ]", ACCENT)
    log(get_room_description(r, detail=True))
    if r["items"]:
        log("Du ser: " + ", ".join(r["items"]), GOLD)
    if r["enemy"] and r["enemy"]["alive"]:
        log(f"⚠  En {r['enemy']['navn']} er her!", RED)
    exits = ", ".join(r["exits"].keys())
    log(f"Udgange: {exits}", DIM_TEXT)

def cmd_undersøg(args):
    if not args:
        log("Undersøg hvad?", DIM_TEXT)
        return
    target = " ".join(args)
    r = current_room()
    room_items = r["items"] or []
    all_items = room_items + player["inventory"]
    match = next((i for i in all_items if target.lower() in i.lower()), None)
    if match:
        descs = {
            "pulsende bær":  "Bærene er røde, og pulser svagt i hånden på dig — de ser nogenlunde spiselige ud.",
            "rusten sværd":  "Et gammelt sværd dækket af rust. Måske det kan bruges?",
            "sølv amulet":   "En kold sølv amulet formet som en slange der bider sig selv i halen. Den føles tung af magi.",
            "gammel bog":    "Bogen er skrevet på et ukendt sprog. Du forstår ingenting.",
            "sværd":         "Et skarpt sværd med runer langs klingen.",
            "guldkrone":     "En strålende guldkrone. Du har klaret det!",
        }
        key = next((k for k in descs if k in match.lower()), None)
        log(descs[key] if key else f"Du ser nærmere på {match}. Intet særligt.")
    else:
        log(f"Du ser ikke '{target}' her.", DIM_TEXT)

def cmd_angrib(args):
    r = current_room()
    enemy = r.get("enemy")
    if not enemy or not enemy["alive"]:
        log("Der er ingen at angribe her.", DIM_TEXT)
        return
    combat_state["active"]           = True
    combat_state["turn"]             = "player"
    combat_state["last_action"]      = None
    combat_state["message"]          = ""
    combat_state["message_queue"]    = []
    combat_state["message_timer"]    = 0
    combat_state["player_defending"] = False
    combat_state["enemy_defending"]  = False
    combat_state["selected_button"]  = 0
    combat_state["shadow_has_struck"]= False
    combat_state["amulet_phase"]     = False

def cmd_escape(args):
    pg.quit()
    sys.exit()

def cmd_svar(args):
    r = current_room()
    p = r.get("puzzle")
    if not p or p["løst"]:
        log("Der er intet puslespil at besvare her.", DIM_TEXT)
        return
    if not args:
        log("Svar hvad? Skriv: svar <dit svar>", DIM_TEXT)
        return
    guess = " ".join(args).lower().strip()
    if guess in [s.lower() for s in p["svar"]]:
        p["løst"] = True
        log(p["belønning"], GREEN)
    else:
        log("Det er ikke det rigtige svar.", RED)

def cmd_hjælp(_):
    log_sep()
    log("Kommandoer:", ACCENT)
    log("  gå <retning>       – Bevæg dig", DIM_TEXT)
    log("  tag <genstand>     – Tag en genstand", DIM_TEXT)
    log("  drop <genstand>    – Smid en genstand", DIM_TEXT)
    log("  brug <genstand>    – Brug en genstand", DIM_TEXT)
    log("  undersøg <ting>    – Undersøg noget", DIM_TEXT)
    log("  angrib             – Angrib fjenden i rummet", DIM_TEXT)
    log("  svar <svar>        – Besvar et puslespil", DIM_TEXT)
    log("  inventory          – Vis din rygsæk", DIM_TEXT)
    log("  kig                – Beskriv rummet igen", DIM_TEXT)
    log("  Escape             – Afslut spillet", DIM_TEXT)
    log_sep()

COMMANDS = {
    "gå": cmd_gå, "ga": cmd_gå,
    "tag": cmd_tag, "pick": cmd_tag,
    "drop": cmd_drop, "smid": cmd_drop,
    "inventory": cmd_inventory, "i": cmd_inventory, "inv": cmd_inventory,
    "kig": cmd_kig, "look": cmd_kig, "l": cmd_kig,
    "undersøg": cmd_undersøg, "undersog": cmd_undersøg, "examine": cmd_undersøg,
    "angrib": cmd_angrib, "attack": cmd_angrib, "kamp": cmd_angrib,
    "brug": cmd_brug, "use": cmd_brug,
    "svar": cmd_svar,
    "hjælp": cmd_hjælp, "help": cmd_hjælp, "?": cmd_hjælp,
    "escape": cmd_escape, "quit": cmd_escape,
    
}

def handle_command(raw):
    parts = raw.strip().split()
    if not parts:
        return
    verb = parts[0].lower()
    args = parts[1:]
    log(f"> {raw}", ACCENT)
    if verb in COMMANDS:
        COMMANDS[verb](args)
    else:
        log(f"Forstår ikke '{verb}'. Skriv 'hjælp' for kommandoliste.", DIM_TEXT)

SCROLL_OFFSET = 0
LINE_H        = 22
VISIBLE_LINES = LOG_H // LINE_H

# ─── Kampsystem ──────────────────────────────────────────────────────────────

def get_weapon_damage():
    return 4 if any("sværd" in i.lower() for i in player["inventory"]) else 0

def queue_message(msg, duration_ms=2000):
    combat_state["message_queue"].append({"text": msg, "timer": duration_ms})

def calculate_damage(attacker_attack, defender_defending):
    base = attacker_attack
    if defender_defending:
        base = int(base * 0.7)
    variance = int(base * 0.2)
    return max(1, base + random.randint(-variance, variance))

def is_shadow_fight():
    """Er vi i kampen mod skyggen/skikkelsen?"""
    r = current_room()
    enemy = r.get("enemy")
    return enemy and ("skikkelse" in enemy["navn"].lower() or "skygge" in enemy["navn"].lower())

def has_amulet():
    return any("amulet" in i.lower() for i in player["inventory"])

def perform_enemy_turn():
    global game_screen, end_timer
    r = current_room()
    enemy = r.get("enemy")
    if not enemy or not enemy["alive"]:
        return

    # ── Scripted slutkamp ──────────────────────────────────────────
    if is_shadow_fight():
        if not combat_state["shadow_has_struck"]:
            # Første slag: dæk spilleren til 1 HP, og vis den faktiske skade
            actual_damage = max(0, player["hp"] - 1)
            combat_state["shadow_has_struck"] = True
            player["hp"] = max(1, player["hp"] - actual_damage)
            combat_state["player_damage_value"] = actual_damage
            combat_state["player_damage_flash"] = 1800
            if actual_damage > 0:
                play_random_sound(enemy_attack_sounds)
                play_sound(hurt_sound)
            queue_message(f"Skikkelsen rækker ud og rammer dig for {actual_damage} skade!", 3000)
            if actual_damage > 0:
                queue_message("Du vakler... kun 1 HP tilbage.", 3000)
            combat_state["animation_timer"]  = 6500
            combat_state["turn"]             = "player"
            combat_state["player_defending"] = False
            combat_state["last_action"]      = None
            return
        else:
            # Andet slag og frem: tjek om spilleren har amuletten
            if has_amulet():
                # Amuletten aktiveres automatisk — ingen skade
                combat_state["amulet_phase"] = True
                queue_message("Amuletten begynder at dirre i hånden på dig — kold som is.", 3000)
                queue_message("Den løsner sig fra dit greb og begynder langsomt at svæve foran dig.", 3000)
                queue_message("Et blændende hvidt lys bryder frem fra slangens øjne.", 3000)
                queue_message("Skikkelsen skriger og trækker sig tilbage...", 3000)
                queue_message("Lyset gennemtrænger mørket. Skikkelsen opløses!", 3000)

                enemy["hp"] = 0
                enemy["alive"] = False
                combat_state["active"] = False
                victory_enemy_name_ref = enemy["navn"]
                globals()["victory_enemy_name"] = victory_enemy_name_ref
                end_timer = 9500   # kortere ventetid på alle beskeder
                game_screen = "winning"
                log("Skikkelsen er besejret af amuletens lys!", GREEN)
                return
            else:
                # Ingen amulet — spilleren dør
                damage = player["hp"]
                player["hp"] = 0
                combat_state["player_damage_value"] = damage
                combat_state["player_damage_flash"] = 1800
                play_sound(death_sound)
                queue_message("Skikkelsen løfter hånden... mørket sluger dig.", 3000)
                queue_message("Du har intet at stå imod med.", 2500)
                queue_message("Du er besejret...", 2500)
                combat_state["active"] = False
                end_timer = 8000
                game_screen = "dying"
                return

    # ── Normal kamp ────────────────────────────────────────────────
    if random.random() < 0.7:
        play_random_sound(enemy_attack_sounds)
        combat_state["enemy_defending"] = False
        damage = calculate_damage(enemy["angreb"], combat_state["player_defending"])
        player["hp"] -= damage
        combat_state["damage_dealt"] = damage
        combat_state["player_damage_value"] = damage
        combat_state["player_damage_flash"] = 1800
        play_sound(hurt_sound)
        queue_message(f"{enemy['navn']} angriber dig for {damage} skade!", 2500)
    else:
        combat_state["enemy_defending"] = True
        queue_message(f"{enemy['navn']} tager en forsvarsposition!", 2500)
        combat_state["damage_dealt"] = 0
    if player["hp"] <= 0:
        player["hp"] = 0
        play_sound(death_sound)
        queue_message("Du er besejret...", 2500)
        combat_state["active"] = False
        end_timer = 3000
        game_screen = "dying"
    else:
        combat_state["animation_timer"]  = 2500
        combat_state["turn"]             = "player"
        combat_state["player_defending"] = False
        combat_state["last_action"]      = None

def perform_player_attack():
    global game_screen, victory_enemy_name, end_timer
    r = current_room()
    enemy = r.get("enemy")
    if not enemy or not enemy["alive"]:
        return

    # ── Skygge-kamp: angreb gør ingen skade ───────────────────────
    if is_shadow_fight():
        play_sound(shadow_miss_sound)
        queue_message("Dit angreb går lige igennem skikkelsen. Den er ikke af denne verden!", 2800)
        combat_state["turn"]            = "enemy"
        combat_state["animation_timer"] = 2800
        return

    play_random_sound(player_attack_sounds)

    # ── Normal kamp ────────────────────────────────────────────────
    weapon_bonus = get_weapon_damage()
    damage = calculate_damage(player["angreb"] + weapon_bonus, combat_state["enemy_defending"])
    enemy["hp"] -= damage
    combat_state["damage_dealt"] = damage
    combat_state["enemy_damage_value"] = damage
    combat_state["enemy_damage_flash"] = 1800
    if weapon_bonus > 0:
        queue_message(f"Du angriber med sværd for {damage} skade!", 2500)
    else:
        queue_message(f"Du angriber for {damage} skade!", 2500)
    if enemy["hp"] <= 0:
        enemy["alive"] = False
        queue_message(f"{enemy['navn']} falder til gulvet!", 2500)
        combat_state["active"] = False
        victory_enemy_name = enemy["navn"]
        end_timer = 3000
        game_screen = "winning"
        log(f"{enemy['navn']} besejret! Vejen er fri!", GREEN)
    else:
        combat_state["turn"]            = "enemy"
        combat_state["animation_timer"] = 2500

def perform_player_defend():
    combat_state["player_defending"] = True
    queue_message("Du tager en forsvarsposition!", 2500)
    combat_state["turn"]            = "enemy"
    combat_state["animation_timer"] = 2500

# ─── Tegning ─────────────────────────────────────────────────────────────────

def draw_combat():
    """Pokémon-stil kampskærm"""
    pg.draw.rect(screen, LOG_BG, (LOG_X, LOG_Y, LOG_W, LOG_H), border_radius=6)
    pg.draw.rect(screen, BORDER, (LOG_X, LOG_Y, LOG_W, LOG_H), 1, border_radius=6)

    r = current_room()
    enemy = r.get("enemy")
    if not enemy:
        return

    # --- Fjende (øverst højre) ---
    enemy_sprite_w, enemy_sprite_h = 220, 220
    enemy_x = LOG_X + LOG_W - enemy_sprite_w - 20
    enemy_y = LOG_Y + 70

    # Vælg det rigtige fjendebillede baseret på navn
    if "skikkelse" in enemy["navn"].lower() or "skygge" in enemy["navn"].lower():
        chosen_enemy_img = shadow_img
    else:
        chosen_enemy_img = enemy_img

    if chosen_enemy_img:
        screen.blit(chosen_enemy_img, (enemy_x, enemy_y))
    else:
        pg.draw.rect(screen, (50, 20, 20), (enemy_x, enemy_y, enemy_sprite_w, enemy_sprite_h), border_radius=3)
        pg.draw.rect(screen, RED,          (enemy_x, enemy_y, enemy_sprite_w, enemy_sprite_h), 2, border_radius=3)
        t = FONT.render("[ENEMY IMAGE]", True, BORDER)
        screen.blit(t, t.get_rect(center=(enemy_x + enemy_sprite_w//2, enemy_y + enemy_sprite_h//2)))

    screen.blit(FONT_BOLD.render(enemy["navn"].title(), True, RED), (enemy_x, LOG_Y + 20))
    screen.blit(FONT.render(f"HP: {enemy['hp']}/{enemy['max_hp']}", True, RED), (enemy_x, LOG_Y + 37))

    hp_bar_w = enemy_sprite_w
    e_ratio  = max(0, enemy["hp"] / enemy["max_hp"])
    pg.draw.rect(screen, (60,30,30), (enemy_x, LOG_Y+55, hp_bar_w, 6), border_radius=2)
    pg.draw.rect(screen, RED,        (enemy_x, LOG_Y+55, int(hp_bar_w*e_ratio), 6), border_radius=2)

    if combat_state["enemy_defending"]:
        screen.blit(FONT.render("⛔ FORSVARING", True, GOLD), (enemy_x+5, enemy_y+enemy_sprite_h+5))

    # Skade-tal på fjenden
    if combat_state["enemy_damage_flash"] > 0:
        alpha = min(255, int(255 * combat_state["enemy_damage_flash"] / 1800))
        dmg_font = pg.font.SysFont("Courier New", 28, bold=True)
        dmg_surf = dmg_font.render(f"-{combat_state['enemy_damage_value']}", True, RED)
        dmg_surf.set_alpha(alpha)
        offset_y = int((1800 - combat_state["enemy_damage_flash"]) / 1800 * 40)
        screen.blit(dmg_surf, dmg_surf.get_rect(center=(enemy_x + enemy_sprite_w//2,
                                                          enemy_y + enemy_sprite_h//2 - offset_y)))

    # --- Spiller (nederst venstre) ---
    player_sprite_w, player_sprite_h = 180, 180
    player_x = LOG_X + 20
    player_y = LOG_Y + LOG_H - player_sprite_h - 110

    if player_img:
        screen.blit(player_img, (player_x, player_y))
    else:
        pg.draw.rect(screen, (30,20,50), (player_x, player_y, player_sprite_w, player_sprite_h), border_radius=3)
        pg.draw.rect(screen, ACCENT,     (player_x, player_y, player_sprite_w, player_sprite_h), 2, border_radius=3)
        t = FONT.render("[PLAYER IMG]", True, BORDER)
        screen.blit(t, t.get_rect(center=(player_x+player_sprite_w//2, player_y+player_sprite_h//2)))

    screen.blit(FONT_BOLD.render("Spiller", True, ACCENT), (player_x, player_y+player_sprite_h+5))
    hp_ratio = max(0, player["hp"] / player["max_hp"])
    screen.blit(FONT.render(f"HP: {player['hp']}/{player['max_hp']}", True, GREEN),
                (player_x, player_y+player_sprite_h+22))
    pg.draw.rect(screen, (60,30,30),
                 (player_x, player_y+player_sprite_h+40, player_sprite_w, 6), border_radius=2)
    pg.draw.rect(screen, GREEN if hp_ratio > 0.3 else RED,
                 (player_x, player_y+player_sprite_h+40, int(player_sprite_w*hp_ratio), 6), border_radius=2)

    if combat_state["player_defending"]:
        screen.blit(FONT.render("⛔ FORSVARING", True, GOLD), (player_x+5, player_y-20))

    # Skade-tal på spilleren
    if combat_state["player_damage_flash"] > 0:
        alpha = min(255, int(255 * combat_state["player_damage_flash"] / 1800))
        dmg_font = pg.font.SysFont("Courier New", 28, bold=True)
        dmg_surf = dmg_font.render(f"-{combat_state['player_damage_value']}", True, RED)
        dmg_surf.set_alpha(alpha)
        offset_y = int((1800 - combat_state["player_damage_flash"]) / 1800 * 40)
        screen.blit(dmg_surf, dmg_surf.get_rect(center=(player_x + player_sprite_w//2,
                                                          player_y + player_sprite_h//2 - offset_y)))

    # --- Amulet-skinne-effekt ---
    if combat_state["amulet_phase"]:
        import math
        pulse = abs(math.sin(pg.time.get_ticks() / 150)) # 0–1 pulserende
        glow_alpha = int(80 + 120 * pulse)
        glow_surf = pg.Surface((LOG_W, LOG_H), pg.SRCALPHA)
        glow_surf.fill((255, 220, 80, glow_alpha))
        screen.blit(glow_surf, (LOG_X, LOG_Y))
        # Stråler fra midten
        cx = LOG_X + LOG_W // 2
        cy = LOG_Y + LOG_H // 2
        ray_len = int(180 + 60 * pulse)
        for angle in range(0, 360, 30):
            rad = math.radians(angle)
            ex = int(cx + math.cos(rad) * ray_len)
            ey = int(cy + math.sin(rad) * ray_len)
            ray_surf = pg.Surface((LOG_W, LOG_H), pg.SRCALPHA)
            pg.draw.line(ray_surf, (255, 220, 80, int(60 * pulse)), (cx - LOG_X, cy - LOG_Y), (ex - LOG_X, ey - LOG_Y), 2)
            screen.blit(ray_surf, (LOG_X, LOG_Y))
        amulet_font = pg.font.SysFont("Courier New", 26, bold=True)
        amulet_text = amulet_font.render("✦ AMULETTEN SKINNER ✦", True, GOLD)
        amulet_text.set_alpha(int(180 + 75 * pulse))
        screen.blit(amulet_text, amulet_text.get_rect(center=(LOG_X + LOG_W // 2, LOG_Y + LOG_H // 2 - 20)))

    # --- Besked-boks (midten) ---
    msg_box_y = LOG_Y + 340
    msg_box_h = 80
    pg.draw.rect(screen, (25,18,40), (LOG_X+15, msg_box_y, LOG_W-30, msg_box_h), border_radius=4)
    pg.draw.rect(screen, BORDER,     (LOG_X+15, msg_box_y, LOG_W-30, msg_box_h), 1, border_radius=4)

    center_x = LOG_X + 15 + (LOG_W-30)//2
    if combat_state["message"]:
        for i, line in enumerate(wrap(combat_state["message"], 60)[:3]):
            t = FONT.render(line, True, ACCENT)
            screen.blit(t, t.get_rect(center=(center_x, msg_box_y+10+i*20)))
    else:
        t = FONT.render("Venter på handling...", True, DIM_TEXT)
        screen.blit(t, t.get_rect(center=(center_x, msg_box_y+25)))

    # --- Knapper (nederst, centreret) ---
    btn_w, btn_h, btn_spacing = 180, 48, 15
    total_w     = btn_w*2 + btn_spacing
    btn_start_x = LOG_X + (LOG_W - total_w)//2
    btn_y       = LOG_Y + LOG_H - 65

    if not hasattr(draw_combat, "button_rects"):
        draw_combat.button_rects = {}

    for i, (label, idx) in enumerate([("ANGRIB", 0), ("FORSVARER", 1)]):
        bx = btn_start_x + i*(btn_w+btn_spacing)
        is_sel   = (combat_state["selected_button"] == idx)
        btn_col  = ACCENT if is_sel else BORDER
        pg.draw.rect(screen, (40,30,60), (bx, btn_y, btn_w, btn_h), border_radius=3)
        pg.draw.rect(screen, btn_col,    (bx, btn_y, btn_w, btn_h), 3 if is_sel else 1, border_radius=3)
        t = FONT_BOLD.render(label, True, btn_col)
        screen.blit(t, t.get_rect(center=(bx+btn_w//2, btn_y+btn_h//2)))
        draw_combat.button_rects[idx] = (bx, btn_y, btn_w, btn_h)

    # --- Tur-indikator ---
    turn_label = "SPILLER" if combat_state["turn"] == "player" else "FJENDE"
    screen.blit(FONT.render(f"Tur: {turn_label}", True, ACCENT), (LOG_X+20, LOG_Y+95))


def draw_game_over():
    """Rød, dramatisk Game Over-skærm"""
    # Mørk rød overlay
    overlay = pg.Surface((W, H), pg.SRCALPHA)
    overlay.fill((60, 0, 0, 210))
    screen.blit(overlay, (0, 0))

    cx = W // 2

    # Stor titel
    big_font   = pg.font.SysFont("Courier New", 72, bold=True)
    small_font = pg.font.SysFont("Courier New", 22)
    tiny_font  = pg.font.SysFont("Courier New", 17)

    title_surf = big_font.render("DU ER DØD", True, RED)
    screen.blit(title_surf, title_surf.get_rect(center=(cx, H//2 - 100)))

    # Dekorativ linje
    pg.draw.line(screen, RED, (cx - 260, H//2 - 50), (cx + 260, H//2 - 50), 2)

    sub_surf = small_font.render("Mørket slugte dig.", True, (200, 120, 120))
    screen.blit(sub_surf, sub_surf.get_rect(center=(cx, H//2 - 20)))

    hp_surf = small_font.render(f"Du faldt med {player['hp']} HP tilbage.", True, DIM_TEXT)
    screen.blit(hp_surf, hp_surf.get_rect(center=(cx, H//2 + 20)))

    hint_surf = tiny_font.render("Tryk ENTER for at afslutte  ·  ESC for at lukke", True, DIM_TEXT)
    screen.blit(hint_surf, hint_surf.get_rect(center=(cx, H//2 + 80)))


def draw_victory():
    """Gylden sejr-skærm"""
    overlay = pg.Surface((W, H), pg.SRCALPHA)
    overlay.fill((10, 40, 10, 200))
    screen.blit(overlay, (0, 0))

    cx = W // 2

    big_font   = pg.font.SysFont("Courier New", 64, bold=True)
    small_font = pg.font.SysFont("Courier New", 22)
    tiny_font  = pg.font.SysFont("Courier New", 17)

    title_surf = big_font.render("SEJR!", True, GOLD)
    screen.blit(title_surf, title_surf.get_rect(center=(cx, H//2 - 110)))

    pg.draw.line(screen, GOLD, (cx - 220, H//2 - 60), (cx + 220, H//2 - 60), 2)

    name_cap = victory_enemy_name.title() if victory_enemy_name else "Fjenden"
    sub_surf = small_font.render(f"{name_cap} er besejret!", True, GREEN)
    screen.blit(sub_surf, sub_surf.get_rect(center=(cx, H//2 - 25)))

    hp_surf = small_font.render(f"Du overlevede med {player['hp']} HP.", True, (160, 220, 160))
    screen.blit(hp_surf, hp_surf.get_rect(center=(cx, H//2 + 20)))

    hint_surf = tiny_font.render("Tryk ENTER for at fortsætte  ·  ESC for at lukke", True, DIM_TEXT)
    screen.blit(hint_surf, hint_surf.get_rect(center=(cx, H//2 + 80)))


def draw_log():
    pg.draw.rect(screen, LOG_BG, (LOG_X, LOG_Y, LOG_W, LOG_H), border_radius=6)
    pg.draw.rect(screen, BORDER, (LOG_X, LOG_Y, LOG_W, LOG_H), 1, border_radius=6)
    total   = len(log_lines)
    start   = max(0, total - VISIBLE_LINES - SCROLL_OFFSET)
    end     = max(0, total - SCROLL_OFFSET)
    for i, (line, color) in enumerate(log_lines[start:end]):
        screen.blit(FONT.render(line, True, color), (LOG_X+8, LOG_Y+8+i*LINE_H))

def draw_input(text, cursor_on):
    pg.draw.rect(screen, INPUT_BG, (LOG_X, INPUT_Y, LOG_W, INPUT_H), border_radius=5)
    pg.draw.rect(screen, BORDER,   (LOG_X, INPUT_Y, LOG_W, INPUT_H), 1, border_radius=5)
    display = "> " + text + ("|" if cursor_on else "")
    screen.blit(FONT.render(display, True, ACCENT), (LOG_X+8, INPUT_Y+13))

def draw_sidebar():
    pg.draw.rect(screen, LOG_BG, (SIDE_X-5, LOG_Y, SIDEBAR_W-5, H-LOG_Y-5), border_radius=6)
    pg.draw.rect(screen, BORDER, (SIDE_X-5, LOG_Y, SIDEBAR_W-5, H-LOG_Y-5), 1, border_radius=6)
    y = LOG_Y + 10

    def side_text(txt, color=TEXT, bold=False):
        nonlocal y
        f = FONT_BOLD if bold else FONT
        screen.blit(f.render(txt, True, color), (SIDE_X+2, y))
        y += 20

    side_text("SPILLER", ACCENT, bold=True)
    hp = player["hp"]
    hp_color = GREEN if hp > 15 else (GOLD if hp > 8 else RED)
    side_text(f"HP: {hp}/{player['max_hp']}", hp_color)
    bar_w = SIDEBAR_W - 30
    ratio = max(0, hp / player["max_hp"])
    pg.draw.rect(screen, (50,30,60), (SIDE_X+2, y, bar_w, 10), border_radius=3)
    pg.draw.rect(screen, hp_color,   (SIDE_X+2, y, int(bar_w*ratio), 10), border_radius=3)
    y += 18

    side_text("")
    side_text("LOKATION", ACCENT, bold=True)
    r = current_room()
    for chunk in textwrap.wrap(r["name"], 18):
        side_text(chunk, DIM_TEXT)

    side_text("")
    side_text("UDGANGE", ACCENT, bold=True)
    for ex in r["exits"]:
        side_text(f"  {ex}", DIM_TEXT)

    side_text("")
    side_text("RYGSÆK", ACCENT, bold=True)
    if player["inventory"]:
        for item in player["inventory"]:
            for chunk in textwrap.wrap(item, 18):
                side_text(f"  {chunk}", GOLD)
    else:
        side_text("  (tom)", DIM_TEXT)

    enemy = r.get("enemy")
    if enemy and enemy["alive"]:
        side_text("")
        side_text("FJENDE", RED, bold=True)
        side_text(enemy["navn"], RED)
        e_ratio = enemy["hp"] / enemy["max_hp"]
        pg.draw.rect(screen, (60,20,20), (SIDE_X+2, y, bar_w, 10), border_radius=3)
        pg.draw.rect(screen, RED,        (SIDE_X+2, y, int(bar_w*e_ratio), 10), border_radius=3)
        y += 14
        side_text(f"HP: {enemy['hp']}/{enemy['max_hp']}", RED)

def draw_minimap():
    map_w = SIDEBAR_W - 18
    map_h = min(240, H - LOG_Y - 30)
    map_x = SIDE_X + 2
    map_y = H - map_h - 10
    tile, gap = 28, 16
    title_y      = map_y + 12
    grid_origin_x = map_x + 14
    grid_origin_y = title_y + 26

    pg.draw.rect(screen, LOG_BG, (map_x, map_y, map_w, map_h), border_radius=10)
    pg.draw.rect(screen, BORDER, (map_x, map_y, map_w, map_h), 1, border_radius=10)
    screen.blit(FONT.render("MINIKORT", True, ACCENT), (map_x+14, title_y))

    compass_x = map_x + map_w - 70
    compass_y = title_y + 8
    compass_cx = compass_x + 20
    compass_cy = compass_y + 20
    pg.draw.circle(screen, (30, 30, 40), (compass_cx, compass_cy), 22)
    pg.draw.circle(screen, BORDER, (compass_cx, compass_cy), 22, 1)
    screen.blit(FONT.render("N", True, TEXT), (compass_cx-7, compass_cy-20))
    screen.blit(FONT.render("S", True, TEXT), (compass_cx-7, compass_cy+12))
    screen.blit(FONT.render("W", True, TEXT), (compass_cx-20, compass_cy-4))
    screen.blit(FONT.render("E", True, TEXT), (compass_cx+12, compass_cy-4))
    screen.blit(FONT.render("Kompas", True, GOLD), (compass_x, compass_y + 44))

    visible_rooms = {
        rid for rid in ROOM_POSITIONS
        if rid in visited_rooms or rid == player["rum"]
    }

    room_centers = {}
    for rid in visible_rooms:
        gx, gy = ROOM_POSITIONS[rid]
        room_centers[rid] = (
            grid_origin_x + gx*(tile+gap) + tile//2,
            grid_origin_y + gy*(tile+gap) + tile//2,
        )

    for rid in visible_rooms:
        for target_id in rooms[rid]["exits"].values():
            if target_id in visible_rooms and target_id in room_centers:
                pg.draw.line(screen, (120,110,160), room_centers[rid], room_centers[target_id], 3)

    for rid in visible_rooms:
        gx, gy = ROOM_POSITIONS[rid]
        px = grid_origin_x + gx*(tile+gap)
        py = grid_origin_y + gy*(tile+gap)
        rect = (px, py, tile, tile)
        is_current = rid == player["rum"]
        pg.draw.rect(screen, ACCENT if is_current else (70,70,100), rect, border_radius=6)
        pg.draw.rect(screen, ACCENT if is_current else BORDER, rect,
                     3 if is_current else 1, border_radius=6)

    screen.blit(FONT.render("Kun besøgte rum", True, DIM_TEXT), (map_x+14, map_y+map_h-24))

def draw_title():
    screen.blit(TITLE_FONT.render("✦  TEXT DUNGEON  ✦", True, ACCENT), (LOG_X, 14))

# ─── Start ───────────────────────────────────────────────────────────────────

log("Velkommen til Text Dungeon!", ACCENT)
log("Skriv 'hjælp' for en liste over kommandoer.", DIM_TEXT)
log_sep()
describe_room()

input_text   = ""
cursor_timer = 0
cursor_on    = True
running      = True
game_screen      = "playing"
victory_enemy_name = ""
end_timer        = 0

if __name__ == "__main__":
    while running:
        dt = clock.tick(60)
        cursor_timer += dt
        if cursor_timer > 500:
            cursor_on    = not cursor_on
            cursor_timer = 0

        # Opdater skade-flash timere
        if combat_state["player_damage_flash"] > 0:
            combat_state["player_damage_flash"] = max(0, combat_state["player_damage_flash"] - dt)
        if combat_state["enemy_damage_flash"] > 0:
            combat_state["enemy_damage_flash"] = max(0, combat_state["enemy_damage_flash"] - dt)

        # Nedtælling inden game_over / victory skærm vises
        if game_screen in ("dying", "winning"):
            end_timer -= dt
            if end_timer <= 0:
                if game_screen == "dying":
                    game_screen = "game_over"
                else:
                    game_screen = "victory"

        # Opdater kamptimerere
        if combat_state["active"] or combat_state["message_queue"]:
            if combat_state["active"]:
                combat_state["animation_timer"] -= dt

            if combat_state["message_queue"]:
                combat_state["message_queue"][0]["timer"] -= dt
                if combat_state["message_queue"][0]["timer"] <= 0:
                    combat_state["message_queue"].pop(0)
                if combat_state["message_queue"]:
                    combat_state["message"] = combat_state["message_queue"][0]["text"]
                else:
                    combat_state["message"] = ""

            if (combat_state["active"]
                    and combat_state["animation_timer"] <= 0
                    and combat_state["turn"] == "enemy"
                    and combat_state["last_action"] is not None
                    and not combat_state["message_queue"]):
                perform_enemy_turn()

        for event in pg.event.get():
            if event.type == pg.QUIT:
                running = False

            elif event.type == pg.KEYDOWN:
                if event.key == pg.K_ESCAPE:
                    running = False

                # ── Game Over / Sejr: ENTER ──────────────────────────
                elif game_screen == "game_over":
                    if event.key == pg.K_RETURN:
                        running = False          # afslut spillet

                elif game_screen == "victory":
                    if event.key == pg.K_RETURN:
                        running = False          # afslut spillet efter sejr

                # ── Kamp-kontrol ─────────────────────────────────────
                elif combat_state["active"] or game_screen in ("dying", "winning"):
                    if event.key in (pg.K_LEFT, pg.K_a):
                        combat_state["selected_button"] = 0
                    elif event.key in (pg.K_RIGHT, pg.K_d):
                        combat_state["selected_button"] = 1
                    elif event.key in (pg.K_RETURN, pg.K_SPACE):
                        if combat_state["turn"] == "player":
                            if combat_state["selected_button"] == 0:
                                combat_state["last_action"]      = "attack"
                                perform_player_attack()
                                combat_state["player_defending"] = False
                                combat_state["animation_timer"]  = 40
                            elif combat_state["selected_button"] == 1:
                                combat_state["last_action"] = "defend"
                                perform_player_defend()

                # ── Normal spilinput ─────────────────────────────────
                else:
                    if event.key == pg.K_RETURN:
                        cmd = input_text.strip()
                        if cmd:
                            handle_command(cmd)
                            SCROLL_OFFSET = 0
                        input_text = ""
                    elif event.key == pg.K_BACKSPACE:
                        input_text = input_text[:-1]
                    elif event.key == pg.K_PAGEUP:
                        SCROLL_OFFSET = min(SCROLL_OFFSET+5, max(0, len(log_lines)-VISIBLE_LINES))
                    elif event.key == pg.K_PAGEDOWN:
                        SCROLL_OFFSET = max(0, SCROLL_OFFSET-5)
                    else:
                        if event.unicode and len(input_text) < 60:
                            input_text += event.unicode

            elif event.type == pg.MOUSEWHEEL:
                if not combat_state["active"] and game_screen == "playing":
                    SCROLL_OFFSET = max(0, min(SCROLL_OFFSET - event.y*2,
                                               max(0, len(log_lines)-VISIBLE_LINES)))

            elif event.type == pg.MOUSEBUTTONDOWN:
                if combat_state["active"] and hasattr(draw_combat, "button_rects"):
                    for btn_idx, (bx, by, bw, bh) in draw_combat.button_rects.items():
                        if bx <= event.pos[0] <= bx+bw and by <= event.pos[1] <= by+bh:
                            if combat_state["turn"] == "player":
                                if btn_idx == 0:
                                    combat_state["last_action"]      = "attack"
                                    perform_player_attack()
                                    combat_state["player_defending"] = False
                                    combat_state["animation_timer"]  = 40
                                elif btn_idx == 1:
                                    combat_state["last_action"] = "defend"
                                    perform_player_defend()

        # ── Tegning ──────────────────────────────────────────────────
        screen.fill(BG)

        if game_screen == "game_over":
            draw_game_over()
        elif game_screen == "victory":
            draw_victory()
        else:
            # "playing", "dying" eller "winning" — vis kampskærm eller log
            draw_title()
            if combat_state["active"] or game_screen in ("dying", "winning"):
                draw_combat()
            else:
                draw_log()
                draw_input(input_text, cursor_on)
            draw_sidebar()
            draw_minimap()

        pg.display.flip()

    pg.quit()
    sys.exit()