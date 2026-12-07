import json
import math
import os
import random
import pygame
import sys

import settings
import ui
import home_def
# Quiet Hunger — процедурный мир тропического острова
# Управление: WASD / стрелки, Shift — бег, E — действие, F — съесть предмет из выбранного слота,
# 1-8 — выбор слота, TAB / I — инвентарь, F11 — полный экран, ESC — меню паузы.

SCREEN_W, SCREEN_H = 1600, 900
SIZE_K = 1.4142                 # размер мира по каждой стороне (площадь острова вдвое больше прошлой версии)
AREA_K = 2                      # во сколько раз больше на острове деревьев, кустов и прочего
WORLD_W, WORLD_H = int(5200 * SIZE_K), int(3800 * SIZE_K)
FPS = 60

SEA = (35, 145, 170)
SAND = (222, 190, 123)
SAND_LIGHT = (237, 210, 151)
GRASS = (58, 112, 57)
JUNGLE = (32, 83, 48)
DARK_JUNGLE = (24, 66, 43)
MEADOW = (104, 158, 70)          # светлая трава на поляне
MEADOW_DARK = (88, 140, 62)      # чуть темнее в глубине поляны

# Остров делится по вертикали: слева — небольшая поляна, справа — тропики.
# Положение границы относительно центра острова (минус = граница левее, поляна меньше).
MEADOW_SPLIT = int(-300 * SIZE_K)

# ---------- спрайты (Farm RPG 16x16 Tiny Asset Pack) ----------
ASSET_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
# День и ночь: каждая фаза длится по 5,5 минуты, закат и рассвет — плавные
# Предметы и крафт
STICK, STONE, AXE, TORCH, PICKAXE = "Палка", "Камень", "Каменный топор", "Факел", "Кирка"
HOE = "Мотыга"
ITEM_FILES = {                            # картинки предметов (папка assets); если файла нет — иконка рисуется кодом
    "Дерево": "item_wood.png", STICK: "item_stick.png", STONE: "item_stone.png", "Молоко": "item_milk.png",
    "Яйцо": "item_egg.png", "Кокос": "item_coconut.png", AXE: "item_axe.png", TORCH: "item_torch.png",
    PICKAXE: "item_pickaxe.png", HOE: "item_hoe.png",
    "Морковь": "item_carrot.png", "Кукуруза": "item_corn.png",
}
ITEM_MAX_DUR = {AXE: 25, TORCH: 240, PICKAXE: 30}   # прочность: топор и кирка — ударов, факел — секунд горения
BOULDERS_TARGET = 22 * AREA_K             # сколько больших валунов на острове (их разбивает кирка)
BOULDER_ROCKS = 3                         # камней из одного валуна
BOULDER_WIDTH = 96                        # ширина валуна на экране, пикселей
STICKS_TARGET = 55 * AREA_K               # сколько палок лежит на острове (раньше было 330)
STONES_TARGET = 125 * AREA_K              # сколько камней
PICKUP_RESPAWN = 75.0                     # раз в сколько секунд на острове появляется одна новая палка или камень
PICKUP_REACH = 46                         # с какого расстояния можно подобрать предмет с земли
TORCH_RADIUS = 480                        # радиус света от факела ночью
RECIPES = [
    {"name": AXE, "needs": [(STICK, 2), (STONE, 2)], "dur": ITEM_MAX_DUR[AXE],
     "desc": ["Нужен, чтобы рубить деревья.", "Хватает на 25 ударов."]},
    {"name": TORCH, "needs": [(STICK, 2), ("Кокос", 1)], "dur": ITEM_MAX_DUR[TORCH],
     "desc": ["Ночью светит дальше. Держи в руке", "(выбери слот): горит 4 минуты."]},
    {"name": PICKAXE, "needs": [(STICK, 3), (STONE, 3)], "dur": ITEM_MAX_DUR[PICKAXE],
     "desc": ["Разбивает большие валуны: из каждого", "выпадает 3 камня. Хватает на 30 ударов."]},
    {"name": "Копьё", "needs": [(STICK, 3), (STONE, 1)],
     "desc": ["Длинное оружие: бьёт далеко.", "Урон 14, дальность 92."]},
    {"name": "Каменный меч", "needs": [(STICK, 1), (STONE, 3), ("Дерево", 2)],
     "desc": ["Быстрый и надёжный клинок.", "Урон 18, дальность 64."]},
    {"name": HOE, "needs": [(STICK, 2), (STONE, 1), ("Дерево", 1)],
     "desc": ["Вскапывает и поливает грядки.", "Нужна для огорода у дома."]},
]
HINT_LINES = [
    "КАК РУБИТЬ ДЕРЕВЬЯ",
    "1. Подбери 2 палки и 2 камня (E рядом с ними).",
    "2. В крафте (C) нажми CRAFT у «Каменный топор».",
    "3. Топор — в быстрый слот; к дереву вплотную и E.",
    "БОЙ",
    "Копьё: 3 палки + камень. Меч: палка + 3 камня + 2 дерева.",
    "Бей ПРОБЕЛОМ или ЛКМ. Броня и артефакты — слева (ПКМ).",
    "ПОДЗЕМЕЛЬЕ",
    "Руины на поляне. 3 уровня, на 2-м и 3-м боссы, в сундуках лут.",
    "КИРКА И ФАКЕЛ",
    "Кирка (3 палки+3 камня) дробит валуны. Факел: 2 палки + кокос.",
    "Факел светит ночью и в подземелье — держи его в руке.",
    "ДОМ И ОГОРОД",
    "Разрушенный дом в джунглях: почини (25 дерева+15 камня) — станет твоим.",
    "Мотыга (2 палки+камень+дерево): вскопай грядку, посади семена, полей.",
    "Поговори с фермером у дома — расскажет про остров и ключ.",
    "ПИРС И СПАСЕНИЕ",
    "На берегу — пирс и разбитая лодка (20 дерева+8 камня на починку).",
    "На 10-й день к пирсу приплывут спасатели — решишь, остаться или уплыть домой.",
]
# Ночные монстры (лист monsters.png в assets). MONSTERS_ENABLED = False — выключить совсем.
MONSTERS_ENABLED = True
MONSTER_SCALE = 2              # во сколько раз увеличить спрайты монстров
MONSTER_DAMAGE = 10            # урон за удар
MONSTER_SPEED = (135, 165)     # скорость погони (герой ходит 260, бегает ~400)
MONSTER_AGGRO = 520            # с какого расстояния монстр замечает героя
MONSTER_LOSE = 950             # дальше этого монстр теряет героя
MONSTER_HIT_RANGE = 40         # на каком расстоянии бьёт
MONSTER_COOLDOWN = 1.4         # пауза между ударами одного монстра, сек
MONSTER_GROUPS = 6             # сколько кучек появляется за ночь

SHARK_DAMAGE = 10              # урон укуса акулы
SHARK_ALERT_TIME = 15.0        # сколько секунд подряд нужно пробыть в открытой воде, чтобы привлечь акул
SHARK_HUNT_RADIUS = 620        # с какого расстояния акула замечает игрока в опасной зоне
SHARK_HIT_RANGE = 42           # на каком расстоянии акула кусает
MONSTER_GROUP_SIZE = (3, 4)    # сколько монстров в кучке
MONSTER_SPAWN_DIST = 1000      # не появляются ближе этого расстояния от героя
MONSTER_STRIDE = 30            # длина шага монстра для анимации
TREE_REACH = 12       # на каком расстоянии от ствола (в пикселях, считая от края) можно рубить дерево — только «в упор»
PALMS_ON_BEACH = True # пальмы на пляже (поставь False, чтобы убрать и их)
DAY_LENGTH = 120      # секунд дня (смена дня/ночи — каждые 2 минуты)
NIGHT_LENGTH = 120    # секунд ночи
DUSK = 15             # сколько секунд длится закат/рассвет (входят в день и в ночь)
LIGHT_RADIUS = 300    # радиус света вокруг героя ночью
HERO_CELL = (16, 22)   # размер одного кадра в hero.png (в «пикселях» рисунка)
HERO_FOOT = 20         # на какой строке кадра заканчиваются ноги
HERO_SCALE = 3         # во сколько раз увеличить героя (целое число): 3 — совсем маленький, 5 — крупный
STRIDE = 38          # сколько пикселей проходит герой за один кадр шага (анимация идёт по пройденному пути)
STEP_FOOT_ROW = 22   # с какой строки (из 32) спрайта героя начинаются ноги — для автоматической анимации шага
SAVE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "savegame.json")
INV_SLOTS = 32    # 8 быстрых слотов + рюкзак 8x3
HOTBAR = 8
PALM_SCALE = 1  # масштаб пальм (целое число; 1 = как в Trees_.png)
PS = 3  # во сколько раз увеличиваем пиксель-арт (целое число, чтобы пиксели оставались чёткими)

# Сколько сытости даёт еда (F по выбранному слоту)
FOOD = {"Кокос": 18, "Яйцо": 15, "Молоко": 30, "Морковь": 14, "Кукуруза": 18, "Арбуз": 32}

# --- дом, огород, NPC ---
KEY_ITEM = "Ржавый ключ"
HOUSE_REPAIR = [("Дерево", 25), ("Камень", 15)]
SEED_ITEMS = {                 # семя -> (что вырастет, сколько секунд игрового времени растёт)
    "Семена моркови": ("Морковь", 660),
    "Семена кукурузы": ("Кукуруза", 1320),
    "Семена арбуза": ("Арбуз", 1980),
}
FARM_ROWS, FARM_COLS = 2, 4
FARM_TILE = 46
NPC_SCALE = 1.0

# --- пирс, лодка игрока и спасение на 10-й день ---
BOAT_REPAIR = [("Дерево", 20), ("Камень", 8)]
RESCUE_DAY = 10          # на какой день приплывают спасатели
RESCUER_SCALE = 1.1      # масштаб спрайта спасателя (лист rescuer.png, ячейки 64x64)
RESCUE_BOAT_SPEED = 110  # скорость катера, пиксели/сек
RESCUER_SPEED = 150      # скорость спасателя пешком, пиксели/сек

# Прямоугольники деревьев на листе Maple_Tree.png (x, y, w, h в исходных пикселях)
TREE_RECTS = {
    "big": (96, 0, 32, 47),
    "young": (70, 13, 22, 34),
    "sap": (42, 33, 11, 13),
    "stump": (136, 34, 16, 13),
}
# Деревья джунглей (тропики): ключ -> файл в папке assets
JUNGLE_TREES = {"jleaf": "Jungle_Leaf1.png", "jbamboo": "Jungle_Bamboo.png",
                "jvine1": "Jungle_Vine1.png", "jvine2": "Jungle_Vine2.png"}
JUNGLE_SCALE = 2     # во сколько раз увеличить деревья джунглей (целое число)
TREE_RADIUS = {"big": 15, "young": 12, "sap": 0, "stump": 9, "oak": 18,
               "jleaf": 14, "jbamboo": 12, "jvine1": 14, "jvine2": 14}   # радиус «ствола» для столкновений

# Новые спрайты (папка assets): дуб, кусты, сундук для окна, самолёт и его салон
BUSH_SCALE = 1       # во сколько раз увеличить кусты (целое число)
PLANE_SCALE = 0.50   # размер самолёта на карте
CHEST_SLOTS = 16     # ячеек в сундуке
BOX_BASE = 100       # номера ячеек сундука в окне (чтобы не путать с ячейками рюкзака)


def _load(name, optional=False):
    path = os.path.join(ASSET_DIR, name)
    if optional and not os.path.exists(path):
        return None
    img = pygame.image.load(path).convert_alpha()
    return pygame.transform.scale(img, (img.get_width() * PS, img.get_height() * PS))


def _cut(sheet, x, y, w, h):
    """Вырезает кусок из уже увеличенного листа; x, y, w, h — в исходных пикселях."""
    return sheet.subsurface((x * PS, y * PS, w * PS, h * PS)).copy()


def _load_plain(name, alpha=True):
    """Грузит картинку как есть (без увеличения); если файла нет — возвращает None."""
    path = os.path.join(ASSET_DIR, name)
    if not os.path.exists(path):
        return None
    try:
        img = pygame.image.load(path)
        return img.convert_alpha() if alpha else img.convert()
    except pygame.error:
        return None


# Пиксельные спрайты палок и камней: '.' — пусто, остальные символы — цвета палитры
PICKUP_PALETTE = {
    "d": (60, 38, 22), "m": (112, 76, 42), "l": (160, 116, 66),     # дерево: тёмный, средний, светлый
    "o": (70, 72, 80), "g": (132, 136, 142), "w": (178, 182, 188),  # камень: контур, серый, блик
}
PICKUP_ART = {
    "stick": [
        [
            "..........dd..",
            "........ddmld.",
            "......ddmmlld.",
            "....ddmmlld...",
            "..ddmmlld.....",
            ".dmmlld..dd...",
            ".dlld...dmmd..",
            "..dd.....dd...",
        ],
        [
            "..dd..........",
            ".dmmd...dd....",
            "..dmmd.dmld...",
            "...dmmddlld...",
            "....ddmmlld...",
            "......ddmmld..",
            "........ddmld.",
            "..........dd..",
        ],
        [
            ".........dd...",
            "........dmld..",
            ".......dmlld..",
            "..dd..dmmld...",
            ".dmmddmmld....",
            "..dmmmmld.....",
            "...ddmld......",
            ".....dd.......",
        ],
    ],
    "stone": [
        [
            "...oooo...",
            "..owwggo..",
            ".owgggggo.",
            ".ogggggggo",
            ".oggggggoo",
            "..oooooo..",
        ],
        [
            "..ooo.....",
            ".owwgoooo.",
            "owgggggggo",
            "ogggggggoo",
            ".ogggggoo.",
            "..oooooo..",
        ],
        [
            "....ooo...",
            "..oowwgo..",
            ".owggggggo",
            "ogggggggo.",
            ".oggggooo.",
            "..oooo....",
        ],
    ],
}


def add_to_list(lst, name, count=1, dur=None):
    """Кладёт предмет в список ячеек: сначала к такой же стопке, потом в первую пустую.
    Инструменты (с прочностью dur) в стопки не складываются."""
    if dur is None and name not in NON_STACKABLE:          # оружие, броня и артефакты в стопки не складываются
        for it in lst:
            if it and it["name"] == name and "dur" not in it:
                it["count"] += count
                return True
    for i, it in enumerate(lst):
        if it is None:
            lst[i] = {"name": name, "count": count}
            if dur is not None:
                lst[i]["dur"] = dur
            return True
    return False


def count_item(lst, name):
    return sum(it["count"] for it in lst if it and it["name"] == name and "dur" not in it)


def take_items(lst, name, n):
    """Убирает n предметов из списка ячеек."""
    for i, it in enumerate(lst):
        if n <= 0:
            break
        if it and it["name"] == name and "dur" not in it:
            used = min(n, it["count"])
            it["count"] -= used
            n -= used
            if it["count"] <= 0:
                lst[i] = None
    return n <= 0


def craftable_materials(inv, recipe):
    return all(count_item(inv, name) >= n for name, n in recipe["needs"])


def craft(inv, recipe):
    """Крафт: списывает материалы и кладёт результат. Возвращает True, если получилось."""
    trial = [dict(it) if it else None for it in inv]
    for name, n in recipe["needs"]:
        if count_item(trial, name) < n:
            return False
        take_items(trial, name, n)
    if not add_to_list(trial, recipe["name"], 1, recipe.get("dur")):
        return False
    inv[:] = trial
    return True


def can_craft(inv, recipe):
    return craft([dict(it) if it else None for it in inv], recipe)


def _clean_slots(raw, n):
    """Проверяет список ячеек из сохранения."""
    raw = list(raw or [])[:n]
    raw += [None] * (n - len(raw))
    out = []
    for it in raw:
        if isinstance(it, dict) and int(it.get("count", 0)) > 0:
            slot = {"name": str(it["name"]), "count": int(it["count"])}
            if it.get("dur") is not None:
                slot["dur"] = float(it["dur"])
            out.append(slot)
        else:
            out.append(None)
    return out


def _lerp_color(a, b, u):
    return tuple(int(a[i] + (b[i] - a[i]) * u) for i in range(3))


def daylight(t):
    """По времени игры возвращает (темнота 0..1, цвет «умножения» сцены, фаза, секунд до смены, номер суток)."""
    cycle = DAY_LENGTH + NIGHT_LENGTH
    c = t % cycle
    if c < DAY_LENGTH - DUSK:
        k = 0.0
    elif c < DAY_LENGTH:
        k = (c - (DAY_LENGTH - DUSK)) / DUSK              # закат
    elif c < cycle - DUSK:
        k = 1.0
    else:
        k = 1.0 - (c - (cycle - DUSK)) / DUSK             # рассвет
    k = k * k * (3 - 2 * k)                               # плавный переход
    warm, night = (255, 196, 150), (68, 82, 148)
    if k < 0.5:
        color = _lerp_color((255, 255, 255), warm, k / 0.5)
    else:
        color = _lerp_color(warm, night, (k - 0.5) / 0.5)
    if c < DAY_LENGTH:
        phase, left = "DAY", DAY_LENGTH - c
    else:
        phase, left = "NIGHT", cycle - c
    return k, color, phase, left, int(t // cycle) + 1


def make_light(radius):
    """Мягкое пятно света вокруг героя (добавляется к тёмному слою ночи)."""
    surf = pygame.Surface((radius * 2, radius * 2))
    surf.fill((0, 0, 0))
    for r in range(radius, 0, -3):
        b = (1 - r / radius) ** 1.4
        pygame.draw.circle(surf, (int(255 * b), int(240 * b), int(200 * b)), (radius, radius), r)
    return surf


def make_walk_frames(base, side):
    """Анимация шага из одного кадра героя: ноги по очереди поднимаются, тело слегка подпрыгивает.
    Работает, когда готовой Walk.png нет."""
    w, h = base.get_size()
    top = STEP_FOOT_ROW * PS
    frames = []
    # (подъём левой ноги, подъём правой ноги, сдвиг ног вбок, подпрыгивание) в пикселях исходника
    for lift_l, lift_r, shift, hop in ((2, 0, 1, 0), (0, 0, 0, 1), (0, 2, -1, 0), (0, 0, 0, 1)):
        f = pygame.Surface((w, h), pygame.SRCALPHA)
        f.blit(base.subsurface((0, 0, w, top)), (0, -hop * PS))
        if side:                                   # вид сбоку: ноги качаются вперёд-назад
            legs = base.subsurface((0, top, w, h - top))
            f.blit(legs, (shift * PS, top - (hop + (1 if shift else 0)) * PS))
        else:                                      # вид спереди/сзади: ноги шагают по очереди
            half = w // 2
            for x0, x1, lift in ((0, half, lift_l), (half, w, lift_r)):
                f.blit(base.subsurface((x0, top, x1 - x0, h - top)), (x0, top - (hop + lift) * PS))
        frames.append(f)
    return frames


def _flip(surf):
    return pygame.transform.flip(surf, True, False)


class Sprites:
    def __init__(self):
        # Герой: ряды — вниз, вверх, вбок (смотрит влево); 4 кадра по 32x32
        idle = _load("Idle.png")
        self.idle = {
            "down": [_cut(idle, i * 32, 0, 32, 32) for i in range(4)],
            "up": [_cut(idle, i * 32, 32, 32, 32) for i in range(4)],
            "left": [_cut(idle, i * 32, 64, 32, 32) for i in range(4)],
        }
        self.idle["right"] = [_flip(s) for s in self.idle["left"]]

        # Необязательная анимация ходьбы: положи Walk.png в папку assets
        self.walk = None
        walk = _load("Walk.png", optional=True)
        if walk is not None and walk.get_height() == 96 * PS and walk.get_width() % (32 * PS) == 0:
            n = walk.get_width() // (32 * PS)
            self.walk = {
                "down": [_cut(walk, i * 32, 0, 32, 32) for i in range(n)],
                "up": [_cut(walk, i * 32, 32, 32, 32) for i in range(n)],
                "left": [_cut(walk, i * 32, 64, 32, 32) for i in range(n)],
            }
            self.walk["right"] = [_flip(s) for s in self.walk["left"]]
        if self.walk is None:                      # Walk.png нет — собираем шаг из кадров стояния
            self.walk = {d: make_walk_frames(self.idle[d][0], side=(d == "left")) for d in ("down", "up", "left")}
            self.walk["right"] = [_flip(s) for s in self.walk["left"]]

        # Размеры/опорная точка героя (для старого героя из Idle.png)
        self.foot_y = 26 * PS
        self.shadow_w = 40
        self.portrait = [pygame.transform.scale(f, (f.get_width() * 2, f.get_height() * 2)) for f in self.idle["down"]]
        self.portrait_foot = 26 * PS * 2

        # Новый герой: hero.png — 3 кадра шага x 4 направления (вниз, вверх, влево, вправо).
        # Если файла нет, остаётся прежний герой.
        hero = _load_plain("hero.png")
        cw, ch = HERO_CELL
        if hero is not None and hero.get_size() == (cw * 3, ch * 4):
            def cells(row, k):
                return [pygame.transform.scale(hero.subsurface((c * cw, row * ch, cw, ch)).copy(), (cw * k, ch * k))
                        for c in range(3)]
            dirs = ("down", "up", "left", "right")
            game = {d: cells(r, HERO_SCALE) for r, d in enumerate(dirs)}
            self.idle = {d: [f[0]] * 4 for d, f in game.items()}
            self.walk = {d: [f[0], f[1], f[0], f[2]] for d, f in game.items()}   # шаг: стоя, левая, стоя, правая
            self.foot_y = HERO_FOOT * HERO_SCALE
            self.shadow_w = HERO_SCALE * 9 + 2
            big = cells(0, 9)
            self.portrait = [big[0]] * 4
            self.portrait_foot = HERO_FOOT * 9

        # Коровы (смотрят влево), 4 кадра по 32x32
        self.cow = {}
        for key, fname in (("f", "Female_Cow_Brown.png"), ("m", "Male_Cow_Brown.png")):
            sheet = _load(fname)
            left = [_cut(sheet, i * 32, 0, 32, 32) for i in range(4)]
            self.cow[key] = {"left": left, "right": [_flip(s) for s in left]}

        # Куры: ряд 0 смотрит влево, ряд 1 — вправо, кадры 16x16
        self.hen = {}
        for key, fname in (("red", "Chicken_Red.png"), ("blonde", "Chicken_Blonde_Green.png")):
            sheet = _load(fname)
            self.hen[key] = {
                "left": [_cut(sheet, i * 16, 0, 16, 16) for i in range(4)],
                "right": [_cut(sheet, i * 16, 16, 16, 16) for i in range(4)],
            }

        # Цыплёнок смотрит вправо
        sheet = _load("Baby_Chicken_Yellow.png")
        right = [_cut(sheet, i * 16, 0, 16, 16) for i in range(4)]
        self.chick = {"right": right, "left": [_flip(s) for s in right]}

        # Деревья и камни
        maple = _load("Maple_Tree.png")
        self.tree = {k: _cut(maple, *r) for k, r in TREE_RECTS.items()}
        rocks = _load("Rocks.png")
        self.rocks = [_cut(rocks, i * 16, 0, 16, 16) for i in range(3)]

        # --- новые необязательные спрайты: если файла нет, соответствующая возможность просто не включается ---
        oak = _load_plain("oak.png")
        if oak is not None:
            self.tree["oak"] = oak
        for key, fname in JUNGLE_TREES.items():
            path = os.path.join(ASSET_DIR, fname)
            if os.path.exists(path):
                img = pygame.image.load(path).convert_alpha()
                self.tree[key] = pygame.transform.scale(
                    img, (img.get_width() * JUNGLE_SCALE, img.get_height() * JUNGLE_SCALE))
        self.bush = {"tropic": [], "meadow": []}
        atlas, rects_path = _load_plain("bushes.png"), os.path.join(ASSET_DIR, "bushes.json")
        if atlas is not None and os.path.exists(rects_path):
            try:
                with open(rects_path, "r", encoding="utf-8") as f:
                    for r in json.load(f):
                        img = atlas.subsurface((r["x"], r["y"], r["w"], r["h"])).copy()
                        if BUSH_SCALE != 1:
                            img = pygame.transform.scale(img, (img.get_width() * BUSH_SCALE, img.get_height() * BUSH_SCALE))
                        self.bush[r["kind"]].append(img)
            except (OSError, ValueError, KeyError, pygame.error):
                self.bush = {"tropic": [], "meadow": []}
        self.pickup = {}
        for kind, variants in PICKUP_ART.items():
            self.pickup[kind] = []
            for rows in variants:
                w, h = max(len(r) for r in rows), len(rows)
                surf = pygame.Surface((w, h), pygame.SRCALPHA)
                for y, row in enumerate(rows):
                    for x, ch in enumerate(row):
                        if ch != ".":
                            surf.set_at((x, y), PICKUP_PALETTE[ch] + (255,))
                self.pickup[kind].append(pygame.transform.scale(surf, (w * 3, h * 3)))
        load_item_icons()
        stick_src, stone_src = _ICON_SRC.get(STICK), _ICON_SRC.get(STONE)
        if stick_src is not None:                      # палка с земли — присланный спрайт (3 поворота)
            self.pickup["stick"] = [stick_src, pygame.transform.flip(stick_src, True, False),
                                    pygame.transform.rotate(stick_src, 90)]
        if stone_src is not None:                      # камень с земли — уменьшенный присланный спрайт
            sw, sh = stone_src.get_size()
            big = pygame.transform.smoothscale(stone_src, (36, max(1, round(sh * 36 / sw))))
            small = pygame.transform.smoothscale(stone_src, (28, max(1, round(sh * 28 / sw))))
            self.pickup["stone"] = [big, pygame.transform.flip(big, True, False), small]
        self.monsters = None
        sheet = _load_plain("monsters.png")                    # 8 монстров: по 3 кадра шага в 4 стороны (кадр 32x48)
        if MONSTERS_ENABLED and sheet is not None and sheet.get_size() == (384, 384):
            fw, fh, k = 32, 48, MONSTER_SCALE
            self.monsters = []
            for n in range(8):
                bx, by = (n % 4) * 96, (n // 4) * 192
                frames, feet = {}, 0
                for r, d in enumerate(("down", "left", "right", "up")):
                    row = []
                    for c in range(3):
                        f = sheet.subsurface((bx + c * fw, by + r * fh, fw, fh)).copy()
                        feet = max(feet, f.get_bounding_rect().bottom)      # самая нижняя точка ног
                        row.append(pygame.transform.scale(f, (fw * k, fh * k)))
                    frames[d] = row
                self.monsters.append({"frames": frames, "foot": feet * k, "cycle": (1, 0, 1, 2), "stand": 1, "shadow": True})
        self.boulder = None
        if stone_src is not None:                      # валун — крупный присланный камень
            sw, sh = stone_src.get_size()
            self.boulder = pygame.transform.smoothscale(stone_src, (BOULDER_WIDTH, max(1, round(sh * BOULDER_WIDTH / sw))))
        load_item_atlas()                                           # иконки оружия, брони, артефактов, зелий
        self.mon_sets = {"night": self.monsters or []}
        z = _load_plain("mon_zombie.png")
        if z is not None and z.get_size() == (288, 256):
            self.mon_sets["zombie"] = [cut_monster_set(z, 32, 64, 0, 0, 3, ZOMBIE_SCALE),
                                       cut_monster_set(z, 32, 64, 96, 0, 3, BIG_ZOMBIE_SCALE)]
        g = _load_plain("mon_goblin.png")
        if g is not None and g.get_size() == (240, 320):
            self.mon_sets["goblin"] = [cut_monster_set(g, 80, 80, 0, 0, 3, GOBLIN_SCALE, shadow=False)]
        bl = _load_plain("mon_bull.png")
        if bl is not None and bl.get_size() == (400, 480):
            self.mon_sets["bull"] = [cut_monster_set(bl, 100, 120, 0, 0, 4, BULL_SCALE, cycle=(0, 1, 2, 3), stand=0, shadow=False)]
        self.dungeon_sheet = _load_plain("dungeon_tiles.png")
        self.entrance_img = make_entrance_img(self.dungeon_sheet) if self.dungeon_sheet is not None else None
        self.chest_ui = _load_plain("chest_ui.png")
        plane = _load_plain("plane.png")
        self.plane = None
        if plane is not None:
            self.plane = pygame.transform.smoothscale(
                plane, (int(plane.get_width() * PLANE_SCALE), int(plane.get_height() * PLANE_SCALE)))
        self.interior = _load_plain("plane_interior.png", alpha=False)
        self.interior_mask = _load_plain("plane_interior_mask.png", alpha=False)

        # Дом: разрушенный/достроенный, интерьер с маской проходимости, NPC-фермер, речевой пузырь, грядки
        def _fit(img, target_w):
            if img is None:
                return None
            w, h = img.get_size()
            k = target_w / w
            return pygame.transform.smoothscale(img, (int(w * k), int(h * k)))
        self.house_ruined = _fit(_load_plain("house_ruined.png"), 420)
        self.house_built = _fit(_load_plain("house_built.png"), 420)
        self.home_interior = _load_plain("home_interior.png", alpha=False)
        self.home_mask = _load_plain("home_mask.png", alpha=False)
        self.bubble = _load_plain("bubble.png")
        self.soil = _load_plain("soil_tile.png")
        self.soil_wet = _load_plain("soil_tile_wet.png")
        self.sand_tile = _load_plain("sand.png")
        self.crop_imgs = {                 # спрайты урожая на грядке (растут из этих же картинок)
            "Морковь": _load_plain("item_carrot.png"),
            "Кукуруза": _load_plain("item_corn.png"),
        }

        # Пирс, разбитая лодка игрока и катер спасателей (событие на 10-й день)
        self.pier = _load_plain("pier.png")
        self.boat_ruined = _load_plain("boat_ruined.png")
        self.boat_built = _load_plain("boat_built.png")
        self.rescue_boat_img = _load_plain("rescue_boat.png")
        self.rescuer = None
        rescuer_sheet = _load_plain("rescuer.png")
        if rescuer_sheet is not None:
            cw, ch = rescuer_sheet.get_width() // 4, rescuer_sheet.get_height() // 4
            if cw > 0 and ch > 0:
                def rcell(row, col):
                    cell = rescuer_sheet.subsurface((col * cw, row * ch, cw, ch)).copy()
                    return pygame.transform.scale(cell, (int(cw * RESCUER_SCALE), int(ch * RESCUER_SCALE)))
                dirs = ("down", "left", "right", "up")
                self.rescuer = {d: [rcell(r, c) for c in range(4)] for r, d in enumerate(dirs)}

        self.npc = None
        npc_sheet = _load_plain("npc_farmer.png")
        npc_json = os.path.join(ASSET_DIR, "npc_farmer.json")
        if npc_sheet is not None and os.path.exists(npc_json):
            try:
                with open(npc_json, "r", encoding="utf-8") as f:
                    nj = json.load(f)
                cw, ch = nj["cw"], nj["ch"]
                self.npc = {}
                for i, d in enumerate(nj["order"]):
                    cell = npc_sheet.subsurface((i * cw, 0, cw, ch)).copy()
                    self.npc[d] = pygame.transform.scale(cell, (int(cw * NPC_SCALE), int(ch * NPC_SCALE)))
            except (OSError, ValueError, KeyError, pygame.error):
                self.npc = None

        chest = _load("chest.png")
        self.chest_closed = _cut(chest, 0, 0, 32, 16)
        self.chest_open = _cut(chest, 0, 16, 32, 16)

        # Пальмы (из Trees_.png): зелёная, тёмная, жёлтая
        self.palm = {}
        for key, fname in (("green", "Palm_Green.png"), ("dark", "Palm_Dark.png"), ("yellow", "Palm_Yellow.png")):
            img = pygame.image.load(os.path.join(ASSET_DIR, fname)).convert_alpha()
            if PALM_SCALE != 1:
                img = pygame.transform.scale(img, (img.get_width() * PALM_SCALE, img.get_height() * PALM_SCALE))
            self.palm[key] = img

        # Акула (из tenor.gif): 10 кадров, в каждом плавник смотрит в свою сторону
        shark = [_load("Shark_%d.png" % i) for i in range(10)]
        self.shark = {
            "left": [shark[i] for i in (0, 1, 2)],
            "down": [shark[i] for i in (3, 4)],
            "right": [shark[i] for i in (5, 6, 7)],
            "up": [shark[i] for i in (8, 9)],
        }


def make_island_points(cx, cy, rx, ry, count=180, seed=12):
    rng = random.Random(seed)
    points = []
    for i in range(count):
        angle = 2 * math.pi * i / count
        noise = 1 + 0.075 * math.sin(angle * 5 + 0.7) + 0.045 * math.sin(angle * 11 + 1.8)
        noise += rng.uniform(-0.025, 0.025)
        points.append((int(cx + math.cos(angle) * rx * noise),
                       int(cy + math.sin(angle) * ry * noise)))
    return points


def shrink_polygon(points, factor):
    cx = sum(p[0] for p in points) / len(points)
    cy = sum(p[1] for p in points) / len(points)
    return [(int(cx + (x - cx) * factor), int(cy + (y - cy) * factor))
            for x, y in points]


def point_in_polygon(point, polygon):
    x, y = point
    inside = False
    j = len(polygon) - 1
    for i in range(len(polygon)):
        xi, yi = polygon[i]
        xj, yj = polygon[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-9) + xi):
            inside = not inside
        j = i
    return inside


class Palm:
    """Пальма из пака деревьев; ствол твёрдый, за ней можно спрятаться."""
    RADIUS = 11

    def __init__(self, x, y, variant):
        self.x, self.y, self.variant = x, y, variant

    def draw(self, surface, cam, sprites):
        img = sprites.palm[self.variant]
        surface.blit(img, (int(self.x - img.get_width() / 2 - cam[0]),
                           int(self.y - img.get_height() - cam[1])))


class Shark:
    """Акула: плавает в море вокруг острова, к берегу не подплывает.
    Если игрок задержался в открытой воде дольше SHARK_ALERT_TIME — ближайшие акулы
    бросаются в погоню и кусают при контакте."""
    SPEED = 70
    HUNT_SPEED = 118
    FPS = 6.7   # как в исходной гифке (150 мс на кадр)

    def __init__(self, x, y):
        self.x, self.y = x, y
        self.angle = random.uniform(0, math.tau)
        self.timer = random.uniform(2, 5)
        self.frame = random.uniform(0, 3)
        self.hunting = False
        self.cool = 0.0

    def update(self, dt, world):
        self.cool = max(0.0, self.cool - dt)
        px, py = world.player.centerx, world.player.bottom
        dist = math.hypot(px - self.x, py - self.y)
        player_in_danger = world.water_timer >= SHARK_ALERT_TIME and world.in_sea(px, py)
        if player_in_danger and (self.hunting or dist <= SHARK_HUNT_RADIUS):
            self.hunting = True
        elif not player_in_danger or dist > SHARK_HUNT_RADIUS * 1.4:
            self.hunting = False

        if self.hunting:
            self.angle = math.atan2(py - self.y, px - self.x)
            nx = self.x + math.cos(self.angle) * self.HUNT_SPEED * dt
            ny = self.y + math.sin(self.angle) * self.HUNT_SPEED * dt
            if world.in_sea(nx, ny) or dist < 150:
                self.x, self.y = nx, ny
            if dist <= SHARK_HIT_RANGE and self.cool <= 0:
                self.cool = MONSTER_COOLDOWN if world.hurt_player(SHARK_DAMAGE) else 0.3
        else:
            self.timer -= dt
            if self.timer <= 0:
                self.angle += random.uniform(-1.0, 1.0)
                self.timer = random.uniform(3, 6)
            nx = self.x + math.cos(self.angle) * self.SPEED * dt
            ny = self.y + math.sin(self.angle) * self.SPEED * dt
            if world.in_sea(nx, ny):
                self.x, self.y = nx, ny
            else:
                self.angle += random.uniform(1.6, 3.0)   # упёрлись в берег или край карты — разворачиваемся
                self.timer = random.uniform(2, 4)
        self.frame += dt * self.FPS

    def direction(self):
        c, s = math.cos(self.angle), math.sin(self.angle)
        if abs(c) >= abs(s):
            return "right" if c > 0 else "left"
        return "down" if s > 0 else "up"

    def draw(self, surface, cam, sprites):
        frames = sprites.shark[self.direction()]
        img = frames[int(self.frame) % len(frames)]
        surface.blit(img, (int(self.x - img.get_width() / 2 - cam[0]),
                           int(self.y - img.get_height() - cam[1])))


class Tree:
    """Клён из пака; можно рубить (E)."""
    def __init__(self, x, y, kind):
        self.x, self.y, self.kind = x, y, kind

    @property
    def radius(self):
        return TREE_RADIUS[self.kind]

    def draw(self, surface, cam, sprites):
        img = sprites.tree[self.kind]
        surface.blit(img, (int(self.x - img.get_width() / 2 - cam[0]),
                           int(self.y - img.get_height() - cam[1])))


# ---------- оружие, броня, артефакты и зелья ----------
NIGHT_MONSTER_HP = 70               # здоровье ночных монстров на острове
ZOMBIE_SCALE, BIG_ZOMBIE_SCALE, GOBLIN_SCALE, BULL_SCALE = 1.5, 2.0, 2.2, 1.8    # размеры врагов подземелья
FACE_VEC = {"down": (0, 1), "up": (0, -1), "left": (-1, 0), "right": (1, 0)}
FISTS = (4, 46, 0.45)                       # кулаки: урон, дальность удара (px), пауза между ударами (с)
WEAPONS = {                                 # название: урон, дальность, пауза, ступень (для добычи из сундуков)
    "Копьё": {"dmg": 14, "reach": 92, "cd": 0.75, "tier": 0},
    "Каменный меч": {"dmg": 18, "reach": 64, "cd": 0.50, "tier": 0},
    "Ржавый кинжал": {"dmg": 10, "reach": 48, "cd": 0.32, "tier": 1},
    "Железный меч": {"dmg": 24, "reach": 66, "cd": 0.50, "tier": 1},
    "Стальной меч": {"dmg": 32, "reach": 68, "cd": 0.50, "tier": 2},
    "Сабля": {"dmg": 36, "reach": 84, "cd": 0.55, "tier": 2},
    "Катана": {"dmg": 46, "reach": 82, "cd": 0.45, "tier": 3},
    "Ледяной меч": {"dmg": 50, "reach": 68, "cd": 0.50, "tier": 3},
    "Рубиновый меч": {"dmg": 58, "reach": 66, "cd": 0.50, "tier": 4},
    "Огненный меч": {"dmg": 66, "reach": 74, "cd": 0.55, "tier": 4},
    "Мифриловый меч": {"dmg": 76, "reach": 78, "cd": 0.50, "tier": 5},
    "Кровавый клинок": {"dmg": 90, "reach": 82, "cd": 0.60, "tier": 5},
    "Радужный клинок": {"dmg": 110, "reach": 80, "cd": 0.55, "tier": 6},
}
TOOL_WEAPONS = {AXE: (14, 56, 0.60), PICKAXE: (11, 52, 0.60)}   # инструментами тоже можно драться

ARMOR_TIERS = ["Кожаный", "Железный", "Стальной", "Мифриловый", "Золотой", "Тёмный"]
_TIER_FORMS = {"Кожаный": ("Кожаный", "Кожаные"), "Железный": ("Железный", "Железные"),
               "Стальной": ("Стальной", "Стальные"), "Мифриловый": ("Мифриловый", "Мифриловые"),
               "Золотой": ("Золотой", "Золотые"), "Тёмный": ("Тёмный", "Тёмные")}
_PART_NAMES = ["шлем", "нагрудник", "набедренник", "сапоги", "перчатки", "щит"]
_PART_SLOTS = ["helmet", "chest", "legs", "boots", "gloves", "shield"]
_ARMOR_VALUES = [                           # по ступеням: шлем, нагрудник, набедренник, сапоги, перчатки, щит (0 — нет такого)
    (2, 4, 3, 2, 1, 0), (4, 8, 6, 4, 3, 6), (6, 12, 9, 6, 4, 0),
    (9, 16, 12, 8, 6, 10), (12, 22, 16, 11, 8, 14), (16, 28, 21, 14, 11, 18)]
ARMOR = {}                                  # название: слот, защита, ступень
for _r, _t in enumerate(ARMOR_TIERS):
    for _c, _p in enumerate(_PART_NAMES):
        if _ARMOR_VALUES[_r][_c] > 0:
            _form = _TIER_FORMS[_t][1 if _p in ("сапоги", "перчатки") else 0]
            ARMOR["%s %s" % (_form, _p)] = {"slot": _PART_SLOTS[_c], "armor": _ARMOR_VALUES[_r][_c], "tier": _r}

ARTIFACTS = {                               # dmg — доля урона, hp — здоровье, regen — HP в секунду
    "Кристалл ярости": {"dmg": 0.25}, "Клык дракона": {"dmg": 0.40}, "Алый кристалл": {"dmg": 0.15, "hp": 20},
    "Синий кристалл": {"hp": 40}, "Яйцо дракона": {"hp": 80}, "Перо феникса": {"regen": 1.5},
    "Рог единорога": {"regen": 3.0}, "Глаз бездны": {"dmg": 0.20, "regen": 2.0}, "Кристалл жизни": {"hp": 60, "regen": 1.0},
}
POTIONS = {
    "Лечебное зелье": {"heal": 60}, "Большое лечебное зелье": {"heal": 150},
    "Зелье регенерации": {"regen": 4.0, "secs": 15}, "Зелье силы": {"power": 0.5, "secs": 60},
}
EQUIP_SLOTS = ["helmet", "chest", "legs", "art", "gloves", "boots", "shield", "art"]   # слева 4 и справа 4 ячейки
EQUIP_BASE = 200
EQUIP_LABELS = {"helmet": "HEAD", "chest": "BODY", "legs": "LEGS", "boots": "FEET", "gloves": "HANDS",
                "shield": "SHIELD", "art": "ARTIFACT"}
NON_STACKABLE = set(WEAPONS) | set(ARMOR) | set(ARTIFACTS)   # такие предметы не складываются в стопки
LOOT_TIERS = {1: ((1, 2), (0, 1)), 2: ((2, 3, 4), (1, 2, 3)), 3: ((4, 5, 6), (3, 4, 5))}   # ступени (оружие, броня) по уровням


def equip_accepts(slot_index, name):
    """Можно ли положить предмет в ячейку экипировки."""
    slot = EQUIP_SLOTS[slot_index]
    if name in ARMOR:
        return ARMOR[name]["slot"] == slot
    if name in ARTIFACTS:
        return slot == "art"
    return False


def roll_loot(rng, depth, boss=False):
    """Добыча для сундука подземелья (список предметов {name, count})."""
    wt, at = LOOT_TIERS[depth]
    items = []

    def add(name, count=1):
        items.append({"name": name, "count": count})

    def weapon(tiers):
        return rng.choice([n for n, w in WEAPONS.items() if w["tier"] in tiers])

    def armor(tiers):
        return rng.choice([n for n, a in ARMOR.items() if a["tier"] in tiers])

    if boss:                                # награда за босса
        add(weapon(wt[-2:]))
        add(armor(at[-2:]))
        add(armor(at[-2:]))
        add(rng.choice(list(ARTIFACTS)))
        add("Большое лечебное зелье", 2)
        add(rng.choice(["Зелье силы", "Зелье регенерации"]))
        return items
    for _ in range(rng.randint(2, 4)):
        roll = rng.random()
        if roll < 0.28:
            add(rng.choice(["Лечебное зелье"] * 3 + ["Зелье регенерации", "Зелье силы"]
                           + (["Большое лечебное зелье"] if depth > 1 else [])))
        elif roll < 0.48:
            add(weapon(wt))
        elif roll < 0.74:
            add(armor(at))
        elif roll < 0.82:
            add(rng.choice(list(ARTIFACTS)))
        else:
            add(rng.choice([STICK, STONE, "Кокос", "Дерево"]), rng.randint(2, 5))
    return items


def cut_monster_set(sheet, fw, fh, ox, oy, ncols, scale, cycle=(1, 0, 1, 2), stand=1, shadow=True):
    """Режет лист монстра на кадры: строки — вниз/влево/вправо/вверх, колонки — кадры шага."""
    frames, feet = {}, 0
    for r, d in enumerate(("down", "left", "right", "up")):
        row = []
        for c in range(ncols):
            f = sheet.subsurface((ox + c * fw, oy + r * fh, fw, fh)).copy()
            feet = max(feet, f.get_bounding_rect().bottom)
            row.append(pygame.transform.scale(f, (round(fw * scale), round(fh * scale))))
        frames[d] = row
    return {"frames": frames, "foot": round(feet * scale), "cycle": cycle, "stand": stand, "shadow": shadow}


def load_item_atlas():
    """Иконки оружия, брони, артефактов и зелий из items2.png (+ items2.json с их положением)."""
    atlas, path = _load_plain("items2.png"), os.path.join(ASSET_DIR, "items2.json")
    if atlas is None or not os.path.exists(path):
        return
    try:
        with open(path, "r", encoding="utf-8") as f:
            for name, (x, y, w, h) in json.load(f).items():
                _ICON_SRC[name] = atlas.subsurface((x, y, w, h)).copy()
    except (OSError, ValueError, pygame.error):
        pass


class Pickup:
    """Палка или камень, лежащие на земле (подбираются клавишей E)."""
    def __init__(self, kind, x, y, variant=0):
        self.kind, self.x, self.y, self.variant = kind, x, y, variant

    def draw(self, surface, cam, sprites):
        img = sprites.pickup[self.kind][self.variant % len(sprites.pickup[self.kind])]
        surface.blit(img, (int(self.x - img.get_width() / 2 - cam[0]), int(self.y - img.get_height() / 2 - cam[1])))


class Boulder:
    """Большой валун: преграда, которую разбивает кирка (даёт камни)."""
    radius = 26

    def __init__(self, x, y):
        self.x, self.y = x, y

    def draw(self, surface, cam, sprites):
        img = sprites.boulder
        surface.blit(img, (int(self.x - img.get_width() / 2 - cam[0]), int(self.y - img.get_height() + 10 - cam[1])))


class Chest:
    def __init__(self, x, y):
        self.x, self.y, self.open = x, y, False
        # внутри сундука с самого начала лежат припасы
        self.items = [{"name": "Дерево", "count": 4}, {"name": "Кокос", "count": 3}] + [None] * (CHEST_SLOTS - 2)

    def draw(self, surface, cam, sprites):
        img = sprites.chest_open if self.open else sprites.chest_closed
        surface.blit(img, (int(self.x - img.get_width() / 2 - cam[0]),
                           int(self.y - img.get_height() - cam[1])))


class Plane:
    """Разбитый самолёт на карте. Корпус твёрдый, войти можно через пролом (E)."""
    def __init__(self, x, y, img):
        self.x, self.y, self.img = x, y, img     # (x, y) — середина нижнего края спрайта
        self.w, self.h = img.get_size()
        self.block = pygame.Rect(x - self.w // 2 + 50, y - 50, self.w - 100, 50)       # то, через что не пройти
        self.door = (x + int(self.w * 0.09), y + 8)                                   # место входа (под проломом)
        self.zone = pygame.Rect(x - self.w // 2 - 140, y - self.h - 140, self.w + 280, self.h + 300)  # тут ничего не растёт

    def draw(self, surface, cam):
        surface.blit(self.img, (int(self.x - self.w / 2 - cam[0]), int(self.y - self.h - cam[1])))


PLANE_LOOT = [              # находки в салоне разбившегося самолёта (координаты картинки plane_interior.png)
    {"id": 0, "at": (1032, 230), "r": 60, "text": "E — открыть аптечку",
     "items": [{"name": "Лечебное зелье", "count": 2}]},
    {"id": 1, "at": (355, 262), "r": 60, "text": "E — обыскать сумку",
     "items": [{"name": STONE, "count": 3}, {"name": STICK, "count": 3}]},
    {"id": 2, "at": (565, 390), "r": 60, "text": "E — открыть чемодан",
     "items": [{"name": "Копьё", "count": 1}]},
]


class PlaneInterior:
    """Салон самолёта (вид сверху): герой ходит по проходу и между креслами.
    Проходимые места берутся из plane_interior_mask.png (белое — можно ходить, зелёное — выход).
    В салоне также разбросан лут (PLANE_LOOT) — аптечка, сумки, чемодан."""
    SPAWN = (1090, 319)       # где появляется герой (координаты исходной картинки интерьера)

    def __init__(self, sprites):
        img = sprites.interior
        self.mask = sprites.interior_mask
        iw, ih = img.get_size()
        self.scale = min((SCREEN_W - 60) / iw, (SCREEN_H - 100) / ih)
        self.img = pygame.transform.smoothscale(img, (int(iw * self.scale), int(ih * self.scale)))
        self.ox = (SCREEN_W - self.img.get_width()) // 2
        self.oy = (SCREEN_H - self.img.get_height()) // 2
        self.px = self.py = 0.0

    def to_screen(self, sx, sy):
        return self.ox + sx * self.scale, self.oy + sy * self.scale

    def mask_at(self, x, y):
        mx, my = int((x - self.ox) / self.scale), int((y - self.oy) / self.scale)
        if 0 <= mx < self.mask.get_width() and 0 <= my < self.mask.get_height():
            c = self.mask.get_at((mx, my))
            return c[1] > 128, (c[1] > 128 and c[0] < 128)      # (можно стоять, зона выхода)
        return False, False

    def can_stand(self, x, y):
        return all(self.mask_at(x + dx, y + dy)[0] for dx in (-11, 11) for dy in (-8, 0))

    def at_exit(self):
        return self.mask_at(self.px, self.py)[1]

    def nearby_loot(self, world):
        best, best_d = None, 1e9
        for spot in PLANE_LOOT:
            if spot["id"] in world.plane_loot_taken:
                continue
            sx, sy = self.to_screen(*spot["at"])
            d = math.hypot(self.px - sx, self.py - sy)
            if d <= spot["r"] * self.scale and d < best_d:
                best, best_d = spot, d
        return best

    def enter(self, world):
        self.px, self.py = self.to_screen(*self.SPAWN)
        world.face = "left"

    def update(self, dt, world):
        keys = pygame.key.get_pressed()
        running = world.tick_needs(dt, keys)
        dx = (keys[pygame.K_d] or keys[pygame.K_RIGHT]) - (keys[pygame.K_a] or keys[pygame.K_LEFT])
        dy = (keys[pygame.K_s] or keys[pygame.K_DOWN]) - (keys[pygame.K_w] or keys[pygame.K_UP])
        length = math.hypot(dx, dy)
        old = (self.px, self.py)
        if length:
            dx, dy = dx / length, dy / length
            speed = world.speed * 0.8 * (1.55 if running and world.stamina > 0 else 1)
            nx, ny = self.px + dx * speed * dt, self.py + dy * speed * dt
            if self.can_stand(nx, self.py):
                self.px = nx
            if self.can_stand(self.px, ny):
                self.py = ny
            if abs(dx) > abs(dy):
                world.face = "left" if dx < 0 else "right"
            else:
                world.face = "up" if dy < 0 else "down"
        moved = math.hypot(self.px - old[0], self.py - old[1])
        world.moving = moved > 0.01
        if world.moving:
            world.walk_phase += moved / STRIDE
        else:
            world.walk_phase = 0.0
            world.anim += dt * 2.5
        world.floats = [f for f in world.floats if (f.__setitem__(3, f[3] - dt) or f[3] > 0)]
        loot = self.nearby_loot(world)
        if loot is not None:
            world.hint = loot["text"]
        else:
            world.hint = "E — выйти из самолёта" if self.at_exit() else ""
        for item in list(world.pending_entry):      # монстры, пришедшие в самолёт следом за героем
            item[0] -= dt
            if item[0] <= 0:
                world.pending_entry.remove(item)
                self.place_monster(world, item[1])
        for m in world.inside_monsters:
            self.update_monster(m, dt, world)
        world.inside_monsters = [m for m in world.inside_monsters if m.alpha > 0 and m.hp > 0]

    def place_monster(self, world, m):
        bx, by = self.to_screen(*self.SPAWN)
        x, y = bx, by
        for _ in range(20):
            tx, ty = bx + random.uniform(-30, 30), by + random.uniform(-14, 14)
            if self.can_stand(tx, ty):
                x, y = tx, ty
                break
        m.x, m.y, m.state, m.cool, m.inside = x, y, "chase", 0.9, True
        world.inside_monsters.append(m)

    def update_monster(self, m, dt, world):
        m.apply_knock(dt, self.can_stand)
        if m.leaving:
            m.alpha -= 255 * dt / 2.5
            m.moving = False
            return
        dx, dy = self.px - m.x, self.py - m.y
        d = math.hypot(dx, dy)
        reach = m.hit_range * self.scale
        m.cool -= dt
        if d > reach - 6:
            m.move_dir(dx, dy, m.speed * 0.8, dt, self.can_stand)
        else:
            m.moving = False
            m.look(dx, dy)
        if d <= reach and m.cool <= 0:
            m.cool = MONSTER_COOLDOWN if world.hurt_player(m.damage) else 0.3

    def interact(self, world):
        loot = self.nearby_loot(world)
        if loot is not None:
            ok = True
            for it in loot["items"]:
                if not world.add_item(it["name"], it["count"]):
                    ok = False
                    break
            if ok:
                world.plane_loot_taken.add(loot["id"])
                names = ", ".join("+%d %s" % (it["count"], it["name"]) for it in loot["items"])
                world._say_at_player(names)
            else:
                world._say_at_player("Инвентарь полон")
            return
        if self.at_exit():
            world.exit_plane()

    def draw(self, world):
        world.screen.fill((0, 0, 0))
        world.screen.blit(self.img, (self.ox, self.oy))
        for spot in PLANE_LOOT:
            if spot["id"] in world.plane_loot_taken:
                continue
            sx, sy = self.to_screen(*spot["at"])
            glow = int(170 + 60 * math.sin(world.anim * 2))
            pygame.draw.circle(world.screen, (glow, glow - 40, 60), (int(sx), int(sy)), 10, 2)
        items = [(self.py, lambda: world.draw_player_at(self.px, self.py))]
        for m in world.inside_monsters:
            items.append((m.y, lambda o=m: o.draw(world.screen, world.sprites, (0, 0))))
        for _, fn in sorted(items, key=lambda it: it[0]):
            fn()
        world.draw_overlay((0, 0))


class HomeInterior:
    """Интерьер дома игрока: ходит по проходимым местам из home_mask.png (зелёное — пол),
    взаимодействия (кровать/стул/комод/камин/книги) берутся из home_def.HOME_SPOTS."""
    SPAWN = home_def.HOME_START

    def __init__(self, sprites):
        img = sprites.home_interior
        self.mask = sprites.home_mask
        iw, ih = img.get_size()
        self.scale = min((SCREEN_W - 60) / iw, (SCREEN_H - 100) / ih)
        self.img = pygame.transform.smoothscale(img, (int(iw * self.scale), int(ih * self.scale)))
        self.ox = (SCREEN_W - self.img.get_width()) // 2
        self.oy = (SCREEN_H - self.img.get_height()) // 2
        self.px = self.py = 0.0
        self.seat = None          # если герой сидит: (face, stand_x, stand_y)
        self.sitting_at = None

    def to_screen(self, sx, sy):
        return self.ox + sx * self.scale, self.oy + sy * self.scale

    def from_screen(self, x, y):
        return (x - self.ox) / self.scale, (y - self.oy) / self.scale

    def can_stand(self, x, y):
        if self.mask is None:
            return True
        for dx, dy in ((-11, 11), (11, 11), (-11, 0), (11, 0)):
            mx, my = int((x + dx - self.ox) / self.scale), int((y + dy - self.oy) / self.scale)
            if not (0 <= mx < self.mask.get_width() and 0 <= my < self.mask.get_height()):
                return False
            if self.mask.get_at((mx, my))[1] <= 128:
                return False
        return True

    def enter(self, world):
        self.px, self.py = self.to_screen(*self.SPAWN)
        self.seat = None
        world.face = "down"

    def nearest_spot(self):
        sx, sy = self.from_screen(self.px, self.py)
        best, best_d = None, 999
        for spot in home_def.HOME_SPOTS:
            d = math.hypot(spot["at"][0] - sx, spot["at"][1] - sy)
            if d <= spot["r"] and d < best_d:
                best, best_d = spot, d
        return best

    def update(self, dt, world):
        running = world.tick_needs(dt, keys=pygame.key.get_pressed())
        if world.dialogue is not None or world.book is not None:
            world.anim += dt * 2.5
            return
        if self.seat is not None:
            world.moving = False
            world.anim += dt * 2.5
            self.sitting_at = None
            return
        keys = pygame.key.get_pressed()
        dx = (keys[pygame.K_d] or keys[pygame.K_RIGHT]) - (keys[pygame.K_a] or keys[pygame.K_LEFT])
        dy = (keys[pygame.K_s] or keys[pygame.K_DOWN]) - (keys[pygame.K_w] or keys[pygame.K_UP])
        length = math.hypot(dx, dy)
        old = (self.px, self.py)
        if length:
            dx, dy = dx / length, dy / length
            speed = world.speed * 0.8 * (1.55 if running and world.stamina > 0 else 1)
            nx, ny = self.px + dx * speed * dt, self.py + dy * speed * dt
            if self.can_stand(nx, self.py):
                self.px = nx
            if self.can_stand(self.px, ny):
                self.py = ny
            if abs(dx) > abs(dy):
                world.face = "left" if dx < 0 else "right"
            else:
                world.face = "up" if dy < 0 else "down"
        moved = math.hypot(self.px - old[0], self.py - old[1])
        world.moving = moved > 0.01
        if world.moving:
            world.walk_phase += moved / STRIDE
        else:
            world.walk_phase = 0.0
            world.anim += dt * 2.5
        world.floats = [f for f in world.floats if (f.__setitem__(3, f[3] - dt) or f[3] > 0)]
        spot = self.nearest_spot()
        world.hint = spot["text"] if spot else ""

    def interact(self, world):
        if self.seat is not None:
            face, sx, sy = self.seat
            self.px, self.py = self.to_screen(sx, sy)
            world.face = face
            self.seat = None
            return
        spot = self.nearest_spot()
        if spot is None:
            return
        kind = spot["kind"]
        if kind == "exit":
            world.exit_home()
        elif kind == "bed":
            world.sleep_in_bed()
        elif kind == "seat":
            fx, fy = spot["seat"]
            self.px, self.py = self.to_screen(fx, fy)
            self.seat = (spot["face"], spot["stand"][0], spot["stand"][1])
            world.face = spot["face"]
        elif kind == "storage":
            world.open_home_storage(spot["id"])
        elif kind == "fire":
            world.say("Приятное тепло...", world.player.centerx, world.player.top)
        elif kind == "msg":
            world.show_book(spot["lines"])

    def draw(self, world):
        world.screen.fill((10, 8, 10))
        world.screen.blit(self.img, (self.ox, self.oy))
        world.draw_player_at(self.px, self.py)
        world.draw_overlay((0, 0))


class Monster:
    """Враг: ночной монстр острова, зомби или скелет подземелья, босс. Бродит рядом с «домом»,
    заметив героя, преследует и бьёт. Здоровье, урон и скорость задаются при создании."""
    def __init__(self, kind, x, y, hp=NIGHT_MONSTER_HP, damage=None, sheet="night", speed=None,
                 radius=22, aggro=MONSTER_AGGRO, ai="melee", name="", boss=False):
        self.kind, self.sheet = kind, sheet
        self.x, self.y = float(x), float(y)       # точка под ногами
        self.home = (float(x), float(y))
        self.face = "down"
        self.hp = self.max_hp = float(hp)
        self.damage = MONSTER_DAMAGE if damage is None else damage
        self.speed = speed if speed is not None else random.uniform(*MONSTER_SPEED)
        self.radius, self.aggro, self.ai, self.name, self.boss = radius, aggro, ai, name, boss
        self.hit_range = radius + 38 if boss else MONSTER_HIT_RANGE
        self.state = "wander"                     # wander — бродит, chase — преследует героя
        self.dir = (0.0, 0.0)
        self.turn_t = 0.0
        self.cool = random.uniform(0.5, 1.2)      # пауза до следующего удара
        self.phase = 0.0
        self.moving = False
        self.alpha = 255                          # на рассвете монстры растворяются
        self.leaving = False
        self.inside = False                       # True — находится в салоне самолёта
        self.stuck = 0.0
        self.uid = None
        self.lost = 0.0                           # сколько секунд не видит героя (подземелье)
        self.kx = self.ky = 0.0                   # отбрасывание после удара
        self.hit_t = 0.0
        self.charge_cd, self.charge_t, self.windup, self.cx, self.cy = 4.0, 0.0, 0.0, 0.0, 0.0   # рывок быка

    def look(self, dx, dy):
        if abs(dx) > abs(dy):
            self.face = "left" if dx < 0 else "right"
        else:
            self.face = "up" if dy < 0 else "down"

    def apply_knock(self, dt, free):
        """Отбрасывание после удара героя и таймер вспышки."""
        if self.kx or self.ky:
            nx, ny = self.x + self.kx * dt, self.y + self.ky * dt
            if free(nx, ny):
                self.x, self.y = nx, ny
            f = max(0.0, 1 - 9 * dt)
            self.kx *= f
            self.ky *= f
            if abs(self.kx) + abs(self.ky) < 8:
                self.kx = self.ky = 0.0
        self.hit_t = max(0.0, self.hit_t - dt)

    def move_dir(self, dx, dy, speed, dt, free):
        """Шаг в сторону (dx, dy); если путь закрыт — пробует обойти препятствие."""
        length = math.hypot(dx, dy)
        if length < 1e-6:
            self.moving = False
            return
        if self.stuck > 0.5:                      # застрял — на мгновение идёт в случайную сторону
            a = random.uniform(0, math.tau)
            dx, dy, length, self.stuck = math.cos(a), math.sin(a), 1.0, 0.25
        dx, dy = dx / length, dy / length
        for off in (0, 0.6, -0.6, 1.2, -1.2, 1.9, -1.9):
            c, s = math.cos(off), math.sin(off)
            vx, vy = dx * c - dy * s, dx * s + dy * c
            nx, ny = self.x + vx * speed * dt, self.y + vy * speed * dt
            if free(nx, ny):
                self.phase += math.hypot(nx - self.x, ny - self.y) / MONSTER_STRIDE
                self.x, self.y = nx, ny
                self.moving = True
                self.stuck = max(0.0, self.stuck - dt)
                self.look(vx, vy)
                return
        self.moving = False
        self.stuck += dt

    def wander(self, dt, free):
        self.turn_t -= dt
        if self.turn_t <= 0:
            self.turn_t = random.uniform(1.5, 3.5)
            if random.random() < 0.4:
                self.dir = (0.0, 0.0)
            else:
                a = random.uniform(0, math.tau)
                self.dir = (math.cos(a), math.sin(a))
            if math.hypot(self.x - self.home[0], self.y - self.home[1]) > 230:     # слишком далеко от кучки — назад
                self.dir = (self.home[0] - self.x, self.home[1] - self.y)
        if self.dir != (0.0, 0.0):
            self.move_dir(self.dir[0], self.dir[1], 45, dt, free)
        else:
            self.moving = False

    def draw(self, surface, sprites, cam):
        data = sprites.mon_sets[self.sheet][self.kind]
        frames = data["frames"][self.face]
        cyc = data["cycle"]
        img = frames[cyc[int(self.phase) % len(cyc)]] if self.moving else frames[data["stand"]]
        if self.alpha < 255 or self.hit_t > 0:
            img = img.copy()
            if self.alpha < 255:
                img.set_alpha(max(0, int(self.alpha)))
            if self.hit_t > 0:                    # короткая белая вспышка при ударе
                img.fill((90, 90, 90), special_flags=pygame.BLEND_RGB_ADD)
        sx, sy = self.x - cam[0], self.y - cam[1]
        if data.get("shadow", True):
            sw = img.get_width() * 0.55
            pygame.draw.ellipse(surface, (18, 26, 22), (sx - sw / 2, sy - 7, sw, 14))
        surface.blit(img, (int(sx - img.get_width() / 2), int(sy - data["foot"])))
        if 0 < self.hp < self.max_hp and not self.boss:        # полоска здоровья над раненым врагом
            bw = 46
            bx, by = int(sx - bw / 2), int(sy - data["foot"] - 10)
            pygame.draw.rect(surface, (20, 14, 14), (bx - 1, by - 1, bw + 2, 7))
            pygame.draw.rect(surface, (200, 50, 45), (bx, by, int(bw * self.hp / self.max_hp), 5))


# ---------- подземелье ----------
TILE = 64                       # размер клетки на экране (клетка в тайлсете 32x32, увеличивается вдвое)
DG_W, DG_H = 150, 110           # размер уровня в клетках (9600 x 7040 пикселей)
DG_THEMES = [                   # колонка стен в тайлсете, пол (колонка, строка), цвет полумрака, название
    {"wall": 0, "floor": (6, 8), "ambient": (150, 152, 178), "name": "КАМЕННЫЕ ПЕЩЕРЫ"},
    {"wall": 3, "floor": (7, 8), "ambient": (112, 150, 124), "name": "ЗАМШЕЛЫЕ ЗАЛЫ"},
    {"wall": 6, "floor": (8, 8), "ambient": (160, 108, 108), "name": "КРОВАВЫЕ ЧЕРТОГИ"},
]
DG_ENEMIES = {                  # ключ: лист, вид, здоровье, урон, скорость, дальность обзора, радиус
    "zombie_small": ("zombie", 0, 45, 6, 105, 380, 20),
    "zombie_big": ("zombie", 1, 110, 10, 85, 420, 26),
    "night": ("night", None, 95, 10, 140, 450, 22),
}
DG_SCALE = {1: (1.0, 0), 2: (1.7, 4), 3: (2.6, 8)}       # на каждом уровне враги живучее и бьют сильнее
BOSSES = {
    2: {"name": "КОРОЛЬ ГОБЛИНОВ", "sheet": "goblin", "hp": 1300, "damage": 15, "speed": 105, "radius": 62, "ai": "melee"},
    3: {"name": "БЫК-ДЕМОН", "sheet": "bull", "hp": 3000, "damage": 30, "speed": 125, "radius": 70, "ai": "bull"},
}


class DungeonArt:
    """Тайлы подземелья из dungeon_tiles.png."""
    def __init__(self, sheet):
        def tile(c, r, flip=(False, False)):
            t = pygame.transform.scale(sheet.subsurface((c * 32, r * 32, 32, 32)), (TILE, TILE))
            return pygame.transform.flip(t, flip[0], flip[1]) if (flip[0] or flip[1]) else t
        self.wall, self.floor = [], []
        for th in DG_THEMES:
            c = th["wall"]
            self.wall.append({"face": tile(c, 0), "face2": tile(c + 1, 0), "mass": tile(c + 2, 0),
                              "deco": [tile(c + 1, 1), tile(c, 2), tile(c + 2, 1)]})
            fc, fr = th["floor"]
            self.floor.append([tile(fc, fr), tile(fc, fr, (True, False)), tile(fc, fr, (False, True)), tile(fc, fr, (True, True))])
        self.stairs_down = tile(0, 3)
        self.stairs_up = tile(1, 3)

    def tile_at(self, lv, tx, ty):
        t = lv.depth - 1
        if lv.grid[ty][tx] == 0:
            return self.floor[t][(tx * 7 + ty * 13) % 4]
        near = False
        for ny in range(max(0, ty - 1), min(DG_H, ty + 2)):
            for nx in range(max(0, tx - 1), min(DG_W, tx + 2)):
                if lv.grid[ny][nx] == 0:
                    near = True
        w = self.wall[t]
        if not near:
            return w["mass"]
        h = (tx * 73856093 ^ ty * 19349663) % 100
        if h < 4:
            return w["deco"][h % len(w["deco"])]
        return w["face"] if h % 2 else w["face2"]


class DungeonLevel:
    """Один уровень: комнаты и коридоры, враги, сундуки, лестницы и (на 2 и 3 уровнях) босс."""
    def __init__(self, depth, seed, saved=None, counts=None):
        self.depth = depth
        counts = counts or {}
        rng = random.Random(seed * 7919 + depth * 104729)
        self.grid = [[1] * DG_W for _ in range(DG_H)]
        self.dead_uids = set()
        self.enemies, self.chests = [], []
        self.boss, self.boss_dead = None, False
        self._rooms(rng)
        self._corridors(rng)
        self._populate(rng, counts)
        if saved:
            self.apply_saved(saved)

    def _set(self, x, y):
        if 1 <= x < DG_W - 1 and 1 <= y < DG_H - 1:
            self.grid[y][x] = 0

    def _carve(self, x, y, w, h):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self._set(xx, yy)

    def _rooms(self, rng):
        start = (4, rng.randint(8, DG_H - 18), 10, 9)
        boss = (DG_W - 28, rng.randint(8, DG_H - 24), 22, 16)
        rooms = [start, boss]

        def ok(r):
            x, y, w, h = r
            return all(x + w + 3 <= o[0] or o[0] + o[2] + 3 <= x or y + h + 3 <= o[1] or o[1] + o[3] + 3 <= y
                       for o in rooms)
        tries = 0
        while len(rooms) < 48 and tries < 1500:
            tries += 1
            w, h = rng.randint(7, 15), rng.randint(6, 12)
            r = (rng.randint(3, DG_W - w - 4), rng.randint(3, DG_H - h - 4), w, h)
            if ok(r):
                rooms.append(r)
        self.rooms = rooms
        for x, y, w, h in rooms:
            self._carve(x, y, w, h)

    def _hline(self, y, xa, xb):
        for x in range(min(xa, xb), max(xa, xb) + 1):
            for dy in (-1, 0, 1):
                self._set(x, y + dy)

    def _vline(self, x, ya, yb):
        for y in range(min(ya, yb), max(ya, yb) + 1):
            for dx in (-1, 0, 1):
                self._set(x + dx, y)

    def _corridors(self, rng):
        rooms = self.rooms

        def center(r):
            return r[0] + r[2] // 2, r[1] + r[3] // 2
        order = sorted(range(len(rooms)), key=lambda i: center(rooms[i])[0])
        links = []
        for k in range(1, len(order)):                  # каждая комната соединена с ближайшей из предыдущих
            a = order[k]
            ax, ay = center(rooms[a])
            b = min(order[:k], key=lambda j: (center(rooms[j])[0] - ax) ** 2 + (center(rooms[j])[1] - ay) ** 2)
            links.append((a, b))
        for _ in range(10):                             # несколько лишних проходов — получаются петли
            a, b = rng.sample(range(len(rooms)), 2)
            links.append((a, b))
        for a, b in links:
            (x1, y1), (x2, y2) = center(rooms[a]), center(rooms[b])
            if rng.random() < 0.5:
                self._hline(y1, x1, x2)
                self._vline(x2, y1, y2)
            else:
                self._vline(x1, y1, y2)
                self._hline(y2, x1, x2)

    def _populate(self, rng, counts):
        rooms = self.rooms
        sx, sy, sw, sh = rooms[0]
        bx, by, bw, bh = rooms[1]
        self.up = (sx + 1, sy + sh // 2)                                        # лестница наверх у входа
        self.down = (bx + bw - 2, by + bh // 2) if self.depth < 3 else None     # лестница вниз за боссом
        hp_mult, dmg_add = DG_SCALE[self.depth]
        uid = 0
        for ri, (x, y, w, h) in enumerate(rooms):
            if ri == 0:
                continue                                                         # первая комната — безопасная
            n = max(3, min(9, w * h // 26))
            if ri == 1:
                n = 9 if self.depth == 1 else 6
            for _ in range(n):
                tx, ty = rng.randint(x + 1, x + w - 2), rng.randint(y + 1, y + h - 2)
                roll = rng.random()
                key = "zombie_small" if roll < 0.42 else ("zombie_big" if roll < 0.70 else "night")
                sheet, kind, hp, dmg, spd, aggro, rad = DG_ENEMIES[key]
                if kind is None:
                    kind = rng.randrange(8)
                if counts.get(sheet, 0) <= kind:                                 # нет такого листа — берём ночного монстра
                    sheet, kind, hp, dmg, spd, aggro, rad = DG_ENEMIES["night"]
                    kind = rng.randrange(8)
                    if counts.get(sheet, 0) <= kind:
                        continue
                m = Monster(kind, (tx + 0.5) * TILE, (ty + 0.9) * TILE, hp=hp * hp_mult, damage=dmg + dmg_add,
                            sheet=sheet, speed=spd, radius=rad, aggro=aggro)
                m.uid = uid
                uid += 1
                self.enemies.append(m)
            if ri != 1 and rng.random() < 0.45:
                tx, ty = rng.randint(x + 1, x + w - 2), rng.randint(y + 1, y + h - 2)
                c = Chest((tx + 0.5) * TILE, (ty + 0.95) * TILE)
                c.items = (roll_loot(rng, self.depth) + [None] * CHEST_SLOTS)[:CHEST_SLOTS]
                self.chests.append(c)
        cfg = BOSSES.get(self.depth)
        if cfg and counts.get(cfg["sheet"], 0) > 0:
            boss = Monster(0, (bx + bw // 2 + 2) * TILE, (by + bh // 2 + 0.9) * TILE, hp=cfg["hp"], damage=cfg["damage"],
                           sheet=cfg["sheet"], speed=cfg["speed"], radius=cfg["radius"], aggro=900, ai=cfg["ai"],
                           name=cfg["name"], boss=True)
            boss.uid = "boss"
            self.enemies.append(boss)
            self.boss = boss

    # ----- состояние для сохранения -----
    def to_save(self):
        return {"dead": list(self.dead_uids), "boss_dead": self.boss_dead,
                "chests": [{"x": c.x, "y": c.y, "open": c.open, "items": c.items} for c in self.chests]}

    def apply_saved(self, s):
        self.dead_uids = set(s.get("dead", []))
        self.enemies = [m for m in self.enemies if m.uid not in self.dead_uids]
        self.boss_dead = bool(s.get("boss_dead"))
        if self.boss_dead or "boss" in self.dead_uids:
            self.boss = None
        if "chests" in s:
            chests = []
            for cd in s["chests"]:
                c = Chest(float(cd["x"]), float(cd["y"]))
                c.open = bool(cd.get("open"))
                c.items = _clean_slots(cd.get("items", []), CHEST_SLOTS)
                chests.append(c)
            self.chests = chests

    # ----- геометрия -----
    def solid_px(self, x, y):
        tx, ty = int(x // TILE), int(y // TILE)
        return tx < 0 or ty < 0 or tx >= DG_W or ty >= DG_H or self.grid[ty][tx] == 1

    def free(self, x, y):
        """Можно ли стоять ногами в точке (x, y)."""
        return not (self.solid_px(x - 11, y) or self.solid_px(x + 11, y)
                    or self.solid_px(x - 11, y - 8) or self.solid_px(x + 11, y - 8))

    def los(self, x0, y0, x1, y1):
        """Нет ли стен на прямой между двумя точками."""
        d = math.hypot(x1 - x0, y1 - y0)
        steps = int(d // 24) + 1
        for i in range(1, steps):
            t = i / steps
            if self.solid_px(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t - 20):
                return False
        return True


class Dungeon:
    """Сцена подземелья: герой ходит по клеткам, сражается с врагами, открывает сундуки, спускается по лестницам."""
    def __init__(self, world):
        self.art = DungeonArt(world.sprites.dungeon_sheet)
        self.levels = {}
        self.depth = 1
        self.px = self.py = 0.0
        self.cam = (0, 0)
        self.banner, self.banner_t = "", 0.0
        self.dark = self.light = self.torch_light = None
        self.font_big = pygame.font.SysFont("consolas", 38, bold=True)
        self.font = pygame.font.SysFont("consolas", 20, bold=True)

    def level(self):
        return self.levels[self.depth]

    def load_level(self, world, depth):
        if depth not in self.levels:
            counts = {k: len(v) for k, v in world.sprites.mon_sets.items()}
            self.levels[depth] = DungeonLevel(depth, world.dungeon_seed, world.dungeon_saved.get(str(depth)), counts)
        return self.levels[depth]

    def enter(self, world, depth, arrive="up", pos=None):
        self.depth = depth
        lv = self.load_level(world, depth)
        if pos is not None:
            self.px, self.py = pos
        else:
            tx, ty = lv.up if arrive == "up" else lv.down
            self.px, self.py = (tx + (1.6 if arrive == "up" else -1.6)) * TILE, (ty + 0.9) * TILE
        if not lv.free(self.px, self.py):
            for r in range(8, 300, 8):
                done = False
                for k in range(12):
                    a = k * math.tau / 12
                    x, y = self.px + math.cos(a) * r, self.py + math.sin(a) * r
                    if lv.free(x, y):
                        self.px, self.py, done = x, y, True
                        break
                if done:
                    break
        world.scene = "dungeon"
        world.face = "right" if arrive == "up" else "left"
        world.hint, world.floats = "", []
        self.banner = "%s — УРОВЕНЬ %d" % (DG_THEMES[depth - 1]["name"], depth)
        self.banner_t = 3.5

    # ---------- события ----------
    def on_kill(self, m, world):
        lv = self.level()
        lv.dead_uids.add(m.uid)
        if m.boss:
            lv.boss_dead = True
            c = Chest(m.x, m.y)
            c.items = (roll_loot(random.Random(world.dungeon_seed + lv.depth * 777), lv.depth, boss=True) + [None] * CHEST_SLOTS)[:CHEST_SLOTS]
            lv.chests.append(c)
            self.banner = "БОСС ПОВЕРЖЕН!" if lv.depth < 3 else "ПОДЗЕМЕЛЬЕ ПРОЙДЕНО!"
            self.banner_t = 5.0

    # ---------- обновление ----------
    def update(self, dt, world):
        keys = pygame.key.get_pressed()
        running = world.tick_needs(dt, keys)
        lv = self.level()
        dx = (keys[pygame.K_d] or keys[pygame.K_RIGHT]) - (keys[pygame.K_a] or keys[pygame.K_LEFT])
        dy = (keys[pygame.K_s] or keys[pygame.K_DOWN]) - (keys[pygame.K_w] or keys[pygame.K_UP])
        length = math.hypot(dx, dy)
        old = (self.px, self.py)
        if length:
            dx, dy = dx / length, dy / length
            speed = world.speed * (1.55 if running and world.stamina > 0 else 1)
            nx, ny = self.px + dx * speed * dt, self.py + dy * speed * dt
            if lv.free(nx, self.py):
                self.px = nx
            if lv.free(self.px, ny):
                self.py = ny
            if abs(dx) > abs(dy):
                world.face = "left" if dx < 0 else "right"
            else:
                world.face = "up" if dy < 0 else "down"
        moved = math.hypot(self.px - old[0], self.py - old[1])
        world.moving = moved > 0.01
        if world.moving:
            world.walk_phase += moved / STRIDE
        else:
            world.walk_phase = 0.0
            world.anim += dt * 2.5
        self.update_enemies(dt, world, lv)
        lv.enemies = [m for m in lv.enemies if m.hp > 0]
        self.banner_t = max(0.0, self.banner_t - dt)
        world.floats = [f for f in world.floats if (f.__setitem__(3, f[3] - dt) or f[3] > 0)]
        world.hint = self.hint_text(lv)

    def update_enemies(self, dt, world, lv):
        free = lv.free
        px, py = self.px, self.py
        for m in lv.enemies:
            m.apply_knock(dt, free)
            dx, dy = px - m.x, py - m.y
            d = math.hypot(dx, dy)
            if d > 1800:
                m.moving = False
                continue
            sees = d < m.aggro and lv.los(m.x, m.y, px, py)
            if m.state == "wander":
                if sees:
                    m.state, m.lost = "chase", 0.0
            else:
                m.lost = 0.0 if sees else m.lost + dt
                if m.lost > 3.0 or d > m.aggro * 2:
                    m.state, m.home = "wander", (m.x, m.y)
            if m.state != "chase":
                m.wander(dt, free)
                continue
            m.cool -= dt
            if m.ai == "bull":                                    # бык делает рывок
                m.charge_cd -= dt
                if m.charge_t > 0:
                    m.charge_t -= dt
                    nx, ny = m.x + m.cx * 430 * dt, m.y + m.cy * 430 * dt
                    if free(nx, ny):
                        m.phase += 430 * dt / MONSTER_STRIDE
                        m.x, m.y, m.moving = nx, ny, True
                    else:
                        m.charge_t = 0.0
                    m.look(m.cx, m.cy)
                    if d <= m.hit_range + 24 and m.cool <= 0:
                        m.cool = MONSTER_COOLDOWN if world.hurt_player(m.damage) else 0.3
                    continue
                if m.windup > 0:
                    m.windup -= dt
                    m.moving = False
                    if m.windup <= 0:
                        m.charge_t = 0.75
                    continue
                if m.charge_cd <= 0 and sees and 220 < d < 800:
                    m.windup, m.cx, m.cy, m.charge_cd = 0.45, dx / d, dy / d, 6.0
                    m.look(dx, dy)
                    world.say("!!!", m.x, m.y - 190)
                    continue
            if d > m.hit_range - 6:
                m.move_dir(dx, dy, m.speed, dt, free)
            else:
                m.moving = False
                m.look(dx, dy)
            if d <= m.hit_range and m.cool <= 0:
                m.cool = MONSTER_COOLDOWN if world.hurt_player(m.damage) else 0.3

    # ---------- взаимодействие ----------
    def _stairs(self, lv):
        out = []
        if lv.up:
            out.append(("up", (lv.up[0] + 0.5) * TILE, (lv.up[1] + 1.0) * TILE))
        if lv.down:
            out.append(("down", (lv.down[0] + 0.5) * TILE, (lv.down[1] + 1.0) * TILE))
        return out

    def _target(self, lv):
        best, best_d = None, 1e9
        for c in lv.chests:
            d = math.hypot(c.x - self.px, c.y - self.py)
            if d < 72 and d < best_d:
                best, best_d = ("chest", c), d
        for kind, sx, sy in self._stairs(lv):
            d = math.hypot(sx - self.px, sy - self.py)
            if d < 90 and d < best_d:
                best, best_d = (kind, None), d
        return best

    def hint_text(self, lv):
        t = self._target(lv)
        if not t:
            return ""
        if t[0] == "chest":
            return "E — открыть сундук"
        if t[0] == "up":
            return "E — выйти на остров" if self.depth == 1 else "E — подняться на уровень выше"
        if self.depth == 1 or lv.boss_dead or lv.boss is None:
            return "E — спуститься ниже"
        return "Сначала победи босса!"

    def interact(self, world):
        lv = self.level()
        t = self._target(lv)
        if not t:
            return
        if t[0] == "chest":
            t[1].open = True
            world.ui_request = ("box", t[1])
        elif t[0] == "up":
            if self.depth == 1:
                world.exit_dungeon()
            else:
                self.enter(world, self.depth - 1, "down")
        elif self.depth == 1 or lv.boss_dead or lv.boss is None:
            self.enter(world, self.depth + 1, "up")
        else:
            world.say("Сначала победи босса!", self.px, self.py - 90)

    # ---------- рисование ----------
    def draw(self, world):
        screen, lv = world.screen, self.level()
        sw, sh = screen.get_size()
        cam_x = int(max(0, min(DG_W * TILE - sw, self.px - sw / 2)))
        cam_y = int(max(0, min(DG_H * TILE - sh, self.py - sh / 2)))
        self.cam = (cam_x, cam_y)
        screen.fill((0, 0, 0))
        tx0, ty0 = cam_x // TILE, cam_y // TILE
        tx1, ty1 = min(DG_W, tx0 + sw // TILE + 2), min(DG_H, ty0 + sh // TILE + 2)
        for ty in range(ty0, ty1):
            for tx in range(tx0, tx1):
                screen.blit(self.art.tile_at(lv, tx, ty), (tx * TILE - cam_x, ty * TILE - cam_y))
        for kind, sx, sy in self._stairs(lv):                      # лестницы
            img = self.art.stairs_down if kind == "down" else self.art.stairs_up
            x, y = int(sx - TILE / 2 - cam_x), int(sy - TILE - cam_y)
            screen.blit(img, (x, y))
            arrow = self.font.render("▼" if kind == "down" else "▲", True, (240, 225, 150))
            screen.blit(arrow, (x + TILE // 2 - arrow.get_width() // 2, y - 22))
        cam = self.cam
        items = [(self.py, lambda: world.draw_player_at(self.px - cam_x, self.py - cam_y))]
        for c in lv.chests:
            items.append((c.y, lambda o=c: o.draw(screen, cam, world.sprites)))
        for m in lv.enemies:
            if cam_x - 200 < m.x < cam_x + sw + 200 and cam_y - 300 < m.y < cam_y + sh + 200:
                items.append((m.y, lambda o=m: o.draw(screen, world.sprites, cam)))
        for _, fn in sorted(items, key=lambda it: it[0]):
            fn()
        self._darken(world, lv, cam)
        world.draw_overlay(cam)
        self._draw_boss_bar(screen, lv)
        if self.banner_t > 0:
            txt = self.font_big.render(self.banner, True, (245, 230, 170))
            sh2 = self.font_big.render(self.banner, True, (10, 10, 12))
            x, y = (sw - txt.get_width()) // 2, 110
            alpha = min(1.0, self.banner_t / 1.0)
            txt.set_alpha(int(255 * alpha))
            sh2.set_alpha(int(255 * alpha))
            screen.blit(sh2, (x + 3, y + 3))
            screen.blit(txt, (x, y))

    def _darken(self, world, lv, cam):
        """Полумрак подземелья: тёмный слой с пятном света вокруг героя (факел светит ярче)."""
        screen = world.screen
        size = screen.get_size()
        if self.dark is None or self.dark.get_size() != size:
            self.dark = pygame.Surface(size)
            self.light = make_light(430)
        self.dark.fill(DG_THEMES[lv.depth - 1]["ambient"])
        held = world.inventory[world.selected_slot]
        light, radius = self.light, 430
        if held and held["name"] == TORCH:
            if self.torch_light is None:
                self.torch_light = make_light(600)
            light, radius = self.torch_light, 600
        lx, ly = self.px - cam[0], self.py - cam[1] - 30
        self.dark.blit(light, (lx - radius, ly - radius), special_flags=pygame.BLEND_RGB_ADD)
        screen.blit(self.dark, (0, 0), special_flags=pygame.BLEND_RGB_MULT)

    def _draw_boss_bar(self, screen, lv):
        boss = lv.boss
        if boss is None or boss.hp <= 0 or boss.state != "chase":
            return
        sw = screen.get_width()
        w, h = 700, 22
        x, y = (sw - w) // 2, 24
        pygame.draw.rect(screen, (12, 10, 10), (x - 3, y - 3, w + 6, h + 6), border_radius=5)
        pygame.draw.rect(screen, (150, 30, 30), (x, y, int(w * boss.hp / boss.max_hp), h), border_radius=4)
        pygame.draw.rect(screen, (200, 170, 100), (x - 3, y - 3, w + 6, h + 6), 2, border_radius=5)
        name = self.font.render("%s   %d / %d" % (boss.name, boss.hp, boss.max_hp), True, (245, 235, 205))
        screen.blit(name, ((sw - name.get_width()) // 2, y + h + 6))


class Entrance:
    """Вход в подземелье на острове: каменные руины с лестницей вниз. Дверь заперта, пока не найден ключ."""
    def __init__(self, x, y, img):
        self.x, self.y, self.img = x, y, img          # (x, y) — середина нижнего края
        self.w, self.h = img.get_size()
        self.block = pygame.Rect(x - self.w // 2 + 8, y - 44, self.w - 16, 44)
        self.door = (x, y + 14)
        self.zone = pygame.Rect(x - self.w // 2 - 160, y - self.h - 140, self.w + 320, self.h + 320)
        self.locked = True

    def draw(self, surface, cam):
        surface.blit(self.img, (int(self.x - self.w / 2 - cam[0]), int(self.y - self.h - cam[1])))


def make_entrance_img(sheet):
    """Руины из трёх плит стены сверху и арки с лестницей по центру снизу."""
    t = 96
    img = pygame.Surface((t * 3, t * 2), pygame.SRCALPHA)

    def tile(c, r):
        return pygame.transform.scale(sheet.subsurface((c * 32, r * 32, 32, 32)), (t, t))
    for i, (c, r) in enumerate([(0, 0), (1, 0), (0, 0)]):
        img.blit(tile(c, r), (i * t, 0))
    for i, (c, r) in enumerate([(1, 0), (0, 3), (0, 0)]):
        img.blit(tile(c, r), (i * t, t))
    return img


class House:
    """Разрушенный дом в джунглях: можно починить (дерево+камень), тогда он станет домом игрока."""
    def __init__(self, x, y, sprites):
        self.x, self.y = x, y            # середина нижнего края картинки
        self.sprites = sprites
        self.built = False
        img = sprites.house_ruined
        self.w, self.h = img.get_size()
        wall_top = y - int(self.h * 0.32)
        wall_h = int(self.h * 0.30)
        door_cx = x - int(self.w * 0.05)
        gap_half = 55                      # ширина дверного проёма в коллизии (чтобы не застревать на входе)
        left_x0 = x - self.w // 2 + 30
        left_w = max(0, (door_cx - gap_half) - left_x0)
        right_x0 = door_cx + gap_half
        right_w = max(0, (x + self.w // 2 - 30) - right_x0)
        self.blocks = [pygame.Rect(left_x0, wall_top, left_w, wall_h),
                       pygame.Rect(right_x0, wall_top, right_w, wall_h)]
        self.block = self.blocks[0].union(self.blocks[1])   # на случай, если где-то используется как единый прямоугольник
        self.door = (door_cx, y - 14)
        self.zone = pygame.Rect(x - self.w // 2 - 170, y - self.h - 160, self.w + 340, self.h + 340)

    def img(self):
        return self.sprites.house_built if self.built else self.sprites.house_ruined

    def draw(self, surface, cam):
        im = self.img()
        surface.blit(im, (int(self.x - im.get_width() / 2 - cam[0]), int(self.y - im.get_height() - cam[1])))


class Pier:
    """Деревянный пирс на берегу — чисто декоративный, (x, y) — нижний левый угол картинки
    (там, где доски встречают песок); дальний конец пирса уходит в открытое море вправо."""
    def __init__(self, x, y, img):
        self.x, self.y, self.img = x, y, img
        self.w, self.h = img.get_size()
        self.zone = pygame.Rect(x - 60, y - self.h - 60, self.w + 300, self.h + 220)

    def draw(self, surface, cam):
        surface.blit(self.img, (int(self.x - cam[0]), int(self.y - self.h - cam[1])))


class RowBoat:
    """Разбитая вёсельная лодка игрока рядом с пирсом: чинится деревом и камнем."""
    def __init__(self, x, y, sprites):
        self.x, self.y = x, y            # середина нижнего края картинки
        self.sprites = sprites
        self.built = False
        img = sprites.boat_ruined
        self.w, self.h = img.get_size()
        self.zone = pygame.Rect(x - self.w // 2 - 140, y - self.h - 140, self.w + 280, self.h + 280)

    def img(self):
        return self.sprites.boat_built if self.built else self.sprites.boat_ruined

    def draw(self, surface, cam):
        im = self.img()
        surface.blit(im, (int(self.x - im.get_width() / 2 - cam[0]), int(self.y - im.get_height() - cam[1])))


class NPC:
    """Фермер рядом с домом: неспешно бродит поблизости, с ним можно поговорить (E)."""
    WANDER_RADIUS = 220
    MIN_RADIUS = 40
    SPEED = 65

    def __init__(self, x, y):
        self.x, self.y = x, y
        self.home = (x, y)
        self.face = "down"
        self.target = None
        self.wait = random.uniform(1.5, 4.0)

    def update(self, dt, world):
        # Во время диалога/книги update() самого мира сюда не доходит (ранний return),
        # так что фермер сам по себе не бродит, пока с ним разговаривают.
        if self.target is None:
            self.wait -= dt
            if self.wait <= 0:
                for _ in range(8):
                    ang = random.uniform(0, math.tau)
                    dist = random.uniform(self.MIN_RADIUS, self.WANDER_RADIUS)
                    tx = self.home[0] + math.cos(ang) * dist
                    ty = self.home[1] + math.sin(ang) * dist
                    if point_in_polygon((tx, ty), world.jungle) and not world.npc_blocked(tx, ty, 12):
                        self.target = (tx, ty)
                        break
                self.wait = random.uniform(2.5, 5.5)
            return
        dx, dy = self.target[0] - self.x, self.target[1] - self.y
        dist = math.hypot(dx, dy)
        if dist < 4:
            self.target = None
            return
        dx, dy = dx / dist, dy / dist
        nx, ny = self.x + dx * self.SPEED * dt, self.y + dy * self.SPEED * dt
        if point_in_polygon((nx, ny), world.jungle) and not world.npc_blocked(nx, ny, 12):
            self.x, self.y = nx, ny
        else:
            self.target = None
            return
        if abs(dx) > abs(dy):
            self.face = "left" if dx < 0 else "right"
        else:
            self.face = "up" if dy < 0 else "down"

    def draw(self, surface, sprites, cam):
        frames = sprites.npc
        if not frames:
            return
        img = frames.get(self.face, frames.get("down"))
        if img is None:
            return
        sw = img.get_width() * 0.55
        pygame.draw.ellipse(surface, (25, 40, 30), (self.x - sw / 2 - cam[0], self.y - 8 - cam[1], sw, sw * 0.35))
        surface.blit(img, (int(self.x - img.get_width() / 2 - cam[0]), int(self.y - img.get_height() - cam[1])))


class FarmPlot:
    """Одна грядка: сначала земля (песок), после вскапывания мотыгой — вскопанная, можно сажать семена."""
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.tilled = False
        self.watered = False
        self.seed = None
        self.t = 0.0

    def ready(self):
        return self.seed is not None and self.t >= SEED_ITEMS[self.seed][1]

    def update(self, dt):
        if self.seed is not None and not self.ready():
            self.t += dt * (1.4 if self.watered else 1.0)

    def draw(self, surface, cam, sprites):
        rect = (self.x - FARM_TILE // 2 - cam[0], self.y - FARM_TILE // 2 - cam[1], FARM_TILE, FARM_TILE)
        if self.tilled:
            img = sprites.soil_wet if self.watered else sprites.soil
            if img is not None:
                scaled = pygame.transform.scale(img, (FARM_TILE, FARM_TILE))
                surface.blit(scaled, (rect[0], rect[1]))
            else:
                pygame.draw.rect(surface, (150, 110, 70), rect)
        else:
            # Невскопанная грядка — песка здесь больше нет, только лёгкая разметка границ.
            pygame.draw.rect(surface, (120, 95, 60), rect, 2)
        if self.seed is not None:
            grow = SEED_ITEMS[self.seed][1]
            crop = SEED_ITEMS[self.seed][0]
            progress = min(1.0, self.t / grow)
            cx, cy = self.x - cam[0], self.y - cam[1]
            img = sprites.crop_imgs.get(crop)
            if img is not None:
                # Растение растёт из той же картинки: от ростка до полного размера на сборку.
                iw, ih = img.get_size()
                scale = (FARM_TILE * (0.40 + 0.55 * progress)) / max(iw, ih)
                sw, sh = max(2, int(iw * scale)), max(2, int(ih * scale))
                scaled = pygame.transform.scale(img, (sw, sh))
                surface.blit(scaled, (cx - sw // 2, cy - sh // 2 - 4))
            else:
                # Запасной вариант для урожая без своей картинки (например, арбуз).
                stage = min(2, int(3 * progress))
                if stage == 0:
                    pygame.draw.line(surface, (90, 160, 70), (cx, cy + 6), (cx, cy - 4), 3)
                elif stage == 1:
                    pygame.draw.line(surface, (70, 140, 60), (cx, cy + 8), (cx, cy - 10), 4)
                    pygame.draw.circle(surface, (80, 155, 65), (cx - 5, cy - 6), 5)
                    pygame.draw.circle(surface, (80, 155, 65), (cx + 5, cy - 8), 5)
                else:
                    pygame.draw.circle(surface, (235, 195, 60), (cx, cy - 8), 11)
                    pygame.draw.circle(surface, (90, 160, 70), (cx, cy - 8), 11, 2)


class KeySpot:
    """Место на пляже, где закопан ключ от двери подземелья. Помечено крестиком на песке."""
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.dug = False

    def draw(self, surface, cam):
        if self.dug:
            return
        cx, cy = self.x - cam[0], self.y - cam[1]
        pygame.draw.ellipse(surface, (150, 120, 75), (cx - 20, cy - 8, 40, 16))
        pygame.draw.ellipse(surface, (120, 95, 58), (cx - 20, cy - 8, 40, 16), 2)
        # Крестик на песке — отмечает место, где копать мотыгой.
        pygame.draw.line(surface, (120, 30, 25), (cx - 11, cy - 11), (cx + 11, cy + 11), 5)
        pygame.draw.line(surface, (120, 30, 25), (cx - 11, cy + 11), (cx + 11, cy - 11), 5)
        pygame.draw.line(surface, (235, 215, 160), (cx - 11, cy - 11), (cx + 11, cy + 11), 2)
        pygame.draw.line(surface, (235, 215, 160), (cx - 11, cy + 11), (cx + 11, cy - 11), 2)


class Animal:
    SPEED = {"cow": 38, "hen": 50, "chick": 62}
    ANIM = {"cow": 5, "hen": 8, "chick": 9}

    def __init__(self, kind, variant, x, y):
        self.kind, self.variant = kind, variant
        self.x, self.y = x, y
        self.vx = self.vy = 0.0
        self.timer = random.uniform(0, 2)
        self.frame = random.uniform(0, 4)
        self.face = random.choice(["left", "right"])
        self.cool = 0.0

    def update(self, dt, world):
        self.timer -= dt
        if self.timer <= 0:
            if random.random() < 0.55:
                a = random.uniform(0, math.tau)
                self.vx, self.vy = math.cos(a), math.sin(a)
                self.timer = random.uniform(1, 3)
            else:
                self.vx = self.vy = 0.0
                self.timer = random.uniform(1, 4)
        if self.vx or self.vy:
            sp = self.SPEED[self.kind]
            nx, ny = self.x + self.vx * sp * dt, self.y + self.vy * sp * dt
            area = world.jungle if self.kind == "cow" else world.beach
            if (point_in_polygon((nx, ny), area) and not world.blocked(nx, ny, 12)
                    and not (self.kind == "cow" and world.is_tropic(nx, ny))):
                self.x, self.y = nx, ny
                self.face = "left" if self.vx < 0 else "right"
                self.frame += dt * self.ANIM[self.kind]
            else:
                self.vx = self.vy = 0.0
                self.timer = 0.3
        self.cool = max(0.0, self.cool - dt)

    def draw(self, surface, cam, sprites):
        fr = int(self.frame) % 4
        if self.kind == "cow":
            img = sprites.cow[self.variant][self.face][fr]
            oy = 0
        elif self.kind == "hen":
            img = sprites.hen[self.variant][self.face][fr]
            oy = PS
        else:
            img = sprites.chick[self.face][fr]
            oy = PS
        surface.blit(img, (int(self.x - img.get_width() / 2 - cam[0]),
                           int(self.y - img.get_height() + oy - cam[1])))


class IslandWorld:
    def __init__(self, screen):
        self.screen = screen
        self.clock = pygame.time.Clock()
        self.rng = random.Random(42)
        self.sprites = Sprites()
        self.font = pygame.font.SysFont("arial", 22, bold=True)
        self.small_font = pygame.font.SysFont("arial", 20, bold=True)
        self.hint_font = pygame.font.SysFont("consolas", 13, bold=True)        # мелкие подсказки в углу
        self.hint_font_big = pygame.font.SysFont("consolas", 15, bold=True)

        self.player = pygame.Rect(WORLD_W//2 - 14, WORLD_H//2 + 120, 28, 18)
        self.face = "down"
        self.anim = 0.0
        self.moving = False
        self.speed = 260
        self.fx, self.fy = float(self.player.x), float(self.player.y)   # точная позиция (без потери дробной части)
        self.walk_phase = 0.0
        self.starve_t = 0.0         # сколько секунд герой уже голодает
        self.game_time = 0.0        # время игры в секундах (для смены дня и ночи)
        self.night_layer = None
        self.light = None
        self.torch_light = None
        self.monsters = []             # монстры на острове
        self.inside_monsters = []      # монстры в салоне самолёта
        self.pending_entry = []        # [секунд до входа, монстр]: идут к двери самолёта за героем
        self.pending_exit = []         # [секунд до выхода, монстр]: выходят из самолёта за героем
        self.monsters_spawned = False  # в эту ночь монстры уже появились
        self.plane_loot_taken = set()  # id найденного лута в салоне самолёта
        self.hurt_t = 0.0              # красная вспышка при ударе
        self.hurt_cd = 0.0
        self.hurt_surf = None
        self.equipment = [None] * len(EQUIP_SLOTS)    # надетая броня и артефакты
        self.buffs = {}                               # действующие зелья: {"regen": [секунд, скорость], "power": [секунд, доля]}
        self.attack_cd = 0.0
        self.swing_t = 0.0
        self.swing_face = "down"
        self.swing_reach = 60
        self.dungeon = None
        self.dungeon_seed = random.randrange(10 ** 9)
        self.dungeon_saved = {}
        self.entrance = None
        self.health = 100
        self.hunger = 100
        self.stamina = 100
        self.inventory = [
            {"name": "Кокос", "count": 3},
        ] + [None] * (INV_SLOTS - 1)
        self.camera_x = 0
        self.camera_y = 0
        self.hint = ""
        self.floats = []   # всплывающие надписи: [текст, x, y, время жизни]

        self.split_x = WORLD_W // 2 + MEADOW_SPLIT
        self.island = make_island_points(WORLD_W//2, WORLD_H//2, int(2100 * SIZE_K), int(1450 * SIZE_K))
        self.beach = shrink_polygon(self.island, 0.91)
        self.jungle = shrink_polygon(self.island, 0.78)
        self.inner = shrink_polygon(self.island, 0.64)
        self.inner2 = shrink_polygon(self.island, 0.43)

        self.decor = pygame.Surface((WORLD_W, WORLD_H))
        self.decor.fill(SEA)
        self._fill_polygon_texture(self.decor, self.island, self.sprites.sand_tile)
        self.paint_zones()

        self.boulders = []          # большие валуны (разбиваются киркой)
        self.scene = "world"        # "world" — остров, "plane" — салон самолёта
        self.ui_request = None      # что нужно открыть в окне (например, сундук)
        self.interior = None
        self.plane = self.place_plane() if self.sprites.plane is not None else None
        self.entrance = self.place_entrance()
        self.house = self.place_house() if self.sprites.house_ruined is not None else None
        self.npc = NPC(self.house.x + 110, self.house.y - 10) if self.house is not None else None
        self.npc_stage = 0          # 0 — ещё не говорили, 1 — спросили про остров, 2 — спросили про подземелье
        self.dialogue = None        # активный диалог: {"lines":[...], "i":0}
        self.book = None            # активная книга: {"lines":[...]}
        self.home = None            # HomeInterior создаётся при первом входе
        self.home_storage = {1: [None] * 8, 2: [None] * 8}
        self.farm = self.place_farm() if self.house is not None else []
        self.key_spot = self.place_key_spot()
        self.locked_chest = self.place_locked_chest()

        # Пирс и разбитая лодка игрока (чинится, но «плыть куда-то» пока Coming Soon)
        pier_pos = self.place_pier() if self.sprites.pier is not None else None
        self.pier = Pier(pier_pos[0], pier_pos[1], self.sprites.pier) if pier_pos else None
        if pier_pos is not None:
            px, py = pier_pos
            pw, ph = self.sprites.pier.get_size()
            deck_y = py - ph * 0.42
            self.rescue_boat_dock = (px + pw + 70, deck_y)
            self.rescue_boat_far = (px + pw + 1500, deck_y)
            self.rescue_boat_far2 = (px + pw + 3300, deck_y)
            self.pier_entry_xy = (px + 24, deck_y)       # где пирс встречает берег — через эту точку идёт весь путь по пирсу
            # Точка для второго нпс — строго посередине между входом на пирс и причалом,
            # гарантированно на самом пирсе (не зависит от того, как именно нарисован спрайт пирса).
            self.pier_stand_xy = ((self.pier_entry_xy[0] + self.rescue_boat_dock[0]) / 2, deck_y)
        else:
            self.rescue_boat_dock = self.rescue_boat_far = self.rescue_boat_far2 = None
            self.pier_entry_xy = self.pier_stand_xy = None
        self.boat = None
        if pier_pos is not None and self.sprites.boat_ruined is not None:
            self.boat = RowBoat(pier_pos[0] - 40, pier_pos[1] + 70, self.sprites)

        # Спасение на 10-й день: состояние сценки (None — ещё не началась)
        self.rescue_triggered = False
        self.rescue_done = False
        self.rescue_stage = None   # approach / walk / dialogue / leave_walk / leave_sail / board / sail_home / done
        self.rescue_boat_xy = None
        self.rescuer_xy = None
        self.rescuer_face = "down"
        self.rescuer2_xy = None
        self.rescuer2_face = "down"
        self.resc1_wp = [0]     # индексы пути по пирсу (для _advance_path)
        self.resc2_wp = [0]
        self.player_wp = [0]
        self.game_won = False
        self.stats = {"monsters_killed": 0, "crops_harvested": 0}

        self.trees = []
        self.palms = []
        self.rocks = []
        self.bushes = []
        self.flowers = []
        self.tufts = []
        self.grass_marks = []
        self.animals = []
        self.sharks = []
        self.water_timer = 0.0   # сколько секунд подряд герой провёл в открытой воде (для атак акул)
        self.selected_slot = 0

        rng = self.rng
        spawn = (self.player.centerx, self.player.bottom)

        def rand_point():
            return rng.randint(250, WORLD_W - 250), rng.randint(250, WORLD_H - 250)

        def far_from(items, x, y, dist):
            d2 = dist * dist
            return all((o.x - x) ** 2 + (o.y - y) ** 2 >= d2 for o in items)

        def near_plane(x, y):
            return self._in_zone(x, y)

        def near_house(x, y):
            return self.house is not None and self.house.zone.collidepoint(x, y)

        # Пальмы на пляже (по всему берегу)
        for _ in range(6000 * AREA_K):
            if len(self.palms) >= (int(90 * SIZE_K) if PALMS_ON_BEACH else 0):
                break
            x, y = rand_point()
            if not (point_in_polygon((x, y), self.beach) and not point_in_polygon((x, y), self.jungle)):
                continue
            if math.hypot(x - spawn[0], y - spawn[1]) < 160:
                continue
            if not far_from(self.palms, x, y, 120):
                continue
            variant = rng.choices(["green", "dark", "yellow"], [0.5, 0.35, 0.15])[0]
            self.palms.append(Palm(x, y, variant))

        # Тропики — джунгли из особых деревьев; пальмы растут только на пляже.
        # (Если файлов Jungle_*.png в assets нет, остаётся прежний лес из пальм и клёнов.)
        jungle_kinds = [k for k in JUNGLE_TREES if k in self.sprites.tree]
        if not jungle_kinds:
            # Тропики: густой пальмовый лес в правой части острова
            for _ in range(9000 * AREA_K):
                if len(self.palms) >= int(90 * SIZE_K) + 170 * AREA_K:
                    break
                x, y = rand_point()
                if not point_in_polygon((x, y), self.jungle) or not self.is_tropic(x, y):
                    continue
                if math.hypot(x - spawn[0], y - spawn[1]) < 230:
                    continue
                if not far_from(self.palms, x, y, 95):
                    continue
                variant = rng.choices(["green", "dark", "yellow"], [0.5, 0.4, 0.1])[0]
                self.palms.append(Palm(x, y, variant))

        # Клёны (дерево для рубки): немного в тропиках и редко на поляне
        def scatter_maples(limit, want_tropic, spacing):
            placed = 0
            for _ in range(6000 * AREA_K):
                if placed >= limit:
                    break
                x, y = rand_point()
                if (not point_in_polygon((x, y), self.jungle) or self.is_tropic(x, y) != want_tropic
                        or near_plane(x, y)):
                    continue
                if math.hypot(x - spawn[0], y - spawn[1]) < 260:
                    continue
                if not far_from(self.trees, x, y, spacing) or not far_from(self.palms, x, y, 60):
                    continue
                if "oak" in self.sprites.tree:
                    kind = "oak"                       # дубы, которые ты прислал
                else:                                  # нет oak.png — запасной вариант со старыми клёнами
                    kind = rng.choices(["big", "young", "sap"], [0.38, 0.4, 0.22])[0]
                self.trees.append(Tree(x, y, kind))
                placed += 1

        if jungle_kinds:
            placed = 0
            for _ in range(15000 * AREA_K):
                if placed >= 176 * AREA_K:          # джунгли разрежены (было 220) — место для дома и NPC
                    break
                x, y = rand_point()
                if not point_in_polygon((x, y), self.jungle) or not self.is_tropic(x, y):
                    continue
                if math.hypot(x - spawn[0], y - spawn[1]) < 230 or near_house(x, y):
                    continue
                if not far_from(self.trees, x, y, 115) or not far_from(self.palms, x, y, 70):
                    continue
                self.trees.append(Tree(x, y, rng.choice(jungle_kinds)))
                placed += 1
        else:
            scatter_maples(70 * AREA_K, True, 110)     # тропики (запасной вариант)
        scatter_maples(45 * AREA_K, False, 170)    # поляна: деревьев мало

        # Камни на пляже
        for _ in range(500 * AREA_K):
            if len(self.rocks) >= 200 * AREA_K:
                break
            x, y = rand_point()
            if point_in_polygon((x, y), self.beach):
                self.rocks.append((x, y, rng.randint(0, 2)))

        # Кусты: в тропиках густо (в основном папоротники), на поляне — редкие круглые
        tropic_imgs, round_imgs = self.sprites.bush["tropic"], self.sprites.bush["meadow"]

        def pick_bush(in_tropics):
            if tropic_imgs and round_imgs:
                pool = tropic_imgs if (in_tropics and rng.random() < 0.75) else round_imgs
                return rng.choice(pool)
            return rng.randint(7, 15)       # нет спрайтов кустов — рисуем круги, как раньше

        for _ in range(5000 * AREA_K):
            if len(self.bushes) >= 360 * AREA_K:            # кустов меньше (было 460) — джунгли не такие густые
                break
            x, y = rand_point()
            if not point_in_polygon((x, y), self.jungle) or near_plane(x, y) or near_house(x, y):
                continue
            in_tropics = self.is_tropic(x, y)
            if not in_tropics and rng.random() > 0.17:      # на поляне кусты редкие
                continue
            self.bushes.append((x, y, pick_bush(in_tropics)))

        # Поляна: цветы и пучки травы
        flower_colors = [(245, 245, 235), (250, 215, 80), (235, 120, 150), (170, 140, 230), (240, 150, 70)]
        for _ in range(6000 * AREA_K):
            if len(self.flowers) >= 650 * AREA_K:
                break
            x, y = rand_point()
            if point_in_polygon((x, y), self.jungle) and not self.is_tropic(x, y) and not near_plane(x, y):
                self.flowers.append((x, y, rng.choice(flower_colors)))
        for _ in range(3000 * AREA_K):
            if len(self.tufts) >= 700 * AREA_K:
                break
            x, y = rand_point()
            if point_in_polygon((x, y), self.jungle) and not self.is_tropic(x, y) and not near_plane(x, y):
                self.tufts.append((x, y))

        # Сухая трава на песке
        for _ in range(6000 * AREA_K):
            if len(self.grass_marks) >= 2800 * AREA_K:
                break
            x, y = rand_point()
            if point_in_polygon((x, y), self.beach) and not point_in_polygon((x, y), self.jungle):
                self.grass_marks.append((x, y))

        # Сундук рядом с местом старта
        self.chest = Chest(spawn[0] + 150, spawn[1] + 40)

        self.spawn_boulders(spawn)
        self.pickups = []            # палки и камни на земле
        self.pickup_timer = 0.0
        self.spawn_pickups(spawn)

        self.sea_safe = shrink_polygon(self.island, 1.06)   # акулы не заплывают внутрь этой границы
        self.spawn_animals()
        self.spawn_sharks()
        self.draw_decorations()

    # ---------- зоны острова: поляна слева, тропики справа ----------
    def border_x(self, y):
        """Граница между поляной и тропиками на высоте y (слегка извилистая)."""
        return (self.split_x + 110 * SIZE_K * math.sin(y * 0.0042 / SIZE_K)
                + 50 * SIZE_K * math.sin(y * 0.011 / SIZE_K + 1.3))

    def is_tropic(self, x, y):
        return x > self.border_x(y)

    def _fill_polygon_texture(self, dest, polygon, texture):
        """Заливает многоугольник на dest тайлами texture (вместо плоского цвета)."""
        if not polygon or texture is None:
            return
        xs = [p[0] for p in polygon]
        ys = [p[1] for p in polygon]
        x0, y0 = int(min(xs)), int(min(ys))
        x1, y1 = int(max(xs)) + 1, int(max(ys)) + 1
        w, h = max(1, x1 - x0), max(1, y1 - y0)

        mask = pygame.Surface((w, h), pygame.SRCALPHA)
        mask.fill((0, 0, 0, 0))
        pygame.draw.polygon(mask, (255, 255, 255, 255), [(px - x0, py - y0) for px, py in polygon])

        tw, th = texture.get_width(), texture.get_height()
        layer = pygame.Surface((w, h), pygame.SRCALPHA)
        for ty in range(0, h, th):
            for tx in range(0, w, tw):
                layer.blit(texture, (tx, ty))
        layer.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        dest.blit(layer, (x0, y0))

    def paint_zones(self):
        # Тропики рисуем по всему острову, а светлую поляну — отдельным слоем,
        # который подставляем слева от извилистой границы.
        pygame.draw.polygon(self.decor, GRASS, self.jungle)
        pygame.draw.polygon(self.decor, JUNGLE, self.inner)
        pygame.draw.polygon(self.decor, DARK_JUNGLE, self.inner2)

        max_bx = int(self.split_x + 240 * SIZE_K)
        step, band = 8, 512
        for by in range(0, WORLD_H, band):
            bh = min(band, WORLD_H - by)
            layer = pygame.Surface((max_bx, bh), pygame.SRCALPHA)
            pygame.draw.polygon(layer, MEADOW, [(px, py - by) for px, py in self.jungle])
            pygame.draw.polygon(layer, MEADOW_DARK, [(px, py - by) for px, py in self.inner])
            for y0 in range(by, by + bh, step):
                bx = int(self.border_x(y0 + step // 2))
                self.decor.blit(layer, (0, y0), (0, y0 - by, bx, min(step, by + bh - y0)))
            del layer

        # Рваный край границы: пятна обеих «зон» вдоль неё
        rng = random.Random(7)
        for y in range(0, WORLD_H, 14):
            x = self.border_x(y) + rng.uniform(-26, 26)
            if not point_in_polygon((x, y), self.jungle):
                continue
            if x > self.border_x(y):
                if point_in_polygon((x, y), self.inner2):
                    color = DARK_JUNGLE
                elif point_in_polygon((x, y), self.inner):
                    color = JUNGLE
                else:
                    color = GRASS
            else:
                color = MEADOW_DARK if point_in_polygon((x, y), self.inner) else MEADOW
            pygame.draw.circle(self.decor, color, (int(x), y), rng.randint(7, 16))

    def spawn_animals(self):
        spawn = (self.player.centerx, self.player.bottom)

        def place(kind, variant, area, rmin, rmax, ok=None):
            for _ in range(1500):
                a = random.uniform(0, math.tau)
                d = random.uniform(rmin, rmax)
                x, y = spawn[0] + math.cos(a) * d, spawn[1] + math.sin(a) * d
                if ok and not ok(x, y):
                    continue
                if point_in_polygon((x, y), area) and not self.blocked(x, y, 20):
                    self.animals.append(Animal(kind, variant, x, y))
                    return

        far = int(1500 * SIZE_K)
        for v in ("f", "m") * 7:
            place("cow", v, self.jungle, 300, far, ok=lambda x, y: not self.is_tropic(x, y))   # коровы на поляне
        for _ in range(18):
            place("hen", random.choice(["red", "blonde"]), self.beach, 250, int(1800 * SIZE_K))
        for _ in range(10):
            place("chick", None, self.beach, 250, int(1800 * SIZE_K))

    def in_sea(self, x, y):
        return 70 < x < WORLD_W - 70 and 70 < y < WORLD_H - 70 and not point_in_polygon((x, y), self.sea_safe)

    def spawn_sharks(self):
        for _ in range(14):
            for _ in range(500):
                x, y = random.uniform(70, WORLD_W - 70), random.uniform(70, WORLD_H - 70)
                if self.in_sea(x, y) and all(math.hypot(x - o.x, y - o.y) > 300 for o in self.sharks):
                    self.sharks.append(Shark(x, y))
                    break

    def draw_decorations(self):
        for x, y in self.grass_marks:
            pygame.draw.line(self.decor, (190, 170, 111), (x, y), (x+2, y-5), 2)
        for x, y, v in self.rocks:
            img = self.sprites.rocks[v]
            self.decor.blit(img, (x - img.get_width() // 2, y - img.get_height()))
        for x, y, b in sorted(self.bushes, key=lambda it: it[1]):
            if isinstance(b, int):                      # запасной вариант без спрайтов
                pygame.draw.circle(self.decor, (23, 76, 42), (x, y), b + 3)
                pygame.draw.circle(self.decor, (47, 119, 57), (x - 3, y - 3), b)
            else:
                self.decor.blit(b, (x - b.get_width() // 2, y - b.get_height()))
        # поляна: пучки травы и цветы
        for x, y in self.tufts:
            pygame.draw.line(self.decor, (74, 126, 54), (x, y), (x - 2, y - 6), 2)
            pygame.draw.line(self.decor, (74, 126, 54), (x + 2, y), (x + 3, y - 5), 2)
        for x, y, color in self.flowers:
            pygame.draw.line(self.decor, (60, 110, 50), (x, y), (x, y + 5), 1)
            pygame.draw.circle(self.decor, color, (x, y), 3)
            self.decor.set_at((x, y), (255, 210, 60))

    # ---------- логика ----------
    def blocked(self, x, y, r=10):
        for t in self.trees:
            rad = t.radius
            if rad and abs(t.x - x) < rad + r and abs(t.y - y) < rad + r:
                if math.hypot(t.x - x, t.y - y) < rad + r:
                    return True
        for p in self.palms:
            if abs(p.x - x) < Palm.RADIUS + r and abs(p.y - y) < Palm.RADIUS + r:
                if math.hypot(p.x - x, p.y - y) < Palm.RADIUS + r:
                    return True
        if math.hypot(self.chest.x - x, self.chest.y - y) < 22 + r:
            return True
        if self.plane is not None and self.plane.block.inflate(2 * r, 2 * r).collidepoint(x, y):
            return True
        if self.entrance is not None and self.entrance.block.inflate(2 * r, 2 * r).collidepoint(x, y):
            return True
        if self.house is not None:
            for wb in self.house.blocks:
                if wb.inflate(2 * r, 2 * r).collidepoint(x, y):
                    return True
        if self.locked_chest is not None and math.hypot(self.locked_chest.x - x, self.locked_chest.y - y) < 22 + r:
            return True
        for b in self.boulders:
            if abs(b.x - x) < Boulder.radius + r and abs(b.y - y) < Boulder.radius + r:
                if math.hypot(b.x - x, b.y - y) < Boulder.radius + r:
                    return True
        return False

    def npc_blocked(self, x, y, r=12):
        """Как blocked(), но без собственного дома фермера — иначе он не сможет
        отойти от крыльца, стоя прямо рядом со своим домом."""
        for t in self.trees:
            rad = t.radius
            if rad and abs(t.x - x) < rad + r and abs(t.y - y) < rad + r:
                if math.hypot(t.x - x, t.y - y) < rad + r:
                    return True
        for p in self.palms:
            if abs(p.x - x) < Palm.RADIUS + r and abs(p.y - y) < Palm.RADIUS + r:
                if math.hypot(p.x - x, p.y - y) < Palm.RADIUS + r:
                    return True
        if math.hypot(self.chest.x - x, self.chest.y - y) < 22 + r:
            return True
        if self.plane is not None and self.plane.block.inflate(2 * r, 2 * r).collidepoint(x, y):
            return True
        if self.entrance is not None and self.entrance.block.inflate(2 * r, 2 * r).collidepoint(x, y):
            return True
        if self.locked_chest is not None and math.hypot(self.locked_chest.x - x, self.locked_chest.y - y) < 22 + r:
            return True
        for b in self.boulders:
            if abs(b.x - x) < Boulder.radius + r and abs(b.y - y) < Boulder.radius + r:
                if math.hypot(b.x - x, b.y - y) < Boulder.radius + r:
                    return True
        return False

    def add_item(self, name, count=1, dur=None):
        return add_to_list(self.inventory, name, count, dur)

    # ---------- сохранение / загрузка ----------
    def get_save_data(self):
        return {
            "version": 7,
            "player": [self.player.x, self.player.y],
            "face": self.face,
            "health": self.health,
            "hunger": self.hunger,
            "stamina": self.stamina,
            "selected_slot": self.selected_slot,
            "inventory": self.inventory,
            "chest_open": self.chest.open,
            "time": self.game_time,
            "chest_items": self.chest.items,
            "equipment": self.equipment,
            "dungeon": self.dungeon_save(),
            "pickups": [[p.kind, p.x, p.y, p.variant] for p in self.pickups],
            "boulders": [[b.x, b.y] for b in self.boulders],
            "trees": [[t.x, t.y, t.kind] for t in self.trees],
            "animals": [[a.kind, a.variant, a.x, a.y, a.cool] for a in self.animals],
            "house_built": self.house.built if self.house else False,
            "npc_stage": self.npc_stage,
            "key_dug": self.key_spot.dug if self.key_spot else False,
            "entrance_locked": getattr(self.entrance, "locked", True),
            "locked_chest": {
                "items": self.locked_chest.items,
            } if self.locked_chest else None,
            "farm": [[p.tilled, p.watered, p.seed, p.t] for p in self.farm],
            "home_storage": self.home_storage,
            "plane_loot_taken": sorted(self.plane_loot_taken),
            "boat_built": self.boat.built if self.boat else False,
            "rescue_done": self.rescue_done,
            "stats": self.stats,
        }

    def load_data(self, d):
        self.player.x, self.player.y = int(d["player"][0]), int(d["player"][1])
        self.face = d.get("face", "down") if d.get("face") in ("up", "down", "left", "right") else "down"
        self.health = max(1.0, min(100.0, float(d.get("health", 100))))
        self.hunger = max(0.0, min(100.0, float(d.get("hunger", 100))))
        self.stamina = max(0.0, min(100.0, float(d.get("stamina", 100))))
        self.selected_slot = max(0, min(HOTBAR - 1, int(d.get("selected_slot", 0))))

        self.inventory = _clean_slots(d.get("inventory", []), INV_SLOTS)
        self.chest.open = bool(d.get("chest_open", False))
        self.equipment = _clean_slots(d.get("equipment", []), len(EQUIP_SLOTS))
        dg = d.get("dungeon") or {}
        if dg:
            self.dungeon_seed = int(dg.get("seed", self.dungeon_seed))
            self.dungeon_saved = dict(dg.get("levels", {}))
            if dg.get("depth") and dg.get("pos") and self.sprites.dungeon_sheet is not None:
                self.dungeon = Dungeon(self)           # сохранялись в подземелье — возвращаемся туда
                self.dungeon.enter(self, int(dg["depth"]), "up", pos=(float(dg["pos"][0]), float(dg["pos"][1])))
        self.game_time = max(0.0, float(d.get("time", 0.0)))
        if "boulders" in d and self.sprites.boulder is not None:
            self.boulders = [Boulder(int(x), int(y)) for x, y in d["boulders"]]
        if d.get("pickups"):
            self.pickups = [Pickup(k, int(x), int(y), int(v)) for k, x, y, v in d["pickups"] if k in ("stick", "stone")]
        if "chest_items" in d:
            self.chest.items = _clean_slots(d["chest_items"], CHEST_SLOTS)
        elif self.chest.open:                       # старое сохранение: припасы уже были забраны
            self.chest.items = [None] * CHEST_SLOTS

        fresh_trees = not (d.get("trees") and d.get("version", 1) >= 4)
        if not fresh_trees:
            self.trees = [Tree(x, y, kind) for x, y, kind in d["trees"] if kind in TREE_RADIUS and kind in self.sprites.tree]
        if self.house is not None:
            self.house.built = bool(d.get("house_built", False))
        self.npc_stage = max(0, min(2, int(d.get("npc_stage", 0))))
        if self.key_spot is not None:
            self.key_spot.dug = bool(d.get("key_dug", False))
        if self.entrance is not None:
            # Старые сохранения не знают про запертую дверь — не запираем задним числом.
            self.entrance.locked = bool(d.get("entrance_locked", False))
        self.plane_loot_taken = set(d.get("plane_loot_taken", []))
        if self.boat is not None:
            self.boat.built = bool(d.get("boat_built", False))
        self.rescue_done = bool(d.get("rescue_done", False))
        self.rescue_triggered = self.rescue_done   # если уже спасались и остались — не запускаем сценку заново
        self.rescue_stage = "done" if self.rescue_done else None
        self.rescuer_xy = None
        self.rescuer2_xy = None
        self.rescue_boat_xy = None
        self.game_won = False
        if isinstance(d.get("stats"), dict):
            self.stats.update(d["stats"])
        lc = d.get("locked_chest")
        if lc and self.locked_chest is not None:
            self.locked_chest.items = _clean_slots(lc.get("items", []), CHEST_SLOTS)
        if d.get("farm") and len(d["farm"]) == len(self.farm):
            for plot, (tilled, watered, seed, t) in zip(self.farm, d["farm"]):
                plot.tilled, plot.watered = bool(tilled), bool(watered)
                plot.seed = seed if seed in SEED_ITEMS else None
                plot.t = float(t)
        if d.get("home_storage"):
            for k in (1, 2):
                if str(k) in d["home_storage"]:
                    self.home_storage[k] = _clean_slots(d["home_storage"][str(k)], 8)
                elif k in d.get("home_storage", {}):
                    self.home_storage[k] = _clean_slots(d["home_storage"][k], 8)
        if d.get("animals"):
            self.animals = []
            for kind, variant, x, y, cool in d["animals"]:
                a = Animal(kind, variant, x, y)
                a.cool = float(cool)
                self.animals.append(a)

        if fresh_trees and self.blocked(self.player.centerx, self.player.bottom, 8):
            self._free_spot()                       # новые деревья выросли там, где стоит герой — отодвигаем его

        self.camera_x = max(0, min(WORLD_W - SCREEN_W, self.player.centerx - SCREEN_W // 2))
        self.camera_y = max(0, min(WORLD_H - SCREEN_H, self.player.centery - SCREEN_H // 2))

    def _free_spot(self):
        """Ставит героя на ближайшее свободное место."""
        cx, bottom = self.player.centerx, self.player.bottom
        for r in range(12, 400, 12):
            for k in range(16):
                a = k * math.tau / 16
                x, y = cx + math.cos(a) * r, bottom + math.sin(a) * r
                if point_in_polygon((x, y), self.island) and not self.blocked(x, y, 12):
                    self.player.centerx, self.player.bottom = int(x), int(y)
                    self.fx, self.fy = float(self.player.x), float(self.player.y)
                    return

    # ---------- самолёт ----------
    def place_plane(self):
        """Ищет на поляне ровное место для самолёта (ничего не должно выходить за берег или в тропики)."""
        img = self.sprites.plane
        w = img.get_width()
        cx0, cy0 = WORLD_W // 2 - int(1000 * SIZE_K), WORLD_H // 2 - 100
        for r in range(0, 900, 50):
            for k in range(12 if r else 1):
                a = k * math.tau / 12
                x, y = cx0 + math.cos(a) * r, cy0 + math.sin(a) * r
                pts = [(x - w * 0.45, y), (x + w * 0.45, y), (x - w * 0.45, y - 140),
                       (x + w * 0.45, y - 140), (x, y + 90)]
                if all(point_in_polygon(p, self.jungle) and not self.is_tropic(p[0] + 150, p[1]) for p in pts):
                    return Plane(int(x), int(y), img)
        return Plane(int(cx0), int(cy0), img)

    def _door_front(self):
        """Ставит героя на землю перед проломом в фюзеляже."""
        self.player.centerx = self.plane.door[0]
        self.player.bottom = self.plane.y + 30

    def enter_plane(self):
        if self.sprites.interior is None or self.sprites.interior_mask is None:
            self.say("Дверь заклинило", self.player.centerx, self.player.top)
            return
        if self.interior is None:
            self.interior = PlaneInterior(self.sprites)
        self._door_front()
        self.scene = "plane"
        self.interior.enter(self)
        self.hint = ""
        door = self.plane.door                      # монстры, которые гонятся за героем или рядом, идут к двери и входят
        keep = []
        for m in self.monsters:
            d = math.hypot(m.x - door[0], m.y - door[1])
            if not m.leaving and (m.state == "chase" or d < 700):
                self.pending_entry.append([min(d / m.speed, 20.0) + random.uniform(0, 1.0), m])
            else:
                keep.append(m)
        self.monsters = keep

    def exit_plane(self):
        self.scene = "world"
        self._door_front()
        self.floats = []
        for m in self.inside_monsters:              # монстры из салона выходят следом
            self.pending_exit.append([random.uniform(0.8, 2.2), m])
        for _, m in self.pending_entry:             # те, что ещё шли к двери, ждут у самолёта
            self._place_near_door(m, 50, 140)
            m.state = "chase"
            self.monsters.append(m)
        self.inside_monsters, self.pending_entry = [], []

    def tick_needs(self, dt, keys):
        """Голод, выносливость и здоровье; возвращает True, если герой бежит."""
        self.game_time += dt
        self.hurt_cd = max(0.0, self.hurt_cd - dt)
        self.hurt_t = max(0.0, self.hurt_t - dt)
        self.attack_cd = max(0.0, self.attack_cd - dt)
        self.swing_t = max(0.0, self.swing_t - dt)
        for key in list(self.buffs):                          # зелья перестают действовать
            self.buffs[key][0] -= dt
            if self.buffs[key][0] <= 0:
                del self.buffs[key]
        regen = self.equip_stats()[3] + (self.buffs["regen"][1] if "regen" in self.buffs else 0.0)
        maxhp = self.max_health()
        if regen > 0 and self.hunger > 0 and 0 < self.health < maxhp:
            self.health = min(maxhp, self.health + regen * dt)
        if self.health > maxhp:
            self.health = float(maxhp)
        self._night_monsters()
        self.hunger = max(0, self.hunger - 0.12 * dt)
        running = keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]
        if running:
            self.stamina = max(0, self.stamina - 25 * dt)
        else:
            self.stamina = min(100, self.stamina + 15 * dt)
        if self.hunger <= 0:                       # еда кончилась: каждые 5 секунд -10 HP
            self.starve_t += dt
            while self.starve_t >= 5.0:
                self.starve_t -= 5.0
                self.health = max(0, self.health - 10)
                if self.scene == "plane" and self.interior is not None:
                    self.say("-10 HP", self.interior.px, self.interior.py - 100)
                elif self.scene == "home" and self.home is not None:
                    self.say("-10 HP", self.home.px, self.home.py - 100)
                else:
                    self.say("-10 HP", self.player.centerx, self.player.top)
        else:
            self.starve_t = 0.0
        return running

    def say(self, text, x, y):
        self.floats.append([text, x, y - 70, 1.6])

    def nearest_target(self):
        px, py = self.player.centerx, self.player.bottom
        best, best_d = None, 85
        for b in self.boulders:
            if abs(b.x - px) > 120 or abs(b.y - py) > 120:
                continue
            d = math.hypot(b.x - px, b.y - py)
            if d <= Boulder.radius + 8 + TREE_REACH and d < best_d:       # только вплотную
                best, best_d = ("boulder", b), d
        for p in self.pickups:
            if abs(p.x - px) > PICKUP_REACH or abs(p.y - py) > PICKUP_REACH:
                continue
            d = math.hypot(p.x - px, p.y - py)
            if d <= PICKUP_REACH and d < best_d:
                best, best_d = ("pickup", p), d
        for a in self.animals:
            d = math.hypot(a.x - px, a.y - py)
            if d < best_d:
                best, best_d = ("animal", a), d
        for t in self.trees:
            if t.kind == "stump":
                continue
            d = math.hypot(t.x - px, t.y - py)
            if d <= t.radius + 8 + TREE_REACH and d < best_d:      # 8 — радиус героя при столкновении
                best, best_d = ("tree", t), d
        d = math.hypot(self.chest.x - px, self.chest.y - py)
        if d < best_d:
            best, best_d = ("chest", self.chest), d
        if self.plane is not None:
            d = math.hypot(self.plane.door[0] - px, self.plane.door[1] - py)
            if d < best_d:
                best, best_d = ("plane", self.plane), d
        if self.entrance is not None:
            d = math.hypot(self.entrance.door[0] - px, self.entrance.door[1] - py)
            if d < best_d:
                best, best_d = ("entrance", self.entrance), d
        if self.house is not None:
            d = math.hypot(self.house.door[0] - px, self.house.door[1] - py)
            if d < best_d:
                best, best_d = ("house", self.house), d
        if self.npc is not None:
            d = math.hypot(self.npc.x - px, self.npc.y - py)
            if d <= 80 and d < best_d:
                best, best_d = ("npc", self.npc), d
        if self.locked_chest is not None:
            d = math.hypot(self.locked_chest.x - px, self.locked_chest.y - py)
            if d < best_d:
                best, best_d = ("locked_chest", self.locked_chest), d
        if self.key_spot is not None and not self.key_spot.dug:
            d = math.hypot(self.key_spot.x - px, self.key_spot.y - py)
            if d <= 60 and d < best_d:
                best, best_d = ("key_spot", self.key_spot), d
        for plot in self.farm:
            d = math.hypot(plot.x - px, plot.y - py)
            if d <= FARM_TILE and d < best_d:
                best, best_d = ("farm", plot), d
        if self.boat is not None:
            d = math.hypot(self.boat.x - px, self.boat.y - py)
            if d < best_d:
                best, best_d = ("boat", self.boat), d
        return best

    def hint_for(self, target):
        if not target:
            return ""
        kind, obj = target
        if kind == "animal":
            if obj.kind == "cow":
                return "Корова отдыхает" if obj.cool > 0 else "E — подоить корову"
            if obj.kind == "hen":
                return "Курица отдыхает" if obj.cool > 0 else "E — взять яйцо"
            return "Цыплёнок ещё маленький"
        if kind == "entrance":
            if getattr(obj, "locked", False):
                return "Заперто — нужен " + KEY_ITEM if count_item(self.inventory, KEY_ITEM) <= 0 else "E — открыть дверь ключом"
            return "E — войти в подземелье"
        if kind == "boulder":
            if self.tool_slot(PICKAXE) is None:
                if any(it and it["name"] == PICKAXE for it in self.inventory):
                    return "Положи кирку в быстрый слот (TAB)"
                return "Нужна кирка: крафт — клавиша C"
            return "E — разбить валун"
        if kind == "pickup":
            return "E — подобрать палку" if obj.kind == "stick" else "E — подобрать камень"
        if kind == "tree":
            if self.axe_slot() is None:
                if any(it and it["name"] == AXE for it in self.inventory):
                    return "Положи топор в быстрый слот (TAB)"
                return "Нужен топор: крафт — клавиша C"
            return "E — рубить дерево"
        if kind == "plane":
            return "E — войти в самолёт"
        if kind == "house":
            if obj.built:
                return "E — войти в дом"
            need = ", ".join("%s %d/%d" % (n, count_item(self.inventory, n), c) for n, c in HOUSE_REPAIR)
            return "E — чинить дом (%s)" % need
        if kind == "boat":
            if obj.built:
                return "E — отплыть"
            need = ", ".join("%s %d/%d" % (n, count_item(self.inventory, n), c) for n, c in BOAT_REPAIR)
            return "E — чинить лодку (%s)" % need
        if kind == "npc":
            return "E — поговорить"
        if kind == "locked_chest":
            return "E — открыть сундук"
        if kind == "key_spot":
            if self.tool_slot(HOE) is None and not any(it and it["name"] == HOE for it in self.inventory):
                return "Тут что-то зарыто — нужна мотыга"
            return "E — раскопать мотыгой"
        if kind == "farm":
            if not obj.tilled:
                return "E — вскопать мотыгой" if self._has_hoe() else "Нужна мотыга (крафт — C)"
            if obj.seed is None:
                return "E — посадить семена" if self._has_seed() else "Нет семян"
            if obj.ready():
                return "E — собрать урожай"
            return "E — полить" if not obj.watered else "Растёт..."
        return "E — открыть сундук"

    def _has_hoe(self):
        return self.tool_slot(HOE) is not None or any(it and it["name"] == HOE for it in self.inventory)

    def _has_seed(self):
        return any(it and it["name"] in SEED_ITEMS for it in self.inventory)

    def interact(self):
        if self.dialogue is not None:
            self.advance_dialogue()
            return
        if self.book is not None:
            self.book = None
            return
        if self.scene == "home":
            self.home.interact(self)
            return
        if self.scene == "dungeon":
            self.dungeon.interact(self)
            return
        if self.scene == "plane":
            self.interior.interact(self)
            return
        target = self.nearest_target()
        if not target:
            return
        kind, obj = target
        if kind == "animal":
            if obj.kind == "cow" and obj.cool <= 0:
                if self.add_item("Молоко"):
                    obj.cool = 45
                    self.say("+1 Молоко", obj.x, obj.y)
                else:
                    self.say("Инвентарь полон", obj.x, obj.y)
            elif obj.kind == "hen" and obj.cool <= 0:
                if self.add_item("Яйцо"):
                    obj.cool = 30
                    self.say("+1 Яйцо", obj.x, obj.y)
                else:
                    self.say("Инвентарь полон", obj.x, obj.y)
        elif kind == "boulder":
            slot = self.tool_slot(PICKAXE)
            if slot is None:                       # без кирки валун не разбить
                self.say("Нужна кирка! Крафт — клавиша C", obj.x, obj.y - 40)
                return
            if self.add_item(STONE, BOULDER_ROCKS):
                self.boulders.remove(obj)
                self.say("+%d Камень" % BOULDER_ROCKS, obj.x, obj.y - 40)
                self.wear_tool(slot)
            else:
                self.say("Инвентарь полон", obj.x, obj.y - 40)
        elif kind == "pickup":
            name = STICK if obj.kind == "stick" else STONE
            if self.add_item(name):
                self.pickups.remove(obj)
                self.say("+1 " + name, obj.x, obj.y - 20)
            else:
                self.say("Инвентарь полон", obj.x, obj.y - 20)
        elif kind == "tree":
            slot = self.axe_slot()
            if slot is None:                       # без топора дерево не срубить
                self.say("Нужен топор! Крафт — клавиша C", obj.x, obj.y - 30)
                return
            amount = {"big": 3, "young": 2, "sap": 1, "oak": 5, "jbamboo": 3}.get(obj.kind, 4)
            if self.add_item("Дерево", amount):
                self.say("+%d Дерево" % amount, obj.x, obj.y - 30)
                if obj.kind == "sap":
                    self.trees.remove(obj)
                else:
                    obj.kind = "stump"
                self.wear_axe(slot)
            else:
                self.say("Инвентарь полон", obj.x, obj.y - 30)
        elif kind == "plane":
            self.enter_plane()
        elif kind == "entrance":
            if getattr(obj, "locked", False):
                if take_items(self.inventory, KEY_ITEM, 1):
                    obj.locked = False
                    self.say("Ключ подошёл! Дверь открыта", obj.x, obj.y - 30)
                else:
                    self.say("Нужен " + KEY_ITEM, obj.x, obj.y - 30)
            else:
                self.enter_dungeon()
        elif kind == "house":
            self.use_house(obj)
        elif kind == "boat":
            self.use_boat(obj)
        elif kind == "npc":
            self.talk_to_npc()
        elif kind == "locked_chest":
            self.ui_request = ("box", obj)
        elif kind == "key_spot":
            if self._has_hoe():
                obj.dug = True
                if self.add_item(KEY_ITEM):
                    self.say("+1 " + KEY_ITEM, obj.x, obj.y - 20)
                else:
                    self.say("Инвентарь полон", obj.x, obj.y - 20)
            else:
                self.say("Нужна мотыга!", obj.x, obj.y - 20)
        elif kind == "farm":
            self.use_farm(obj)
        else:
            self.ui_request = ("box", self.chest)       # окно сундука откроет игровой цикл

    # ---------- дом, NPC, огород ----------
    def use_house(self, house):
        if house.built:
            self.enter_home()
            return
        if all(count_item(self.inventory, n) >= c for n, c in HOUSE_REPAIR):
            for n, c in HOUSE_REPAIR:
                take_items(self.inventory, n, c)
            house.built = True
            self.say("Дом починен!", house.x, house.y - house.h)
        else:
            need = ", ".join("%s %d/%d" % (n, count_item(self.inventory, n), c) for n, c in HOUSE_REPAIR)
            self.say("Нужно: " + need, house.x, house.y - 40)

    def use_boat(self, boat):
        if boat.built:
            self.say("Coming Soon!", boat.x, boat.y - boat.h - 10)
            return
        if all(count_item(self.inventory, n) >= c for n, c in BOAT_REPAIR):
            for n, c in BOAT_REPAIR:
                take_items(self.inventory, n, c)
            boat.built = True
            self.say("Лодка починена!", boat.x, boat.y - boat.h)
        else:
            need = ", ".join("%s %d/%d" % (n, count_item(self.inventory, n), c) for n, c in BOAT_REPAIR)
            self.say("Нужно: " + need, boat.x, boat.y - 40)

    def enter_home(self):
        if self.sprites.home_interior is None or self.sprites.home_mask is None:
            self.say("Дверь не открывается", self.player.centerx, self.player.top)
            return
        if self.home is None:
            self.home = HomeInterior(self.sprites)
        self.scene = "home"
        self.home.enter(self)
        self.hint = ""

    def exit_home(self):
        self.scene = "world"
        self.player.centerx, self.player.bottom = self.house.door[0], self.house.y + 26
        self.fx, self.fy = float(self.player.x), float(self.player.y)
        self.floats = []

    def sleep_in_bed(self):
        self.health = min(self.max_health(), self.health + 40)
        self.stamina = 100
        self.hunger = min(100, self.hunger + 10)
        advance = (DAY_LENGTH + NIGHT_LENGTH) - (self.game_time % (DAY_LENGTH + NIGHT_LENGTH))
        self.game_time += advance
        self.say("Хороший сон...", self.player.centerx, self.player.top)

    def open_home_storage(self, box_id):
        self.ui_request = ("home_box", box_id)

    def show_book(self, lines):
        self.book = {"lines": lines}

    def talk_to_npc(self):
        if self.npc_stage == 0:
            lines = [
                "Фермер: «О, выживший! Добро пожаловать на остров.»",
                "«Здесь есть вода, еда и неплохая земля под огород.»",
                "«Спроси меня про остров или про подземелье — если интересно.»",
            ]
            self.npc_stage = 1
            if self.add_item("Семена моркови", 3) and self.add_item("Семена кукурузы", 2):
                lines.append("«Держи — немного семян, пригодятся для грядок.»")
        elif self.npc_stage == 1:
            lines = [
                "«Остров неплохой, если не считать того, что творится ночью.»",
                "«По ночам из темноты выходят твари — прячься или дерись.»",
                "«А ещё — спроси меня про руины с лестницей вниз.»",
            ]
            self.npc_stage = 2
        else:
            lines = [
                "«Под теми руинами — старое подземелье. Темно и опасно.»",
                "«Дверь туда заперта — без ключа не войти.»",
                "«Ключ закопан на пляже, там, где крестик на песке.»",
                "«Возьми мотыгу и раскопай это место.»",
            ]
        self.dialogue = {"lines": lines, "i": 0}

    def advance_dialogue(self):
        d = self.dialogue
        if d.get("choices") and d["i"] >= len(d["lines"]) - 1:
            return                          # на последней реплике с выбором ждём 1/2, E не закрывает диалог
        d["i"] += 1
        if d["i"] >= len(d["lines"]):
            self.dialogue = None

    def choose_dialogue(self, idx):
        """Выбор варианта (клавиши 1/2) в диалоге с choices — сейчас это только финал спасения."""
        d = self.dialogue
        if d is None or not d.get("choices") or idx >= len(d["choices"]):
            return
        if d["i"] < len(d["lines"]) - 1:
            return
        label, action = d["choices"][idx]
        self.dialogue = None
        if self.rescue_stage == "dialogue":
            self.rescue_choose(action)

    # ---------- спасение на 10-й день ----------
    def start_rescue(self):
        self.rescue_triggered = True
        self.rescue_stage = "approach"
        self.rescue_boat_xy = [float(self.rescue_boat_far[0]), float(self.rescue_boat_far[1])]

    @staticmethod
    def _step_toward(pos, target, speed, dt):
        """Двигает pos (список [x,y]) к target на speed px/сек. Возвращает True, если дошли."""
        dx, dy = target[0] - pos[0], target[1] - pos[1]
        d = math.hypot(dx, dy)
        if d < 2:
            pos[0], pos[1] = target[0], target[1]
            return True
        step = min(d, speed * dt)
        pos[0] += dx / d * step
        pos[1] += dy / d * step
        return False

    def _pier_path(self, target):
        """Путь до точки у пирса (катера): сначала выходим на доски у берега, потом идём по пирсу —
        чтобы и игрок, и нпс не резали по воде/песку напрямик, а шли только по пирсу."""
        if self.pier_entry_xy is None:
            return [target]
        return [self.pier_entry_xy, target]

    def _advance_path(self, pos, waypoints, wp_i, speed, dt):
        """Двигает pos по списку путевых точек, храня текущий индекс в wp_i (однаэлементный список).
        Возвращает True, когда дошли до последней точки."""
        i = wp_i[0]
        if i >= len(waypoints):
            return True
        if self._step_toward(pos, waypoints[i], speed, dt):
            wp_i[0] += 1
        return wp_i[0] >= len(waypoints)

    def update_rescue(self, dt):
        st = self.rescue_stage
        if st == "approach":
            if self._step_toward(self.rescue_boat_xy, self.rescue_boat_dock, RESCUE_BOAT_SPEED, dt):
                self.rescuer_xy = [float(self.rescue_boat_dock[0]), float(self.rescue_boat_dock[1])]
                # второй нпс сразу встаёт на пирс и ждёт там — в воду не заходит
                stand = self.pier_stand_xy or self.rescue_boat_dock
                self.rescuer2_xy = [float(stand[0]), float(stand[1])]
                self.rescuer2_face = "left"
                self.resc1_wp = [0]
                self.rescue_stage = "walk"
        elif st == "walk":
            target = (self.player.centerx, self.player.bottom)
            self._advance_path(self.rescuer_xy, self._pier_path(target), self.resc1_wp, RESCUER_SPEED, dt)
            dx, dy = target[0] - self.rescuer_xy[0], target[1] - self.rescuer_xy[1]
            d = math.hypot(dx, dy)
            if d > 1e-3:
                self.rescuer_face = ("left" if dx < 0 else "right") if abs(dx) > abs(dy) else \
                    ("up" if dy < 0 else "down")
            if d <= 70:
                self.start_rescue_dialogue()
        elif st == "leave_walk":
            # НПС №1 возвращается с берега к катеру по пирсу, НПС №2 уже на пирсе — просто доходит до катера.
            done1 = self._advance_path(self.rescuer_xy, self._pier_path(self.rescue_boat_dock),
                                        self.resc1_wp, RESCUER_SPEED, dt)
            done2 = self._advance_path(self.rescuer2_xy, [self.rescue_boat_dock], self.resc2_wp, RESCUER_SPEED, dt)
            if done1 and done2:
                self.rescue_stage = "leave_sail"
        elif st == "leave_sail":
            # Катер уходит без игрока только теперь, когда оба нпс точно сели в лодку.
            if self._step_toward(self.rescue_boat_xy, self.rescue_boat_far, RESCUE_BOAT_SPEED, dt):
                self.rescuer_xy = None
                self.rescuer2_xy = None
                self.rescue_stage = "done"
                self.rescue_done = True
        elif st == "board":
            # Игрок идёт к катеру только по пирсу (через точку входа на пирс), а не напрямик по воде.
            pos = [float(self.player.centerx), float(self.player.bottom)]
            done_p = self._advance_path(pos, self._pier_path(self.rescue_boat_dock), self.player_wp, self.speed, dt)
            dx, dy = pos[0] - self.player.centerx, pos[1] - self.player.bottom
            if abs(dx) > 1e-3 or abs(dy) > 1e-3:
                self.face = ("left" if dx < 0 else "right") if abs(dx) > abs(dy) else ("up" if dy < 0 else "down")
            self.player.centerx, self.player.bottom = int(round(pos[0])), int(round(pos[1]))
            self.fx, self.fy = float(self.player.x), float(self.player.y)
            # оба нпс одновременно возвращаются к катеру — все садятся вместе
            done1 = self._advance_path(self.rescuer_xy, self._pier_path(self.rescue_boat_dock),
                                        self.resc1_wp, RESCUER_SPEED, dt)
            done2 = self._advance_path(self.rescuer2_xy, [self.rescue_boat_dock], self.resc2_wp, RESCUER_SPEED, dt)
            if done_p and done1 and done2:
                self.rescue_stage = "sail_home"
        elif st == "sail_home":
            # Катер уплывает домой вместе с игроком и обоими нпс — все сдвигаются вместе с ним,
            # а не остаются стоять на пирсе.
            if self._step_toward(self.rescue_boat_xy, self.rescue_boat_far2, RESCUE_BOAT_SPEED * 1.3, dt):
                self.stats["days_survived"] = daylight(self.game_time)[4]
                self.game_won = True
                self.rescue_stage = "done"
                self.rescue_done = True
            else:
                bx, by = self.rescue_boat_xy
                self.player.centerx, self.player.bottom = int(bx - 18), int(by + 10)
                self.fx, self.fy = float(self.player.x), float(self.player.y)
                if self.rescuer_xy is not None:
                    self.rescuer_xy[0], self.rescuer_xy[1] = bx + 18, by + 4
                if self.rescuer2_xy is not None:
                    self.rescuer2_xy[0], self.rescuer2_xy[1] = bx - 2, by - 8

    def start_rescue_dialogue(self):
        self.rescue_stage = "dialogue"
        lines = [
            "«Наконец-то! Мы искали вас много дней.»",
            "«Вы же важная персона — летели отдыхать, когда самолёт разбился.»",
            "«Об этом крушении говорил весь мир. Но теперь всё позади.»",
            "«Хотите остаться на острове или отправиться с нами домой?»",
        ]
        self.dialogue = {
            "lines": lines, "i": 0,
            "choices": [("Остаться на острове", "stay"), ("Плыть домой", "leave")],
        }

    def rescue_choose(self, action):
        self.resc1_wp = [0]
        self.resc2_wp = [0]
        self.player_wp = [0]
        # Если разговор застал игрока далеко от пирса (например, он заплыл в открытое море),
        # подтягиваем игрока и нпс поближе к берегу у пирса, прежде чем начать посадку на катер —
        # иначе весь долгий путь назад идёт за кадром, и кажется, что катер «пропал».
        if self.pier_entry_xy is not None:
            ex, ey = self.pier_entry_xy
            if math.hypot(self.player.centerx - ex, self.player.bottom - ey) > 260:
                self.player.centerx, self.player.bottom = int(ex - 40), int(ey + 30)
                self.fx, self.fy = float(self.player.x), float(self.player.y)
            if self.rescuer_xy is not None and math.hypot(self.rescuer_xy[0] - ex, self.rescuer_xy[1] - ey) > 260:
                self.rescuer_xy[0], self.rescuer_xy[1] = ex - 10, ey + 20
        if action == "stay":
            self.say("«Как скажете. Если передумаете — мы недалеко.»", self.rescuer_xy[0], self.rescuer_xy[1] - 30)
            self.rescue_stage = "leave_walk"
        else:
            self.say("«Отлично — идёмте на катер.»", self.player.centerx, self.player.top - 20)
            self.rescue_stage = "board"

    def use_farm(self, plot):
        if not plot.tilled:
            if self._has_hoe():
                plot.tilled = True
                self.say("Вскопано", plot.x, plot.y - 20)
            else:
                self.say("Нужна мотыга", plot.x, plot.y - 20)
            return
        if plot.seed is None:
            seed = next((it["name"] for it in self.inventory if it and it["name"] in SEED_ITEMS), None)
            if seed is None:
                self.say("Нет семян", plot.x, plot.y - 20)
                return
            take_items(self.inventory, seed, 1)
            plot.seed, plot.t, plot.watered = seed, 0.0, False
            self.say("Посажено: " + seed, plot.x, plot.y - 20)
            return
        if plot.ready():
            crop = SEED_ITEMS[plot.seed][0]
            if self.add_item(crop):
                self.say("+1 " + crop, plot.x, plot.y - 20)
                plot.seed, plot.t, plot.watered = None, 0.0, False
                self.stats["crops_harvested"] = self.stats.get("crops_harvested", 0) + 1
            else:
                self.say("Инвентарь полон", plot.x, plot.y - 20)
            return
        if not plot.watered:
            plot.watered = True
            self.say("Полито", plot.x, plot.y - 20)

    # ---------- экипировка, бой, зелья ----------
    def equip_stats(self):
        """Суммарно по надетому: (защита, прибавка к урону, прибавка к здоровью, регенерация в секунду)."""
        armor, dmg, hp, regen = 0, 0.0, 0, 0.0
        for it in self.equipment:
            if not it:
                continue
            n = it["name"]
            if n in ARMOR:
                armor += ARMOR[n]["armor"]
            elif n in ARTIFACTS:
                a = ARTIFACTS[n]
                dmg += a.get("dmg", 0.0)
                hp += a.get("hp", 0)
                regen += a.get("regen", 0.0)
        return armor, dmg, hp, regen

    def max_health(self):
        return 100 + self.equip_stats()[2]

    def damage_reduction(self):
        armor = self.equip_stats()[0]
        return min(0.8, armor / (armor + 80.0))

    def weapon_stats(self):
        """Оружие в руке (выбранный быстрый слот): (название, урон, дальность, пауза)."""
        it = self.inventory[self.selected_slot]
        if it:
            n = it["name"]
            if n in WEAPONS:
                w = WEAPONS[n]
                return n, w["dmg"], w["reach"], w["cd"]
            if n in TOOL_WEAPONS:
                return (n,) + TOOL_WEAPONS[n]
        return ("кулаки",) + FISTS

    def _hero_pos(self):
        if self.scene == "plane" and self.interior is not None:
            return self.interior.px, self.interior.py
        if self.scene == "dungeon" and self.dungeon is not None:
            return self.dungeon.px, self.dungeon.py
        if self.scene == "home" and self.home is not None:
            return self.home.px, self.home.py
        return self.player.centerx, self.player.bottom

    def _enemy_list(self):
        if self.scene == "plane":
            return self.inside_monsters
        if self.scene == "dungeon" and self.dungeon is not None:
            return self.dungeon.level().enemies
        if self.scene == "home":
            return []
        return self.monsters

    def attack(self):
        """Удар оружием из руки по врагам перед героем (пробел или левая кнопка мыши)."""
        if self.attack_cd > 0 or self.health <= 0:
            return
        name, dmg, reach, cd = self.weapon_stats()
        self.attack_cd, self.swing_t, self.swing_face, self.swing_reach = cd, 0.18, self.face, reach
        px, py = self._hero_pos()
        fx, fy = FACE_VEC[self.face]
        mult = 1 + self.equip_stats()[1] + (self.buffs["power"][1] if "power" in self.buffs else 0.0)
        for m in list(self._enemy_list()):
            if m.hp <= 0 or m.leaving:
                continue
            dx, dy = m.x - px, m.y - py
            d = math.hypot(dx, dy)
            if d > reach + m.radius:
                continue
            if d > 30 and (dx * fx + dy * fy) / d < 0.2:           # враг сбоку или позади
                continue
            self.hit_enemy(m, dmg * mult * random.uniform(0.9, 1.1), px, py)

    def hit_enemy(self, m, dmg, px, py):
        dmg = max(1, int(round(dmg)))
        m.hp -= dmg
        m.hit_t = 0.15
        d = math.hypot(m.x - px, m.y - py) or 1.0
        if not m.boss:                                             # боссов не отбрасывает
            m.kx, m.ky = (m.x - px) / d * 260, (m.y - py) / d * 260
        self.say(str(dmg), m.x, m.y - 80)
        if m.hp <= 0:
            self.kill_enemy(m)

    def kill_enemy(self, m):
        m.hp = 0
        self.stats["monsters_killed"] = self.stats.get("monsters_killed", 0) + 1
        self.drop_loot(m)
        if self.scene == "dungeon" and self.dungeon is not None:
            self.dungeon.on_kill(m, self)

    def drop_loot(self, m):
        """С врагов иногда выпадает зелье или артефакт (сразу в инвентарь)."""
        if m.boss:
            return                                                 # босс оставляет сундук
        r = random.random()
        name = None
        if r < 0.14:
            name = "Лечебное зелье"
        elif r < 0.17:
            name = "Зелье регенерации"
        elif r < 0.185:
            name = random.choice(list(ARTIFACTS))
        if name and self.add_item(name):
            self.say("+" + name, m.x, m.y - 100)

    def use_potion(self, item):
        p = POTIONS[item["name"]]
        if "heal" in p:
            self.health = min(self.max_health(), self.health + p["heal"])
            self._say_at_player("+%d HP" % p["heal"])
        if "regen" in p:
            self.buffs["regen"] = [p["secs"], p["regen"]]
            self._say_at_player("Регенерация %d с" % p["secs"])
        if "power" in p:
            self.buffs["power"] = [p["secs"], p["power"]]
            self._say_at_player("Сила +%d%% на %d с" % (p["power"] * 100, p["secs"]))
        item["count"] -= 1
        if item["count"] <= 0:
            self.inventory[self.selected_slot] = None

    # ---------- подземелье ----------
    def place_entrance(self):
        """Вход в подземелье стоит на поляне, подальше от самолёта."""
        img = self.sprites.entrance_img
        if img is None:
            return None
        w = img.get_width()
        cx0, cy0 = WORLD_W // 2 - int(900 * SIZE_K), WORLD_H // 2 + int(450 * SIZE_K)
        for r in range(0, 900, 50):
            for k in range(12 if r else 1):
                a = k * math.tau / 12
                x, y = cx0 + math.cos(a) * r, cy0 + math.sin(a) * r
                pts = [(x - w * 0.55, y), (x + w * 0.55, y), (x - w * 0.55, y - 200), (x + w * 0.55, y - 200), (x, y + 140)]
                if not all(point_in_polygon(p, self.jungle) and not self.is_tropic(p[0] + 150, p[1]) for p in pts):
                    continue
                ent = Entrance(int(x), int(y), img)
                if self.plane is None or not ent.zone.colliderect(self.plane.zone):
                    return ent
        return Entrance(int(cx0), int(cy0), img)

    def place_house(self):
        """Разрушенный дом стоит в тропиках, подальше от самолёта и входа в подземелье."""
        img = self.sprites.house_ruined
        w, h = img.get_size()
        cx0 = WORLD_W // 2 + int(650 * SIZE_K)
        cy0 = WORLD_H // 2 - int(250 * SIZE_K)
        spawn = (self.player.centerx, self.player.bottom)
        for r in range(0, 1100, 50):
            for k in range(12 if r else 1):
                a = k * math.tau / 12
                x, y = cx0 + math.cos(a) * r, cy0 + math.sin(a) * r
                pts = [(x - w * 0.5, y), (x + w * 0.5, y), (x, y - h), (x, y + 60)]
                if not all(point_in_polygon(p, self.jungle) and self.is_tropic(*p) for p in pts):
                    continue
                if math.hypot(x - spawn[0], y - spawn[1]) < 420:
                    continue
                h_ = House(int(x), int(y), self.sprites)
                if ((self.plane is None or not h_.zone.colliderect(self.plane.zone)) and
                        (self.entrance is None or not h_.zone.colliderect(self.entrance.zone))):
                    return h_
        return House(int(cx0), int(cy0), self.sprites)

    def place_farm(self):
        """Небольшой огород рядом с домом (слева от крыльца)."""
        hx, hy = self.house.x - self.house.w // 2 - 70, self.house.y - 40
        plots = []
        step = FARM_TILE + 10
        for row in range(FARM_ROWS):
            for col in range(FARM_COLS):
                x = hx - col * step
                y = hy - row * step
                plots.append(FarmPlot(int(x), int(y)))
        return plots

    def place_locked_chest(self):
        """Бонусный сундук рядом со входом в подземелье — не заперт, лут внутри — сильный."""
        if self.entrance is None:
            return None
        c = Chest(self.entrance.x - 90, self.entrance.y + 20)
        best_armor = max(ARMOR.items(), key=lambda kv: kv[1]["armor"])[0] if ARMOR else None
        best_weapon = max(WEAPONS.items(), key=lambda kv: kv[1]["dmg"])[0] if WEAPONS else None
        best_artifact = next(iter(ARTIFACTS), None)
        loot = [n for n in (best_weapon, best_armor, best_artifact) if n]
        c.items = [{"name": n, "count": 1} for n in loot] + [None] * (CHEST_SLOTS - len(loot))
        return c

    def place_key_spot(self):
        """Место на пляже, где закопан ключ (подсказка от NPC и в доме: «там, где пляж встречает камень»)."""
        rng = self.rng
        spawn = (self.player.centerx, self.player.bottom)
        for _ in range(4000):
            x, y = rng.randint(250, WORLD_W - 250), rng.randint(250, WORLD_H - 250)
            if not point_in_polygon((x, y), self.beach) or point_in_polygon((x, y), self.jungle):
                continue
            if math.hypot(x - spawn[0], y - spawn[1]) < 500:
                continue
            return KeySpot(int(x), int(y))
        return KeySpot(spawn[0] + 900, spawn[1])

    def place_pier(self):
        """Пирс ставим на восточном берегу острова: оттуда движение вправо (+x) — точно открытое море,
        без поворота картинки (на ней пирс и так уходит вправо, в воду)."""
        rng = self.rng
        cx = WORLD_W / 2
        for _ in range(4000):
            x = rng.randint(int(cx + 250), WORLD_W - 750)
            y = rng.randint(300, WORLD_H - 400)
            if not point_in_polygon((x, y), self.beach) or point_in_polygon((x, y), self.jungle):
                continue
            if point_in_polygon((x + 650, y), self.island):     # справа и правда открытое море
                continue
            return (int(x), int(y))
        return None

    def enter_dungeon(self):
        if self.sprites.dungeon_sheet is None:
            self.say("Вход завален", self.player.centerx, self.player.top)
            return
        if self.dungeon is None:
            self.dungeon = Dungeon(self)
        self.dungeon.enter(self, 1, "up")

    def exit_dungeon(self):
        self.scene = "world"
        self.player.centerx = self.entrance.door[0]
        self.player.bottom = self.entrance.y + 44
        self.fx, self.fy = float(self.player.x), float(self.player.y)
        self.floats = []

    def dungeon_save(self):
        levels = dict(self.dungeon_saved)
        data = {"seed": self.dungeon_seed, "depth": 0, "pos": None}
        if self.dungeon is not None:
            for depth, lv in self.dungeon.levels.items():
                levels[str(depth)] = lv.to_save()
            if self.scene == "dungeon":
                data["depth"], data["pos"] = self.dungeon.depth, [self.dungeon.px, self.dungeon.py]
        data["levels"] = levels
        return data

    def _in_zone(self, x, y):
        """Рядом с самолётом или входом в подземелье ничего не растёт."""
        return any(z is not None and z.zone.collidepoint(x, y) for z in (self.plane, self.entrance))

    # ---------- ночные монстры ----------
    def _free_for_monster(self, x, y):
        return point_in_polygon((x, y), self.island) and not self.blocked(x, y, 10)

    def _say_at_player(self, text):
        if self.scene == "plane" and self.interior is not None:
            self.say(text, self.interior.px, self.interior.py - 100)
        elif self.scene == "home" and self.home is not None:
            self.say(text, self.home.px, self.home.py - 100)
        else:
            self.say(text, self.player.centerx, self.player.top)

    def hurt_player(self, dmg=MONSTER_DAMAGE):
        """Удар врага (не чаще раза в 0.8 с); броня снижает урон. Возвращает True, если удар прошёл."""
        if self.hurt_cd > 0:
            return False
        dmg = max(1, int(round(dmg * (1 - self.damage_reduction()))))
        self.health = max(0, self.health - dmg)
        self.hurt_cd, self.hurt_t = 0.8, 0.35
        self._say_at_player("-%d HP" % dmg)
        return True

    def _night_monsters(self):
        """Ночью появляются монстры, на рассвете они растворяются."""
        if not MONSTERS_ENABLED or not self.sprites.monsters:
            return
        k = daylight(self.game_time)[0]
        if k > 0.55 and not self.monsters_spawned:
            self.monsters_spawned = True
            self.spawn_monsters()
        elif k < 0.25 and self.monsters_spawned:
            self.monsters_spawned = False
            for m in self.monsters + self.inside_monsters:
                m.leaving = True
            self.pending_entry, self.pending_exit = [], []

    def spawn_monsters(self):
        """Несколько небольших кучек в разных местах острова, подальше от героя."""
        px, py = self.player.centerx, self.player.bottom
        centers = []
        for _ in range(MONSTER_GROUPS):
            for _try in range(80):
                x, y = random.randint(300, WORLD_W - 300), random.randint(300, WORLD_H - 300)
                if (point_in_polygon((x, y), self.beach) and not self.blocked(x, y, 14)
                        and math.hypot(x - px, y - py) > MONSTER_SPAWN_DIST
                        and all(math.hypot(x - cx, y - cy) > 800 for cx, cy in centers)):
                    centers.append((x, y))
                    break
        kinds = list(range(len(self.sprites.monsters)))
        for cx, cy in centers:
            kind = random.choice(kinds)
            for _ in range(random.randint(*MONSTER_GROUP_SIZE)):
                for _try in range(30):
                    a, r = random.uniform(0, math.tau), random.uniform(20, 110)
                    x, y = cx + math.cos(a) * r, cy + math.sin(a) * r
                    if self._free_for_monster(x, y):
                        m = Monster(kind, x, y)
                        m.home = (cx, cy)
                        self.monsters.append(m)
                        break
        if self.scene == "plane" and self.plane is not None:     # герой в самолёте: монстры придут к двери и войдут
            door = self.plane.door
            nearest = sorted(self.monsters, key=lambda m: math.hypot(m.x - door[0], m.y - door[1]))[:6]   # к двери идут ближайшие
            for m in nearest:
                d = math.hypot(m.x - door[0], m.y - door[1])
                m.state = "chase"
                self.pending_entry.append([min(d / m.speed, 25.0) + random.uniform(2, 6), m])
            self.monsters = [m for m in self.monsters if m not in nearest]

    def _place_near_door(self, m, rmin, rmax):
        door = self.plane.door
        for _ in range(30):
            a, r = random.uniform(0, math.tau), random.uniform(rmin, rmax)
            x, y = door[0] + math.cos(a) * r, door[1] + 30 + math.sin(a) * r
            if self._free_for_monster(x, y):
                m.x, m.y = x, y
                return
        m.x, m.y = door[0], door[1] + 40

    def update_monsters(self, dt):
        # монстры, вышедшие из самолёта следом за героем
        for item in list(self.pending_exit):
            item[0] -= dt
            if item[0] <= 0:
                self.pending_exit.remove(item)
                m = item[1]
                self._place_near_door(m, 30, 90)
                m.state, m.cool, m.inside = "chase", 0.8, False
                self.monsters.append(m)
        if not self.monsters:
            return
        px, py = self.player.centerx, self.player.bottom
        free = self._free_for_monster
        for m in self.monsters:
            m.apply_knock(dt, free)
            if m.leaving:
                m.alpha -= 255 * dt / 2.5
                m.moving = False
                continue
            dx, dy = px - m.x, py - m.y
            d = math.hypot(dx, dy)
            if d > 2200:                                          # далеко от героя — стоят на месте
                m.moving = False
                continue
            if m.state == "wander" and d < MONSTER_AGGRO:
                m.state = "chase"
            elif m.state == "chase" and d > MONSTER_LOSE:
                m.state, m.home = "wander", (m.x, m.y)
            if m.state == "chase":
                m.cool -= dt
                if d > m.hit_range - 6:
                    m.move_dir(dx, dy, m.speed, dt, free)
                else:
                    m.moving = False
                    m.look(dx, dy)
                if d <= m.hit_range and m.cool <= 0:
                    m.cool = MONSTER_COOLDOWN if self.hurt_player(m.damage) else 0.3
            else:
                m.wander(dt, free)
        ms = self.monsters                                        # не слипаются в одну точку
        for i in range(len(ms)):
            a = ms[i]
            for j in range(i + 1, len(ms)):
                b = ms[j]
                ddx, ddy = a.x - b.x, a.y - b.y
                dd = math.hypot(ddx, ddy)
                if 0 < dd < 30:
                    push = (30 - dd) * 0.5
                    for obj, sgn in ((a, 1), (b, -1)):
                        nx, ny = obj.x + ddx / dd * push * sgn, obj.y + ddy / dd * push * sgn
                        if free(nx, ny):
                            obj.x, obj.y = nx, ny
        self.monsters = [m for m in ms if m.alpha > 0 and m.hp > 0]

    # ---------- валуны ----------
    def spawn_boulders(self, spawn):
        if self.sprites.boulder is None:
            return
        rng = self.rng
        for _ in range(BOULDERS_TARGET * 25):
            if len(self.boulders) >= BOULDERS_TARGET:
                break
            x, y = rng.randint(250, WORLD_W - 250), rng.randint(250, WORLD_H - 250)
            if (not point_in_polygon((x, y), self.beach) or math.hypot(x - spawn[0], y - spawn[1]) < 250
                    or self.blocked(x, y, 34) or self._in_zone(x, y)):
                continue
            if any(math.hypot(b.x - x, b.y - y) < 170 for b in self.boulders):
                continue
            self.boulders.append(Boulder(x, y))

    # ---------- палки и камни на земле ----------
    def _new_pickup(self, kind, rng, spawn=None, near=None, avoid=None):
        for _ in range(60):
            if near:
                a, d = rng.uniform(0, math.tau), rng.uniform(*near)
                x, y = spawn[0] + math.cos(a) * d, spawn[1] + math.sin(a) * d
            else:
                x, y = rng.randint(250, WORLD_W - 250), rng.randint(250, WORLD_H - 250)
            if kind == "stick":
                ok = point_in_polygon((x, y), self.jungle)           # палки — в лесу и на поляне
            else:                                                    # камни — в основном на пляже
                ok = point_in_polygon((x, y), self.beach) and (
                    rng.random() < 0.4 or not point_in_polygon((x, y), self.jungle))
            if not ok or self.blocked(x, y, 10):
                continue
            if avoid and math.hypot(x - avoid[0], y - avoid[1]) < 800:
                continue
            return Pickup(kind, int(x), int(y), rng.randint(0, 2))
        return None

    def spawn_pickups(self, spawn):
        rng = self.rng
        for kind, n in (("stick", 5), ("stone", 6)):                 # немного рядом со стартом
            for _ in range(n):
                p = self._new_pickup(kind, rng, spawn, near=(120, 450))
                if p:
                    self.pickups.append(p)
        for kind, target in (("stick", STICKS_TARGET), ("stone", STONES_TARGET)):
            have = sum(1 for p in self.pickups if p.kind == kind)
            for _ in range(target * 3):
                if have >= target:
                    break
                p = self._new_pickup(kind, rng)
                if p:
                    self.pickups.append(p)
                    have += 1

    def respawn_pickup(self):
        """Раз в несколько секунд подкладывает недостающую палку или камень подальше от героя."""
        counts = {"stick": 0, "stone": 0}
        for p in self.pickups:
            counts[p.kind] += 1
        lacking = [k for k, t in (("stick", STICKS_TARGET), ("stone", STONES_TARGET)) if counts[k] < t]
        if lacking:
            p = self._new_pickup(random.choice(lacking), random, avoid=(self.player.centerx, self.player.bottom))
            if p:
                self.pickups.append(p)

    # ---------- инструменты ----------
    def tool_slot(self, name):
        """Номер быстрого слота с инструментом (или None)."""
        for i in range(HOTBAR):
            it = self.inventory[i]
            if it and it["name"] == name:
                return i
        return None

    def axe_slot(self):
        return self.tool_slot(AXE)

    def wear_tool(self, slot):
        """Каждый удар снижает прочность; на нуле инструмент ломается."""
        item = self.inventory[slot]
        item["dur"] = item.get("dur", ITEM_MAX_DUR[item["name"]]) - 1
        if item["dur"] <= 0:
            self.inventory[slot] = None
            self.say("Сломалось: " + item["name"], self.player.centerx, self.player.top)

    def wear_axe(self, slot):
        self.wear_tool(slot)

    def _burn_torch(self, dt):
        """Факел в руке ночью понемногу сгорает."""
        item = self.inventory[self.selected_slot]
        if item and item["name"] == TORCH and daylight(self.game_time)[0] > 0.2:
            item["dur"] = item.get("dur", ITEM_MAX_DUR[TORCH]) - dt
            if item["dur"] <= 0:
                self.inventory[self.selected_slot] = None
                self.say("Факел догорел", self.player.centerx, self.player.top)

    def use_selected(self):
        item = self.inventory[self.selected_slot]
        if not item:
            return
        if item["name"] in POTIONS:
            self.use_potion(item)
            return
        if item["name"] not in FOOD:
            return
        self.hunger = min(100, self.hunger + FOOD[item["name"]])
        item["count"] -= 1
        if item["count"] <= 0:
            self.inventory[self.selected_slot] = None
        self.say("+%d сытость" % FOOD[item["name"]], self.player.centerx, self.player.top)

    def update(self, dt):
        if self.scene == "dungeon":
            self.dungeon.update(dt, self)
            return
        if self.scene == "plane":
            self.interior.update(dt, self)
            return
        if self.scene == "home":
            self.home.update(dt, self)
            return
        if self.dialogue is not None or self.book is not None:
            self.anim += dt * 2.5
            return
        if not self.rescue_triggered and self.pier is not None and daylight(self.game_time)[4] >= RESCUE_DAY:
            self.start_rescue()
        if self.rescue_stage not in (None, "done"):
            self.update_rescue(dt)
            if self.rescue_stage in ("board", "sail_home"):
                self.anim += dt * 2.5
                return                      # игроком в этот момент управляет катсцена, не клавиатура
        for plot in self.farm:
            plot.update(dt)
        if self.npc is not None:
            self.npc.update(dt, self)
        keys = pygame.key.get_pressed()
        running = self.tick_needs(dt, keys)
        dx = (keys[pygame.K_d] or keys[pygame.K_RIGHT]) - (keys[pygame.K_a] or keys[pygame.K_LEFT])
        dy = (keys[pygame.K_s] or keys[pygame.K_DOWN]) - (keys[pygame.K_w] or keys[pygame.K_UP])
        length = math.hypot(dx, dy)
        if round(self.fx) != self.player.x or round(self.fy) != self.player.y:
            self.fx, self.fy = float(self.player.x), float(self.player.y)   # героя переставили (вход/выход, загрузка)
        old = (self.fx, self.fy)
        if length:
            dx, dy = dx/length, dy/length
            speed = self.speed * (1.55 if running and self.stamina > 0 else 1)
            nx = self.fx + dx * speed * dt
            ny = self.fy + dy * speed * dt
            # Герой может заходить в воду (пляж/остров больше не ограничивают движение) —
            # важны только препятствия (blocked()) и край карты.
            if (40 < nx + self.player.width/2 < WORLD_W - 40
                    and not self.blocked(nx + self.player.width/2, self.player.bottom, 8)):
                self.fx = nx
                self.player.x = int(round(nx))
            if (40 < ny + self.player.height/2 < WORLD_H - 40
                    and not self.blocked(self.player.centerx, ny + self.player.height, 8)):
                self.fy = ny
                self.player.y = int(round(ny))
            if abs(dx) > abs(dy):
                self.face = "left" if dx < 0 else "right"
            else:
                self.face = "up" if dy < 0 else "down"
        moved = math.hypot(self.fx - old[0], self.fy - old[1])
        self.moving = moved > 0.01
        if self.moving:
            self.walk_phase += moved / STRIDE      # шаг зависит от пройденного пути — ноги не «скользят»
        else:
            self.walk_phase = 0.0
            self.anim += dt * 2.5

        for a in self.animals:
            a.update(dt, self)
        if self.in_sea(self.player.centerx, self.player.bottom):
            self.water_timer += dt
        else:
            self.water_timer = 0.0
        for sh in self.sharks:
            sh.update(dt, self)
        self.floats = [f for f in self.floats if (f.__setitem__(3, f[3] - dt) or f[3] > 0)]
        self.pickup_timer += dt
        if self.pickup_timer >= PICKUP_RESPAWN:
            self.pickup_timer = 0.0
            self.respawn_pickup()
        self._burn_torch(dt)
        self.update_monsters(dt)
        self.hint = self.hint_for(self.nearest_target())

        self.camera_x = max(0, min(WORLD_W-SCREEN_W, self.player.centerx-SCREEN_W//2))
        self.camera_y = max(0, min(WORLD_H-SCREEN_H, self.player.centery-SCREEN_H//2))

    # ---------- рисование ----------
    def draw_player(self, cam):
        self.draw_player_at(self.player.centerx - cam[0], self.player.bottom - cam[1])

    def draw_player_at(self, cx, bottom):
        sp = self.sprites
        if self.moving and sp.walk:
            frames = sp.walk[self.face]
            img = frames[int(self.walk_phase) % len(frames)]
        else:
            frames = sp.idle[self.face]
            img = frames[int(self.anim) % len(frames)]
        sw = sp.shadow_w
        pygame.draw.ellipse(self.screen, (30, 50, 35), (cx - sw // 2, bottom - sw // 6 - 1, sw, int(sw * 0.35)))
        # ступни героя стоят на линии foot_y внутри кадра -> ставим эту линию на землю
        self.screen.blit(img, (int(cx - img.get_width() / 2), int(bottom - sp.foot_y)))
        if self.swing_t > 0:                                   # взмах оружием: светлая дуга перед героем
            fx, fy = FACE_VEC[self.swing_face]
            k = self.swing_t / 0.18
            r = int(self.swing_reach * 0.8) + 12
            x0, y0 = int(cx + fx * 14), int(bottom - sp.foot_y * 0.5 + fy * 14)
            ang = math.atan2(-fy, fx)
            rect = pygame.Rect(x0 - r, y0 - r, 2 * r, 2 * r)
            pygame.draw.arc(self.screen, (235, 238, 255), rect, ang - 0.95, ang + 0.95, max(2, int(7 * k)))
            pygame.draw.arc(self.screen, (170, 185, 235), rect.inflate(-14, -14), ang - 0.8, ang + 0.8, max(1, int(3 * k)))

    def draw(self):
        if self.scene == "dungeon":
            self.dungeon.draw(self)
            return
        if self.scene == "plane":
            self.interior.draw(self)
            return
        if self.scene == "home":
            self.home.draw(self)
            return
        cam = (int(self.camera_x), int(self.camera_y))
        self.screen.blit(self.decor, (0, 0), (cam[0], cam[1], SCREEN_W, SCREEN_H))

        for plot in self.farm:
            plot.draw(self.screen, cam, self.sprites)
        for p in self.pickups:
            if cam[0] - 60 < p.x < cam[0] + SCREEN_W + 60 and cam[1] - 60 < p.y < cam[1] + SCREEN_H + 60:
                p.draw(self.screen, cam, self.sprites)
        if self.key_spot is not None:
            self.key_spot.draw(self.screen, cam)

        view = pygame.Rect(cam[0] - 150, cam[1] - 250, SCREEN_W + 300, SCREEN_H + 450)
        for sh in self.sharks:
            if view.collidepoint(sh.x, sh.y):
                sh.draw(self.screen, cam, self.sprites)
        items = []
        for p in self.palms:
            if view.collidepoint(p.x, p.y):
                items.append((p.y, lambda o=p: o.draw(self.screen, cam, self.sprites)))
        for t in self.trees:
            if view.collidepoint(t.x, t.y):
                items.append((t.y, lambda o=t: o.draw(self.screen, cam, self.sprites)))
        for a in self.animals:
            if view.collidepoint(a.x, a.y):
                items.append((a.y, lambda o=a: o.draw(self.screen, cam, self.sprites)))
        for b in self.boulders:
            if view.collidepoint(b.x, b.y):
                items.append((b.y, lambda o=b: o.draw(self.screen, cam, self.sprites)))
        for m in self.monsters:
            if view.collidepoint(m.x, m.y):
                items.append((m.y, lambda o=m: o.draw(self.screen, self.sprites, cam)))
        if self.plane is not None and view.colliderect(self.plane.zone):
            items.append((self.plane.y, lambda: self.plane.draw(self.screen, cam)))
        if self.entrance is not None and view.colliderect(self.entrance.zone):
            items.append((self.entrance.y, lambda: self.entrance.draw(self.screen, cam)))
        if self.house is not None and view.colliderect(self.house.zone):
            items.append((self.house.y, lambda: self.house.draw(self.screen, cam)))
        if self.pier is not None and view.colliderect(self.pier.zone):
            items.append((self.pier.y - self.pier.h + 20, lambda: self.pier.draw(self.screen, cam)))
        if self.boat is not None and view.colliderect(self.boat.zone):
            items.append((self.boat.y, lambda: self.boat.draw(self.screen, cam)))
        if self.rescue_boat_xy is not None and self.sprites.rescue_boat_img is not None:
            bx, by = self.rescue_boat_xy
            if view.collidepoint(bx, by):
                boat_img = self.sprites.rescue_boat_img
                # Картинку и координаты фиксируем аргументами по умолчанию — иначе лямбда захватывает
                # переменную img по ссылке, и более поздний блок (нпс) переприсваивает её до отрисовки,
                # из-за чего катер "пропадает" (рисуется не своей картинкой), как только появляется нпс.
                items.append((by, lambda img=boat_img, bx=bx, by=by: self.screen.blit(
                    img, (int(bx - img.get_width() / 2 - cam[0]), int(by - img.get_height() / 2 - cam[1])))))
        if self.rescuer_xy is not None and self.sprites.rescuer is not None:
            rx, ry = self.rescuer_xy
            if view.collidepoint(rx, ry):
                frames = self.sprites.rescuer.get(self.rescuer_face) or self.sprites.rescuer.get("down")
                r1_img = frames[int(self.anim) % len(frames)] if frames else None
                if r1_img is not None:
                    items.append((ry, lambda img=r1_img, rx=rx, ry=ry: self.screen.blit(
                        img, (int(rx - img.get_width() / 2 - cam[0]), int(ry - img.get_height() - cam[1])))))
        if self.rescuer2_xy is not None and self.sprites.rescuer is not None:
            rx2, ry2 = self.rescuer2_xy
            if view.collidepoint(rx2, ry2):
                frames2 = self.sprites.rescuer.get(self.rescuer2_face) or self.sprites.rescuer.get("down")
                r2_img = frames2[int(self.anim) % len(frames2)] if frames2 else None
                if r2_img is not None:
                    items.append((ry2, lambda img=r2_img, rx2=rx2, ry2=ry2: self.screen.blit(
                        img, (int(rx2 - img.get_width() / 2 - cam[0]), int(ry2 - img.get_height() - cam[1])))))
        if self.npc is not None and view.collidepoint(self.npc.x, self.npc.y):
            items.append((self.npc.y, lambda: self.npc.draw(self.screen, self.sprites, cam)))
        if view.collidepoint(self.chest.x, self.chest.y):
            items.append((self.chest.y, lambda: self.chest.draw(self.screen, cam, self.sprites)))
        if self.locked_chest is not None and view.collidepoint(self.locked_chest.x, self.locked_chest.y):
            items.append((self.locked_chest.y, lambda: self.locked_chest.draw(self.screen, cam, self.sprites)))
        items.append((self.player.bottom, lambda: self.draw_player(cam)))
        for _, fn in sorted(items, key=lambda it: it[0]):
            fn()

        self.apply_daynight(cam)
        self.draw_overlay(cam)

    def apply_daynight(self, cam):
        """Ночью затемняет сцену синим; вокруг героя остаётся пятно света."""
        k, color = daylight(self.game_time)[:2]
        if k <= 0.001:
            return
        size = self.screen.get_size()
        if self.night_layer is None or self.night_layer.get_size() != size:
            self.night_layer = pygame.Surface(size)
            self.light = make_light(LIGHT_RADIUS)
        self.night_layer.fill(color)
        lx = self.player.centerx - cam[0]
        ly = self.player.centery - cam[1] - 20
        held = self.inventory[self.selected_slot]
        if held and held["name"] == TORCH:
            if self.torch_light is None:
                self.torch_light = make_light(TORCH_RADIUS)
            light, radius = self.torch_light, TORCH_RADIUS
        else:
            light, radius = self.light, LIGHT_RADIUS
        self.night_layer.blit(light, (lx - radius, ly - radius), special_flags=pygame.BLEND_RGB_ADD)
        self.screen.blit(self.night_layer, (0, 0), special_flags=pygame.BLEND_RGB_MULT)

    def draw_overlay(self, cam):
        if self.hurt_t > 0:                         # красная вспышка при ударе монстра
            if self.hurt_surf is None or self.hurt_surf.get_size() != self.screen.get_size():
                self.hurt_surf = pygame.Surface(self.screen.get_size())
                self.hurt_surf.fill((200, 20, 20))
            self.hurt_surf.set_alpha(int(110 * min(1.0, self.hurt_t / 0.35)))
            self.screen.blit(self.hurt_surf, (0, 0))
        # Всплывающие надписи
        for text, x, y, life in self.floats:
            rise = (1.6 - life) * 30
            img = self.small_font.render(text, True, (255, 245, 205))
            shadow = self.small_font.render(text, True, (15, 25, 20))
            pos = (int(x - cam[0] - img.get_width() / 2), int(y - cam[1] - rise))
            self.screen.blit(shadow, (pos[0] + 2, pos[1] + 2))
            self.screen.blit(img, pos)

        # Подсказки в правом верхнем углу: сначала клавиши, ниже — действие рядом с героем
        lines = ["WASD — движение · SHIFT — бег", "ПРОБЕЛ / ЛКМ — удар · F — съесть/выпить",
                 "E — действие · TAB — рюкзак и экипировка", "C — крафт · H — подсказки крафта", "ESC — меню · F11 — экран"]
        imgs = [self.hint_font.render(t, True, (235, 235, 215)) for t in lines]
        w = max(i.get_width() for i in imgs) + 20
        h = len(imgs) * 17 + 12
        panel = pygame.Surface((w, h), pygame.SRCALPHA)
        panel.fill((12, 30, 25, 110))
        px, py = SCREEN_W - w - 14, 14
        self.screen.blit(panel, (px, py))
        for k, img in enumerate(imgs):
            self.screen.blit(img, (px + 10, py + 6 + k * 17))

        if self.hint:
            txt = self.hint_font_big.render(self.hint, True, (255, 245, 205))
            box = pygame.Surface((txt.get_width() + 20, 26), pygame.SRCALPHA)
            box.fill((12, 30, 25, 170))
            bx, by = SCREEN_W - box.get_width() - 14, py + h + 8
            self.screen.blit(box, (bx, by))
            self.screen.blit(txt, (bx + 10, by + 4))

        if self.dialogue is not None:
            d = self.dialogue
            at_choice = bool(d.get("choices")) and d["i"] >= len(d["lines"]) - 1
            self._draw_bubble(d["lines"][d["i"]], "E — дальше",
                               choices=d["choices"] if at_choice else None)
        elif self.book is not None:
            self._draw_book(self.book["lines"])

    def _draw_bubble(self, text, footer, choices=None):
        words = text.split(" ")
        lines, cur = [], ""
        for w in words:
            trial = (cur + " " + w).strip()
            if self.font.size(trial)[0] > 560 and cur:
                lines.append(cur)
                cur = w
            else:
                cur = trial
        if cur:
            lines.append(cur)
        extra = (len(choices) * 34 + 16) if choices else 0
        bw, bh = 640, 70 + len(lines) * 30 + extra
        bubble = self.sprites.bubble
        box_x, box_y = SCREEN_W // 2 - bw // 2, SCREEN_H - bh - 170
        if bubble is not None:
            scaled = pygame.transform.smoothscale(bubble, (bw, bh))
            self.screen.blit(scaled, (box_x, box_y))
        else:
            panel = pygame.Surface((bw, bh), pygame.SRCALPHA)
            panel.fill((250, 250, 248, 235))
            pygame.draw.rect(panel, (10, 10, 10), panel.get_rect(), 4)
            self.screen.blit(panel, (box_x, box_y))
        for i, ln in enumerate(lines):
            img = self.font.render(ln, True, (20, 16, 10))
            self.screen.blit(img, (box_x + 34, box_y + 26 + i * 30))
        if choices:
            cy = box_y + 26 + len(lines) * 30 + 12
            for i, (label, _) in enumerate(choices):
                img = self.font.render("%d — %s" % (i + 1, label), True, (120, 40, 20))
                self.screen.blit(img, (box_x + 34, cy + i * 34))
        else:
            foot = self.small_font.render(footer, True, (90, 80, 60))
            self.screen.blit(foot, (box_x + bw - foot.get_width() - 30, box_y + bh - 36))

    def _draw_book(self, lines):
        bw = 760
        bh = 100 + len(lines) * 34
        box_x, box_y = SCREEN_W // 2 - bw // 2, SCREEN_H // 2 - bh // 2
        panel = pygame.Surface((bw, bh), pygame.SRCALPHA)
        panel.fill((40, 28, 18, 235))
        pygame.draw.rect(panel, (210, 180, 120), panel.get_rect(), 4)
        self.screen.blit(panel, (box_x, box_y))
        for i, ln in enumerate(lines):
            img = self.small_font.render(ln, True, (240, 228, 200))
            self.screen.blit(img, (box_x + 32, box_y + 30 + i * 34))
        foot = self.small_font.render("E — закрыть", True, (200, 185, 150))
        self.screen.blit(foot, (box_x + bw - foot.get_width() - 24, box_y + bh - 32))


def has_save():
    return os.path.exists(SAVE_PATH)


def write_save(data):
    try:
        tmp = SAVE_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
        os.replace(tmp, SAVE_PATH)
        return True
    except OSError:
        return False


def read_save():
    try:
        with open(SAVE_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else None
    except (OSError, ValueError):
        return None


def draw_hud(screen, world):
    font = pygame.font.SysFont("consolas", 18, bold=True)
    small = pygame.font.SysFont("consolas", 14, bold=True)

    # Пиксельная панель показателей
    panel = pygame.Rect(20, 20, 310, 154)


    stats = [
        ("HP", world.health, (190, 55, 55)),
        ("FOOD", world.hunger, (206, 155, 57)),
        ("ENERGY", world.stamina, (80, 180, 85))
    ]

    for i, (name, value, color) in enumerate(stats):
        y = 36 + i * 32

        label = font.render(name, True, (230, 230, 205))
        shadow = font.render(name, True, (10, 18, 14))
        screen.blit(shadow, (34, y + 2))
        screen.blit(label, (32, y))

        bar = pygame.Rect(115, y + 3, 155, 17)
        trough = pygame.Surface(bar.size, pygame.SRCALPHA)       # полупрозрачная подложка полоски
        trough.fill((12, 20, 17, 120))
        screen.blit(trough, bar.topleft)

        fill = int(bar.width * max(0.0, min(1.0, value / (world.max_health() if name == "HP" else 100))))
        if fill > 0:
            pygame.draw.rect(
                screen, color,
                (bar.x, bar.y, fill, bar.height)
            )

        pygame.draw.rect(screen, (160, 165, 135), bar, 2)

        number = small.render(
            str(int(value)), True, (255, 255, 255)
        )
        number_shadow = small.render(str(int(value)), True, (10, 18, 14))
        screen.blit(number_shadow, (282, y + 5))
        screen.blit(number, (280, y + 3))

    # Время суток: номер дня, фаза и сколько осталось до смены
    k, _, phase, left, day_no = daylight(world.game_time)
    clock_text = "DAY %d  %s  %d:%02d" % (day_no, phase, int(left) // 60, int(left) % 60)
    clock_color = (255, 225, 150) if phase == "DAY" else (160, 185, 255)
    screen.blit(small.render(clock_text, True, (10, 18, 14)), (34, 134))
    screen.blit(small.render(clock_text, True, clock_color), (32, 132))

    # Быстрые слоты
    slot_size = 66
    gap = 7
    total_width = 8 * slot_size + 7 * gap
    start_x = (screen.get_width() - total_width) // 2
    start_y = screen.get_height() - 95

    for i in range(HOTBAR):
        x = start_x + i * (slot_size + gap)
        rect = pygame.Rect(x, start_y, slot_size, slot_size)
        draw_slot(screen, rect, world.inventory[i], i == world.selected_slot, i + 1)


# ---------- предметы, слоты и инвентарь ----------
_font_cache = {}


def _font(size):
    f = _font_cache.get(size)
    if f is None:
        f = _font_cache[size] = pygame.font.SysFont("consolas", size, bold=True)
    return f


def item_description(name, item=None):
    if name in FOOD:
        return "F — съесть (+%d сытость)" % FOOD[name]
    if name == AXE:
        left = int(item.get("dur", ITEM_MAX_DUR[AXE])) if item else ITEM_MAX_DUR[AXE]
        return "Рубит деревья (E) · ударов: %d/%d" % (left, ITEM_MAX_DUR[AXE])
    if name == PICKAXE:
        left = int(item.get("dur", ITEM_MAX_DUR[PICKAXE])) if item else ITEM_MAX_DUR[PICKAXE]
        return "Дробит валуны (E) · ударов: %d/%d" % (left, ITEM_MAX_DUR[PICKAXE])
    if name == TORCH:
        left = int(item.get("dur", ITEM_MAX_DUR[TORCH])) if item else ITEM_MAX_DUR[TORCH]
        return "Светит ночью, если держать в руке · %d с" % left
    if name in WEAPONS:
        w = WEAPONS[name]
        return "Урон %d · дальность %d · пауза %.2f с" % (w["dmg"], w["reach"], w["cd"])
    if name in ARMOR:
        a = ARMOR[name]
        part = {"helmet": "голова", "chest": "тело", "legs": "ноги", "boots": "ступни", "gloves": "руки", "shield": "щит"}
        return "Защита +%d (%s) · ПКМ — надеть" % (a["armor"], part[a["slot"]])
    if name in ARTIFACTS:
        a, bits = ARTIFACTS[name], []
        if "dmg" in a:
            bits.append("урон +%d%%" % round(a["dmg"] * 100))
        if "hp" in a:
            bits.append("здоровье +%d" % a["hp"])
        if "regen" in a:
            bits.append("лечение %.1f HP/с" % a["regen"])
        return "Артефакт: " + ", ".join(bits) + " · ПКМ — надеть"
    if name in POTIONS:
        p = POTIONS[name]
        if "heal" in p:
            return "F — выпить: +%d HP" % p["heal"]
        if "regen" in p:
            return "F — выпить: +%.0f HP/с на %d с" % (p["regen"], p["secs"])
        return "F — выпить: урон +%d%% на %d с" % (p["power"] * 100, p["secs"])
    if name in (STICK, STONE):
        return "Материал для крафта (C)"
    if name == HOE:
        return "E — вскопать/полить грядку у дома"
    if name in SEED_ITEMS:
        return "E на вскопанной грядке — посадить"
    if name == KEY_ITEM:
        return "Открывает дверь в подземелье"
    return "Материал"


_ICON_SRC = {}      # исходные картинки предметов
_ICON_CACHE = {}    # уже подогнанные под размер ячейки


def load_item_icons():
    for name, fname in ITEM_FILES.items():
        img = _load_plain(fname)
        if img is not None:
            _ICON_SRC[name] = img


def _item_icon(name, box):
    """Картинка предмета, вписанная в квадрат box. Пиксель-арт увеличивается целым числом раз (чёткие пиксели)."""
    src = _ICON_SRC.get(name)
    if src is None or box < 8:
        return None
    img = _ICON_CACHE.get((name, box))
    if img is None:
        w, h = src.get_size()
        k = box / max(w, h)
        if k >= 1:
            ki = int(k)
            img = pygame.transform.scale(src, (w * ki, h * ki)) if ki > 1 else src
        else:
            img = pygame.transform.smoothscale(src, (max(1, round(w * k)), max(1, round(h * k))))
        _ICON_CACHE[(name, box)] = img
    return img


def draw_item_icon(screen, name, rect):
    """Иконка предмета: картинка из assets, а если её нет — простой значок, нарисованный кодом."""
    img = _item_icon(name, min(rect.width, rect.height) - 14)
    if img is not None:
        screen.blit(img, img.get_rect(center=rect.center))
        return
    cx, cy = rect.center
    r = min(rect.width, rect.height) // 2 - 10
    if name == "Кокос":
        pygame.draw.circle(screen, (70, 45, 28), (cx, cy), r)
        pygame.draw.circle(screen, (122, 82, 48), (cx - 2, cy - 2), r - 3)
        for dx, dy in ((-r // 3, -r // 4), (r // 4, -r // 3), (0, r // 6)):
            pygame.draw.circle(screen, (45, 28, 18), (cx + dx, cy + dy), max(2, r // 7))
    elif name == "Дерево":
        for off in (-r // 2, r // 3):
            log = pygame.Rect(cx - r, cy + off - r // 3, 2 * r, (2 * r) // 3)
            pygame.draw.rect(screen, (140, 92, 50), log, border_radius=4)
            pygame.draw.rect(screen, (88, 58, 32), log, 2, border_radius=4)
            pygame.draw.circle(screen, (205, 165, 105), (log.right - 4, log.centery), max(2, log.height // 2 - 2))
    elif name == "Камень":
        pts = [(cx - r, cy + r // 2), (cx - r // 2, cy - r // 2), (cx + r // 3, cy - r),
               (cx + r, cy - r // 6), (cx + r * 2 // 3, cy + r * 2 // 3)]
        pygame.draw.polygon(screen, (130, 134, 138), pts)
        pygame.draw.polygon(screen, (80, 84, 90), pts, 3)
    elif name == "Молоко":
        body = pygame.Rect(cx - r // 2, cy - r // 2, r, int(r * 1.5))
        pygame.draw.rect(screen, (245, 248, 250), body, border_radius=4)
        pygame.draw.rect(screen, (120, 150, 190), body, 2, border_radius=4)
        pygame.draw.rect(screen, (90, 140, 200), (cx - r // 3, cy - r // 2 - 8, r * 2 // 3, 9), border_radius=2)
    elif name == STICK:
        pygame.draw.line(screen, (60, 38, 22), (cx - r, cy + r // 2), (cx + r, cy - r // 2), 8)
        pygame.draw.line(screen, (150, 106, 58), (cx - r, cy + r // 2 - 1), (cx + r, cy - r // 2 - 1), 4)
        pygame.draw.line(screen, (60, 38, 22), (cx - r // 4, cy + r // 5), (cx + r // 5, cy + r), 5)
    elif name == AXE:
        pygame.draw.line(screen, (60, 38, 22), (cx - r, cy + r), (cx + r // 3, cy - r // 2), 9)
        pygame.draw.line(screen, (150, 106, 58), (cx - r, cy + r - 1), (cx + r // 3, cy - r // 2 - 1), 5)
        head = [(cx - r // 6, cy - r), (cx + r, cy - r // 3), (cx + r * 2 // 3, cy + r // 4), (cx - r // 5, cy - r // 6)]
        pygame.draw.polygon(screen, (132, 136, 142), head)
        pygame.draw.polygon(screen, (70, 72, 80), head, 3)
    elif name == TORCH:
        pygame.draw.line(screen, (60, 38, 22), (cx - r // 2, cy + r), (cx, cy - r // 4), 9)
        pygame.draw.line(screen, (150, 106, 58), (cx - r // 2, cy + r - 1), (cx, cy - r // 4 - 1), 5)
        pygame.draw.circle(screen, (225, 110, 30), (cx, cy - r // 2), r // 2 + 2)
        pygame.draw.circle(screen, (255, 200, 70), (cx, cy - r // 2 + 2), r // 3)
        pygame.draw.polygon(screen, (225, 110, 30), [(cx - r // 3, cy - r // 2), (cx, cy - r - 4), (cx + r // 3, cy - r // 2)])
    elif name == "Яйцо":
        egg = pygame.Rect(cx - r * 2 // 3, cy - r, r * 4 // 3, int(r * 1.9))
        pygame.draw.ellipse(screen, (240, 225, 190), egg)
        pygame.draw.ellipse(screen, (190, 170, 130), egg, 2)
    elif name == KEY_ITEM:
        pygame.draw.circle(screen, (170, 130, 60), (cx - r // 2, cy), r // 2, 4)
        pygame.draw.line(screen, (170, 130, 60), (cx - r // 2 + r // 2, cy), (cx + r, cy), 5)
        pygame.draw.line(screen, (170, 130, 60), (cx + r, cy), (cx + r, cy + r // 2), 4)
        pygame.draw.line(screen, (170, 130, 60), (cx + r * 2 // 3, cy), (cx + r * 2 // 3, cy + r // 3), 4)
    elif name in SEED_ITEMS:
        pygame.draw.rect(screen, (150, 110, 60), (cx - r, cy - r // 3, 2 * r, r // 2), border_radius=3)
        for dx in (-r // 2, 0, r // 2):
            pygame.draw.circle(screen, (90, 60, 30), (cx + dx, cy - r // 6), 3)
    elif name == "Морковь":
        pygame.draw.polygon(screen, (230, 140, 50), [(cx, cy + r), (cx - r // 2, cy - r // 2), (cx + r // 2, cy - r // 2)])
        pygame.draw.line(screen, (70, 150, 60), (cx, cy - r // 2), (cx, cy - r), 4)
    elif name == "Кукуруза":
        pygame.draw.ellipse(screen, (235, 200, 70), (cx - r // 2, cy - r, r, int(r * 1.8)))
        pygame.draw.ellipse(screen, (90, 150, 70), (cx - r // 2 - 4, cy - r, 6, r), )
    elif name == "Арбуз":
        pygame.draw.circle(screen, (60, 130, 70), (cx, cy), r)
        pygame.draw.circle(screen, (40, 95, 55), (cx, cy), r, 3)
    else:
        txt = _font(22).render(name[:1].upper(), True, (240, 232, 195))
        screen.blit(txt, txt.get_rect(center=rect.center))


def draw_slot(screen, rect, item, selected=False, number=None, hover=False):
    pygame.draw.rect(screen, (58, 42, 26) if hover else (30, 21, 14), rect)
    pygame.draw.rect(screen, (225, 180, 90) if selected else (120, 92, 56), rect, 4 if selected else 2)
    if item:
        draw_item_icon(screen, item["name"], rect)
        top = ITEM_MAX_DUR.get(item["name"])
        if item.get("dur") is not None and top:                # инструменты: полоска прочности
            frac = max(0.0, min(1.0, item["dur"] / top))
            bar = pygame.Rect(rect.x + 8, rect.bottom - 11, rect.width - 16, 6)
            pygame.draw.rect(screen, (14, 20, 17), bar)
            pygame.draw.rect(screen, (int(230 * (1 - frac)) + 25, int(210 * frac) + 25, 50),
                             (bar.x, bar.y, int(bar.width * frac), bar.height))
        elif item["name"] not in NON_STACKABLE:
            txt = _font(16).render(str(item["count"]), True, (255, 255, 255))
            screen.blit(txt, (rect.right - txt.get_width() - 6, rect.bottom - txt.get_height() - 4))
    if number is not None:
        screen.blit(_font(14).render(str(number), True, (210, 210, 190)), (rect.x + 5, rect.y + 4))


class InventoryUI:
    """Окно инвентаря (вкладки BACKPACK / CRAFTING) или окно сундука.
    Предметы переносятся мышью: ЛКМ — взять/положить, ПКМ — половина стопки / один предмет,
    Shift + ЛКМ — быстро переложить между рюкзаком и сундуком."""
    SLOT, GAP = 80, 8

    def __init__(self):
        self.overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        self.overlay.fill((0, 0, 0, 190))
        self.layouts = {"inv": self._build(False), "box": self._build(True)}
        self.mode = "inv"
        self.L = self.layouts["inv"]
        self.tab = "bag"          # "bag" — рюкзак, "craft" — крафт
        self.craft_scroll = 0     # с какого рецепта показан список крафта
        self.show_hints = False   # окно подсказок по крафту
        self.status, self.status_until = "", 0
        self.box = None           # список ячеек открытого сундука
        self.title = "INVENTORY"
        self.box_img = None
        self._box_scaled = None
        self.preview = None
        self.held = None          # предмет «в руке» (на курсоре)
        self.held_src = None      # из какой ячейки взяли
        self.press_pos = None
        self.pressing = False

    def _build(self, with_box):
        step = self.SLOT + self.GAP
        panel = pygame.Rect(0, 0, 1120, 820 if with_box else 650)
        panel.center = (SCREEN_W // 2, SCREEN_H // 2)
        p = panel
        gx = p.x + 380
        rects, labels = {}, {}
        if with_box:
            gy = p.y + 124
            for n in range(CHEST_SLOTS):                         # ячейки сундука: 8 x 2
                rects[BOX_BASE + n] = pygame.Rect(gx + (n % 8) * step, gy + (n // 8) * step, self.SLOT, self.SLOT)
            labels["box"] = (gx, gy - 30)
            pack_y = gy + 2 * step + 52
        else:
            pack_y = p.y + 128
        labels["pack"] = (gx, pack_y - 30)
        for n in range(INV_SLOTS - HOTBAR):                      # рюкзак: 8 x 3
            rects[HOTBAR + n] = pygame.Rect(gx + (n % 8) * step, pack_y + (n // 8) * step, self.SLOT, self.SLOT)
        hot_y = pack_y + 3 * step + 58
        labels["hot"] = (gx, hot_y - 30)
        for n in range(HOTBAR):                                  # быстрые слоты
            rects[n] = pygame.Rect(gx + n * step, hot_y, self.SLOT, self.SLOT)
        portrait = pygame.Rect(p.x + 30, p.y + 100, 320, 300 if with_box else 470)
        L = {"panel": panel, "rects": rects, "labels": labels, "portrait": portrait}
        if not with_box:                                         # вкладки, крафт и подсказки
            L["tabs"] = {"bag": pygame.Rect(gx, p.y + 20, 150, 42),
                         "craft": pygame.Rect(gx + 160, p.y + 20, 180, 42),
                         "hints": pygame.Rect(gx + 696 - 150, p.y + 20, 150, 42)}
            L["rows"] = [pygame.Rect(gx, p.y + 124 + i * 92, 696, 84) for i in range(3)]       # видно 3 рецепта, остальные — колёсиком
            L["craft_btns"] = [pygame.Rect(r.right - 140, r.y + 22, 124, 40) for r in L["rows"]]
            L["hints_panel"] = pygame.Rect(gx - 8, p.y + 92, 712, 322)
            for i in range(8):                                   # ячейки экипировки по бокам от героя
                x = portrait.x + 8 if i < 4 else portrait.right - 8 - 64
                rects[EQUIP_BASE + i] = pygame.Rect(x, portrait.y + 8 + (i % 4) * 72, 64, 64)
        return L

    # ----- открыть / закрыть -----
    def open_inventory(self, tab="bag", hints=False):
        self.mode, self.L = "inv", self.layouts["inv"]
        self.box, self.title = None, "INVENTORY"
        self.tab, self.show_hints = tab, hints

    def open_box(self, items, title, image):
        self.mode, self.L = "box", self.layouts["box"]
        self.box, self.title, self.box_img = items, title, image
        self._box_scaled = None

    def close(self, world):
        self.return_held(world)
        self.mode, self.L = "inv", self.layouts["inv"]
        self.box, self.title = None, "INVENTORY"
        self.show_hints = False

    # ----- логика -----
    def _active(self):
        """Какие ячейки сейчас на экране (на вкладке крафта рюкзака нет — только быстрые слоты)."""
        rects = self.L["rects"]
        if self.mode == "inv" and self.tab == "craft":
            return {k: r for k, r in rects.items() if k < HOTBAR or k >= EQUIP_BASE}
        return rects

    def slot_at(self, pos):
        for key, r in self._active().items():
            if r.collidepoint(pos):
                return key
        return None

    def _ref(self, world, key):
        """(список, индекс) для ячейки: рюкзак/быстрые слоты или ячейка сундука."""
        if key >= EQUIP_BASE:
            return world.equipment, key - EQUIP_BASE
        if key >= BOX_BASE:
            return self.box, key - BOX_BASE
        return world.inventory, key

    def scroll(self, step):
        """Прокрутка списка рецептов колёсиком мыши."""
        if self.mode == "inv" and self.tab == "craft" and not self.show_hints:
            self.craft_scroll = max(0, min(max(0, len(RECIPES) - 3), self.craft_scroll + step))

    def _quick_equip(self, world, key):
        """ПКМ по броне или артефакту: надеть (или снять, если он уже надет)."""
        lst, idx = self._ref(world, key)
        item = lst[idx]
        name = item["name"]
        if key >= EQUIP_BASE:                                   # снять: в рюкзак
            if add_to_list(world.inventory, name, item["count"], item.get("dur")):
                lst[idx] = None
                self.say_status("Снято: " + name)
            else:
                self.say_status("Нет места в рюкзаке")
            return True
        if name not in ARMOR and name not in ARTIFACTS:
            return False
        targets = [i for i in range(len(EQUIP_SLOTS)) if equip_accepts(i, name)]
        slot = next((i for i in targets if world.equipment[i] is None), targets[0])
        lst[idx], world.equipment[slot] = world.equipment[slot], item      # надели, прежний предмет вернулся в рюкзак
        self.say_status("Надето: " + name)
        return True

    def say_status(self, text):
        self.status, self.status_until = text, pygame.time.get_ticks() + 2500

    def try_craft(self, world, i):
        recipe = RECIPES[i]
        if craft(world.inventory, recipe):
            self.say_status("Создано: " + recipe["name"])
        elif not craftable_materials(world.inventory, recipe):
            self.say_status("Не хватает материалов")
        else:
            self.say_status("Нет места в рюкзаке")

    def _click_ui(self, world, pos):
        """Клик по вкладкам, кнопке подсказок и кнопкам CRAFT. Возвращает True, если клик обработан."""
        if self.mode != "inv":
            return False
        tabs = self.L["tabs"]
        if tabs["bag"].collidepoint(pos):
            self.tab, self.show_hints = "bag", False
            return True
        if tabs["craft"].collidepoint(pos):
            self.tab, self.show_hints = "craft", False
            return True
        if tabs["hints"].collidepoint(pos):
            self.tab = "craft"
            self.show_hints = not self.show_hints
            return True
        if self.tab == "craft" and not self.show_hints:
            for i, r in enumerate(self.L["craft_btns"]):
                if r.collidepoint(pos):
                    self.try_craft(world, self.craft_scroll + i)
                    return True
        return False

    def mouse_down(self, world, button, pos, shift=False):
        if button == 1 and self._click_ui(world, pos):
            return
        key = self.slot_at(pos)
        if self.held is None:
            if key is None:
                return
            lst, idx = self._ref(world, key)
            if not lst[idx]:
                return
            if button == 3 and self.mode == "inv" and self._quick_equip(world, key):
                return
            if shift and button == 1 and self.box is not None:
                self.quick_move(world, key)
                return
            if button == 1 or "dur" in lst[idx] or lst[idx]["name"] in NON_STACKABLE:   # инструмент и снаряжение берём целиком
                self.held, lst[idx] = lst[idx], None
            elif button == 3:
                half = (lst[idx]["count"] + 1) // 2
                self.held = {"name": lst[idx]["name"], "count": half}
                lst[idx]["count"] -= half
                if lst[idx]["count"] <= 0:
                    lst[idx] = None
            else:
                return
            self.held_src = key
            self.press_pos = pos
            self.pressing = (button == 1)
        else:
            self.pressing = False
            if key is None:
                self.return_held(world)
            else:
                self.place(world, key, button)

    def mouse_up(self, world, button, pos):
        # «перетаскивание»: взяли ЛКМ, сдвинули мышь и отпустили над ячейкой
        if button == 1 and self.pressing and self.held is not None:
            if math.hypot(pos[0] - self.press_pos[0], pos[1] - self.press_pos[1]) > 10:
                key = self.slot_at(pos)
                if key is None:
                    self.return_held(world)
                else:
                    self.place(world, key, 1)
        self.pressing = False

    def quick_move(self, world, key):
        lst, idx = self._ref(world, key)
        item = lst[idx]
        target = world.inventory if key >= BOX_BASE else self.box
        if add_to_list(target, item["name"], item["count"], item.get("dur")):
            lst[idx] = None

    def place(self, world, key, button):
        lst, idx = self._ref(world, key)
        held, slot = self.held, lst[idx]
        if key >= EQUIP_BASE and not equip_accepts(key - EQUIP_BASE, held["name"]):
            return                             # в эту ячейку такой предмет не надеть
        if "dur" in held or held["name"] in NON_STACKABLE:
            button = 1                         # инструменты и снаряжение кладём целиком и не складываем в стопки
        stackable = (slot is not None and slot["name"] == held["name"] and "dur" not in slot and "dur" not in held
                     and held["name"] not in NON_STACKABLE)
        if button == 3:                        # положить один предмет
            if slot is None:
                lst[idx] = {"name": held["name"], "count": 1}
            elif stackable:
                slot["count"] += 1
            else:
                return
            held["count"] -= 1
            if held["count"] <= 0:
                self.held = None
            return
        if slot is None:
            lst[idx] = held
            self.held = None
        elif stackable:                        # одинаковые предметы складываются в одну стопку
            slot["count"] += held["count"]
            self.held = None
        else:                                  # разные — меняются местами
            lst[idx], self.held = held, slot

    def return_held(self, world):
        if self.held is None:
            return
        src = self.held_src
        if src is not None and (src < BOX_BASE or src >= EQUIP_BASE or self.box is not None):
            lst, idx = self._ref(world, src)
            if lst[idx] is None and (src < EQUIP_BASE or equip_accepts(src - EQUIP_BASE, self.held["name"])):
                lst[idx] = self.held
                self.held = None
        if self.held is not None and world.add_item(self.held["name"], self.held["count"], self.held.get("dur")):
            self.held = None
        self.pressing = False

    def number_key(self, world, n):
        """Цифра 1-8 над предметом: обменять его с быстрым слотом n."""
        key = self.slot_at(pygame.mouse.get_pos())
        if key is None or key >= EQUIP_BASE or self.held is not None or key == n:
            return
        lst, idx = self._ref(world, key)
        lst[idx], world.inventory[n] = world.inventory[n], lst[idx]

    # ----- рисование -----
    def draw(self, screen, world, t):
        mouse = pygame.mouse.get_pos()
        L = self.L
        screen.blit(self.overlay, (0, 0))
        p, pr = L["panel"], L["portrait"]
        pygame.draw.rect(screen, (42, 29, 18), p, border_radius=10)
        pygame.draw.rect(screen, (190, 150, 75), p, 4, border_radius=10)
        screen.blit(_font(30).render(self.title, True, (250, 220, 150)), (p.x + 30, p.y + 24))
        pygame.draw.line(screen, (190, 150, 75), (p.x + 20, p.y + 76), (p.right - 20, p.y + 76), 3)

        pygame.draw.rect(screen, (33, 23, 15), pr, border_radius=8)
        pygame.draw.rect(screen, (160, 120, 65), pr, 2, border_radius=8)
        if self.mode == "box":
            self._draw_chest_picture(screen, pr)
        else:
            self._draw_player_portrait(screen, world, pr, t)
            self._draw_tabs(screen, mouse)

        crafting = self.mode == "inv" and self.tab == "craft"
        lab = L["labels"]
        if "box" in lab:
            screen.blit(_font(16).render("CHEST", True, (225, 205, 170)), lab["box"])
        screen.blit(_font(16).render("CRAFTING" if crafting else "BACKPACK", True, (225, 205, 170)), lab["pack"])
        screen.blit(_font(16).render("QUICK SLOTS  (1-8)", True, (225, 205, 170)), lab["hot"])
        for key, r in self._active().items():
            lst, idx = self._ref(world, key)
            draw_slot(screen, r, lst[idx],
                      selected=(key < HOTBAR and key == world.selected_slot),
                      number=(key + 1 if key < HOTBAR else None),
                      hover=r.collidepoint(mouse))
            if key >= EQUIP_BASE and lst[idx] is None:         # подпись пустой ячейки экипировки
                tag = _font(11).render(EQUIP_LABELS[EQUIP_SLOTS[key - EQUIP_BASE]], True, (150, 125, 90))
                screen.blit(tag, tag.get_rect(center=r.center))
        if crafting:
            self._draw_craft(screen, world, mouse)
            if self.show_hints:
                self._draw_hints(screen)

        if self.mode == "box":
            hint = "LMB - take / put   RMB - half / one   SHIFT+LMB - quick move   E / ESC - close"
        else:
            hint = "LMB - take / put   RMB - half / one   1-8 - quick slot   C - craft   H - hints   TAB / ESC - close"
        screen.blit(_font(15).render(hint, True, (225, 205, 170)), (p.x + 30, p.bottom - 38))

        # подсказка над предметом
        hover = self.slot_at(mouse)
        if self.held is None and hover is not None:
            lst, idx = self._ref(world, hover)
            item = lst[idx]
            if item:
                l1 = _font(18).render(item["name"], True, (255, 245, 205))
                l2 = _font(14).render(item_description(item["name"], item), True, (205, 215, 180))
                box = pygame.Rect(mouse[0] + 18, mouse[1] + 18, max(l1.get_width(), l2.get_width()) + 24, 56)
                box.clamp_ip(screen.get_rect())
                pygame.draw.rect(screen, (12, 24, 20), box, border_radius=6)
                pygame.draw.rect(screen, (125, 145, 95), box, 2, border_radius=6)
                screen.blit(l1, (box.x + 12, box.y + 8))
                screen.blit(l2, (box.x + 12, box.y + 32))

        # предмет на курсоре
        if self.held is not None:
            r = pygame.Rect(0, 0, 64, 64)
            r.center = mouse
            draw_item_icon(screen, self.held["name"], r)
            if "dur" not in self.held:
                cnt = _font(16).render(str(self.held["count"]), True, (255, 255, 255))
                screen.blit(cnt, (r.right - cnt.get_width(), r.bottom - cnt.get_height()))

    def _draw_tabs(self, screen, mouse):
        tabs = self.L["tabs"]
        for key, label in (("bag", "BACKPACK"), ("craft", "CRAFTING")):
            active = self.tab == key
            r = tabs[key]
            pygame.draw.rect(screen, (120, 80, 36) if active else (46, 33, 22), r, border_radius=8)
            pygame.draw.rect(screen, (225, 180, 90) if active else (120, 92, 56), r, 3 if active else 2, border_radius=8)
            txt = _font(18).render(label, True, (250, 235, 200) if active else (200, 180, 150))
            screen.blit(txt, txt.get_rect(center=r.center))
        r = tabs["hints"]
        on = self.show_hints
        pygame.draw.rect(screen, (120, 70, 120) if on or r.collidepoint(mouse) else (60, 40, 60), r, border_radius=8)
        pygame.draw.rect(screen, (210, 170, 220), r, 2, border_radius=8)
        txt = _font(18).render("? HINTS", True, (245, 235, 250))
        screen.blit(txt, txt.get_rect(center=r.center))

    def _draw_craft(self, screen, world, mouse):
        inv = world.inventory
        for i, (recipe, row, btn) in enumerate(zip(RECIPES[self.craft_scroll:], self.L["rows"], self.L["craft_btns"])):
            ok = craftable_materials(inv, recipe)
            pygame.draw.rect(screen, (24, 40, 33), row, border_radius=8)
            pygame.draw.rect(screen, (90, 160, 90) if ok else (80, 95, 75), row, 2, border_radius=8)
            icon = pygame.Rect(row.x + 10, row.y + 10, 64, 64)
            draw_slot(screen, icon, {"name": recipe["name"], "count": 1, "dur": recipe.get("dur")})
            screen.blit(_font(20).render(recipe["name"], True, (240, 230, 190)), (row.x + 88, row.y + 8))
            for k, line in enumerate(recipe["desc"]):
                screen.blit(_font(14).render(line, True, (190, 200, 175)), (row.x + 88, row.y + 36 + k * 18))
            x = row.x + 360
            for name, need in recipe["needs"]:
                have = count_item(inv, name)
                r = pygame.Rect(x, row.y + 8, 38, 38)
                draw_item_icon(screen, name, pygame.Rect(r.x - 14, r.y - 14, 66, 66))
                color = (130, 220, 120) if have >= need else (235, 110, 100)
                txt = _font(16).render("%d/%d" % (min(have, 99), need), True, color)
                screen.blit(txt, txt.get_rect(midtop=(r.centerx, row.y + 52)))
                x += 64
            can = can_craft(inv, recipe)
            pygame.draw.rect(screen, (60, 130, 65) if can else (50, 55, 50), btn, border_radius=8)
            if can and btn.collidepoint(mouse):
                pygame.draw.rect(screen, (90, 170, 95), btn, border_radius=8)
            pygame.draw.rect(screen, (150, 180, 120) if can else (85, 90, 80), btn, 2, border_radius=8)
            txt = _font(18).render("CRAFT", True, (245, 245, 225) if can else (120, 125, 115))
            screen.blit(txt, txt.get_rect(center=btn.center))
        x, y = self.L["rows"][0].x + 120, self.L["rows"][0].y - 31
        if self.status and pygame.time.get_ticks() < self.status_until:
            screen.blit(_font(18).render(self.status, True, (255, 235, 160)), (x, y - 2))
        else:
            tip = "Палки и камни лежат на земле: подойди и нажми E."
            screen.blit(_font(15).render(tip, True, (160, 170, 145)), (x, y))

    def _draw_hints(self, screen):
        r = self.L["hints_panel"]
        pygame.draw.rect(screen, (14, 24, 22), r, border_radius=10)
        pygame.draw.rect(screen, (150, 160, 230), r, 3, border_radius=10)
        y = r.y + 14
        for line in HINT_LINES:
            if line.isupper():
                txt = _font(17).render(line, True, (255, 225, 150))
                if y > r.y + 20:
                    y += 6
            else:
                txt = _font(16).render(line, True, (225, 230, 210))
            screen.blit(txt, (r.x + 18, y))
            y += 21

    def _draw_chest_picture(self, screen, pr):
        if self.box_img is not None:
            if self._box_scaled is None:
                iw, ih = self.box_img.get_size()
                k = min((pr.width - 20) / iw, (pr.height - 20) / ih)
                self._box_scaled = pygame.transform.smoothscale(self.box_img, (int(iw * k), int(ih * k)))
            screen.blit(self._box_scaled, self._box_scaled.get_rect(center=pr.center))
        else:
            pygame.draw.rect(screen, (110, 70, 40), pr.inflate(-60, -60), border_radius=6)
        txt = _font(15).render("Items stay in the chest", True, (170, 175, 150))
        screen.blit(txt, txt.get_rect(midtop=(pr.centerx, pr.bottom + 14)))

    def _draw_player_portrait(self, screen, world, pr, t):
        sp = world.sprites
        img = sp.portrait[int(t * 2.5) % len(sp.portrait)]
        top = pr.y + 20
        pygame.draw.ellipse(screen, (16, 28, 22), (pr.centerx - 55, top + sp.portrait_foot - 13, 110, 26))
        screen.blit(img, (pr.centerx - img.get_width() // 2, top))
        label = _font(22).render("SURVIVOR", True, (230, 210, 150))
        screen.blit(label, label.get_rect(midtop=(pr.centerx, pr.y + 236)))
        maxhp = world.max_health()
        for k, (name, value, vmax, color) in enumerate((("HP", world.health, maxhp, (190, 55, 55)),
                                                        ("FOOD", world.hunger, 100, (206, 155, 57)),
                                                        ("ENERGY", world.stamina, 100, (80, 180, 85)))):
            y = pr.y + 300 + k * 36
            screen.blit(_font(16).render(name, True, (230, 230, 205)), (pr.x + 22, y))
            bar = pygame.Rect(pr.x + 110, y + 1, 180, 18)
            pygame.draw.rect(screen, (35, 43, 39), bar)
            fill = int(bar.width * max(0.0, min(1.0, value / vmax)))
            if fill > 0:
                pygame.draw.rect(screen, color, (bar.x, bar.y, fill, bar.height))
            pygame.draw.rect(screen, (160, 165, 135), bar, 2)
            if name == "HP":
                num = _font(13).render("%d/%d" % (value, vmax), True, (255, 255, 255))
                screen.blit(num, num.get_rect(center=bar.center))
        armor, dmg, _hp, regen = world.equip_stats()
        line1 = "ARMOR %d  (-%d%% урона)" % (armor, round(world.damage_reduction() * 100))
        screen.blit(_font(15).render(line1, True, (190, 205, 235)), (pr.x + 22, pr.y + 414))
        bonus = []
        if dmg:
            bonus.append("урон +%d%%" % round(dmg * 100))
        if regen:
            bonus.append("лечение %.1f/с" % regen)
        if bonus:
            screen.blit(_font(14).render(", ".join(bonus), True, (170, 215, 170)), (pr.x + 22, pr.y + 436))


# ---------- меню паузы ----------
PAUSE_PANEL = pygame.Rect(0, 0, 520, 520)
PAUSE_PANEL.center = (SCREEN_W // 2, SCREEN_H // 2)
PAUSE_BUTTONS = {}
for _k, _name in enumerate(("RESUME", "SETTINGS", "SAVE GAME", "MAIN MENU")):
    _r = pygame.Rect(0, 0, 360, 62)
    _r.center = (PAUSE_PANEL.centerx, PAUSE_PANEL.y + 140 + _k * 80)
    PAUSE_BUTTONS[_name] = _r


def draw_pause_menu(screen, dim, fonts):
    mouse = pygame.mouse.get_pos()
    screen.blit(dim, (0, 0))
    ui.draw_frame(screen, PAUSE_PANEL, "PAUSED", fonts)
    for name, rect in PAUSE_BUTTONS.items():
        base = (60, 110, 65) if name == "SAVE GAME" else (40, 62, 48)
        ui.draw_button(screen, fonts["button"], rect, name, rect.collidepoint(mouse), base=base)
    ui.draw_text(screen, fonts["small"], "Unsaved progress is lost when you leave", (170, 170, 150),
                 midbottom=(PAUSE_PANEL.centerx, PAUSE_PANEL.bottom - 16))


def draw_death_screen(screen):
    overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 190))
    screen.blit(overlay, (0, 0))

    title_font = pygame.font.SysFont("arial", 90, bold=True)
    button_font = pygame.font.SysFont("arial", 30, bold=True)

    title = title_font.render("DEATH", True, (190, 45, 45))
    screen.blit(
        title,
        title.get_rect(center=(800, 330))
    )

    new_game_button = pygame.Rect(600, 440, 400, 70)
    menu_button = pygame.Rect(600, 540, 400, 70)

    pygame.draw.rect(screen, (65, 105, 65), new_game_button, border_radius=8)
    pygame.draw.rect(screen, (100, 100, 100), menu_button, border_radius=8)

    pygame.draw.rect(screen, (180, 180, 180), new_game_button, 2, border_radius=8)
    pygame.draw.rect(screen, (180, 180, 180), menu_button, 2, border_radius=8)

    text = button_font.render("NEW GAME", True, (255, 255, 255))
    screen.blit(text, text.get_rect(center=new_game_button.center))

    text = button_font.render("MAIN MENU", True, (255, 255, 255))
    screen.blit(text, text.get_rect(center=menu_button.center))

    return new_game_button, menu_button


def draw_victory_screen(screen, world):
    overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
    overlay.fill((8, 18, 14, 200))
    screen.blit(overlay, (0, 0))

    title_font = pygame.font.SysFont("arial", 72, bold=True)
    stat_font = pygame.font.SysFont("arial", 30)
    button_font = pygame.font.SysFont("arial", 30, bold=True)

    title = title_font.render("ВЫ ПРОШЛИ ИГРУ!", True, (255, 220, 120))
    screen.blit(title, title.get_rect(center=(800, 260)))

    sub = stat_font.render("Спасательный катер забрал вас домой.", True, (225, 235, 220))
    screen.blit(sub, sub.get_rect(center=(800, 320)))

    stats = world.stats
    lines = [
        "Дней на острове: %d" % stats.get("days_survived", RESCUE_DAY),
        "Убито монстров: %d" % stats.get("monsters_killed", 0),
        "Собрано урожая: %d" % stats.get("crops_harvested", 0),
    ]
    for i, ln in enumerate(lines):
        img = stat_font.render(ln, True, (210, 220, 210))
        screen.blit(img, img.get_rect(center=(800, 380 + i * 36)))

    menu_button = pygame.Rect(600, 540, 400, 70)
    pygame.draw.rect(screen, (65, 105, 65), menu_button, border_radius=8)
    pygame.draw.rect(screen, (180, 180, 180), menu_button, 2, border_radius=8)
    text = button_font.render("ГЛАВНОЕ МЕНЮ", True, (255, 255, 255))
    screen.blit(text, text.get_rect(center=menu_button.center))
    return menu_button


def run_game(load=False):
    pygame.init()

    screen = pygame.display.get_surface()

    if screen is None:
        screen = pygame.display.set_mode((1600, 900), settings.display_flags())

    pygame.display.set_caption("Quiet Hunger — Survival")

    world = IslandWorld(screen)
    notice, notice_t = "", 0.0

    if load:
        data = read_save()
        try:
            if data is None:
                raise ValueError("нет сохранения")
            if data.get("version", 1) < 3:
                notice = "Old save does not fit the bigger island - new game started"
                raise ValueError("старая версия сохранения")
            world.load_data(data)
        except (ValueError, KeyError, TypeError, IndexError):
            world = IslandWorld(screen)            # сохранение битое или старое — начинаем заново
            notice, notice_t = notice or "Could not load the save - new game started", 4.0

    fonts = ui.make_fonts()
    dim = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
    dim.fill((0, 0, 0, 150))
    settings_panel = ui.SettingsPanel((SCREEN_W // 2, SCREEN_H // 2))
    inv_ui = InventoryUI()

    running = True
    inventory_open = False
    pause = None            # None | "menu" | "settings"
    dead = False
    t = 0.0

    while running:
        dt = min(world.clock.tick(FPS) / 1000, 0.05)
        t += dt
        notice_t = max(0.0, notice_t - dt)

        for event in pygame.event.get():

            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                settings.toggle_fullscreen()
                continue

            if dead:
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    new_game_button = pygame.Rect(600, 440, 400, 70)
                    menu_button = pygame.Rect(600, 540, 400, 70)

                    if new_game_button.collidepoint(event.pos):
                        world = IslandWorld(screen)
                        inv_ui = InventoryUI()
                        inventory_open = False
                        dead = False

                    elif menu_button.collidepoint(event.pos):
                        running = False

                continue

            if world.game_won:
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    menu_button = pygame.Rect(600, 540, 400, 70)
                    if menu_button.collidepoint(event.pos):
                        running = False
                continue

            # --- меню паузы ---
            if pause == "settings":
                if settings_panel.handle(event):
                    pause = "menu"
                continue

            if pause == "menu":
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    pause = None
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    for name, rect in PAUSE_BUTTONS.items():
                        if not rect.collidepoint(event.pos):
                            continue
                        if name == "RESUME":
                            pause = None
                        elif name == "SETTINGS":
                            pause = "settings"
                        elif name == "SAVE GAME":
                            ok = write_save(world.get_save_data())
                            notice, notice_t = ("Game saved" if ok else "Could not save the game"), 2.5
                        elif name == "MAIN MENU":
                            running = False
                continue

            # --- обычная игра / инвентарь ---
            if inventory_open:
                if event.type == pygame.MOUSEBUTTONDOWN:
                    inv_ui.mouse_down(world, event.button, event.pos,
                                      bool(pygame.key.get_mods() & pygame.KMOD_SHIFT))
                elif event.type == pygame.MOUSEBUTTONUP:
                    inv_ui.mouse_up(world, event.button, event.pos)
                elif event.type == pygame.MOUSEWHEEL:
                    inv_ui.scroll(-event.y)
            elif event.type == pygame.MOUSEWHEEL:
                world.selected_slot = (world.selected_slot - event.y) % HOTBAR
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                world.attack()

            if event.type == pygame.KEYDOWN:

                if event.key in (pygame.K_TAB, pygame.K_i):
                    inventory_open = not inventory_open
                    if inventory_open:
                        inv_ui.open_inventory("bag")
                    else:
                        inv_ui.close(world)

                elif event.key in (pygame.K_c, pygame.K_h) and (not inventory_open or inv_ui.mode == "inv"):
                    hints = event.key == pygame.K_h            # H — сразу с подсказками, C — только крафт
                    if inventory_open and inv_ui.tab == "craft" and inv_ui.show_hints == hints:
                        inventory_open = False                 # та же клавиша ещё раз — закрыть
                        inv_ui.close(world)
                    else:
                        inventory_open = True
                        inv_ui.open_inventory("craft", hints)

                elif event.key == pygame.K_ESCAPE:
                    if inventory_open:
                        inventory_open = False
                        inv_ui.close(world)
                    else:
                        pause = "menu"

                elif inventory_open:
                    if event.key == pygame.K_e and inv_ui.mode == "box":
                        inventory_open = False
                        inv_ui.close(world)
                    elif pygame.K_1 <= event.key <= pygame.K_8:
                        inv_ui.number_key(world, event.key - pygame.K_1)

                else:
                    pending_choice = (world.dialogue is not None and world.dialogue.get("choices")
                                       and world.dialogue["i"] >= len(world.dialogue["lines"]) - 1)
                    if pending_choice:
                        if event.key == pygame.K_1:
                            world.choose_dialogue(0)
                        elif event.key == pygame.K_2:
                            world.choose_dialogue(1)
                    elif pygame.K_1 <= event.key <= pygame.K_8:
                        world.selected_slot = event.key - pygame.K_1
                    elif event.key == pygame.K_e:
                        world.interact()
                    elif event.key == pygame.K_f:
                        world.use_selected()
                    elif event.key == pygame.K_SPACE:
                        world.attack()

        if world.ui_request:
            request, world.ui_request = world.ui_request, None
            if isinstance(request, tuple) and request[0] == "box" and not inventory_open and pause is None and not dead:
                request[1].open = True
                inventory_open = True
                inv_ui.open_box(request[1].items, "CHEST", world.sprites.chest_ui)
            elif isinstance(request, tuple) and request[0] == "home_box" and not inventory_open and pause is None and not dead:
                inventory_open = True
                inv_ui.open_box(world.home_storage[request[1]], "ХРАНИЛИЩЕ", world.sprites.chest_ui)

        if not dead and not world.game_won:

            if not inventory_open and pause is None:
                world.update(dt)

            if world.health <= 0:
                world.health = 0
                dead = True
                if inventory_open:
                    inventory_open = False
                    inv_ui.close(world)

        world.draw()
        draw_hud(screen, world)

        if inventory_open and not dead and not world.game_won:
            inv_ui.draw(screen, world, t)

        if pause == "menu":
            draw_pause_menu(screen, dim, fonts)
        elif pause == "settings":
            settings_panel.draw(screen, dim, fonts)

        if dead:
            draw_death_screen(screen)
        elif world.game_won:
            draw_victory_screen(screen, world)

        if notice_t > 0:
            ui.draw_text(screen, fonts["text"], notice, (255, 240, 190), midtop=(SCREEN_W // 2, 24))

        pygame.display.flip()

    pygame.display.set_caption("Quiet Hunger")


def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H), pygame.SCALED | pygame.RESIZABLE)
    pygame.display.set_caption("Quiet Hunger — Island")
    world = IslandWorld(screen)
    running = True

    while running:
        dt = min(world.clock.tick(FPS) / 1000, 0.05)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False

        world.update(dt)
        world.draw()
        pygame.display.flip()

    pygame.quit()
