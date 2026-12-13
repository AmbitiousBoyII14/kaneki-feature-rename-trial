# HOOK v2 - safe, reported, idempotent.
#  * missing/non-callable target -> class left UNTOUCHED, logged
#  * no exception-swallowing wrapper: the installed function IS
#    the body below, so real returns/exceptions behave normally
#  * originals kept at Cls._<Method> (same convention as before)
def HOOK(clazz, bLog=True, _name=None):
    def decorator(func):
        name = func.__name__
        backup = _name or ('_' + name)
        try:
            if clazz is None or clazz is _Missing:
                _plog("[HOOK] SKIP %s.%s (class missing)" % (getattr(clazz, '__name__', clazz), name))
                return func
            if backup in getattr(clazz, '__dict__', {}):
                if bLog: _plog("[HOOK] already installed %s.%s" % (clazz.__name__, name))
                return func
            orig = getattr(clazz, name, None)
            if not callable(orig):
                _plog("[HOOK] MISSING %s.%s left untouched" % (clazz.__name__, name))
                return func
            setattr(clazz, backup, orig)
            setattr(clazz, name, func)
            if bLog: _plog("[HOOK] OK %s.%s" % (clazz.__name__, name))
        except Exception as e:
            _plog("[HOOK] ERROR %s.%s: %r" % (getattr(clazz, '__name__', clazz), name, e))
        return func
    return decorator

WEP = {}
WEP_NAMES = {}
WEP_SKIN_INFO = {}
# v8.20: display-only rows for the merged melee slots (97/107/141).
# Skins apply through Dagger (33); the menu lists them under their
# own gun ids so every real gun is visible.
WEP_MERGED_DISPLAY = {}
# v7.21: weapon scopes. Harvested once from the game's own optic tables,
# fed to the Skins tab as "O|" catalog lines, applied via the same
# ChangeWeaponOpticReticle call the skin FX pass already uses.
OPTIC_LIST = []            # sorted [(optic_id, name)]
_optic_catalog_done = [False]
_optic_catalog_dirty = [False]  # v7.22: tells the weapon sender to resend
_fx_row_keys_done = set()  # v7.21: one-shot key dump per skin (tier fields)

def _harvest_optics():
    """v7.22: the REAL scope catalog.

    v7.21 scanned every module with 'optic' in its name and harvested 675
    entries - but those tables are keyed by SKIN id, so the menu was fed
    skin names as scopes. The only ids ChangeWeaponOpticReticle actually
    accepts are the optic PART ids the skin rows reference
    (skin_optic_id / skin_lobby_default_optic - e.g. 21402200, 2330202
    straight from the [SHOTS] dumps). Harvest exactly those, named after
    the skin that carries them.
    """
    found = {}
    try:
        for _sid, _info in (WEP_SKIN_INFO or {}).items():
            _nm = _display_text(_info.get('name') or str(_sid), '')
            for _k in ('skin_optic_id', 'optic_id'):
                _oid = _safe_int(_info.get(_k), 0)
                if _oid and _oid not in found:
                    found[_oid] = ('%s scope' % _nm) if _nm else ''
            try:
                _proto = SKIN_LOBBY_PROTO.get(_sid)
                _oid = _safe_int(_proto_get(_proto, 'skin_optic_id', None), 0)
                if _oid and _oid not in found:
                    found[_oid] = ('%s scope' % _nm) if _nm else ''
            except Exception:
                pass
    except Exception:
        pass
    out = []
    for _oid in sorted(found):
        _nm = found[_oid] or ('Optic %d' % _oid)
        if _contains_cjk(_nm):
            _tr = _lang_translate(_nm)
            if _tr and not _contains_cjk(_tr):
                _nm = _tr
        out.append((_oid, _nm))
    OPTIC_LIST[:] = out
    _optic_catalog_dirty[0] = len(out) > 0
    _plog('[OPTIC] catalog harvested=%d sample=%r'
          % (len(out), out[:8]))
    return len(out)

def _optic_id_by_index(idx):
    """1-based menu index -> optic id (0 / out of range -> None)."""
    idx = _safe_int(idx, 0)
    if 0 < idx <= len(OPTIC_LIST):
        return OPTIC_LIST[idx - 1][0]
    return None
SKIN_TO_EQUIP = {}
SKIN_TO_ITEM = {}
ITEM_TO_SKIN = {}
SKIN_LOBBY_PROTO = {}
WEP_GUN_IDS = {}
WEP_MELEE_IDS = {}
_late_lobby_name_scan = [None]

try:
    import gclient.data.effect_data as efd
except:
    efd = None

def _resolve_effect(effect_id):
    if not efd or not effect_id:
        return None
    try:
        info = _data_get(getattr(efd, 'data', None), effect_id)
        if not info:
            return None
        return _proto_get(info, 'path') or _proto_get(info, 'effect_string')
    except:
        return None

def _skin_effect_id(skin_info):
    fx = _proto_get(skin_info, 'optic_b_fx')
    if fx:
        return fx
    return None

PAINT_EN = {
    "一触即碎": "One-Touch Shatter",
    "七彩律动": "Rainbow Rhythm",
    "三色堇": "Pansy",
    "三角星尘": "Triangle Stardust",
    "丛林夜色": "Jungle Night",
    "乱序": "Disorder",
    "云洇": "Cloud Bleed",
    "云海泡影": "Cloudsea Mirage",
    "云海长空": "Cloudsea Horizon",
    "云涡": "Cloud Vortex",
    "云绚霞染": "Blushing Clouds",
    "云蔚": "Cloud Glow",
    "仙女座": "Andromeda",
    "仲夏夜之梦": "Midsummer Night's Dream",
    "仲夏梦影": "Midsummer Dream",
    "余晖": "Afterglow",
    "余白": "Negative Space",
    "信号撕裂": "Signal Tear",
    "像素天空": "Pixel Sky",
    "像素斑点": "Pixel Dots",
    "元素逸散": "Element Dissipation",
    "光影幻境": "Light & Shadow Mirage",
    "光澜": "Light Ripples",
    "冰壁": "Ice Wall",
    "冰川": "Glacier",
    "冰晶": "Ice Crystal",
    "冰析": "Crystallization",
    "冰蓝晶脉": "Ice-Blue Veins",
    "冰蓝蜜桃": "Icy Blue Peach",
    "冰镇特调": "On the Rocks",
    "冰镜流银": "Ice Mirror Silver",
    "凤翎华彩": "Phoenix Plume",
    "刀光剑影": "Blade Gleam",
    "初春": "Early Spring",
    "刮白": "Scraped White",
    "剧毒弥漫": "Toxic Haze",
    "勿忘草": "Forget-Me-Not",
    "北极光": "Northern Lights",
    "印象派": "Impressionist",
    "危险地带": "Danger Zone",
    "厚彩颂歌": "Ode to Color",
    "叠阈": "Layered Threshold",
    "叶纹": "Leaf Grain",
    "啸焰吞宙": "Roaring Flames",
    "土黄": "Earth Yellow",
    "圣辉琉璃": "Holy Radiance Glass",
    "坚壁": "Bastion",
    "墨影溅金": "Ink Splash Gold",
    "墨染": "Ink-Dyed",
    "墨染朱砂": "Ink & Cinnabar",
    "墨染金辉": "Ink & Gold",
    "墨玫": "Ink Rose",
    "墨纹": "Ink Grain",
    "复古紫": "Retro Purple",
    "复古花布": "Retro Floral",
    "夏日印象": "Summer Impression",
    "夕照": "Sunset Glow",
    "多彩飞溅": "Color Splash",
    "夜凌": "Night's Edge",
    "夜幕": "Nightfall",
    "夜漩星语": "Starry Night Vortex",
    "夜空星尘": "Night-Sky Stardust",
    "夜蓝": "Night Blue",
    "夜魅": "Night Charm",
    "大洋猎手": "Ocean Hunter",
    "大漠丛云": "Desert Clouds",
    "大理石": "Marble",
    "大马士革": "Damascus",
    "天地涟漪": "World Ripples",
    "天幕奇韵": "Sky Canopy",
    "天蓝": "Sky Blue",
    "天际线": "Skyline",
    "天青": "Azure",
    "天靛": "Indigo Sky",
    "天鹅绒": "Velvet",
    "太阳风暴": "Solar Storm",
    "奶牛": "Cow Print",
    "孤岛": "Lone Island",
    "宇宙": "Cosmos",
    "寂纹": "Silent Grain",
    "寒霜": "Frostbite",
    "寰宇": "Universe",
    "尘埃": "Dust",
    "山染": "Mountain Dye",
    "山水": "Landscape",
    "岩痕": "Rock Traces",
    "帝王黑金": "Imperial Black-Gold",
    "幻变猎手": "Phantom Hunter",
    "幻夜霓虹": "Neon Phantom Night",
    "幻彩云裳": "Iridescent Clouds",
    "幻彩流苏": "Iridescent Tassels",
    "幻彩涟漪": "Iridescent Ripples",
    "幻彩炫舞": "Iridescent Dance",
    "幻影叠浪": "Phantom Surge",
    "幻梦": "Dreamland",
    "幻波": "Dream Waves",
    "幻海": "Sea of Illusion",
    "幻渏": "Dreamy Ripples",
    "幻色": "Phantom Hues",
    "幻谱": "Phantom Spectrum",
    "幻金紫影": "Gold-Purple Phantom",
    "幽叶": "Shadow Leaf",
    "幽域": "Shadow Realm",
    "幽影": "Dark Shadow",
    "幽河星砂": "Shadow River Stardust",
    "幽海冰花": "Abyssal Ice Bloom",
    "幽渊": "Abyss",
    "幽紫": "Deep Violet",
    "幽蓝冰川": "Dark-Blue Glacier",
    "库斯特鸡尾酒": "Kuster Cocktail",
    "异星幽谷": "Alien Valley",
    "彩云": "Spectrum Clouds",
    "彩云间": "Among the Clouds",
    "彩墙": "Painted Wall",
    "彩影梦澜": "Color Dream Ripples",
    "彩瓷": "Porcelain",
    "彩窗": "Stained Glass",
    "彩立方": "Color Cubes",
    "彩笔": "Crayon",
    "彩绸飞扬": "Flying Ribbons",
    "彩辉琉璃": "Radiant Glass",
    "彩霞": "Rosy Dawn",
    "彩霞映辉": "Dawn Radiance",
    "影格": "Shadow Grid",
    "影碎岚光": "Shattered Mountain Light",
    "微风": "Breeze",
    "心怡": "Delight",
    "怒海狂涛": "Raging Seas",
    "怒火中烧": "Burning Rage",
    "恐怖之夜": "Night of Terror",
    "情欲猎手": "Desire Hunter",
    "战": "War",
    "战火": "Warfire",
    "扭曲": "Distortion",
    "折纸幻境": "Origami Wonderland",
    "折纸脉冲": "Origami Pulse",
    "折蓝": "Folded Blue",
    "拼图": "Jigsaw",
    "挤压": "Squeeze",
    "数据堡垒": "Data Fortress",
    "数码灰": "Digital Grey",
    "数码蓝": "Digital Blue",
    "斑斓": "Vivid",
    "斑斓幻境": "Vivid Wonderland",
    "斑虎": "Tiger Stripes",
    "斜虹掠影": "Slanting Rainbow",
    "断锋": "Broken Edge",
    "日冕": "Corona",
    "日出龙舌兰": "Tequila Sunrise",
    "旧香": "Old Perfume",
    "旭日": "Rising Sun",
    "旭日初升": "Daybreak",
    "明暗交织": "Chiaroscuro",
    "星幻": "Starlight Fantasy",
    "星映辰河": "Starlit River",
    "星沙": "Stardust Sand",
    "星河": "Galaxy",
    "星河琉璃": "Glass Galaxy",
    "星脉织空": "Star Veins",
    "星陨涟漪": "Meteor Ripples",
    "春意": "Spring",
    "春绘": "Spring Painting",
    "晚霞晕染": "Dusk Gradient",
    "晨光霞影": "Morning Glow",
    "晨曦": "First Light",
    "晴枝繁雪": "Snowy Branches",
    "晴空": "Clear Sky",
    "晴空流玉": "Clear-Sky Jade",
    "晴霞": "Sunny Dawn",
    "晶体": "Crystal",
    "晶划": "Crystal Streaks",
    "暖冷交织": "Warm & Cold",
    "暖流": "Warm Current",
    "暖锈": "Warm Rust",
    "暗流": "Undercurrent",
    "暗红涌动": "Dark Red Surge",
    "暮海": "Evening Sea",
    "暮色呢喃": "Dusk Whisper",
    "暮霁": "Clear Dusk",
    "月痕星涌": "Moonmark Surge",
    "月色": "Moonlight",
    "木纹": "Wood Grain",
    "朱砂玉脉": "Cinnabar Jade Veins",
    "朱砂金箔": "Cinnabar Gold Foil",
    "朱红": "Vermilion",
    "朱红烈焰": "Vermilion Blaze",
    "朱线": "Red Thread",
    "杏粉": "Apricot Pink",
    "杏雨青岚": "Apricot Rain",
    "松烟": "Pine Smoke",
    "松绿": "Pine Green",
    "板岩": "Slate",
    "极光": "Aurora",
    "极光垂幕": "Aurora Curtain",
    "极地": "Polar",
    "极地猎手": "Polar Hunter",
    "极夜繁星": "Polar Night Stars",
    "极速霓虹": "Speed Neon",
    "林地": "Woodland",
    "林深": "Deep Forest",
    "染迹": "Dye Traces",
    "柠檬": "Lemon",
    "格蓝": "Checkered Blue",
    "桃花": "Peach Blossom",
    "桔梗": "Bellflower",
    "梦境涂鸦": "Dream Graffiti",
    "梦幻彩虹": "Dream Rainbow",
    "梦幻星河": "Dreamy Galaxy",
    "梦樱": "Dream Sakura",
    "梦池": "Dream Pool",
    "梦涂": "Dream Paint",
    "梦漾彩韵": "Dreamy Hues",
    "森影叠棱": "Forest Shadows",
    "棱镜": "Prism",
    "棱镜迷踪": "Prism Maze",
    "楔乱": "Wedge Chaos",
    "模糊信号": "Blurred Signal",
    "橄榄绿": "Olive Green",
    "橘红": "Tangerine",
    "橙光": "Orange Glow",
    "橙瓣": "Orange Zest",
    "橙酒": "Orange Liqueur",
    "毛刺菱阵": "Burr Array",
    "水彩": "Watercolor",
    "水蓝": "Aqua Blue",
    "水蜜桃": "Honey Peach",
    "沁岚": "Refreshing Mist",
    "沙棕色": "Sand Brown",
    "沙砾": "Gravel",
    "沙色": "Sand",
    "沧浪冰焰": "Cold-Wave Fire",
    "沧溟云涛": "Vast Sea Clouds",
    "油彩飞旋": "Swirling Oil Paint",
    "波光粼粼": "Shimmering Waves",
    "波光银影": "Silver Waves",
    "波尔多红": "Bordeaux Red",
    "流云幻境": "Flowing Clouds",
    "流云星河": "Cloudy Galaxy",
    "流光扇韵": "Flowing Fan",
    "流光溢彩": "Radiant Flow",
    "流光溢火": "Flowing Fire",
    "流宴": "Flowing Feast",
    "流火夏日": "Blazing Summer",
    "流胶碧浪": "Jade Surge",
    "流萤蝶语": "Firefly Whispers",
    "流蓝紫光": "Blue-Violet Flow",
    "流行时尚": "Pop Fashion",
    "流金岁月": "Golden Years",
    "流驳": "Mottled Flow",
    "浅梦轻纱": "Sheer Dream",
    "浅海骄阳": "Shallow Sea Sun",
    "测试动态迷彩": "Test Camo (Dynamic)",
    "浓彩涂抹": "Thick Paint",
    "浩瀚": "Vast",
    "浩瀚霓虹": "Vast Neon",
    "浮光掠彩": "Floating Hues",
    "浮纹深蓝": "Deep-Blue Drift",
    "浮阳": "Drifting Sun",
    "海军蓝": "Navy Blue",
    "海底世界": "Underwater World",
    "海渚": "Sea Islets",
    "海草": "Seaweed",
    "海蓝微澜": "Sea-Blue Ripples",
    "海藻": "Kelp",
    "海韵": "Sea Rhyme",
    "涂鸦季": "Graffiti Season",
    "涡影": "Vortex Shadow",
    "淘金时代": "Gold Rush",
    "深海": "Deep Sea",
    "深海凝流": "Deep-Sea Current",
    "深空旅程": "Deep-Space Journey",
    "深蓝": "Deep Blue",
    "混沌交错": "Chaos Interlock",
    "湖底": "Lakebed",
    "湛蓝矩阵": "Azurite Matrix",
    "溅血": "Blood Spatter",
    "溪流": "Creek",
    "漩涡": "Whirlpool",
    "漾彩": "Rippling Hues",
    "潜光": "Submerged Light",
    "潮声幻影": "Tide Phantom",
    "潮汐漫沙": "Tidal Sands",
    "澄夏": "Clear Summer",
    "澄泓": "Clear Waters",
    "灰": "Grey",
    "灰影金辉": "Grey Shadow Gold",
    "灰烬": "Ashes",
    "灰绿幽谷": "Grey-Green Valley",
    "灰色": "Grey Shade",
    "灰韵": "Grey Charm",
    "灵纹": "Spirit Grain",
    "炙热": "Scorching",
    "炫夏": "Dazzling Summer",
    "炫彩幻境": "Dazzling Mirage",
    "炫彩星涡": "Dazzling Star Vortex",
    "炫彩飞舞": "Dazzling Flutter",
    "炫阳": "Blazing Sun",
    "炭黑": "Charcoal Black",
    "点阵": "Dot Matrix",
    "炽热岩魂": "Molten Rock Soul",
    "炽焰金辉": "Blazing Gold",
    "烁彩焕影": "Gleaming Hues",
    "烈火燎原": "Wildfire",
    "烈霞": "Blazing Dawn",
    "烟辞": "Smoke Verse",
    "烬漩": "Ember Vortex",
    "热带风暴": "Tropical Storm",
    "烽火狼烟": "Beacon Smoke",
    "焦糖": "Caramel",
    "焰旋": "Flame Spiral",
    "煌石": "Radiant Stone",
    "熊熊烈火": "Raging Flames",
    "熔核溯光": "Molten Core Light",
    "熔炉": "Furnace",
    "熔珀": "Molten Amber",
    "熔金光轨": "Molten Gold Trails",
    "熔金赤瓷": "Molten Gold Ceramic",
    "牛仔布": "Denim",
    "牡丹": "Peony",
    "狂想": "Rhapsody",
    "猩红": "Crimson",
    "玄纹": "Dark Grain",
    "玫瑰星云": "Rose Nebula",
    "玫瑰金": "Rose Gold",
    "环映": "Ringed Reflections",
    "珠光宝气": "Pearlescent",
    "琉璃幻星": "Glass Fantasy Stars",
    "琉璃星海": "Glass Star Sea",
    "琉璃梦境": "Glass Dreamscape",
    "琉茵": "Glazed Jade",
    "琥珀": "Amber",
    "琥珀金鳞": "Amber Gold Scales",
    "瑰丽夏日": "Magnificent Summer",
    "瑰丽流光": "Magnificent Flow",
    "璞玉蓝韵": "Uncut Jade Blue",
    "璧金": "Jade Gold",
    "甘露": "Sweet Dew",
    "电子恶魔专属": "E-Demon Exclusive",
    "电磁场": "Electromagnetic Field",
    "电群青": "Electric Ultramarine",
    "电路图": "Circuit Diagram",
    "电路板": "Circuit Board",
    "疾电涂鸦": "Lightning Graffiti",
    "白昼": "Daylight",
    "白色": "White",
    "百叶窗": "Venetian Blinds",
    "皇家焰纹": "Royal Flame",
    "皇家蓝": "Royal Blue",
    "盈绿": "Lush Green",
    "睡莲": "Water Lily",
    "瞬流虹轨": "Instant Rainbow Trail",
    "矩阵网络": "Matrix Network",
    "石板灰": "Slate Grey",
    "石纹": "Stone Grain",
    "石纹矩阵": "Stone Matrix",
    "破土": "Breaking Ground",
    "破碎之潮": "Shattered Tide",
    "硫磺地带": "Sulfur Zone",
    "碎层": "Fractured Layers",
    "碎斑": "Broken Spots",
    "碎织": "Woven Scraps",
    "碎金": "Gold Fragments",
    "碎雨斜痕": "Slanting Rain",
    "碧波": "Azure Waves",
    "碧波荡漾": "Rippling Azure",
    "碧海云翔": "Azure Sea Clouds",
    "碧海蓝天": "Azure Seas & Skies",
    "碧琉": "Azure Glass",
    "碧落星砂": "Azure Stardust",
    "碧蓝海域": "Azure Waters",
    "碧蓝涟漪": "Azure Ripples",
    "碾迹": "Roller Traces",
    "秋色": "Autumn Hues",
    "积木": "Building Blocks",
    "空间裂隙": "Spatial Rift",
    "竹影": "Bamboo Shadows",
    "竹绿": "Bamboo Green",
    "笔触流影": "Brushstroke Flow",
    "粉彩": "Pastel",
    "粉砖": "Pink Brick",
    "粉红诱惑": "Pink Temptation",
    "粉色": "Pink",
    "粉蓝": "Powder Blue",
    "粉蔓": "Pink Vines",
    "粉裂晶尘": "Pink Crystal Dust",
    "粉霓": "Pink Neon",
    "粉露": "Pink Dew",
    "粉黛": "Rouge",
    "糖幻星漩": "Sugar Star Swirl",
    "糖果印象": "Candy Impression",
    "紫": "Purple",
    "紫丁香": "Lilac",
    "紫堇": "Deep Violet",
    "紫宝石": "Amethyst",
    "紫斑": "Purple Spots",
    "紫晶夺目": "Dazzling Amethyst",
    "紫暮": "Purple Dusk",
    "紫澜": "Purple Billows",
    "紫绀": "Violet-Blue",
    "紫绒": "Purple Velvet",
    "紫罗兰": "Violet",
    "紫罗兰雾": "Violet Mist",
    "紫色": "Purple Tone",
    "紫色幻梦": "Purple Dream",
    "紫蔓": "Purple Vines",
    "紫金": "Purple-Gold",
    "紫霞仙境": "Purple Fairyland",
    "紫韵流光": "Purple Flow",
    "紫韵流彩": "Purple Hues",
    "紫韵金辉": "Purple Gold Radiance",
    "红宝石": "Ruby",
    "红矮星": "Red Dwarf",
    "红绸魅影": "Red Silk Phantom",
    "红蓝韵律": "Red-Blue Rhythm",
    "红霭": "Red Haze",
    "纯金": "Pure Gold",
    "纯银": "Pure Silver",
    "纸屑": "Confetti",
    "织彩": "Woven Colors",
    "织火燎原": "Woven Fire",
    "织纹": "Woven Texture",
    "绘梦": "Painted Dreams",
    "绚丽糖圈": "Splendid Candy Rings",
    "绚影": "Splendid Shadows",
    "绚烂华章": "Splendid Chapter",
    "绚蓝金羽": "Blue-Gold Plumes",
    "绣花": "Embroidery",
    "绮梦云海": "Beautiful Cloudsea",
    "绮波流光": "Lovely Waves",
    "绮流": "Lovely Flow",
    "绮花": "Lovely Blossoms",
    "绯云": "Crimson Clouds",
    "绯夜": "Crimson Night",
    "绯斑": "Crimson Spots",
    "绯柔": "Crimson Softness",
    "绯红闪烁": "Crimson Glimmer",
    "绯羽霜痕": "Crimson Frost Plumes",
    "绯色雕卷": "Crimson Scrolls",
    "绯金华章": "Crimson-Gold Chapter",
    "绸海叠云": "Silk Sea Clouds",
    "绸缎浮金": "Floating Silk Gold",
    "绿宝石": "Emerald",
    "绿影游丝": "Green Silk Threads",
    "绿影琉璃": "Green Glass Shadows",
    "绿松石": "Turquoise",
    "绿洲": "Oasis",
    "绿码流光": "Green Code Flow",
    "绿野": "Green Fields",
    "绿野仙踪": "Emerald Wonderland",
    "编织": "Knitted",
    "缭绕": "Lingering Smoke",
    "网格": "Mesh",
    "罗氏鸡尾酒": "Luo's Cocktail",
    "群青": "Ultramarine",
    "羽化": "Feathering",
    "翠瑛": "Jadeite",
    "翠纹锦绣": "Jade Brocade",
    "翠雪": "Jade Snow",
    "翠馨": "Jade Fragrance",
    "翡翠沙歌": "Jade Sandsong",
    "翡翠金砂": "Jade Gold Sand",
    "肆意": "Unrestrained",
    "胭棠": "Rouge Crabapple",
    "胭脂": "Carmine",
    "致命幻觉": "Deadly Illusion",
    "致幻迷蕈": "Psychedelic Mushrooms",
    "花蔓": "Flower Vines",
    "花锦": "Floral Brocade",
    "苍松翠绿": "Pine Verdure",
    "苍蓝蔓影": "Verdant Blue Vines",
    "苏打": "Soda",
    "苔棱": "Moss Ridges",
    "苹果花": "Apple Blossom",
    "荧光冲击": "Fluorescent Impact",
    "荧光绿": "Fluorescent Green",
    "荧潮断层": "Fluorescent Fault",
    "荧绿点阵": "Neon Green Dots",
    "荧绿矩阵": "Neon Green Matrix",
    "萤石": "Fluorite",
    "落日": "Setting Sun",
    "葡萄": "Grape",
    "葡霜": "Grape Frost",
    "蓝": "Blue",
    "蓝叶": "Blue Leaves",
    "蓝宝石": "Sapphire",
    "蓝弦流光": "Blue String Flow",
    "蓝彩华章": "Blue Chapter",
    "蓝影浮丝": "Blue Floating Silk",
    "蓝木": "Blue Wood",
    "蓝柠": "Blue Lemon",
    "蓝洋红": "Blue-Magenta",
    "蓝海星云": "Blue Sea Nebula",
    "蓝海星辰": "Blue Sea Stars",
    "蓝海逐浪": "Chasing Blue Waves",
    "蓝漾星烁": "Blue Ripple Stars",
    "蓝翠": "Blue Jade",
    "蓝色": "Blue Tone",
    "蓝街": "Blue Street",
    "蓝闪": "Blue Flash",
    "蓝霜炽影": "Blue Frost Blaze",
    "蓝黄交响": "Blue-Yellow Symphony",
    "蔓越莓": "Cranberry",
    "蔚蓝沙海": "Azure Sandsea",
    "蔚蓝波光": "Azure Glimmer",
    "蔚霞": "Rosy Azure",
    "薄荷": "Mint",
    "薰衣草": "Lavender",
    "虚海悬星": "Void Sea Hanging Stars",
    "虹彩流光": "Iridescent Flow",
    "虹翎翩飞": "Fluttering Plumes",
    "虹隙": "Rainbow Gap",
    "蚀虹": "Eroded Rainbow",
    "蛇纹": "Serpentine",
    "蛛网": "Cobweb",
    "蜂巢": "Honeycomb",
    "蜜桃绸光": "Peach Silk",
    "蝶斓": "Butterfly Splendor",
    "蝶羽": "Butterfly Wings",
    "血影": "Blood Shadow",
    "血晕": "Blood Halo",
    "血脉琼华": "Blood Jade",
    "血色晶影": "Crimson Crystal Shadows",
    "血色涌动": "Blood Surge",
    "街头艺术": "Street Art",
    "装饰主义": "Art Deco",
    "解构": "Deconstruction",
    "警示橙": "Warning Orange",
    "调查意志": "Investigative Will",
    "调酒师": "Bartender",
    "象牙金曜": "Ivory Gold Sun",
    "赤叶流纹": "Red Leaf Streams",
    "赤晶若梦": "Red Crystal Dream",
    "赤曜": "Crimson Sun",
    "赤橙": "Red-Orange",
    "赤潮云涌": "Red Tide Clouds",
    "赤焰晶格": "Crimson Flame Lattice",
    "赤红": "Scarlet",
    "赤辉": "Scarlet Radiance",
    "赤金龙鳞": "Gold Dragon Scales",
    "赤锈": "Red Rust",
    "赤黑龙鳞": "Black Dragon Scales",
    "超越空间": "Beyond Space",
    "跃迁": "Quantum Leap",
    "运动": "Sport",
    "进化矩阵": "Evolution Matrix",
    "迷城": "Lost City",
    "迷宫": "Labyrinth",
    "迷幻": "Psychedelic",
    "迷雾": "Mist",
    "酸柠": "Sour Lemon",
    "酸橙": "Lime",
    "金日蓝天": "Golden Sun Blue Sky",
    "金晖墨影": "Golden Ink Shadows",
    "金枝玉影": "Golden Branches",
    "金波交辉": "Golden Waves",
    "金涟": "Golden Ripples",
    "金色荒原": "Golden Wasteland",
    "金蓝奇缘": "Gold-Blue Romance",
    "金蓝穹墨": "Gold-Blue Dome",
    "金虎": "Golden Tiger",
    "金钻": "Golden Diamond",
    "金霞紫影": "Golden Dawn Purple",
    "鎏金涡夜": "Gilded Night Vortex",
    "钢铁意志": "Iron Will",
    "钴锋碎晶": "Cobalt Shards",
    "铅笔画": "Pencil Sketch",
    "铜青": "Copper Verdigris",
    "银河绽裂": "Galaxy Split",
    "银波幻影": "Silver Wave Phantom",
    "银线星轨": "Silver Star Trails",
    "银钻": "Silver Diamond",
    "错综": "Intricate",
    "锯影": "Saw Shadows",
    "镍生恶物": "Nickel Fiend",
    "镭射": "Laser",
    "闪金": "Glitter Gold",
    "阳光海岸": "Sunny Coast",
    "阳澜": "Sun Waves",
    "阳蓝": "Sun Blue",
    "阵印": "Formation Seal",
    "雀羽": "Sparrow Plumes",
    "雅革": "Elegant Leather",
    "雨帘": "Rain Curtain",
    "雨露": "Rain & Dew",
    "雪崩": "Avalanche",
    "雷击风暴": "Thunderstorm",
    "雾漪": "Mist Ripples",
    "雾绡叠翠": "Misty Jade Layers",
    "雾色": "Misty Hue",
    "雾蓝": "Misty Blue",
    "霁色": "Clear-Sky Hue",
    "霓菌": "Neon Fungi",
    "霓虹地平线": "Neon Horizon",
    "霓虹梦境": "Neon Dreamscape",
    "霓虹沙暴": "Neon Sandstorm",
    "霓虹黄": "Neon Yellow",
    "霓裳幻彩": "Rainbow Robes",
    "霓锋": "Neon Edge",
    "霜钢蓝焰": "Frost-Steel Blue Flame",
    "霞光": "Dawn Glow",
    "霞光辉映": "Radiant Dawn",
    "霞光霓影": "Dawn Neon",
    "霞浪流金": "Golden Dawn Waves",
    "霞穹": "Dawn Dome",
    "青冥之浪": "Azure Abyss Waves",
    "青墨刃": "Ink-Blue Blade",
    "青墨记忆": "Ink-Blue Memories",
    "青岚雾影": "Verdant Mist",
    "青峰暮霭": "Green Peak Dusk",
    "青幔遮阳": "Verdant Canopy",
    "青影": "Verdant Shadow",
    "青玉": "Celadon",
    "青琉": "Celadon Glass",
    "青碧棱界": "Verdant Prism",
    "青翠波澜": "Verdant Billows",
    "青花碎瓷": "Blue-White Shards",
    "青苔": "Moss",
    "青苹果": "Green Apple",
    "青蓝": "Cyan",
    "青金黑曜": "Cyan-Gold Obsidian",
    "青黄蓝影": "Cyan-Yellow-Blue",
    "静谧深湖": "Tranquil Deep Lake",
    "靛影": "Indigo Shadow",
    "靛瓷": "Indigo Porcelain",
    "靛蓝": "Indigo",
    "音律狂潮": "Rhythm Storm",
    "风化灰蓝": "Weathered Grey-Blue",
    "风沙漫舞": "Dancing Sands",
    "风纹": "Wind Grain",
    "香槟微醺": "Tipsy Champagne",
    "马天尼": "Martini",
    "魔爪": "Monster",
    "鳞甲": "Scale Armor",
    "鸢尾": "Iris",
    "鹅卵石": "Cobblestone",
    "麹尘": "Pale Willow",
    "黄昏": "Dusk",
    "黄铜机甲": "Brass Mech",
    "黑曜鎏金裂": "Obsidian Gold Cracks",
    "黑曜银隙": "Obsidian Silver Gaps",
    "黑纹": "Black Grain",
    "黑金花": "Black Gold Flower",
    "黑钢": "Black Steel",
    "龙羽洒金": "Dragon Plume Gold",
}

def _v816_translate_paint(name):
    """v8.16: the 0100-family skins are '<Gun> - <CJK paint>' -
    644 distinct paints shared across every gun (27,684 rows on
    the v8.15 device, the whole CJK report). Translate through the
    embedded table; exact full-name fallback."""
    try:
        text = _display_text(name, '')
        if not text:
            return name
        if ' - ' in text:
            head, tail = text.split(' - ', 1)
            tr = PAINT_EN.get(tail.strip())
            if tr:
                return '%s - %s' % (head.strip(), tr)
        tr = PAINT_EN.get(text.strip())
        if tr:
            return tr
    except Exception:
        pass
    return name

# v8.17: the menu's STATIC weapon table is the source of truth
# again - the v8.16 map re-guessed 40 categories and got Spear
# (131) dumped into AR. Now the payload sends a category ONLY
# for weapons the static table does not have: G36 (150) and
# Scorpion (148) - plus any genuinely new gun that appears
# later (logged as v816_new_guns, defaults to AR).
_V816_WEAPON_CATS = {
    148: 'SMG',
    150: 'AR',
}
_v816_cat_unknown = {}

def _v816_weapon_cat(equip_id):
    """v8.16: the menu's weapon tabs. The old C++ list was a
    hardcoded 47-entry table - G36 (150) and Scorpion (148) were
    simply not in it (their v8.15 skins were in the catalog but
    unreachable), SKS sat in the wrong tab, and every future gun
    would repeat that. The payload now sends a C|id|cat line per
    weapon; melees come from the equip-table discovery."""
    try:
        if equip_id in (globals().get('WEP_MELEE_IDS') or {}):
            return 'MEL'
        cat = _V816_WEAPON_CATS.get(equip_id)
        if cat:
            return cat
        _v816_cat_unknown.setdefault(equip_id, True)
        return 'AR'
    except Exception:
        return 'AR'

try:
    try:
        import re
    except Exception:
        re = None

    def _base_skin_name_and_level(name):
        text = _display_text(name, '')
        if not text:
            return text, 0
        if re is not None:
            m = re.search(r'\s*-?\s*LV(\d+)\s*$', text)
            if not m:
                return text, 0
            return text[:m.start()].strip(), int(m.group(1))
        upper = text.upper()
        idx = upper.rfind('LV')
        if idx > 0 and text[idx - 1] in (' ', '-'):
            suffix = text[idx + 2:].strip()
            if suffix.isdigit():
                return text[:idx].rstrip(' -'), int(suffix)
        return text, 0

    def _v841all_unique_ids(values):
        out = []
        seen = set()
        for value in values:
            if value in seen:
                continue
            seen.add(value)
            out.append(value)
        return out

    def build_auto_wep_dictionary():
        global WEP, WEP_NAMES, WEP_SKIN_INFO, SKIN_TO_EQUIP
        global SKIN_TO_ITEM, ITEM_TO_SKIN, SKIN_LOBBY_PROTO
        global WEP_GUN_IDS, WEP_MELEE_IDS

        # Lazy + retryable imports. On vc163 the payload runs on the 2nd
        # PyRun call, before every split gclient.data module is registered.
        # v2.3 proved hero/lobby data can be present while the gun data
        # import path is not ready yet, so do not import these at top level.
        ed = _import_module('gclient.data.equip_data')
        ed_data = getattr(ed, 'data', None)
        equip_items = _data_items(ed_data)
        if not equip_items:
            raise RuntimeError(
                'equip_data imported but data is empty/not ready (data type=%s)'
                % (type(ed_data).__name__,))

        equip_names = {}
        equip_by_id = {}
        gun_to_equip_map = {}
        for equip_id, equip_info in equip_items:
            equip_by_id[equip_id] = equip_info
            equip_names[equip_id] = _proto_english_name(
                equip_info,
                ('en_name', 'english_name', 'name_en', 'name', 'equip_name', 'gun_name'),
                str(equip_id))
            gun_id = _proto_get(equip_info, 'gun_id')
            if gun_id:
                gun_to_equip_map[gun_id] = equip_id

        gst_sources = []
        gst_attempts = []
        for module_name in (
            'gclient.data.gun_skin_template_data',
            'gclient.data.gun_skin_template_base_data',
        ):
            try:
                candidate = _import_module(module_name)
                candidate_items = _data_items(getattr(candidate, 'data', None))
                gst_attempts.append('%s=%d items' % (module_name, len(candidate_items)))
                if candidate_items:
                    gst_sources.append((module_name, candidate_items))
            except Exception as _gst_err:
                gst_attempts.append('%s error=%r' % (module_name, _gst_err))
        if not gst_sources:
            raise RuntimeError('gun skin template data not ready: ' + '; '.join(gst_attempts))

        # Merge both sources by skin ID. Combined stays primary for the
        # force/effect fields, while names/effect fields can fall back to
        # base. v2.5 used combined only and device logs proved its
        # skin_name values are predominantly Chinese.
        gst_source = '+'.join(name for name, _items in gst_sources)
        gst_items_by_id = {}
        gst_infos_by_id = {}
        gst_name_candidates = {}
        for _source_name, _source_items in gst_sources:
            for _sid, _info in _source_items:
                gst_infos_by_id.setdefault(_sid, []).append(_info)
                if _sid not in gst_items_by_id:
                    gst_items_by_id[_sid] = _info
                _candidate_name = _proto_display_name(
                    _info,
                    ('en_name', 'english_name', 'name_en', 'skin_name', 'name'),
                    '')
                if _candidate_name:
                    _names = gst_name_candidates.setdefault(_sid, [])
                    if _candidate_name not in _names:
                        _names.append(_candidate_name)
        gst_items = list(gst_items_by_id.items())

        melee_case_map = {'Melee': 33, 'DualMelee': 97, 'Heirloom': 141}
        melee_id_map = {2: 84, 3: 86, 4: 89, 5: 107}
        # v8.13: the hardcoded maps only know the four launch melees -
        # every melee added since was silently DROPPED from the catalog
        # ("new melees are missing"). Discover melee slots straight
        # from the game's own equip table: any equip carrying a
        # melee_weapon_id is a melee slot. Launch slots stay mapped
        # exactly as before; new ones are appended.
        _known_melee_slots = set(melee_case_map.values()) \
            | set(melee_id_map.values())
        for _eq_id, _eq_info in equip_by_id.items():
            try:
                if _proto_get(_eq_info, 'gun_id'):
                    continue   # a gun is NEVER a melee (this is the
                                # exact hole that put the spear in the
                                # melee tab)
                _mid2 = _safe_int(
                    _proto_get(_eq_info, 'melee_weapon_id'), 0)
                if not _mid2 or _eq_id in _known_melee_slots:
                    continue
                if _mid2 == 1:
                    _case2 = _display_text(
                        _proto_get(_eq_info, 'equip_case'), '')
                    if _case2 and _case2 not in melee_case_map:
                        melee_case_map[_case2] = _eq_id
                        _known_melee_slots.add(_eq_id)
                elif _mid2 not in melee_id_map:
                    melee_id_map[_mid2] = _eq_id
                    _known_melee_slots.add(_eq_id)
            except Exception:
                pass
        temp_skins = {}
        built_skin_info = {}
        candidate_count = 0
        skin_type_counts = {}
        _v815_admitted = {}
        _v815_admit_names = []
        _v816_rejects = []
        _v817_camo_dropped = 0
        _v817_melee_merged = 0
        _v841g_recovered = 0
        _v841g_new_type_admitted = 0
        _v841g_same_level_kept = 0
        _v841g_append_ids = set()
        _v841g_recovery_samples = []
        # v8.41-gunmax: broaden GUN rows only. Melee admission/filtering and
        # saved iSkin_* selections remain untouched. Stats are aggregate only;
        # the larger camo/variant catalog must not create per-row log spam.
        _v841all_gun_rows = 0
        _v841all_broadened = 0
        _v841all_exact_duplicates = 0
        _v841all_name_levels = {}
        # v8.20: skin_id -> original merged slot (97/107/141) so the
        # menu can list those guns' skins under their own rows while
        # the apply keeps routing through the Dagger equip (33).
        _v820_merge_src = {}
        # v8.18: the AR-picker junk purge counters - base-default
        # bodies (type -1, skin_id == gun id) and non-displayable
        # variant names (placeholder / low-spec / advanced-body).
        _v818_base_dropped = 0
        _v818_junk_dropped = 0
        try:
            _eq1 = next(iter(equip_by_id.values()), None)
            if _eq1 is not None:
                _plog('[CATALOG] v816 equip-row probe keys=%r'
                      % (sorted(str(k) for k, _v
                                in _data_items(_eq1))[:48],))
        except Exception:
            pass

        def _v815_row_has_skin_signal(row):
            # v8.15: a real skin row carries display/effect fields a
            # parts/junk row does not - this keeps the type-0/-1
            # admission honest.
            try:
                for _f in ('skin_name', 'skin_quality', 'kill_mat',
                           'fps_tracer_bullet_id',
                           'tps_tracer_bullet_id',
                           'skin_optic_id', 'kill_tip_icon_replace',
                           'SkinAdsEmptyReloadAnimName',
                           'gun_skin_part_model_list'):
                    if _proto_get(row, _f, None) is not None:
                        return True
            except Exception:
                return False
            return False

        # v8.41-guncatalog: link template rows to REAL lobby gun items
        # BEFORE admission. The old late pass could rename/map only rows that
        # had already survived, so an unresolved/new-type skin was unrecoverable.
        # This is a selective gun-skin/subtype-index scan, never a 65k vault scan.
        def _v841g_collect_ids(value, out=None, seen=None, depth=0):
            if out is None:
                out = []
            if seen is None:
                seen = set()
            if depth > 4 or len(out) >= 16384:
                return out
            if isinstance(value, (list, tuple)):
                for _entry in value:
                    _v841g_collect_ids(_entry, out, seen, depth + 1)
                return out
            _ivalue = _safe_int(value, 0)
            if _ivalue and _ivalue not in seen:
                seen.add(_ivalue)
                out.append(_ivalue)
            return out

        _v841g_lobby_links = {}
        _v841g_lobby_gun_hints = {}
        _v841g_lobby_scanned = [0]

        def _v841g_template_candidates(proto, item_id=0):
            out = []
            def _add(value, depth=0):
                if depth > 3:
                    return
                if isinstance(value, (list, tuple)):
                    for nested in value[:8]:
                        _add(nested, depth + 1)
                    return
                ivalue = _safe_int(value, 0)
                if ivalue in gst_items_by_id and ivalue not in out:
                    out.append(ivalue)
            _add(item_id)
            try:
                for _key, _value in _data_items(proto):
                    if str(_key).lower() in (
                            'skin', 'skin_id', 'gun_skin_id', 'guise_id',
                            'guise_template_id', 'skin_template_id',
                            'template_id', 'skin_template', 'guise'):
                        _add(_value)
            except Exception:
                pass
            return out

        def _v841g_add_lobby_item(item_id, proto):
            try:
                _item_int = _safe_int(item_id, 0)
                if not _item_int or proto is None or not _data_items(proto):
                    return
                _candidates = _v841g_template_candidates(proto, _item_int)
            except Exception:
                return
            _v841g_lobby_scanned[0] += 1
            for _sid in _candidates:
                _new = (_item_int, proto)
                _old = _v841g_lobby_links.get(_sid)
                if _old is None:
                    _v841g_lobby_links[_sid] = _new
                else:
                    # Prefer the link that can independently resolve a gun.
                    _old_gun = (_proto_get(_old[1], 'gun_id', None)
                                or _proto_get(_old[1], 'equip_id', None))
                    _new_gun = (_proto_get(proto, 'gun_id', None)
                                or _proto_get(proto, 'equip_id', None))
                    if not _old_gun and _new_gun:
                        _v841g_lobby_links[_sid] = _new

        _v841g_gunskin_mod = None
        _v841g_lid_mod = None
        try:
            _v841g_gunskin_mod = _import_module(
                'gclient.data.lobby_gun_skin_item_data')
        except Exception:
            pass
        try:
            _v841g_lid_mod = _import_module('gclient.data.lobby_item_data')
        except Exception:
            pass
        _v841g_gunskin_data = getattr(_v841g_gunskin_mod, 'data', None)
        _v841g_lid_data = getattr(_v841g_lid_mod, 'data', None)

        def _v841g_lookup_lobby_item(item_id):
            for _data in (_v841g_gunskin_data, _v841g_lid_data):
                try:
                    _row = _data_get(_data, item_id, None)
                    if _row is not None and _data_items(_row):
                        return _row
                except Exception:
                    continue
            return None

        try:
            for _item_id, _proto in _data_items(_v841g_gunskin_data):
                _v841g_add_lobby_item(_item_id, _proto)
        except Exception:
            pass
        try:
            for _attr in ('GUN_ID_TO_SKIN_ITEM_IDS',
                          'GUN_ID_TO_GUISE_ITEM_IDS'):
                _mapping = getattr(_v841g_gunskin_mod, _attr, None)
                for _gun_id, _item_ids in _data_items(_mapping):
                    for _item_id in _v841g_collect_ids(_item_ids):
                        _proto = _v841g_lookup_lobby_item(_item_id)
                        _v841g_add_lobby_item(_item_id, _proto)
                        _gun_hint = _safe_int(_gun_id, 0)
                        if _gun_hint in gun_to_equip_map:
                            for _sid in _v841g_template_candidates(
                                    _proto, _item_id):
                                if _sid in _v841g_lobby_links:
                                    _v841g_lobby_gun_hints.setdefault(
                                        _sid, _gun_hint)
        except Exception:
            pass
        try:
            _subtype_mod = _import_module(
                'gclient.data.sub_type_to_item_ids_data')
            # Android gun_skin_util evidence names the exported table
            # SUB_TYPE_TO_ITEM_IDS. Older fixtures/builds may expose .data;
            # support both and deduplicate shared IDs across aliases.
            _v841g_seen_subtype_items = set()
            for _attr in ('data', 'SUB_TYPE_TO_ITEM_IDS'):
                _subtype_data = getattr(_subtype_mod, _attr, None)
                for _sub_type in (100, 550, 210):
                    _ids = _data_get(_subtype_data, _sub_type, None)
                    for _item_id in _v841g_collect_ids(_ids):
                        if _item_id in _v841g_seen_subtype_items:
                            continue
                        _v841g_seen_subtype_items.add(_item_id)
                        _v841g_add_lobby_item(
                            _item_id, _v841g_lookup_lobby_item(_item_id))
        except Exception:
            pass

        for skin_id, skin_info in gst_items:
            skin_type = _proto_get(skin_info, 'gun_skin_type')
            type_key = repr(skin_type)
            skin_type_counts[type_key] = skin_type_counts.get(type_key, 0) + 1

            target_equip_id = None
            resolved_gun_id = None
            gun_family_id = None
            replace_id = _proto_get(skin_info, 'replace_equip_id')
            if replace_id:
                orig_equip = equip_by_id.get(replace_id)
                if orig_equip is None:
                    orig_equip = _data_get(ed_data, replace_id, {})
                if _proto_get(orig_equip, 'gun_id'):
                    # v8.13: a skin whose replacement target is a GUN
                    # is a gun skin. The spear (a gun) ended up in the
                    # melee tab through this exact hole.
                    target_equip_id = gun_to_equip_map.get(
                        _proto_get(orig_equip, 'gun_id'))
                    gun_family_id = _proto_get(orig_equip, 'gun_id')
                else:
                    m_id = _proto_get(orig_equip, 'melee_weapon_id')
                    e_case = _display_text(
                        _proto_get(orig_equip, 'equip_case'), '')
                    if m_id == 1:
                        target_equip_id = melee_case_map.get(e_case)
                    else:
                        target_equip_id = melee_id_map.get(m_id)
            else:
                gun_id = _proto_get(skin_info, 'gun_id')
                if gun_id:
                    target_equip_id = gun_to_equip_map.get(gun_id)
                    resolved_gun_id = gun_id
                    gun_family_id = gun_id

            _v841g_link = _v841g_lobby_links.get(skin_id)
            _v841g_recovery_used = False
            _st_v = _safe_int(skin_type, 0)
            _v841g_template_signal = _v815_row_has_skin_signal(skin_info)
            if not target_equip_id and _v841g_link:
                _lobby_proto = _v841g_link[1]
                _lobby_gun = (_safe_int(
                    _proto_get(_lobby_proto, 'gun_id', None), 0)
                    or _safe_int(_v841g_lobby_gun_hints.get(skin_id), 0))
                if _lobby_gun in gun_to_equip_map:
                    resolved_gun_id = _lobby_gun
                    gun_family_id = _lobby_gun
                    target_equip_id = gun_to_equip_map.get(_lobby_gun)
                else:
                    _lobby_equip = _safe_int(
                        _proto_get(_lobby_proto, 'replace_equip_id',
                                   _proto_get(_lobby_proto, 'equip_id', None)), 0)
                    _lobby_equip_row = equip_by_id.get(_lobby_equip)
                    _lobby_gun = _safe_int(
                        _proto_get(_lobby_equip_row, 'gun_id', None), 0)
                    if _lobby_gun in gun_to_equip_map:
                        resolved_gun_id = _lobby_gun
                        gun_family_id = _lobby_gun
                        target_equip_id = gun_to_equip_map.get(_lobby_gun)
                _v841g_recovery_used = bool(target_equip_id)
            _v841g_skin_signal = _v841g_template_signal
            if (_v841g_link and gun_family_id
                    and not _v841g_skin_signal
                    and (_st_v == -1 or _st_v > 9)):
                _v841g_skin_signal = _v815_row_has_skin_signal(
                    _v841g_link[1])
                if _v841g_skin_signal:
                    _v841g_recovery_used = True
            if _v841g_link and (_v841g_recovery_used or _st_v > 9):
                # Only recovered rows get lobby names before the stable sort;
                # existing rows keep their established naming/index path.
                _lobby_name = _proto_english_name(
                    _v841g_link[1],
                    ('en_name', 'english_name', 'name_en', 'name', 'skin_name'),
                    '')
                if _lobby_name:
                    _names = gst_name_candidates.setdefault(skin_id, [])
                    if _lobby_name not in _names:
                        _names.append(_lobby_name)

            # v8.17: the discovered slots 97 (Dual Blades), 107
            # (Scythe) and 141 (Artifact) are NOT separate
            # weapons - their skins are dagger-family model
            # swaps ("the chainblade ... belong to dagger").
            # Listing them under their own equip also BROKE the
            # apply: the loadout melee is 33, so forcing a case
            # for 97/107/141 never reached the game. Fold them
            # into the classic Dagger equip so they both list
            # and apply where the player's melee actually is.
            # v8.20: the apply still folds into 33, but the menu
            # now gives each of the three its own ROW again (the
            # v8.20 report: every real gun must be visible) -
            # remember the original slot so the display lines
            # can list the skins under their own gun too.
            if target_equip_id in (97, 107, 141):
                _v820_merge_src[skin_id] = target_equip_id
                target_equip_id = 33
                _v817_melee_merged += 1

            if not target_equip_id:
                # v8.16: the new melees the user reports missing
                # die HERE if their rows do not resolve - log a
                # bounded sample of the -1/0 rejects so the next
                # device log pins exactly which rows and why.
                _st_probe = _safe_int(skin_type, 0)
                if _st_probe in (0, -1) and len(_v816_rejects) < 24:
                    _v816_rejects.append(
                        '%s/t=%s/gun=%r/rep=%r/sig=%s/unresolved'
                        % (skin_id, skin_type,
                           _proto_get(skin_info, 'gun_id', None),
                           replace_id,
                           _v815_row_has_skin_signal(skin_info)))
                continue
            # v8.13: the old `!= 1` filter dropped every skin whose
            # gun_skin_type was not exactly 1 - new guns ship with new
            # type values and vanished from the catalog. Accept the
            # full 1-9 range; 0/None (non-skin rows) stay excluded.
            # v8.15: the v8.14 device types histogram
            # [(0, 28220), (1, 1475), (-1, 23), (None, 3)] says the
            # NEW guns (G3 + the new SMG) and the new melees ship
            # with type -1 (exactly 23 rows - too few for junk, too
            # many for one item) and 0. A -1 row resolves to an equip
            # like any skin and is admitted when it carries skin
            # fields; a 0 row needs the full strict chain (own gun_id
            # that maps to an equip + id prefix == gun_id + skin
            # fields) so the 28k type-0 junk rows stay out. Real skin
            # ids use 7- AND 8-digit suffixes (a fixed-length rule
            # would drop half the catalog), so prefix + fields is the
            # discriminator.
            _st_v = _safe_int(skin_type, 0)
            _v817_is_camo = False
            _v841g_new_type_row = False
            _v841all_gun_row = bool(gun_family_id)
            _v841all_broadened_row = False
            if _v841all_gun_row and (_st_v < 1 or _st_v > 9):
                # Owner directive: every genuine resolved gun-skin row returns,
                # including camos/default bodies/new families. Signal-less and
                # unresolved rows remain out, so this is not a 28k-junk unlock.
                _admit15 = bool(_v841g_skin_signal)
                if not _admit15:
                    if len(_v816_rejects) < 24:
                        _v816_rejects.append(
                            '%s/t=%s/gun=%r/rep=%r/sig=%s/no-real-skin-signal'
                            % (skin_id, skin_type, resolved_gun_id,
                               replace_id, _v841g_skin_signal))
                    continue
                _v841all_broadened_row = True
                _v841g_new_type_row = (_st_v > 9)
                _v841g_append_ids.add(skin_id)
                _v815_admitted[_st_v] = _v815_admitted.get(_st_v, 0) + 1
                if len(_v815_admit_names) < 24:
                    _v815_admit_names.append(
                        '%s/%s' % (skin_id,
                                   _proto_get(skin_info, 'skin_name', None)))
            else:
                _st_v = _safe_int(skin_type, 0)
                _v817_is_camo = False
                _v841g_new_type_row = False
                if _st_v < 1 or _st_v > 9:
                    _admit15 = False
                    if _st_v > 9:
                        # New SDK skin families can use types above the old 1-9
                        # range. Admit only a resolved GUN with real skin fields.
                        _admit15 = bool(gun_family_id and _v841g_skin_signal)
                        _v841g_new_type_row = _admit15
                    elif _st_v == -1:
                        _admit15 = _v841g_skin_signal
                        # v8.18: the 15 admitted -1 rows whose skin_id IS
                        # the gun id (1/M4A1, 4/Glock, 6/Origin-12, 8/
                        # Vector, 10/AK47, ...) are the gun's own DEFAULT
                        # body, not a skin - they listed in the picker
                        # named after the gun ("unnecessary things on
                        # AR"). A real -1 skin is a long id that differs
                        # from its gun (6011990015 vs 60).
                        if _admit15:
                            _gid18 = _safe_int(
                                _proto_get(skin_info, 'gun_id', None), 0)
                            if (skin_id == _gid18
                                    or (resolved_gun_id
                                        and skin_id == resolved_gun_id)):
                                _admit15 = False
                                _v818_base_dropped += 1
                    elif _st_v == 0 and resolved_gun_id:
                        _sid15 = str(skin_id)
                        _gid15 = str(resolved_gun_id)
                        if (_sid15.startswith(_gid15)
                                and len(_sid15) >= len(_gid15) + 7
                                and _v815_row_has_skin_signal(skin_info)):
                            # v8.17: the type-0 family IS the camo
                            # set - 28,137 rows, ~640 per weapon
                            # ('X - Abyss', 'X - Crimson', ...).
                            # The user wants every camo out of the
                            # picker; the ONE exception is the Pure
                            # Gold camo (CJK '纯金'). Real skins are
                            # type 1-9 and the new guns' skins are
                            # -1 - both untouched.
                            _nm17 = ''
                            _cands17 = gst_name_candidates.get(
                                skin_id, [])
                            if _cands17:
                                _nm17 = str(_cands17[0] or '')
                            if not _nm17:
                                _nm17 = str(_proto_get(
                                    skin_info, 'skin_name', '') or '')
                            _sfx17 = _nm17.split(' - ', 1)[1].strip() \
                                if ' - ' in _nm17 else _nm17.strip()
                            if (_sfx17 == '纯金'
                                    or _sfx17 == 'Pure Gold'):
                                _admit15 = True   # the gold camo stays
                            else:
                                _v817_camo_dropped += 1
                                _v817_is_camo = True
                    if not _admit15:
                        # v8.17: camos are an intentional drop, not a
                        # reject - the reject sample stays for real
                        # failures (unresolved rows, junk rows).
                        if (not _v817_is_camo
                                and len(_v816_rejects) < 24):
                            _v816_rejects.append(
                                '%s/t=%s/gun=%r/rep=%r/sig=%s/filtered'
                                % (skin_id, skin_type,
                                   resolved_gun_id,
                                   replace_id,
                                   _v815_row_has_skin_signal(skin_info)))
                        continue
                    _v815_admitted[_st_v] = _v815_admitted.get(_st_v, 0) + 1
                    if len(_v815_admit_names) < 24:
                        _v815_admit_names.append(
                            '%s/%s' % (skin_id,
                                       _proto_get(skin_info, 'skin_name',
                                                  None)))

            candidate_count += 1
            if target_equip_id not in temp_skins:
                temp_skins[target_equip_id] = {}
            _name_candidates = gst_name_candidates.get(skin_id, [])
            skin_name = ''
            for _candidate_name in _name_candidates:
                if not _contains_cjk(_candidate_name):
                    skin_name = _candidate_name
                    break
            if not skin_name:
                skin_name = _name_candidates[0] if _name_candidates else _proto_english_name(
                    skin_info,
                    ('en_name', 'english_name', 'name_en', 'skin_name', 'name'),
                    'Skin_%s' % (skin_id,))
            if _contains_cjk(skin_name):
                # v8.16: the embedded 644-paint table first - it
                # covers the whole 0100 family the v8.15 device
                # reported (27,684 CJK names).
                skin_name = _v816_translate_paint(skin_name)
            if _contains_cjk(skin_name):
                skin_name = _english_display_text(skin_name, skin_name)
            if _contains_cjk(skin_name):
                # v4.2: revert the v4.1 "Skin <id>" fallback. The user wants
                # real names with their level, not bare ids. Try the game's
                # own offline table one last time, then keep the original
                # name rather than degrading it to a number.
                _tr = _lang_translate(skin_name)
                if _tr and not _contains_cjk(_tr):
                    skin_name = _tr
            # v8.18: non-displayable variant rows - placeholder bodies
            # ('Yamato(Placeholder)'), low-spec / low-grade meshes
            # ('Low-Spec Appearance', 'Low Grade Inspect') and the
            # advanced-body upgrade meshes ('Heavenly Ink Armor LV5
            # Advanced Body'). Real displayable skins never carry
            # these tokens.
            if _v818_is_junk_skin_name(skin_name):
                if _v841all_gun_row:
                    _v841all_broadened_row = True
                    _v841g_append_ids.add(skin_id)
                else:
                    _v818_junk_dropped += 1
                    continue
            if _v841g_recovery_used or _v841g_new_type_row:
                _v841g_append_ids.add(skin_id)
            if _v841g_recovery_used:
                _v841g_recovered += 1
                if len(_v841g_recovery_samples) < 24:
                    _v841g_recovery_samples.append(
                        '%s/%s' % (skin_id, skin_name))
            if _v841g_new_type_row:
                _v841g_new_type_admitted += 1
            base_name, level = _base_skin_name_and_level(skin_name)
            dedup_key = base_name if base_name else skin_id
            existing = (_v841all_name_levels.get((target_equip_id, dedup_key))
                        if _v841all_gun_row else
                        temp_skins[target_equip_id].get(dedup_key))
            if _v841all_gun_row:
                if existing:
                    # A second name/level variant was historically collapsed.
                    _v841all_broadened_row = True
                    _v841g_append_ids.add(skin_id)
                    if existing[0] == level and existing[1] != skin_id:
                        _v841g_same_level_kept += 1
                exact_key = 'skin-id:%s' % (skin_id,)
                if exact_key in temp_skins[target_equip_id]:
                    _v841all_exact_duplicates += 1
                    continue
                if (target_equip_id, dedup_key) not in _v841all_name_levels:
                    _v841all_name_levels[(target_equip_id, dedup_key)] = (
                        level, skin_id)
                temp_skins[target_equip_id][exact_key] = (level, skin_id)
            else:
                base_name, level = _base_skin_name_and_level(skin_name)
                dedup_key = base_name if base_name else skin_id
                existing = temp_skins[target_equip_id].get(dedup_key)
                if existing and existing[0] > level:
                    continue
                if (existing and existing[0] == level
                        and existing[1] != skin_id):
                    # Same name + same max level can still be DISTINCT skins.
                    # Keep every such ID; only lower upgrade levels are collapsed.
                    _alt_key = '%s|skin:%s' % (dedup_key, skin_id)
                    temp_skins[target_equip_id][_alt_key] = (level, skin_id)
                    _v841g_append_ids.add(skin_id)
                    _v841g_same_level_kept += 1
                else:
                    if existing and existing[0] < level and isinstance(dedup_key, str):
                        _prefix = dedup_key + '|skin:'
                        for _key, (_lv, _sid) in list(
                                temp_skins[target_equip_id].items()):
                            if ((_key == dedup_key or _key.startswith(_prefix))
                                    and _lv < level):
                                del temp_skins[target_equip_id][_key]
                    temp_skins[target_equip_id][dedup_key] = (level, skin_id)

            if _v841all_gun_row:
                _v841all_gun_rows += 1
                if _v841all_broadened_row:
                    _v841all_broadened += 1

            eff_id = _skin_effect_id(skin_info)
            info = {
                'name': skin_name,
                'skin_level': level,
                'skin_quality': _safe_int(_proto_get(
                    skin_info, 'skin_quality',
                    _proto_get(skin_info, 'quality', None)), 0),
                'effect_id': eff_id,
                'effect_path': _resolve_effect(eff_id),
                'optic_b_fx': _proto_get(skin_info, 'optic_b_fx'),
                'optic_b_fx_path': _resolve_effect(_proto_get(skin_info, 'optic_b_fx')),
                'skin_optic_id': _proto_get(skin_info, 'skin_optic_id'),
                'kill_mat': _proto_get(skin_info, 'kill_mat'),
                'team_kill_mat': _proto_get(skin_info, 'Team_kill_mat'),
                'kill_mat_start_time': _proto_get(skin_info, 'kill_mat_start_time'),
                'team_kill_mat_start_time': _proto_get(skin_info, 'Team_kill_mat_start_time'),
                'kill_team_extra_model_id': _proto_get(skin_info, 'kill_team_extra_model_id'),
                'kill_team_extra_hexie_model_id': _proto_get(skin_info, 'kill_team_extra_hexie_model_id'),
                'kill_tip_icon_replace': _proto_get(skin_info, 'kill_tip_icon_replace'),
                'extra_model_kill_team_anim_name': _proto_get(skin_info, 'ExtraModelKillTeamAnimName'),
                'team_die_action_pose': _proto_get(skin_info, 'TeamDieActionPose'),
                'team_die_action_pose_time': _proto_get(skin_info, 'TeamDieActionPoseTime'),
                'special_die_action_pose': _proto_get(skin_info, 'SpecialDieActionPose'),
                'fps_tracer_bullet_id': _proto_get(skin_info, 'fps_tracer_bullet_id'),
                'fps_adstracer_bullet_id': _proto_get(skin_info, 'fps_adstracer_bullet_id'),
                'tps_tracer_bullet_id': _proto_get(skin_info, 'tps_tracer_bullet_id'),
                'fps_simple_tracer_bullet_id': _proto_get(skin_info, 'fps_simple_tracer_bullet_id'),
                'extra_ballistic_tracer_bullet_id': _proto_get(skin_info, 'extra_ballistic_tracer_bullet_id'),
            }
            # Fill missing known effect/optic fields from the secondary
            # template source, and retain every effect-like scalar field
            # for WeaponFX. Field names differ between skin families, so
            # guessing only the old fixed subset lost hit/tracer data.
            for _field in (
                'skin_optic_id', 'kill_mat', 'team_kill_mat',
                'kill_mat_start_time', 'team_kill_mat_start_time',
                'kill_team_extra_model_id', 'kill_team_extra_hexie_model_id',
                'kill_tip_icon_replace', 'fps_tracer_bullet_id',
                'fps_adstracer_bullet_id', 'tps_tracer_bullet_id',
                'fps_simple_tracer_bullet_id', 'extra_ballistic_tracer_bullet_id',
            ):
                if info.get(_field) is None:
                    for _src_info in gst_infos_by_id.get(skin_id, []):
                        _value = _proto_get(_src_info, _field, None)
                        if _value is not None:
                            info[_field] = _value
                            break
            if info.get('effect_id') is None:
                for _src_info in gst_infos_by_id.get(skin_id, []):
                    _value = _skin_effect_id(_src_info)
                    if _value is not None:
                        info['effect_id'] = _value
                        info['effect_path'] = _resolve_effect(_value)
                        break
            _raw_effect_fields = {}
            for _src_info in gst_infos_by_id.get(skin_id, []):
                for _key, _value in _data_items(_src_info):
                    if _value is None:
                        continue
                    _key_text = str(_key)
                    _lower = _key_text.lower()
                    if not any(token in _lower for token in (
                        'fx', 'effect', 'tracer', 'trace', 'hit', 'kill',
                        'optic', 'scope', 'reticle', 'sfx', 'bullet',
                    )):
                        continue
                    if isinstance(_value, (str, int, float, bool)):
                        _raw_effect_fields.setdefault(_key_text, _value)
                    elif isinstance(_value, (list, tuple)) and len(_value) <= 8:
                        _raw_effect_fields.setdefault(_key_text, _value)
            info['raw_effect_fields'] = _raw_effect_fields
            info['lobby_item_id'] = None
            if _v841g_link:
                _linked_item_id, _linked_proto = _v841g_link
                if _linked_item_id:
                    info['lobby_item_id'] = _linked_item_id
                    SKIN_TO_ITEM[skin_id] = _linked_item_id
                    ITEM_TO_SKIN[_linked_item_id] = skin_id
                    SKIN_LOBBY_PROTO[skin_id] = _linked_proto
            built_skin_info[skin_id] = info

        if candidate_count <= 0:
            samples = []
            for sample_id, sample_info in gst_items[:3]:
                samples.append((
                    sample_id,
                    _proto_keys(sample_info),
                    _proto_get(sample_info, 'gun_id'),
                    _proto_get(sample_info, 'replace_equip_id'),
                    _proto_get(sample_info, 'gun_skin_type'),
                ))
            raise RuntimeError(
                'gun template data present but no type-1 candidates '
                '(equip=%d templates=%d types=%r samples=%r)'
                % (len(equip_items), len(gst_items), skin_type_counts, samples))

        HARDCORE_SKINS = {33: [21000009,91000001,91000002,91000003,11000018,21000005,11000007,31000010,21000008,31000007,11000002,811990203,141199023]}
        for equip_id, hardcore_list in HARDCORE_SKINS.items():
            if equip_id not in temp_skins:
                temp_skins[equip_id] = {}
            existing_skin_ids = set(
                sid for _lvl, sid in temp_skins[equip_id].values())
            for skin_id in hardcore_list:
                if skin_id in existing_skin_ids:
                    continue
                existing_skin_ids.add(skin_id)
                temp_skins[equip_id]['hardcore_%s' % (skin_id,)] = (99, skin_id)
                if skin_id not in built_skin_info:
                    built_skin_info[skin_id] = {
                        'name': 'Skin_%s' % (skin_id,),
                        'effect_id': None, 'effect_path': None,
                        'optic_b_fx': None, 'optic_b_fx_path': None,
                        'skin_optic_id': None, 'kill_mat': None,
                        'team_kill_mat': None, 'kill_mat_start_time': None,
                        'team_kill_mat_start_time': None,
                        'kill_team_extra_model_id': None,
                        'kill_team_extra_hexie_model_id': None,
                        'kill_tip_icon_replace': None,
                        'extra_model_kill_team_anim_name': None,
                        'team_die_action_pose': None,
                        'team_die_action_pose_time': None,
                        'special_die_action_pose': None,
                        'fps_tracer_bullet_id': None,
                        'fps_adstracer_bullet_id': None,
                        'tps_tracer_bullet_id': None,
                        'fps_simple_tracer_bullet_id': None,
                        'extra_ballistic_tracer_bullet_id': None,
                        'raw_effect_fields': {}, 'lobby_item_id': None,
                    }

        # ---- English display names from lobby item protos (v2.5) ----
        # Gun template skin_name can be a Chinese source/design name.
        # The global client's display name lives on the matching lobby
        # item. Build template-id -> English lobby-name without changing
        # any force IDs or menu ordering yet (sorting happens below).
        def _candidate_ids_from_proto(proto):
            out = []
            def _add_candidate(value):
                if isinstance(value, (list, tuple)):
                    for item in value[:8]:
                        _add_candidate(item)
                    return
                ivalue = _safe_int(value, 0)
                if ivalue and ivalue not in out:
                    out.append(ivalue)
            for _key, _value in _data_items(proto):
                _key_text = str(_key)
                _lower = _key_text.lower()
                if any(token in _lower for token in ('skin', 'guise', 'template')):
                    _add_candidate(_value)
                elif _lower in ('id', 'item_id'):
                    _ivalue = _safe_int(_value, 0)
                    if _ivalue in built_skin_info:
                        _add_candidate(_ivalue)
            return out

        def _collect_int_values(value, out=None, _depth=0):
            if out is None:
                out = []
            if _depth > 4 or len(out) >= 64:
                return out
            if isinstance(value, (list, tuple)):
                for item in value[:32]:
                    _collect_int_values(item, out, _depth + 1)
                return out
            ivalue = _safe_int(value, 0)
            if ivalue and ivalue not in out:
                out.append(ivalue)
                return out
            for _key, _nested in _data_items(value)[:32]:
                _collect_int_values(_key, out, _depth + 1)
                _collect_int_values(_nested, out, _depth + 1)
            return out

        _lobby_scan_completed = [False]

        def _lobby_english_names():
            skin_names = {}
            equip_names2 = {}
            proto_by_item = {}
            item_by_skin = {}
            if _lobby_scan_completed[0]:
                return skin_names, equip_names2, proto_by_item, item_by_skin
            lid_mod = None
            gunskin_mod = None
            try:
                lid_mod = _import_module('gclient.data.lobby_item_data')
            except Exception:
                lid_mod = None
            try:
                gunskin_mod = _import_module('gclient.data.lobby_gun_skin_item_data')
            except Exception:
                gunskin_mod = None
            if lid_mod is None and gunskin_mod is None:
                return skin_names, equip_names2, proto_by_item, item_by_skin

            def _lookup_item(item_id):
                item_id = _safe_int(item_id, 0)
                if not item_id:
                    return None
                if item_id in proto_by_item:
                    return proto_by_item[item_id]
                for mod in (gunskin_mod, lid_mod):
                    if mod is None:
                        continue
                    record = _data_get(getattr(mod, 'data', None), item_id, None)
                    if record is not None and _data_items(record):
                        proto_by_item[item_id] = record
                        return record
                return None

            def _consider(item_id, proto):
                if proto is None:
                    return
                candidates = _candidate_ids_from_proto(proto)
                item_int = _safe_int(item_id, 0)
                if item_int and item_int in built_skin_info:
                    candidates.append(item_int)
                equip_candidate = _safe_int(_proto_get(proto, 'equip_id', None), 0)
                sub_type = _safe_int(_proto_get(proto, 'sub_type', None), 0)
                is_gun_skin_item = sub_type in (100, 550, 210)
                if not candidates and not equip_candidate and not is_gun_skin_item:
                    return
                for sid in candidates:
                    if sid in built_skin_info and item_int:
                        item_by_skin.setdefault(sid, item_int)
                display = _proto_english_name(
                    proto,
                    ('en_name', 'english_name', 'name_en', 'name', 'skin_name'),
                    '')
                if not display or _contains_cjk(display):
                    return
                for sid in candidates:
                    if sid in built_skin_info:
                        skin_names.setdefault(sid, display)
                if equip_candidate and equip_candidate in equip_names:
                    equip_names2.setdefault(equip_candidate, display)

            # Smaller generated gun-skin module first; its data/maps are
            # the authoritative template->item relationship.
            processed = 0
            try:
                for item_id, proto in _data_items(getattr(gunskin_mod, 'data', None)):
                    proto_by_item[item_id] = proto
                    _consider(item_id, proto)
                    processed += 1
            except Exception:
                pass
            try:
                for attr in ('GUN_ID_TO_SKIN_ITEM_IDS', 'GUN_ID_TO_GUISE_ITEM_IDS'):
                    mapping = getattr(gunskin_mod, attr, None)
                    for _gun_id, item_ids in _data_items(mapping):
                        for item_id in _collect_int_values(item_ids):
                            _consider(item_id, _lookup_item(item_id))
                            processed += 1
            except Exception:
                pass
            # Subtype index -> direct O(1) lobby lookups (no full scan).
            try:
                subtype_mod = _import_module('gclient.data.sub_type_to_item_ids_data')
                subtype_data = getattr(subtype_mod, 'data', None)
                for sub_type in (550, 100, 210):
                    for item_id in _collect_int_values(_data_get(subtype_data, sub_type, None)):
                        _consider(item_id, _lookup_item(item_id))
                        processed += 1
            except Exception:
                pass
            if processed:
                _lobby_scan_completed[0] = True
            return skin_names, equip_names2, proto_by_item, item_by_skin

        _english_skin_names, _english_equip_names, _lobby_proto_by_item, _item_by_skin = _lobby_english_names()
        _late_lobby_name_scan[0] = _lobby_english_names
        for _sid, _item_id in _item_by_skin.items():
            SKIN_TO_ITEM[_sid] = _item_id
            ITEM_TO_SKIN[_item_id] = _sid
            _info = built_skin_info.get(_sid)
            _proto = _lobby_proto_by_item.get(_item_id)
            if _info is not None:
                _info['lobby_item_id'] = _item_id
            if _proto is not None:
                SKIN_LOBBY_PROTO[_sid] = _proto
                if _info is not None:
                    if _info.get('skin_optic_id') is None:
                        _info['skin_optic_id'] = _proto_get(_proto, 'skin_optic_id', None)
                    _raw = _info.setdefault('raw_effect_fields', {})
                    for _key, _value in _data_items(_proto):
                        if _value is None:
                            continue
                        _key_text = str(_key)
                        _lower = _key_text.lower()
                        if any(token in _lower for token in (
                            'fx', 'effect', 'tracer', 'trace', 'hit', 'kill',
                            'optic', 'scope', 'reticle', 'sfx', 'bullet',
                        )) and isinstance(_value, (str, int, float, bool)):
                            _raw.setdefault(_key_text, _value)
        _localized_skins = 0
        for _sid, _english_name in _english_skin_names.items():
            _info = built_skin_info.get(_sid)
            if not _info:
                continue
            _old_name = _display_text(_info.get('name'), '')
            if _contains_cjk(_old_name) or _old_name.startswith('Skin_'):
                _info['name'] = _english_name
                _localized_skins += 1
        _localized_equips = 0
        for _equip_id, _english_name in _english_equip_names.items():
            if _contains_cjk(equip_names.get(_equip_id, '')):
                equip_names[_equip_id] = _english_name
                _localized_equips += 1

        # The game's own gun-name helper is localized for the selected
        # client language. Use it for any weapon names still in CJK.
        try:
            _gun_ui_util = _import_module('gclient.util.gun_ui_util')
            _get_gun_name = getattr(_gun_ui_util, 'GetGunNameByGunId', None)
            if callable(_get_gun_name):
                for _equip_id, _old_name in list(equip_names.items()):
                    if not _contains_cjk(_old_name):
                        continue
                    _gun_id = _proto_get(equip_by_id.get(_equip_id, {}), 'gun_id', None)
                    if not _gun_id:
                        continue
                    _new_name = _english_display_text(_get_gun_name(_gun_id), '')
                    if _new_name and not _contains_cjk(_new_name):
                        equip_names[_equip_id] = _new_name
                        _localized_equips += 1
        except Exception:
            pass

        # ---- v4.7 runtime translation ----------------------------------
        # Everything above (lobby proto, gclient.lang, GetGunNameByGunId) is
        # best-effort and comes back empty on vc163. This is the pass that
        # actually guarantees English: any name still carrying CJK goes
        # through the segment table, so the menu never shows it raw.
        _translated_skins = 0
        for _sid, _info in built_skin_info.items():
            if not _info:
                continue
            _old_name = _display_text(_info.get('name'), '')
            if not _old_name:
                continue
            # Run researched exact/alias matches even when an earlier paint or
            # language pass already produced English.  Ordinary English names
            # are returned unchanged by translate_name.
            _new_name = translate_name(_old_name)
            if _new_name and _new_name != _old_name:
                _info['name'] = _new_name
                _translated_skins += 1
        _translated_equips = 0
        for _equip_id, _old_name in list(equip_names.items()):
            if not _contains_cjk(_old_name):
                continue
            _new_name = translate_name(_old_name)
            if _new_name:
                equip_names[_equip_id] = _new_name
                _translated_equips += 1
        _plog('[NAME] translated skins=%d weapons=%d overrides=%d unresolved_chars=%d'
              % (_translated_skins, _translated_equips, _name_overrides_loaded[0],
                 len(_name_unresolved_chars)))

        _unresolved_names = []
        for _equip_id, _old_name in equip_names.items():
            if _contains_cjk(_old_name) and len(_unresolved_names) < 8:
                _unresolved_names.append('W%s=%s' % (_equip_id, _old_name))
        for _sid, _info in built_skin_info.items():
            _old_name = _display_text(_info.get('name'), '')
            if _contains_cjk(_old_name) and len(_unresolved_names) < 16:
                _unresolved_names.append('S%s=%s' % (_sid, _old_name))
        _plog('[CATALOG] English names: lobby skins localized=%d equips=%d '
              'unresolved_samples=%r'
              % (_localized_skins, _localized_equips, _unresolved_names))

        built_wep = {}
        built_names = dict(equip_names)
        built_skin_to_equip = {}
        for equip_id, entries in temp_skins.items():
            skin_ids = _v841all_unique_ids(
                [sid for _lvl, sid in entries.values()])
            if not skin_ids:
                continue
            # Stable, human-friendly order in the menu. The same order is
            # used by both the UDP lines and the Python force-by-index code.
            skin_ids = sorted(
                skin_ids,
                key=lambda sid: (
                    1 if sid in _v841g_append_ids else 0,
                    _display_text(_proto_get(built_skin_info.get(sid, {}), 'name'), '').lower(),
                    _safe_int(sid, 0),
                ))
            name = equip_names.get(equip_id, str(equip_id))
            built_wep[equip_id] = [name] + skin_ids
            built_names[equip_id] = name
            for sid in skin_ids:
                built_skin_to_equip[sid] = equip_id

        if not built_wep:
            raise RuntimeError('gun catalog build produced no weapons')

        # v8.20: display rows for the merged melee slots. Their skins
        # live under Dagger (33) for the APPLY, but the user's v8.20
        # report wants every real gun visible - 97 Dual Blades, 107
        # Scythe and 141 Artifact each get their own menu row with
        # their own skin list (same skin ids, same apply path).
        _V820_MERGED_FALLBACK_NAMES = {97: 'Dual Blades',
                                       107: 'Scythe',
                                       141: 'Artifact'}
        built_merged_display = {}
        for _src in (97, 107, 141):
            _src_skins = sorted(
                (sid for sid, ssrc in _v820_merge_src.items()
                 if ssrc == _src),
                key=lambda sid: (
                    1 if sid in _v841g_append_ids else 0,
                    _display_text(_proto_get(built_skin_info.get(sid, {}), 'name'), '').lower(),
                    _safe_int(sid, 0), ))
            if not _src_skins:
                continue
            _src_name = _display_text(equip_names.get(_src, ''), '')
            if (not _src_name) or _contains_cjk(_src_name):
                _src_name = _V820_MERGED_FALLBACK_NAMES.get(_src, str(_src))
            built_merged_display[_src] = [_src_name] + _src_skins

        WEP_GUN_IDS = {}
        for _gun_id, _equip_id in gun_to_equip_map.items():
            WEP_GUN_IDS[_equip_id] = _gun_id
        WEP_MELEE_IDS = {}
        for _equip_id, _equip_info in equip_by_id.items():
            _melee_id = _proto_get(_equip_info, 'melee_weapon_id', None)
            # A row with a real gun mapping is never a melee slot, even if
            # the export also carries a melee_weapon_id compatibility field.
            if _melee_id and _equip_id not in WEP_GUN_IDS:
                WEP_MELEE_IDS[_equip_id] = _melee_id

        # Publish only after a complete build; a failed retry cannot leave
        # a half-populated catalog behind.
        WEP = built_wep
        WEP_NAMES = built_names
        WEP_SKIN_INFO = built_skin_info
        SKIN_TO_EQUIP = built_skin_to_equip
        _v841all_cache = globals().get('_v841all_level_cache')
        if _v841all_cache is not None:
            _v841all_cache['sig'] = None
        global WEP_MERGED_DISPLAY
        WEP_MERGED_DISPLAY = built_merged_display
        return {
            'source': gst_source,
            'equip_raw': len(equip_items),
            'skin_raw': len(gst_items),
            'candidates': candidate_count,
            'types': sorted(skin_type_counts.items(),
                            key=lambda kv: -kv[1])[:8],
            'melee_slots': sorted(_known_melee_slots),
            'v815_admitted': dict(_v815_admitted),
            'v815_admit_names': list(_v815_admit_names),
            'v816_rejects': list(_v816_rejects),
            'v816_new_guns': sorted(_v816_cat_unknown),
            'v817_camo_dropped': _v817_camo_dropped,
            'v817_melee_merged': _v817_melee_merged,
            'v818_base_dropped': _v818_base_dropped,
            'v818_junk_dropped': _v818_junk_dropped,
            'v841g_lobby_scanned': _v841g_lobby_scanned[0],
            'v841g_lobby_links': len(_v841g_lobby_links),
            'v841g_recovered': _v841g_recovered,
            'v841g_new_type_admitted': _v841g_new_type_admitted,
            'v841g_same_level_kept': _v841g_same_level_kept,
            'v841g_recovery_samples': list(_v841g_recovery_samples),
            'v841all_gun_rows': _v841all_gun_rows,
            'v841all_broadened': _v841all_broadened,
            'v841all_exact_duplicates': _v841all_exact_duplicates,
            'melee_skin_counts': {
                _eq: len(temp_skins.get(_eq, {}))
                for _eq in sorted(_known_melee_slots)
                if temp_skins.get(_eq)},
        }

    _weapon_catalog_ready = [False]
    _weapon_catalog_attempts = [0]

    def _try_build_weapon_catalog(reason):
        if _weapon_catalog_ready[0]:
            return True
        _weapon_catalog_attempts[0] += 1
        attempt = _weapon_catalog_attempts[0]
        try:
            stats = build_auto_wep_dictionary()
            _weapon_catalog_ready[0] = True
            _plog(
                "[CATALOG] weapon build ok reason=%s attempt=%d source=%s "
                "equip_raw=%d skin_raw=%d candidates=%d weapons=%d names=%d skins=%d types=%r "
                "v815_admitted=%r v815_admit_names=%r "
                "v816_rejects=%r v816_new_guns=%r melee_skins=%r "
                "v817_camo_dropped=%r v817_melee_merged=%r "
                "v818_base_dropped=%r v818_junk_dropped=%r"
                % (
                    reason, attempt, stats.get('source'),
                    stats.get('equip_raw', 0), stats.get('skin_raw', 0),
                    stats.get('candidates', 0), len(WEP), len(WEP_NAMES),
                    len(WEP_SKIN_INFO),
                    stats.get('types'),
                    stats.get('v815_admitted', {}),
                    stats.get('v815_admit_names', [])[:24],
                    stats.get('v816_rejects', [])[:24],
                    stats.get('v816_new_guns', []),
                    stats.get('melee_skin_counts', {}),
                    stats.get('v817_camo_dropped', 0),
                    stats.get('v817_melee_merged', 0),
                    stats.get('v818_base_dropped', 0),
                    stats.get('v818_junk_dropped', 0),
                ))
            _plog('[CATALOG] gun completeness lobby_scanned=%d '
                  'lobby_links=%d recovered=%d new_types=%d '
                  'same_level_kept=%d samples=%r'
                  % (stats.get('v841g_lobby_scanned', 0),
                     stats.get('v841g_lobby_links', 0),
                     stats.get('v841g_recovered', 0),
                     stats.get('v841g_new_type_admitted', 0),
                     stats.get('v841g_same_level_kept', 0),
                     stats.get('v841g_recovery_samples', [])[:24]))
            _plog('[CATALOG] all-guns reset rows=%d broadened=%d exact_duplicates=%d; saved selections untouched'
                  % (stats.get('v841all_gun_rows', 0),
                     stats.get('v841all_broadened', 0),
                     stats.get('v841all_exact_duplicates', 0)))
            return True
        except Exception:
            if attempt == 1 or attempt % 10 == 0:
                _plog("[CATALOG] weapon build not ready reason=%s attempt=%d\n%s"
                      % (reason, attempt, _exc_text()))
            return False

    _try_build_weapon_catalog('initial')

    _gunskinutil_scanned_guns = set()
    _late_enrich_tick = [0]

    def _count_cjk_weapon_names():
        count = 0
        try:
            for _info in WEP_SKIN_INFO.values():
                if _contains_cjk(_display_text(_info.get('name'), '')):
                    count += 1
            for _equip_id, _name in WEP_NAMES.items():
                if _equip_id in WEP and _contains_cjk(_name):
                    count += 1
        except Exception:
            pass
        return count

    def _apply_late_weapon_name(skin_id, display):
        if not display or _contains_cjk(display):
            return False
        info = WEP_SKIN_INFO.get(skin_id)
        if not info:
            return False
        old = _display_text(info.get('name'), '')
        if _contains_cjk(old) or old.startswith('Skin_'):
            info['name'] = display
            return True
        return False

    def _apply_late_equip_name(equip_id, display):
        if not display or _contains_cjk(display):
            return False
        changed = False
        if _contains_cjk(WEP_NAMES.get(equip_id, '')):
            WEP_NAMES[equip_id] = display
            changed = True
        entries = WEP.get(equip_id)
        if entries and _contains_cjk(entries[0]):
            entries[0] = display
            changed = True
        return changed

    def _extract_gunskinutil_item(item):
        proto = None
        item_id = 0
        candidates = []
        def _add(value):
            if isinstance(value, (list, tuple)):
                for nested in value[:8]:
                    _add(nested)
                return
            ivalue = _safe_int(value, 0)
            if ivalue and ivalue not in candidates:
                candidates.append(ivalue)
        # GetAllGunSkinItemList may return ids, mappings, or IHallItems.
        if isinstance(item, (int, str)):
            item_id = _safe_int(item, 0)
            for modname in ('gclient.data.lobby_gun_skin_item_data', 'gclient.data.lobby_item_data'):
                try:
                    mod = _import_module(modname)
                    proto = _data_get(getattr(mod, 'data', None), item_id, None)
                    if proto is not None and _data_items(proto):
                        break
                except Exception:
                    proto = None
        else:
            try:
                proto = getattr(item, 'item_proto', None)
            except Exception:
                proto = None
            if proto is None:
                proto = item
            for attr in ('item_id', 'id'):
                try:
                    value = getattr(item, attr, None)
                    if value:
                        item_id = _safe_int(value, 0)
                        if item_id:
                            break
                except Exception:
                    pass
            if not item_id:
                item_id = _safe_int(_proto_get(proto, 'id', None), 0) or _safe_int(_proto_get(proto, 'item_id', None), 0)
            if not item_id:
                try:
                    packed = item.Pack()
                    if isinstance(packed, (list, tuple)) and len(packed) > 1:
                        item_id = _safe_int(packed[1], 0)
                    elif isinstance(packed, dict):
                        item_id = _safe_int(packed.get('item_id'), 0)
                except Exception:
                    pass
            for attr in ('skin_id', 'guise_id', 'guise_template_id', 'skin_template_id', 'template_id'):
                try:
                    _add(getattr(item, attr, None))
                except Exception:
                    pass
        for _key, _value in _data_items(proto):
            _lower = str(_key).lower()
            if any(token in _lower for token in ('skin', 'guise', 'template')):
                _add(_value)
        if item_id and item_id in WEP_SKIN_INFO:
            _add(item_id)
        display = _proto_english_name(
            proto, ('en_name', 'english_name', 'name_en', 'name', 'skin_name'), '')
        if not display:
            try:
                display = _english_display_text(getattr(item, 'name', ''), '')
            except Exception:
                display = ''
        if (not display or _contains_cjk(display)) and item_id:
            for _modname in ('gclient.data.lobby_item_data', 'gclient.data.lobby_gun_skin_item_data'):
                try:
                    _mod = _import_module(_modname)
                    _record = _data_get(getattr(_mod, 'data', None), item_id, None)
                    _alt = _proto_english_name(
                        _record, ('en_name', 'english_name', 'name_en', 'name', 'skin_name'), '')
                    if _alt and not _contains_cjk(_alt):
                        proto = _record
                        display = _alt
                        break
                except Exception:
                    pass
        return item_id, candidates, proto, display

    _late_gun_cursor = [0]
    _gunskinutil_sample_logged = [False]

    def _enrich_weapon_names_late(reason='late', allow_gunskinutil=False, max_guns=1):
        """Retry English names + template->item mapping after lobby/lang
        data is ready. This only edits display names/maps in place; it
        never re-sorts WEP lists, so saved menu indices stay stable."""
        if not _weapon_catalog_ready[0]:
            return 0
        changed = 0
        mapped = 0
        _reset_lang_caches_if_empty()

        scan = _late_lobby_name_scan[0]
        if callable(scan):
            try:
                skin_names, equip_names2, proto_by_item, item_by_skin = scan()
                for sid, item_id in item_by_skin.items():
                    if SKIN_TO_ITEM.get(sid) != item_id:
                        SKIN_TO_ITEM[sid] = item_id
                        ITEM_TO_SKIN[item_id] = sid
                        mapped += 1
                    info = WEP_SKIN_INFO.get(sid)
                    if info is not None:
                        info['lobby_item_id'] = item_id
                    proto = proto_by_item.get(item_id)
                    if proto is not None:
                        SKIN_LOBBY_PROTO[sid] = proto
                for sid, display in skin_names.items():
                    changed += 1 if _apply_late_weapon_name(sid, display) else 0
                for equip_id, display in equip_names2.items():
                    changed += 1 if _apply_late_equip_name(equip_id, display) else 0
            except Exception:
                pass

        # The game's own warehouse/list helper is authoritative for
        # template <-> lobby item mapping and localized item protos, but
        # it needs an avatar and should run on the game thread, so the
        # sender-thread pass leaves it to Space post-tick.
        try:
            if not allow_gunskinutil:
                raise RuntimeError('gunskinutil deferred to game thread')
            gun_skin_util = _import_module('gclient.util.gun_skin_util')
            get_all = getattr(gun_skin_util, 'GetAllGunSkinItemList', None)
            get_melee = getattr(gun_skin_util, 'GetAllMeleeSkinItemList', None)
            get_guise = getattr(gun_skin_util, 'GetWarehouseGunGuiseItemList', None)
            equip_entries = list(WEP.items())
            if equip_entries:
                processed_guns = 0
                checked_guns = 0
                while checked_guns < len(equip_entries) and processed_guns < max(1, max_guns):
                    equip_id, entries = equip_entries[_late_gun_cursor[0] % len(equip_entries)]
                    _late_gun_cursor[0] = (_late_gun_cursor[0] + 1) % len(equip_entries)
                    checked_guns += 1
                    skin_ids = entries[1:]
                    needs = any(
                        _contains_cjk(_display_text((WEP_SKIN_INFO.get(sid) or {}).get('name'), '')) or
                        sid not in SKIN_TO_ITEM
                        for sid in skin_ids)
                    if not needs:
                        continue
                    processed_guns += 1
                    gun_id = WEP_GUN_IDS.get(equip_id)
                    melee_id = WEP_MELEE_IDS.get(equip_id)
                    item_objects = []
                    try:
                        if gun_id and callable(get_all):
                            result = get_all(gun_id, include_mall=False, need_random=False, include_locked=True)
                            if result:
                                item_objects.extend(list(result))
                                _gunskinutil_scanned_guns.add(('gun', gun_id))
                        if gun_id and callable(get_guise):
                            try:
                                result = get_guise(gun_id, need_random=False)
                            except TypeError:
                                result = get_guise(gun_id)
                            if result:
                                item_objects.extend(list(result))
                                _gunskinutil_scanned_guns.add(('guise', gun_id))
                        if melee_id and callable(get_melee):
                            result = get_melee(melee_id, include_locked=True)
                            if result:
                                item_objects.extend(list(result))
                                _gunskinutil_scanned_guns.add(('melee', melee_id))
                    except Exception:
                        item_objects = []
                    if item_objects and not _gunskinutil_sample_logged[0]:
                        _gunskinutil_sample_logged[0] = True
                        _sample = item_objects[0]
                        _plog('[CATALOG] GunSkinUtil sample gun=%r melee=%r count=%d first_type=%s first=%r'
                              % (gun_id, melee_id, len(item_objects), type(_sample).__name__, _sample))
                    for item in item_objects:
                        try:
                            item_id, candidates, proto, display = _extract_gunskinutil_item(item)
                        except Exception:
                            continue
                        for sid in candidates:
                            if sid not in WEP_SKIN_INFO:
                                continue
                            if item_id and SKIN_TO_ITEM.get(sid) != item_id:
                                SKIN_TO_ITEM[sid] = item_id
                                ITEM_TO_SKIN[item_id] = sid
                                WEP_SKIN_INFO[sid]['lobby_item_id'] = item_id
                                mapped += 1
                            if proto is not None:
                                SKIN_LOBBY_PROTO[sid] = proto
                            changed += 1 if _apply_late_weapon_name(sid, display) else 0
        except Exception:
            pass

        # Retry direct lang translation now that the client language
        # package has had time to initialize.
        try:
            _v816_n = 0
            for info in WEP_SKIN_INFO.values():
                old = _display_text(info.get('name'), '')
                if _contains_cjk(old):
                    # v8.16: paint table first (covers everything
                    # the v8.15 device reported), then the segment
                    # translator.
                    _p = _v816_translate_paint(old)
                    if _p != old and not _contains_cjk(_p):
                        info['name'] = _p
                        changed += 1
                        old = _p
                    if _contains_cjk(old):
                        translated = _lang_translate(old)
                        if translated and not _contains_cjk(translated):
                            info['name'] = translated
                            changed += 1
                _v816_n += 1
                if (_v816_n % 200) == 0:
                    # v8.16: the v8.15 device stalled the game
                    # thread 0.4-1.0 s while this pass held the GIL
                    # across 29k names. Yield every 200 names.
                    time.sleep(0.02)
            for equip_id in list(WEP.keys()):
                old = WEP_NAMES.get(equip_id, '')
                if _contains_cjk(old):
                    translated = _lang_translate(old)
                    if translated:
                        changed += 1 if _apply_late_equip_name(equip_id, translated) else 0
        except Exception:
            pass

        if changed or mapped:
            _plog('[CATALOG] late English enrichment reason=%s changed=%d mapped=%d cjk_remaining=%d item_maps=%d'
                  % (reason, changed, mapped, _count_cjk_weapon_names(), len(SKIN_TO_ITEM)))
        return changed

    def _build_skin_info_lines():
        lines = ['BEGIN']
        # v8.16: category per weapon - the menu list is now DYNAMIC
        # (the hardcoded C++ table missed G36/Scorpion entirely).
        for equip_id in WEP.keys():
            lines.append('C|%d|%s' % (equip_id,
                                      _v816_weapon_cat(equip_id)))
        for equip_id, entries in WEP.items():
            weapon_name = _display_text(entries[0], str(equip_id))
            weapon_display = weapon_name
            lines.append("W|%d|%s" % (equip_id, weapon_display))
            for idx, skin_id in enumerate(entries[1:], start=1):
                _info = WEP_SKIN_INFO.get(skin_id) or {}
                skin_name = _display_text(_info.get('name') or str(skin_id),
                                          str(skin_id))
                # v4.2: level back in the label, e.g. "Night Raid  Lv.3"
                _lvl = _safe_int(_info.get('skin_level'), 0)
                if _lvl > 0:
                    skin_name = '%s  Lv.%d' % (skin_name, _lvl)
                lines.append("S|%d|%d|%s" % (equip_id, idx, skin_name))
        # v8.19: the "every other named equip" W| loop is GONE. It
        # fed the menu one W| line per discovered equip (the whole
        # equip table - event items, grenades, utilities, merged
        # melee slots...), and the C++ W| handler ADDS every unknown
        # id to the weapon order with a default AR category - that
        # is exactly the "PayPal / melee / grenade rows in the AR
        # tab" report. The menu shows ONLY WEP weapons (the static
        # table + future real guns appended through C|).
        # v8.20 EXCEPTION: the merged melee slots 97/107/141 get
        # their own W|+S| rows - they are real guns in the static
        # table now, and the C++ only fills names/skins from these
        # lines (the rows themselves come from the static table,
        # so no AR-tab pollution is possible).
        for equip_id, entries in (globals().get('WEP_MERGED_DISPLAY') or {}).items():
            weapon_display = _display_text(entries[0], str(equip_id))
            lines.append("W|%d|%s" % (equip_id, weapon_display))
            for idx, skin_id in enumerate(entries[1:], start=1):
                _info = WEP_SKIN_INFO.get(skin_id) or {}
                skin_name = _display_text(_info.get('name') or str(skin_id),
                                          str(skin_id))
                _lvl = _safe_int(_info.get('skin_level'), 0)
                if _lvl > 0:
                    skin_name = '%s  Lv.%d' % (skin_name, _lvl)
                lines.append("S|%d|%d|%s" % (equip_id, idx, skin_name))
        lines.append("END")
        return ("\n".join(lines) + "\n")

    def _send_skin_info_loop():
        # v2.7.1 freeze fix. v2.7 still rebuilt the whole weapon catalog
        # on a 5 s retry (each retry scans the 64k-row lobby table) and
        # rebuilt the line payload every 2-15 s, holding the GIL on the
        # game thread. Now: rebuild only while the catalog is pending
        # (exponential backoff, capped at 60 s) or when late enrichment
        # reports a real change; otherwise resend the cached text as a
        # 30 s keepalive.
        n = 0
        next_try = 0.0
        retry_gap = 5.0
        next_late_enrich = 0.0
        late_enrich_attempts = 0
        last_payload_hash = None
        last_sent = 0.0
        cached_payload = None
        dirty = True
        while True:
            try:
                now = time.time()
                if not _weapon_catalog_ready[0] and now >= next_try:
                    if _try_build_weapon_catalog('retry'):
                        dirty = True
                        retry_gap = 5.0
                    else:
                        retry_gap = min(retry_gap * 2.0, 60.0)
                    next_try = now + retry_gap
                if _weapon_catalog_ready[0] and now >= next_late_enrich and late_enrich_attempts < 3:
                    if _count_cjk_weapon_names() > 0 or len(SKIN_TO_ITEM) < max(1, len(WEP_SKIN_INFO) // 2):
                        if _enrich_weapon_names_late('sender', allow_gunskinutil=False):
                            dirty = True
                        late_enrich_attempts += 1
                    next_late_enrich = now + 30.0
                # v7.22: a late optic catalog must reach the menu
                if _optic_catalog_dirty[0]:
                    _optic_catalog_dirty[0] = False
                    dirty = True
                if _weapon_catalog_ready[0] and (dirty or cached_payload is None):
                    cached_payload = _build_skin_info_lines()
                    dirty = False
                if _weapon_catalog_ready[0] and cached_payload is not None:
                    payload_hash = hash(cached_payload)
                    # v7.30: no keepalive resends mid-match - change-
                    # triggered sends only.
                    if payload_hash != last_payload_hash or (
                            (now - last_sent) >= 30.0
                            and _hero_scene_stable() != 'match'):
                        _write_udp_chunked(_write_udp_skin, cached_payload)
                        last_payload_hash = payload_hash
                        last_sent = now
            except Exception:
                pass
            n += 1
            time.sleep(2 if not _weapon_catalog_ready[0] else 10)

    if not _ALREADY_LOADED:
        threading.Thread(target=_send_skin_info_loop, daemon=True).start()
        _plog('[BOOT] weapon sender started')

    try:
        from gclient.gameplay.uicomponents.hud_killrecord_comp import HudKillRecordComp, HudKillRecordCompPC, HudKillRecordCompV2

        def _weapon_name_and_wids(weapon_id):
            try:
                weapon_id = int(weapon_id or 0)
                entry = WEP.get(weapon_id)
                if not entry:
                    return None, []
                return entry[0], entry[1:]
            except Exception:
                return None, []

        def _get_selected_skin_for_weapon(weapon_id):
            try:
                return _get_forced_weapon_skin(weapon_id) or 0
            except Exception:
                return 0

        def _get_case_skin(wc):
            if not wc:
                return 0
            try:
                wid = getattr(wc, 'weapon_id', 0) or getattr(wc, 'equip_id', 0)
                if wid:
                    sid = _get_selected_skin_for_weapon(wid)
                    if sid:
                        return sid
            except Exception:
                pass
            try:
                sid = getattr(wc, '_selected_skin_id', 0)
                if sid:
                    return sid
            except Exception:
                pass
            try:
                sid = getattr(wc, '_treacky_skin_template_id', 0) or getattr(wc, 'guise_template_id', 0) or getattr(wc, 'guise_id', 0)
                if sid:
                    return ITEM_TO_SKIN.get(sid, sid)
                item_sid = getattr(wc, 'guise_item_id', 0) or getattr(wc, 'skin_item_id', 0)
                if item_sid:
                    return ITEM_TO_SKIN.get(item_sid, item_sid)
            except Exception:
                pass
            try:
                d = getattr(wc, '__dict__', {})
                sid = d.get('_selected_skin_id', 0) or d.get('guise_id', 0) or d.get('guise_item_id', 0) or d.get('guise_template_id', 0)
                if sid:
                    return sid
            except Exception:
                pass
            return 0

        def _get_weapon_case_from_info(ca, info):
            if not ca or info is None:
                return None
            try:
                wguid = _mapping_get(info, 'weapon_guid', None) or _mapping_get(info, 'weapon_id', None)
                if wguid and hasattr(ca, 'GetWeaponCase'):
                    for is_fps in (True, False):
                        try:
                            wc = ca.GetWeaponCase(wguid, is_fps_weapon=is_fps)
                        except TypeError:
                            try:
                                wc = ca.GetWeaponCase(wguid, is_fps)
                            except Exception:
                                wc = None
                        except Exception:
                            wc = None
                        if wc:
                            return wc
                    return ca.GetWeaponCase(wguid)
            except Exception:
                pass
            return None

        def _get_kill_skin(info=None):
            try:
                ca = None
                _get_local = globals().get('_local_combat_avatar')
                if callable(_get_local):
                    ca = _get_local()
                if ca is None:
                    sp = getattr(Space, '_instance', None)
                    owner = getattr(sp, 'owner', None) if sp else None
                    ca = getattr(owner, 'combat_avatar', None) if owner else None
                if not ca:
                    return 0, None
                wc = _get_weapon_case_from_info(ca, info)
                if wc:
                    sid = _get_case_skin(wc)
                    if sid:
                        return sid, wc
                try:
                    weapon = ca.GetCurWeapon()
                    if weapon and hasattr(ca, 'GetWeaponCase'):
                        guid = getattr(weapon, 'guid', None)
                        if guid:
                            wc = ca.GetWeaponCase(guid)
                            if wc:
                                sid = _get_case_skin(wc)
                                if sid:
                                    return sid, wc
                except Exception:
                    pass
                try:
                    weapon = ca.GetCurWeapon()
                    if weapon:
                        wid = getattr(weapon, 'weapon_id', 0) or getattr(weapon, 'equip_id', 0)
                        sid = _get_selected_skin_for_weapon(wid)
                        if sid:
                            return sid, None
                except Exception:
                    pass
            except Exception:
                pass
            return 0, None

        def _get_skin_data(skin_id):
            template = None
            feature = None
            item_id = SKIN_TO_ITEM.get(skin_id)
            try:
                from gclient.data import gun_skin_template_data
                data = getattr(gun_skin_template_data, 'data', None)
                template = _data_get(data, skin_id)
            except Exception:
                pass
            try:
                from gclient.data import item_feature_data
                data = getattr(item_feature_data, 'data', None)
                for _key in (item_id, skin_id):
                    if not _key:
                        continue
                    value = _data_get(data, _key)
                    if value is not None:
                        feature = value
                        break
            except Exception:
                pass
            return template, feature

        def _copy_skin_kill_broadcast_data(info, skin_id):
            if info is None or not skin_id:
                return
            template_id = ITEM_TO_SKIN.get(skin_id, skin_id)
            item_id = SKIN_TO_ITEM.get(template_id) or (WEP_SKIN_INFO.get(template_id) or {}).get('lobby_item_id') or template_id
            template, feature = _get_skin_data(template_id)
            # ---- v4.8: restored to the 14 MB original -----------------
            # The original assigned the SKIN id to all four keys:
            #     info['guise_id']          = skin_id
            #     info['guise_item_id']     = skin_id
            #     info['guise_template_id'] = skin_id
            #     info['hud_kill_ui']       = skin_id
            # v4.x remapped guise_item_id / skin_item_id / hud_kill_ui to the
            # LOBBY ITEM id. Those are two different namespaces (template vs
            # item) and the kill-HUD lookup walks the guise namespace, so the
            # remap pointed it at an id it has no kill animation for. That is
            # why the kill animation regressed after the original build.
            _mapping_set(info, 'guise_id', template_id)
            _mapping_set(info, 'guise_template_id', template_id)
            _mapping_set(info, 'guise_item_id', template_id)
            _mapping_set(info, 'hud_kill_ui', template_id)
            _mapping_set(info, 'skin_id', template_id)
            _mapping_set(info, 'skin_item_id', item_id)
            # Official KillPushAsidePanel.Push passes guise_item_id directly
            # to GetKillHudConfigForGameplay, whose item_feature_data and
            # lobby_item_data lookups require the authentic lobby item ID.
            # Keep the established template namespace for gun records, but
            # correct an active native melee record at this shared boundary.
            try:
                melee_record_fields = globals().get(
                    '_v109_melee_kill_record_fields')
                if callable(melee_record_fields):
                    melee_record_fields(info, template_id)
            except Exception:
                pass
            prefixes = ('kill', 'broadcast', 'racer')
            exact_keys = {
                'kill_tip_icon', 'kill_tip_icon_replace', 'kill_icon', 'kill_icon_replace',
                'kill_fx', 'kill_fx_id', 'kill_effect', 'kill_effect_id', 'kill_effect_type',
                'kill_avatar_effect', 'kill_avatar_effect_id', 'kill_avatar_effect_id_replace',
                'kill_racer_effect', 'kill_racer_effect_id', 'kill_racer_effect_id_replace',
                'kill_broadcast', 'kill_broadcast_id', 'kill_broadcast_id_replace',
                'broadcast_effect', 'broadcast_effect_id', 'broadcast_effect_id_replace',
                'racer_effect', 'racer_effect_id', 'kill_mat', 'Team_kill_mat',
            }
            sources = [template, feature, SKIN_LOBBY_PROTO.get(template_id)]
            skin_info = WEP_SKIN_INFO.get(template_id) or {}
            raw = skin_info.get('raw_effect_fields') or {}
            if raw:
                sources.append(raw)
            for source in sources:
                if source is None:
                    continue
                for key, value in _data_items(source):
                    if value is None:
                        continue
                    key_text = str(key)
                    lower = key_text.lower()
                    if key_text in exact_keys or lower.startswith(prefixes):
                        _mapping_set(info, key, value)
            for key in ('kill_mat', 'team_kill_mat', 'kill_mat_start_time', 'team_kill_mat_start_time', 'kill_tip_icon_replace'):
                if skin_info.get(key) is not None:
                    _mapping_set(info, key, skin_info.get(key))
            _has_kill_data = any(
                _mapping_get(info, _k, None) not in (None, False, 0, '')
                for _k in ('kill_mat', 'Team_kill_mat', 'team_kill_mat', 'kill_fx', 'kill_fx_id',
                           'kill_effect_id', 'kill_avatar_effect', 'kill_tip_icon_replace'))
            if _has_kill_data:
                _mapping_set(info, 'kill_effect', True)
            # v4.8: kill_effect is set UNCONDITIONALLY, as the 14 MB
            # original's PlaySkinDead* hooks did. v4.x gated it on
            # _has_kill_data (the skin's kill_mat / kill_fx / kill_effect_id
            # fields), which the device probe proved are all None for forced
            # skins - so the flag was never set and the death FX had nothing
            # to play. The richer keys collected above stay; they add detail
            # when the skin does carry them.
            _mapping_set(info, 'kill_effect', True)
            icon = _proto_get(template, 'kill_tip_icon_replace') or _proto_get(template, 'kill_tip_icon') or _proto_get(template, 'kill_icon_replace') or _proto_get(template, 'kill_icon') or skin_info.get('kill_tip_icon_replace')
            if icon:
                _mapping_set(info, 'weapon_icon', icon)
                _mapping_set(info, 'kill_tip_icon', icon)

        _force_kill_hud_skin = [None]

        def _install_kill_feed(cls):
            try:
                if cls is None:
                    return
                backup = '_actual_skin_original_push_kill_record'
                if hasattr(cls, backup):
                    return
                original_push = getattr(cls, 'PushKillRecord', None)
                if not callable(original_push):
                    return
                setattr(cls, backup, original_push)

                def PushKillRecordWithActualSkin(self, info, *args, **kwargs):
                    is_my_kill = False
                    forced_skin = 0
                    try:
                        if info is not None and sync_attrs.get('bSkinHack', False):
                            ca = None
                            _get_local = globals().get('_local_combat_avatar')
                            if callable(_get_local):
                                ca = _get_local()
                            if ca is None:
                                sp = getattr(Space, '_instance', None)
                                owner = getattr(sp, 'owner', None) if sp else None
                                ca = getattr(owner, 'combat_avatar', None) if owner else None
                            my_ids = set()
                            if ca is not None:
                                for attr in ('id', 'entity_id', 'guid', 'entityid'):
                                    value = getattr(ca, attr, None)
                                    if value is not None:
                                        my_ids.add(value)
                                        my_ids.add(str(value))
                            caster_value = None
                            for key in ('caster_id', 'killer_id', 'attacker_id', 'source_id', 'owner_id', 'caster', 'killer'):
                                caster_value = _mapping_get(info, key, None)
                                if caster_value is not None:
                                    break
                            weapon_guid = _mapping_get(info, 'weapon_guid', None)
                            current_guid = None
                            try:
                                current_weapon = ca.GetCurWeapon() if ca is not None else None
                                current_guid = getattr(current_weapon, 'guid', None)
                            except Exception:
                                pass
                            is_mine = (
                                (caster_value is not None and (caster_value in my_ids or str(caster_value) in my_ids)) or
                                (weapon_guid is not None and current_guid is not None and str(weapon_guid) == str(current_guid))
                            )
                            _weaponfx_log_once(
                                'pushkill-first',
                                '[WEAPONFX] PushKillRecord first keys=%r caster=%r my_ids=%r weapon_guid=%r current_guid=%r mine=%s'
                                % (_mapping_keys(info), caster_value, list(my_ids)[:6], weapon_guid, current_guid, is_mine))
                            if is_mine:
                                skin_id, _wc = _get_kill_skin(info)
                                if skin_id:
                                    template_id = ITEM_TO_SKIN.get(skin_id, skin_id)
                                    trace_v841 = globals().get('_v841_kill_record_trace')
                                    if callable(trace_v841):
                                        trace_v841(info, template_id, 'before-copy')
                                    _copy_skin_kill_broadcast_data(info, template_id)
                                    if callable(trace_v841):
                                        trace_v841(info, template_id, 'after-copy')
                                    _force_kill_hud_skin[0] = SKIN_TO_ITEM.get(template_id) or template_id
                                    # v8.41: seed real kill_hud_* fields from
                                    # the game's own config when available.
                                    try:
                                        enrich_v841 = globals().get('_v841_enrich_kill_config')
                                        if callable(enrich_v841):
                                            enrich_v841(info, template_id)
                                    except Exception:
                                        pass
                                    if callable(trace_v841):
                                        trace_v841(info, template_id, 'after-seed')
                                    # v10.12.3 FIX R1: additive missing-
                                    # broadcast pass AFTER the complete
                                    # copier/enrichment chain.  Empty fields
                                    # only, authentic same-family rows only,
                                    # bounded to the 15 device-logged IDs.
                                    try:
                                        kbfix = globals().get(
                                            '_fixr1_missing_broadcast')
                                        if callable(kbfix):
                                            kbfix(info, skin_id, template_id,
                                                  is_mine)
                                    except Exception:
                                        pass
                                    forced_skin = template_id
                                    is_my_kill = True
                                    _weaponfx_log_once(
                                        ('pushkill-skin', template_id),
                                        '[WEAPONFX] kill notification enriched skin=%s item=%s keys=%r'
                                        % (template_id, _force_kill_hud_skin[0], _mapping_keys(info)))
                    except Exception as e:
                        _weaponfx_log_once(('pushkill-error', repr(e)), '[WEAPONFX] PushKillRecord hook error=%r' % (e,))
                    try:
                        return original_push(self, info, *args, **kwargs)
                    finally:
                        if is_my_kill:
                            _force_kill_hud_skin[0] = None

                setattr(cls, 'PushKillRecord', PushKillRecordWithActualSkin)
            except Exception:
                pass

        _install_kill_feed(HudKillRecordComp)
        _install_kill_feed(HudKillRecordCompPC)
        _install_kill_feed(HudKillRecordCompV2)

        try:
            import gclient.gameplay.uicomponents.hud_killrecord_comp as hkrc_mod
            if not hasattr(hkrc_mod, '_orig_GetKillHudConfigForGameplay'):
                hkrc_mod._orig_GetKillHudConfigForGameplay = hkrc_mod.GetKillHudConfigForGameplay

                def _hooked_GetKillHudConfigForGameplay(guise_item_id, *args, **kwargs):
                    use_id = guise_item_id
                    forced = _force_kill_hud_skin[0]
                    if forced:
                        use_id = forced
                    return hkrc_mod._orig_GetKillHudConfigForGameplay(use_id, *args, **kwargs)

                hkrc_mod.GetKillHudConfigForGameplay = _hooked_GetKillHudConfigForGameplay
        except Exception as e:
            pass

    except Exception as e:
        pass

    try:
        from gclient.gameplay.logic_base.models.avatar_model import AvatarModel
        _optional_skin_selection = {}

        def _get_active_guise_id(info):
            try:
                sp = getattr(Space, '_instance', None)
                if not sp:
                    return None
                lo = getattr(sp, 'owner', None)
                ca = getattr(lo, 'combat_avatar', None) if lo else None
                if not ca:
                    return None
                try:
                    cur_weapon = ca.GetCurWeapon() if hasattr(ca, 'GetCurWeapon') else None
                    if cur_weapon:
                        wid = getattr(cur_weapon, 'weapon_id', None) or getattr(cur_weapon, 'equip_id', None)
                        if wid:
                            skin = _optional_skin_selection.get(wid, 0)
                            if skin:
                                return skin
                            try:
                                selected = _get_forced_weapon_skin(wid)
                                if selected:
                                    return selected
                            except Exception:
                                pass
                except Exception:
                    pass
                try:
                    wguid = info.get('weapon_guid') if isinstance(info, dict) else None
                    if wguid and hasattr(ca, 'GetWeaponCase'):
                        wc = ca.GetWeaponCase(wguid)
                        if wc:
                            guise_id = getattr(wc, 'guise_id', None) or getattr(wc, 'guise_item_id', None) or wc.__dict__.get('guise_id') or wc.__dict__.get('guise_item_id')
                            if guise_id:
                                return guise_id
                            wid = getattr(wc, 'weapon_id', 0)
                            if wid:
                                skin = _optional_skin_selection.get(wid, 0)
                                if skin:
                                    return skin
                except Exception:
                    pass
                try:
                    if hasattr(ca, 'weapon_cases') and ca.weapon_cases:
                        for wc in ca.weapon_cases.values():
                            guise_id = getattr(wc, 'guise_id', None) or getattr(wc, 'guise_item_id', None) or wc.__dict__.get('guise_id') or wc.__dict__.get('guise_item_id')
                            if guise_id:
                                return guise_id
                            wid = getattr(wc, 'weapon_id', 0)
                            if wid:
                                skin = _optional_skin_selection.get(wid, 0)
                                if skin:
                                    return skin
                except Exception:
                    pass
            except Exception:
                pass
            return None

        def _ensure_kill_effect_data(guise_id):
            # v4.8: restored to the 14 MB original's behaviour.
            #
            # The original CREATED the feature/template records when the skin
            # had none, which is the normal case for the skins this hack
            # forces (they are not owned, so the client never materialised
            # their rows). v4.x only patched records that already existed
            # ("if record is not None"), so for exactly those skins this was
            # a no-op and the kill animation had nothing to read.
            #
            # Now: create-if-missing AND patch-if-present, under both ID
            # namespaces, with the original's exact seed dict.
            if not guise_id:
                return
            template_id = ITEM_TO_SKIN.get(guise_id, guise_id)
            item_id = SKIN_TO_ITEM.get(template_id) or (WEP_SKIN_INFO.get(template_id) or {}).get('lobby_item_id') or template_id
            keys = []
            for _k in (guise_id, template_id, item_id):
                if _k and _k not in keys:
                    keys.append(_k)
            try:
                from gclient.data import item_feature_data
                data = getattr(item_feature_data, 'data', None)
                if data is not None:
                    for key in keys:
                        record = _data_get(data, key, None)
                        if record is None:
                            # original: create an empty record then set the flag
                            try:
                                if hasattr(data, '__setitem__'):
                                    data[key] = {}
                                    record = _data_get(data, key, None)
                            except Exception:
                                record = None
                        if record is not None:
                            _mapping_set(record, 'kill_effect', True)
            except Exception:
                pass
            try:
                from gclient.data import gun_skin_template_data
                data = getattr(gun_skin_template_data, 'data', None)
                if data is not None:
                    for key in keys:
                        record = _data_get(data, key, None)
                        if record is None:
                            try:
                                if hasattr(data, '__setitem__'):
                                    data[key] = {
                                        'dlc_id': None,
                                        'kill_fx': True,
                                        'die_action_attach_model_id': None,
                                        'die_action_attach_model_time': 0.0,
                                        'die_action_disappear_time': 0.0,
                                        'SpecialDieActionPose': None,
                                    }
                                    record = _data_get(data, key, None)
                            except Exception:
                                record = None
                        if record is not None and _proto_get(record, 'kill_fx', None) is None:
                            _mapping_set(record, 'kill_fx', True)
            except Exception:
                pass

        @HOOK(AvatarModel, bLog=False)
        def PlaySkinDeadAnimAndEffect(self, info, *args, **kwargs):
            try:
                if sync_attrs.get('bSkinHack', False):
                    guise_id = _get_active_guise_id(info)
                    if guise_id:
                        _ensure_kill_effect_data(guise_id)
                        try:
                            owner = getattr(self, 'owner', None)
                            if owner and hasattr(owner, 'final_kill_info'):
                                import _pickle as cPickle
                                raw_fki = owner.final_kill_info
                                if raw_fki:
                                    fki = cPickle.loads(raw_fki)
                                    if isinstance(fki, dict):
                                        _copy_skin_kill_broadcast_data(fki, guise_id)
                                        owner.final_kill_info = cPickle.dumps(fki)
                        except Exception:
                            pass
                        _copy_skin_kill_broadcast_data(info, guise_id)
            except Exception:
                pass
            return self._PlaySkinDeadAnimAndEffect(info, *args, **kwargs)

        @HOOK(AvatarModel, bLog=False)
        def PlaySkinDeadEffect(self, sfx_info, material, time_offset, info, *args, **kwargs):
            try:
                if sync_attrs.get('bSkinHack', False):
                    guise_id = _get_active_guise_id(info)
                    if guise_id:
                        _ensure_kill_effect_data(guise_id)
                        _copy_skin_kill_broadcast_data(info, guise_id)
            except Exception:
                pass
            try:
                if sync_attrs.get('bSkinHack', False):
                    guise_id = _get_active_guise_id(info)
                    if guise_id:
                        _weaponfx_log_once(
                            ('dead-effect', guise_id),
                            '[WEAPONFX] PlaySkinDeadEffect skin=%s material=%r info_keys=%r args=%r kwargs=%r'
                            % (guise_id, material, _mapping_keys(info), args, list(kwargs.keys())))
            except Exception:
                pass
            return self._PlaySkinDeadEffect(sfx_info, material, time_offset, info, *args, **kwargs)

    except Exception:
        pass

except Exception:
    if not WEP:
        WEP = {1: ['M4A1', 11100002]}
        WEP_NAMES = {1: 'M4A1'}

_stage('imports', 'ok')
_stage('weaponfx', 'start')
# WEAPONFX v2.6 - apply the selected skin's tracer / hit /
# scope-optic / kill data to live WeaponCase objects.
# v2.5 only post-processed EquipCaseFactory.Create results and
# called several refresh names that are not in the game stubs.

_weaponfx_applied = {}
_weaponfx_logged = set()
_weaponfx_tick = [0]
_weaponfx_effect_hooks_installed = [False]
_weaponfx_effect_hook_attempts = [0]

def _weaponfx_log_once(key, message):
    try:
        if key in _weaponfx_logged:
            return
        _weaponfx_logged.add(key)
        _plog(message)
    except Exception:
        pass

def _mapping_get(mapping, key, default=None):
    return _proto_get(mapping, key, default)

def _mapping_set(mapping, key, value):
    if mapping is None:
        return False
    try:
        mapping[key] = value
        return True
    except Exception:
        pass
    try:
        setter = getattr(mapping, 'setdefault', None)
        if callable(setter):
            setter(key, value)
            return True
    except Exception:
        pass
    try:
        setattr(mapping, str(key), value)
        return True
    except Exception:
        return False

def _mapping_keys(mapping, limit=40):
    try:
        return [str(k) for k, _v in _data_items(mapping)[:limit]]
    except Exception:
        return []

def _set_case_attr(case, name, value):
    if case is None or value is None:
        return False
    try:
        setattr(case, name, value)
        return True
    except Exception:
        pass
    try:
        data = getattr(case, '__dict__', None)
        if data is not None and hasattr(data, '__setitem__'):
            data[name] = value
            return True
    except Exception:
        pass
    return False

def _call_case_method(case, method_name, args=(), kwargs=None, called=None, errors=None):
    if kwargs is None:
        kwargs = {}
    try:
        fn = getattr(case, method_name, None)
        if not callable(fn):
            return False
        fn(*args, **kwargs)
        if called is not None:
            called.append(method_name)
        return True
    except Exception as e:
        if errors is not None:
            errors.append('%s=%r' % (method_name, e))
        return False

def _skin_raw_field(skin_info, *keys):
    if not skin_info:
        return None
    raw = skin_info.get('raw_effect_fields') or {}
    for key in keys:
        value = skin_info.get(key)
        if value is not None:
            return value
        value = raw.get(key)
        if value is not None:
            return value
    lower_map = {}
    try:
        for key, value in raw.items():
            lower_map.setdefault(str(key).lower(), value)
    except Exception:
        pass
    for key in keys:
        value = lower_map.get(str(key).lower())
        if value is not None:
            return value
    return None

def _resolve_skin_optic_id(equip_id, template_id, item_id, case=None):
    skin_info = WEP_SKIN_INFO.get(template_id) or {}
    optic_id = _skin_raw_field(
        skin_info, 'skin_optic_id', 'optic_id', 'reticle_id',
        'reticle_template_id', 'skin_optic_part_id')
    if optic_id:
        return optic_id

    lobby_proto = SKIN_LOBBY_PROTO.get(template_id)
    for key in ('skin_optic_id', 'optic_id', 'reticle_id', 'reticle_template_id'):
        value = _proto_get(lobby_proto, key, None)
        if value:
            return value

    try:
        gun_skin_util = _import_module('gclient.util.gun_skin_util')
        for fn_name, arg in (
            ('GetGunOpticGuiseOpticIdByGuise', template_id),
            ('GetGunOpticGuiseOpticIdByItem', item_id),
        ):
            if not arg:
                continue
            fn = getattr(gun_skin_util, fn_name, None)
            if callable(fn):
                value = fn(arg)
                if value:
                    return value
    except Exception:
        pass

    # WeaponCase component resolver needs the currently equipped optic
    # guise item + part. Try only when the case exposes those values.
    try:
        fn = getattr(case, 'GetSkinOpticIdByOpticItemId', None)
        if callable(fn) and item_id:
            part_id = None
            for attr in ('cur_optic_part_id', 'optic_part_id', 'skin_optic_part_id'):
                part_id = getattr(case, attr, None)
                if part_id:
                    break
            if part_id:
                value = fn(item_id, part_id)
                if value:
                    return value
    except Exception:
        pass

    try:
        optic_mod = _import_module('gclient.data.gun_skin_optic_data')
        data = getattr(optic_mod, 'data', None)
        for key in (template_id, item_id):
            record = _data_get(data, key, None)
            if record is not None:
                value = _proto_get(record, 'skin_optic_id', None) or _proto_get(record, 'optic_id', None) or _proto_get(record, 'id', None)
                if value:
                    return value
        # Bounded reverse scan, cached by the caller's applied-map.
        for record_id, record in _data_items(data):
            for _key, _value in _data_items(record):
                if _safe_int(_value, 0) in (template_id, item_id):
                    value = _proto_get(record, 'skin_optic_id', None) or _proto_get(record, 'optic_id', None) or record_id
                    if value:
                        return value
    except Exception:
        pass
    return None

_v815_mat_healed = set()
_v815_dlc_tried = set()
_v815_dlc_probed = [False]

def _v815_heal_skin_row(skin_id):
    """v8.15: the game arrow/missile loader (arrow.py
    LoadModelSkin) indexes gun-skin template rows directly. The
    v8.14 device crashed 46x with KeyError(gun_skin_part_mat_list)
    on rows that ship gun_skin_part_model_list but no mat list.
    Fill the missing key on the forced skin row - donor = another
    row of the same gun that carries it, else zeros matching the
    model list - so the game read succeeds. Once per skin."""
    try:
        skin_id = _safe_int(skin_id, 0)
        if not skin_id or skin_id in _v815_mat_healed:
            return
        _v815_mat_healed.add(skin_id)
        _healed = []
        for _mod_name in ('gclient.data.gun_skin_template_data',
                          'gclient.data.gun_skin_template_base_data'):
            _mod = sys.modules.get(_mod_name)
            _data = getattr(_mod, 'data', None) \
                if _mod is not None else None
            if _data is None:
                continue
            _row = _data_get(_data, skin_id, None)
            if _row is None:
                continue
            try:
                if _row.get('gun_skin_part_mat_list') is not None:
                    continue
            except Exception:
                pass
            _donor = None
            try:
                _own_gun = _proto_get(_row, 'gun_id', None)
                if _own_gun:
                    _own_gun = _safe_int(_own_gun, 0)
                    for _sid2, _row2 in _data_items(_data):
                        if (_safe_int(
                                _proto_get(_row2, 'gun_id', 0), 0)
                                == _own_gun
                                and _proto_get(
                                    _row2, 'gun_skin_part_mat_list',
                                    None) is not None):
                            _donor = _proto_get(
                                _row2, 'gun_skin_part_mat_list', None)
                            break
            except Exception:
                _donor = None
            if _donor is None:
                try:
                    _ml = _proto_get(_row,
                                     'gun_skin_part_model_list', None)
                    _donor = (0,) * (len(_ml) if _ml else 0)
                except Exception:
                    _donor = ()
            try:
                _row['gun_skin_part_mat_list'] = _donor
                _healed.append('%s:%r' % (
                    _mod_name.rsplit('.', 1)[-1],
                    _donor if not isinstance(_donor, tuple) else (
                        'len%d' % (len(_donor),))))
            except Exception:
                pass
        if _healed:
            _plog('[V815] healed template row skin=%s %r'
                  % (skin_id, _healed))
    except Exception:
        pass

def _v815_dlc_api_probe():
    """v8.15: the melee models need the game DLC download before
    they render (the per-item download ask). The v8.14 probe found
    the modules; this logs the real signatures + method names once
    so the next device log shows the exact call shape."""
    if _v815_dlc_probed[0]:
        return
    _v815_dlc_probed[0] = True
    try:
        out = []
        for _mod_name in ('gclient.framework.util.downloader',
                          'gclient.framework.util.'
                          'dlc_download_request'):
            _mod = sys.modules.get(_mod_name)
            if _mod is None:
                continue
            for _attr in ('DownloadableContentManager',
                          'DownloadContent', 'DlcDownloadRequest',
                          'DLCTask', 'Singleton'):
                _obj = getattr(_mod, _attr, None)
                if _obj is None:
                    continue
                try:
                    _sig = str(inspect.signature(
                        _obj.__init__ if isinstance(_obj, type)
                        else _obj))
                except Exception:
                    _sig = '?'
                out.append('%s.%s%s'
                           % (_mod_name.rsplit('.', 1)[-1],
                              _attr, _sig))
                if isinstance(_obj, type):
                    try:
                        out.append('  %s.methods=%r'
                                   % (_attr, sorted(
                                       _m for _m in dir(_obj)
                                       if not _m.startswith('_')
                                       and callable(getattr(
                                           _obj, _m, None)))[:40]))
                    except Exception:
                        pass
        if out:
            _plog('[V815] dlc probe %r' % (out[:24],))
    except Exception:
        pass

_v816_dlc2_tried = set()

def _v816_dlcmgr():
    """v8.16: the probe showed DownloadableContentManager has a
    classmethod instance() (plus init/Destroy on the Singleton
    base)."""
    try:
        _mod = sys.modules.get(
            'gclient.framework.util.downloader')
        _mgr = getattr(_mod, 'DownloadableContentManager',
                       None) if _mod else None
        if isinstance(_mgr, type):
            _inst = getattr(_mgr, 'instance', None)
            if callable(_inst):
                return _inst()
    except Exception:
        pass
    return None

def _v820_dlc_download_now(item_id, dlc_ids=None):
    """v8.16: per-item download with the REAL API shapes the v8.15
    probe logged: manager AutoDownloadItem(item) /
    AutoBatchDownloadByLobbyItems([items]),
    DlcDownloadRequest.instance().RequestDlc([dlc], None, dlc),
    DLCTask(dlc_ids, callback, key). Item-level first (that is
    the game's own 'download this item' path - the per-item
    replacement for the 'download all resources' prompt), then
    the batch, then the raw dlc ids. Each shape tried once per
    item, fully guarded, results logged.
    v8.20: this is now the WORKER body - callers go through
    _v816_try_dlc_download, which serializes items onto the
    staggered queue below instead of firing them all at once."""
    out = []
    try:
        mgr = _v816_dlcmgr()
        if mgr is None:
            out.append('no manager')
            return out
        _item_ok = False
        for meth, args in (
            ('AutoDownloadItem', (item_id,)),
            ('AutoBatchDownloadByLobbyItems', ([item_id],)),
        ):
            try:
                fn = getattr(mgr, meth, None)
                if not callable(fn):
                    continue
                fn(*args)
                out.append('%s ok' % (meth,))
                _item_ok = True
                break
            except Exception as _e:
                out.append('%s=%r' % (meth, _e,))
        if _item_ok:
            # the item download implies its dlc pack - asking again
            # would be a redundant second download.
            if out:
                _plog('[V816] dlc download item=%s -> %r'
                      % (item_id, out))
            return out
        req_mod = sys.modules.get(
            'gclient.framework.util.dlc_download_request')
        _req_cls = getattr(req_mod, 'DlcDownloadRequest',
                           None) if req_mod else None
        if isinstance(_req_cls, type):
            try:
                _ri = getattr(_req_cls, 'instance', None)
                _req = _ri() if callable(_ri) else None
                _rf = getattr(_req, 'RequestDlc', None)
                if callable(_rf):
                    for _dlc in (dlc_ids or ())[:3]:
                        try:
                            _rf([_dlc], None, _dlc)
                            out.append('RequestDlc(%s) ok' % (_dlc,))
                        except Exception as _e:
                            out.append('RequestDlc(%s)=%r'
                                       % (_dlc, _e,))
            except Exception as _e:
                out.append('req=%r' % (_e,))
        if out:
            _plog('[V816] dlc download item=%s dlc=%r -> %r'
                  % (item_id, list(dlc_ids or ())[:3], out))
    except Exception as _e:
        out.append('guard=%r' % (_e,))
    return out

# v8.20: THE DLC STAGGER QUEUE. The v8.19 device log showed the
# hall-entry storm: every forced skin fired its AutoDownloadItem
# in the same frame (items 41100010, 141199002, 6040000500,
# 221100008, ...) and the downloads fought for the same threads -
# that is the "small lag on FIRST lobby entry" and a growing
# chunk of the match-entry stall (49.89s v8.16 -> 73.71s v8.19).
# One worker, one item at a time, 0.45s apart, deduped by the
# existing _v816_dlc2_tried set. A ~10-item burst now spreads
# over ~4.5s of background time instead of one frozen frame.
_v820_dlc_queue = []
_v820_dlc_lock = threading.Lock()
_v820_dlc_worker_started = [False]
_V820_DLC_SPACING = 0.45

# v10.12.2-lagfix-r1: in a MATCH the only job this queue exists for is
# making an injected item's assets resident, and the game loads whatever
# weapon the player actually holds on its own.  Firing AutoDownloadItem
# between ticks while the player is picking a gun up only competes for the
# same resource requests - the r1 log shows it firing on every single
# pickup ('dlc queue item=550040055 waited=0.41s ... AutoDownloadItem ok',
# then 5100390134, 510010117, 5100380147 - one per weapon swap).  Drop the
# job instead of queueing it there; the lobby path (where resource
# availability actually decides whether a list/preview renders) is unchanged.
def _v820_dlc_match_skip(item_id):
    try:
        if _hero_scene_stable() != 'match':
            return False
        _plog('[V820] dlc skipped item=%s reason=match (game owns weapon '
              'resource load in-match)' % (item_id,))
        return True
    except Exception:
        return False

def _v820_dlc_worker():
    while True:
        try:
            time.sleep(_V820_DLC_SPACING)
            with _v820_dlc_lock:
                if not _v820_dlc_queue:
                    _job = None
                else:
                    _job = _v820_dlc_queue.pop(0)
            if _job is None:
                continue
            _item, _dlcs, _queued_at = _job
            _waited = time.time() - _queued_at
            try:
                _res = _v820_dlc_download_now(_item, _dlcs)
            except Exception:
                _res = ['worker-guard']
            with _v820_dlc_lock:
                _depth = len(_v820_dlc_queue)
            _plog('[V820] dlc queue item=%s waited=%.2fs '
                  'depth=%d res=%r'
                  % (_item, _waited, _depth, _res[:2]))
        except Exception:
            time.sleep(1.0)

def _v820_dlc_enqueue(item_id, dlc_ids):
    try:
        with _v820_dlc_lock:
            _v820_dlc_queue.append((item_id, list(dlc_ids or ()),
                                    time.time()))
            _depth = len(_v820_dlc_queue)
        if not _v820_dlc_worker_started[0]:
            _v820_dlc_worker_started[0] = True
            threading.Thread(target=_v820_dlc_worker,
                             daemon=True).start()
        return _depth
    except Exception:
        return -1

def _v816_try_dlc_download(item_id, dlc_ids=None):
    """v8.20: the entry point - dedupes exactly like v8.16 did
    (the _v816_dlc2_tried set), then hands the item to the
    staggered background queue instead of downloading inline.
    The download still happens, just not all at once."""
    try:
        item_id = _safe_int(item_id, 0)
        if not item_id:
            return []
        key = (item_id, tuple(dlc_ids or ()))
        if key in _v816_dlc2_tried:
            return []
        if _v820_dlc_match_skip(item_id):
            _v816_dlc2_tried.add(key)
            return ['match-skip']
        _v816_dlc2_tried.add(key)
        _depth = _v820_dlc_enqueue(item_id, dlc_ids)
        if _depth >= 0:
            _plog('[V820] dlc queued item=%s depth=%d'
                  % (item_id, _depth))
            return ['queued']
        # queue broken - fall back to the inline download
        return _v820_dlc_download_now(item_id, dlc_ids)
    except Exception:
        return []

def _v815_try_dlc_call(dlc_id):
    """Guarded best-effort per-item download: the module-level
    DownloadContent entry point, else a download-named method on
    the manager singleton. Everything is wrapped and reported; the
    probe above tells the next log whether the shape was right."""
    tries = []
    _fn_ok = False
    try:
        _mod = sys.modules.get(
            'gclient.framework.util.downloader')
        if _mod is not None:
            _fn = getattr(_mod, 'DownloadContent', None)
            if callable(_fn) and not isinstance(_fn, type):
                _nreq = 1
                try:
                    _sig = inspect.signature(_fn)
                    _nreq = len([
                        p for p in _sig.parameters.values()
                        if p.default is inspect.Parameter.empty
                        and p.kind in (
                            inspect.Parameter.POSITIONAL_ONLY,
                            inspect.Parameter.POSITIONAL_OR_KEYWORD)])
                except Exception:
                    pass
                if _nreq <= 1:
                    try:
                        if _nreq == 0:
                            _fn()
                        else:
                            _fn(dlc_id)
                        tries.append('DownloadContent ok')
                        _fn_ok = True
                    except Exception as _e:
                        tries.append('DownloadContent=%r' % (_e,))
            _mgr = getattr(_mod, 'DownloadableContentManager',
                           None)
            if isinstance(_mgr, type) and not _fn_ok:
                _inst = None
                for _acc in ('instance', 'Instance',
                             'GetInstance', 'GetInstancePtr'):
                    try:
                        _f = getattr(_mgr, _acc, None)
                        if callable(_f):
                            _cand = _f()
                            if _cand is not None:
                                _inst = _cand
                                tries.append('inst via %s' % (_acc,))
                                break
                    except Exception:
                        continue
                if _inst is None:
                    try:
                        _sing = getattr(_mod, 'Singleton', None)
                        if callable(_sing) \
                                and not isinstance(_sing, type):
                            _cand = _sing()
                            if _cand is not None:
                                _inst = _cand
                                tries.append('inst via Singleton()')
                    except Exception:
                        pass
                if _inst is not None:
                    for _mname in sorted(dir(_inst)):
                        if _mname.startswith('_') \
                                or 'download' not in _mname.lower():
                            continue
                        _mf = getattr(_inst, _mname, None)
                        if not callable(_mf):
                            continue
                        _nreq2 = 1
                        _npar2 = 1
                        try:
                            _sig2 = inspect.signature(_mf)
                            _params2 = [
                                p for p in _sig2.parameters.values()
                                if p.kind in (
                                    inspect.Parameter.POSITIONAL_ONLY,
                                    inspect.Parameter.
                                    POSITIONAL_OR_KEYWORD)]
                            _npar2 = len(_params2)
                            _nreq2 = len([
                                p for p in _params2
                                if p.default is
                                inspect.Parameter.empty])
                        except Exception:
                            pass
                        if _nreq2 > 1 or _npar2 > 2:
                            continue
                        try:
                            _mf(dlc_id)
                            tries.append('%s(%s) ok'
                                          % (_mname, dlc_id))
                        except Exception as _e:
                            tries.append('%s=%r' % (_mname, _e,))
                        break
    except Exception as _e:
        tries.append('guard=%r' % (_e,))
    if not tries:
        tries.append('no entry point found')
    return tries

def _v815_maybe_download_melee(equip_id, skin_id):
    """v8.15: best-effort per-item DLC download for a forced MELEE
    skin. The skin template row carries dlc_id / dlc_pack_ids (the
    v8.14 FXROW proved the fields exist). Only the ids the game
    itself associates with the skin are ever requested, each once,
    fully guarded and logged."""
    try:
        if not equip_id or not skin_id:
            return
        _melee_ids = globals().get('WEP_MELEE_IDS') or {}
        if equip_id not in _melee_ids:
            return
        _row = None
        for _mod_name in ('gclient.data.gun_skin_template_data',
                          'gclient.data.gun_skin_template_base_data'):
            _mod = sys.modules.get(_mod_name)
            if _mod is None:
                continue
            _row = _data_get(getattr(_mod, 'data', None),
                             skin_id, None)
            if _row is not None:
                break
        if _row is None:
            return
        _dlc_ids = []
        for _f in ('dlc_id', 'dlc_pack_ids'):
            _v = _proto_get(_row, _f, None)
            if _v is None:
                continue
            if isinstance(_v, (list, tuple)):
                _dlc_ids.extend(_safe_int(_x, 0) for _x in _v)
            else:
                _iv = _safe_int(_v, 0)
                if _iv:
                    _dlc_ids.append(_iv)
        _dlc_ids = [d for d in _dlc_ids if d]
        if not _dlc_ids:
            if ('nodlc', skin_id) not in _v815_dlc_tried:
                _v815_dlc_tried.add(('nodlc', skin_id))
                _plog('[V815] melee skin=%s carries no dlc ids on '
                      'its row' % (skin_id,))
            return
        _v815_dlc_api_probe()
        for _dlc in _dlc_ids[:3]:
            if ('dlc', _dlc) in _v815_dlc_tried:
                continue
            _v815_dlc_tried.add(('dlc', _dlc))
            _res = _v815_try_dlc_call(_dlc)
            _plog('[V815] melee dlc attempt skin=%s dlc=%s -> %r'
                  % (skin_id, _dlc, _res))
    except Exception:
        pass

# v8.21: THE v7.30 WEAPON-SKIN RESTORE.
# Deleted here (owner directive, v8.20 log evidence): the v8.18
# melee guise retry (failed on MeleeCase.is_in_combat - the heal
# never ran on the retried case), the v8.18 profile-weapon apply
# wraps, and the v8.20 GetActualSkinItemId "resolver" (WRONG
# METHOD: the v8.20 log proved it resolves the HERO skin - zero
# overrides all session; the v8.17 showroom wrap already owns it
# for hero skins). The apply core below is the original v7.30R26
# body, verbatim.

_v820_profile_painted = {}
# v8.21: (timestamp, [ctrl objects]) - filled by _striker_live_dolls'
# single walk, consumed by _v820_profile_paint so a paint pass pays
# for ONE gc walk instead of two.
_v820_ctrl_stash = [(0.0, [])]
# v8.22: live-object REGISTRIES. The v8.21 device log showed every
# paint pass paying 2-3 FULL gc walks (~300k objects each, 2.3-9.6 s
# per pass, the retry burst re-running them every 3 s) just to
# rediscover the same few dolls/controllers. The registers are filled
# for free by the hooks that already touch these objects (weapon
# adds, shows, model owners); the gc walk stays as the cold-start
# fallback when a register is empty.
_striker_doll_reg = []      # weakrefs: live Doll-family objects
_v820_ctrl_reg = []         # weakrefs: HeroSelectModelCtrl /
                            # PersonalHomepageModelCtrl
# v8.22 walk markers: a register warmed this scene is authoritative
# (no walk); an EMPTY register re-walks on the retry cadence but at
# most once per 5 s (the v8.21 log: retry bursts re-walked ~300k
# objects every 3 s while nothing was live yet); a scene change
# re-walks once so the new scene's un-noted objects are caught.
_striker_doll_walk_at = [0.0]
_striker_doll_walk_scene = [None]
_v820_ctrl_walk_scene = [None]

def _reg_live(reg, bound=64):
    """Live objects from a weakref register; dead refs pruned."""
    out = []
    dead = []
    try:
        for w in reg:
            try:
                o = w() if callable(w) else w
            except Exception:
                o = None
            if o is None:
                dead.append(w)
            else:
                out.append(o)
        for w in dead:
            try:
                reg.remove(w)
            except Exception:
                pass
    except Exception:
        pass
    return out[:bound]

def _striker_doll_note(obj):
    """v8.22: remember a live Doll-family object (deduped, capped)."""
    try:
        if obj is None:
            return
        if type(obj).__name__ not in ('Doll', 'DollLike',
                                      'CalculationDoll',
                                      'BigHeadCalculationDoll'):
            return
        for w in _striker_doll_reg:
            try:
                if w() is obj:
                    return
            except Exception:
                pass
        import weakref as _wr
        _striker_doll_reg.append(_wr.ref(obj))
        if len(_striker_doll_reg) > 64:
            del _striker_doll_reg[:-64]
    except Exception:
        pass

def _v820_ctrl_note(obj):
    """v8.22: remember a live profile controller (deduped, capped).
    v8.34: the one-shot-paint trigger now fires for EVERY weapon
    build through a known ctrl too - the game REUSES the ctrl object
    when the profile page reopens, so the v8.33 first-note-only
    trigger went silent after the first open."""
    try:
        if obj is None:
            return
        if type(obj).__name__ not in ('HeroSelectModelCtrl',
                                      'PersonalHomepageModelCtrl'):
            return
        _known834 = False
        for w in _v820_ctrl_reg:
            try:
                if w() is obj:
                    _known834 = True
                    break
            except Exception:
                pass
        if not _known834:
            import weakref as _wr
            _v820_ctrl_reg.append(_wr.ref(obj))
            if len(_v820_ctrl_reg) > 32:
                del _v820_ctrl_reg[:-32]
        # v8.33: a NEW controller coming alive IS the profile page
        # opening (or the showroom) - the game builds its weapon via
        # AddWeaponByEquipId and that call is what noted this object.
        # The paint passes had NO trigger on profile-open, so the
        # profile always showed the default striker. Schedule the
        # one-shot paint exactly like the game's Load hook does
        # (deferred thread - never paint on the game thread, v8.06).
        try:
            if (not _v8_dispatch_pending[0]
                    and not _v8_paint_once_active[0]
                    and sync_attrs.get('bHeroSkinHack', False)):
                _v8_dispatch_pending[0] = True
                _herofx_note(
                    'v8-dispatch',
                    '[V8] ctrl alive -> one-shot paint scheduled')

                def _defer_ctrl(_src='ctrl-alive'):
                    try:
                        time.sleep(0.35)
                        _rfn = globals().get('_striker_lobby_refresh')
                        if callable(_rfn):
                            _rfn(_src)
                    except Exception:
                        pass
                    finally:
                        _v8_dispatch_pending[0] = False
                threading.Thread(target=_defer_ctrl,
                                 daemon=True).start()
        except Exception:
            pass
    except Exception:
        pass

def _v820_display_objects(bound=8):
    """v8.29: profile controllers come from the shared one-sweep
    collector; the separate walk was one of the three lobby stalls."""
    try:
        _h, _d, ctrls = _striker_collect_scene_objects()
        if ctrls:
            return ctrls[:bound]
    except Exception:
        pass
    return _reg_live(_v820_ctrl_reg, bound)

def _v820_profile_paint():
    """v8.20: the PROFILE page striker. The personal-homepage model
    controller is a HeroSelectModelCtrl with the SAME
    ShowHeroSkinModel channel the lobby doll paint drives - it was
    simply never in the paint walk. Paint it exactly like a doll
    (sticky, throttled, bounded to 2 per pass)."""
    n = 0
    try:
        gf = globals().get('_get_forced_skin_proto')
        if not callable(gf):
            return 0
        if not (sync_attrs.get('bHeroSkinHack', False)):
            return 0
        _show = globals().get('_striker_show_on_doll')
        if not callable(_show):
            return 0
        # v8.22: REGISTER first (the showroom weapon hooks note the
        # controllers exactly when they are alive and displaying),
        # the v8.21 stash from the doll walk rides along when fresh,
        # and ONE bounded walk per scene entry catches controllers
        # our hooks never touched (cold start / pre-injection) - the
        # retry burst NEVER walks.
        _objs = []
        try:
            _skey = _scene_at[0]
        except Exception:
            _skey = None
        try:
            _objs = list(_reg_live(_v820_ctrl_reg))
        except Exception:
            _objs = []
        try:
            _ts, _st = _v820_ctrl_stash[0]
            if time.time() - _ts < 2.0:
                for _c in _st:
                    _v820_ctrl_note(_c)
        except Exception:
            pass
        if _v820_ctrl_walk_scene[0] != _skey:
            _v820_ctrl_walk_scene[0] = _skey
            # v8.23: a FRESH NON-EMPTY stash means the doll walk just
            # ran and found the controllers - skip this scene-entry
            # walk (a fresh-but-EMPTY stash still walks: nothing was
            # found and the ctrls may predate our hooks).
            _stash_ok = False
            try:
                _ts2, _st2 = _v820_ctrl_stash[0]
                if time.time() - _ts2 < 2.0 and _st2:
                    _stash_ok = True
            except Exception:
                pass
            if not _stash_ok:
                try:
                    for _c in _v820_display_objects():
                        _v820_ctrl_note(_c)
                    _objs = list(_reg_live(_v820_ctrl_reg)) or _objs
                except Exception:
                    pass
        if not _objs:
            try:
                _ts, _st = _v820_ctrl_stash[0]
                if time.time() - _ts < 2.0:
                    _objs = list(_st)
            except Exception:
                _objs = []
        for obj in _objs:
            if type(obj).__name__ not in ('HeroSelectModelCtrl',
                                          'PersonalHomepageModelCtrl'):
                continue
            try:
                _v820_ctrl_note(obj)
            except Exception:
                pass
            key = id(obj)
            if _v820_profile_painted.get(key) \
                    == (_hero_apply_sig[0], _v8_paint_hero[0]):
                continue
            try:
                hid = obj.GetHeroId()
            except Exception:
                hid = None
            if not hid:
                hid = globals().get('_hero_id_deep')(obj) \
                    if callable(globals().get('_hero_id_deep')) \
                    else None
            # v8.34: the profile ctrl carries NO hero id of its own -
            # the profile page shows the CURRENT striker by definition
            # (the v8.33 log: homepage ctrl noted + weapon built, but
            # hid=None -> proto=None -> never painted).
            if not hid:
                hid = _v8_paint_hero[0] or None
            # v8.34: PersonalHomepageModelCtrl has no ShowModel of its
            # own - resolve the doll/model it drives (one attribute
            # level, bounded) and paint THAT.
            _tgt = obj
            try:
                if not callable(getattr(obj, 'ShowHeroSkinModel', None)) \
                        and not callable(getattr(obj, 'ShowDisplayModel',
                                                 None)):
                    for _an, _av in list(vars(obj).items())[:12]:
                        try:
                            if callable(getattr(_av, 'ShowHeroSkinModel',
                                                None)) \
                                    or callable(getattr(
                                        _av, 'ShowDisplayModel', None)):
                                _tgt = _av
                                _herofx_note(
                                    'v834-profile',
                                    '[V834] profile target via ctrl '
                                    'attr %r' % (_an,))
                                break
                        except Exception:
                            continue
            except Exception:
                pass
            proto = gf(hid) if hid else None
            if proto and _show(_tgt, proto, sticky=True):
                _v820_profile_painted[key] = \
                    (_hero_apply_sig[0], _v8_paint_hero[0])
                n += 1
                if n >= 2:
                    break
        if len(_v820_profile_painted) > 32:
            try:
                _v820_profile_painted.clear()
            except Exception:
                pass
    except Exception:
        pass
    return n

def _apply_weapon_case_skin_core(case, equip_id, forced_skin, reason='apply', force=False):
    _v826_apply_t0 = time.time()
    if case is None or not forced_skin or not sync_attrs.get('bSkinHack', False):
        return False
    equip_id = _safe_int(equip_id, 0)
    if not equip_id:
        try:
            equip_id = _safe_int(getattr(case, 'equip_id', 0) or getattr(case, 'weapon_id', 0), 0)
        except Exception:
            equip_id = 0
    apply_key = (id(case), equip_id, forced_skin)
    if not force and _weaponfx_applied.get(id(case)) == (equip_id, forced_skin):
        return True

    skin_info = WEP_SKIN_INFO.get(forced_skin) or {}
    item_id = SKIN_TO_ITEM.get(forced_skin) or skin_info.get('lobby_item_id') or forced_skin
    optic_id = _resolve_skin_optic_id(equip_id, forced_skin, item_id, case)
    called = []
    errors = []

    # Distinct ID namespaces: template/guise template vs lobby item.
    for attr_name, attr_val in (
        ('_selected_skin_id', forced_skin),
        ('_treacky_skin_template_id', forced_skin),
        ('_treacky_skin_item_id', item_id),
        ('skin_id', forced_skin),
        ('guise_id', forced_skin),
        ('guise_template_id', forced_skin),
        ('skin_template_id', forced_skin),
        ('guise_item_id', item_id),
        ('skin_item_id', item_id),
        ('skin_optic_id', optic_id),
        ('show_guise_bullet_trace', True),
        ('show_guise_hit_effect', True),
        ('show_hit_effect', True),
        ('upgrade_level', 10),
    ):
        _set_case_attr(case, attr_name, attr_val)

    # Mirror every captured effect-like template field onto the case.
    # Ballistic/hit code reads several of these from the active case.
    try:
        for _key, _value in (skin_info.get('raw_effect_fields') or {}).items():
            _set_case_attr(case, str(_key), _value)
        for _key in (
            'effect_id', 'effect_path', 'optic_b_fx', 'optic_b_fx_path',
            'kill_mat', 'team_kill_mat', 'kill_mat_start_time',
            'team_kill_mat_start_time', 'kill_team_extra_model_id',
            'kill_team_extra_hexie_model_id', 'kill_tip_icon_replace',
            'fps_tracer_bullet_id', 'fps_adstracer_bullet_id',
            'tps_tracer_bullet_id', 'fps_simple_tracer_bullet_id',
            'extra_ballistic_tracer_bullet_id',
        ):
            if skin_info.get(_key) is not None:
                _set_case_attr(case, _key, skin_info.get(_key))
    except Exception:
        pass

    _call_case_method(case, 'ClearGuiseItemCache', called=called, errors=errors)

    # Real WeaponCase signature from device diag:
    # ChangeWeaponSkin(skin_id, data_changed=True, force_refresh=False).
    # v2.6 left force_refresh=False, so tracer/scope/hit data stayed on
    # the previously created case. Force the refresh explicitly.
    _change_skin_done = False
    try:
        _change_fn = getattr(case, 'ChangeWeaponSkin', None)
        if callable(_change_fn):
            try:
                _params = inspect.signature(_change_fn).parameters
            except Exception:
                _params = {}
            if 'force_refresh' in _params:
                _change_skin_done = _call_case_method(
                    case, 'ChangeWeaponSkin', (forced_skin,),
                    {'data_changed': True, 'force_refresh': True}, called, errors)
            if not _change_skin_done:
                _change_skin_done = _call_case_method(case, 'ChangeWeaponSkin', (forced_skin,), called=called, errors=errors)
    except Exception:
        pass
    if not _change_skin_done:
        _call_case_method(case, 'ChangeWeaponSkin', (forced_skin, True), called=called, errors=errors)

    # Guise change: prefer the mapped lobby item for guise_item_id.
    if hasattr(case, 'ChangeWeaponGuise'):
        done = _call_case_method(
            case, 'ChangeWeaponGuise', (forced_skin,),
            {'guise_item_id': item_id}, called, errors)
        if not done:
            _call_case_method(case, 'ChangeWeaponGuise', (forced_skin,), called=called, errors=errors)

    if optic_id:
        for method_name in ('ChangeWeaponOpticReticle', 'ChangeOpticReticle', 'SetOpticReticle', 'RefreshOpticReticle'):
            if _call_case_method(case, method_name, (optic_id,), called=called, errors=errors):
                break

    # Real WeaponGuiseComponent / WeaponSkinComponent methods from the
    # game stubs, plus the legacy names as harmless fallbacks.
    _call_case_method(case, 'InitGuiseIllusion', called=called, errors=errors)
    if not _call_case_method(case, 'WeaponBodyIllusion', (True,), called=called, errors=errors):
        _call_case_method(case, 'WeaponBodyIllusion', (False,), called=called, errors=errors)
    _call_case_method(case, 'RefreshIllusionEffect', called=called, errors=errors)
    _call_case_method(case, 'ShowWeaponBodyEffectVisible', (True,), called=called, errors=errors)
    _call_case_method(case, 'ShowWeaponAdsSfxVisible', (True,), called=called, errors=errors)
    if not _call_case_method(case, 'LoadModelSkin', (forced_skin,), {'is_init': False, 'start_load': True}, called, errors):
        _call_case_method(case, 'LoadModelSkin', (forced_skin,), called=called, errors=errors)
    _call_case_method(case, 'RefreshModelSkin', called=called, errors=errors)
    _call_case_method(case, 'PostprocessPerformance', called=called, errors=errors)
    _call_case_method(case, 'PostprocessMeleePerformance', called=called, errors=errors)
    # Device diag: RefreshFireSfxId(guise_template_data, guise_item_id).
    try:
        _template_record = None
        _get_skin_data_fn = globals().get('_get_skin_data')
        if callable(_get_skin_data_fn):
            _template_record, _feature_record = _get_skin_data_fn(forced_skin)
        if _template_record is None:
            _gst_mod = _import_module('gclient.data.gun_skin_template_data')
            _template_record = _data_get(getattr(_gst_mod, 'data', None), forced_skin, None)
        if _template_record is not None:
            _call_case_method(case, 'RefreshFireSfxId', (_template_record, item_id), called=called, errors=errors)
    except Exception as _e:
        errors.append('RefreshFireSfxId(resolve)=%r' % (_e,))
    for method_name in (
        'RefreshGuiseEffect', 'RefreshGuise3PEffectInCombat',
        'RefreshRacerForChangeGuise',
        'RefreshFireSfxIdForGunPart', 'RefreshKillCounterForChangeGuise',
    ):
        _call_case_method(case, method_name, called=called, errors=errors)

    _weaponfx_applied[id(case)] = (equip_id, forced_skin)
    _weaponfx_log_once(
        ('apply', equip_id, forced_skin),
        '[WEAPONFX] apply ms=%.0f reason=%s equip=%s skin=%s item=%s optic=%r '
        'tracer=%r ads_tracer=%r kill_mat=%r raw_keys=%r called=%r errors=%r'
        % (1000.0 * (time.time() - _v826_apply_t0), reason, equip_id, forced_skin, item_id, optic_id,
           skin_info.get('fps_tracer_bullet_id'),
           skin_info.get('fps_adstracer_bullet_id'),
           skin_info.get('kill_mat'),
           sorted((skin_info.get('raw_effect_fields') or {}).keys())[:24],
           called, errors[:6]))
    return True

# ---- v4.7 gate instrumentation (behaviour-preserving) -------------------
# The v4.2 body above stays byte-identical on purpose: this wrapper only
# reports WHY it is about to bail, then delegates unchanged.

def _weaponfx_skip(reason, equip_id=None, forced_skin=None):
    # A silent False here is why "nothing happens" was impossible to see in
    # the field: the whole apply chain (ChangeWeaponSkin, ChangeWeaponGuise,
    # LoadModelSkin, illusion refresh, optic reticle) is skipped before it
    # starts. Log each distinct reason once so the next log names it.
    _key = (reason, str(equip_id), str(forced_skin))
    if _key in _weaponfx_skip_seen:
        return
    _weaponfx_skip_seen.add(_key)
    _plog('[WEAPONFX] SKIP reason=%s equip=%r skin=%r bSkinHack=%r bForceFX=%r'
          % (reason, equip_id, forced_skin,
             sync_attrs.get('bSkinHack'), sync_attrs.get('bForceFX')))

_weaponfx_skip_seen = set()
