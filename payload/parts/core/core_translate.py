# RUNTIME NAME TRANSLATOR (v4.7)
# The client ships NO localized skin names: gun_skin_template_data
# rows carry a hardcoded CJK 'skin_name' literal, gclient.lang has no
# *SKIN*/*GUN* keys at all, and lobby_item_data lookups come back
# empty on vc163. So the only way to show English is to translate
# the strings ourselves at load time.
#
# This is a CLOSED vocabulary: 1,172 distinct name strings in the live
# catalog are built from exactly 545 distinct CJK/ASCII segments, so
# a segment dictionary gives 100%% coverage with no MT at runtime.
# Segment order matters: longest match wins, so compounds such as
# 'HANK指挥战车' beats the shorter pieces inside it.
#
# Overrides: drop levi_names.json next to the game's files dir
# (or /sdcard/levi_names.json) as {"CJK or full name": "English"}
# and it is merged over this table at startup - no rebuild needed.
_NAME_SEGMENTS = {
    '占位': 'Placeholder',
    '至臻': 'Zenith',
    '荣耀': 'Glory',
    '墨冰': 'Inkfrost',
    '地狱犬': 'Cerberus',
    '熔岩': 'Lava',
    '嗜血狂徒': 'Bloodthirsty',
    '宿命钟摆': 'Doom Pendulum',
    '毒液': 'Venom',
    '鬼面冥具': 'Ghostface Shroud',
    '暗潮': 'Undertow',
    '失落世界': 'Lost World',
    '占位测试': 'Placeholder Test',
    '末磐': 'Last Bastion',
    '盘盘': 'Panpan',
    '落日余晖': 'Afterglow',
    '黎明': 'Dawn',
    '东万联动占位': 'Tokyo Revengers Crossover Placeholder',
    '至高天': 'Empyrean',
    '绿龙': 'Green Dragon',
    '苍穹': 'Firmament',
    '龙与地下城': 'Dungeons & Dragons',
    '深渊': 'Abyss',
    '复合弓': 'Compound Bow',
    '寂灭': 'Nirvana',
    '血晶': 'Blood Crystal',
    '探索者': 'Explorer',
    '电子凤凰': 'Cyber Phoenix',
    '七大罪占位': 'Seven Deadly Sins Placeholder',
    '太空死灵': 'Space Necron',
    '子弹计数': 'Bullet Counter',
    '幽海梦蓝': 'Abyssal Dream Blue',
    '终末': 'The End',
    '世界杯': 'World Cup',
    '死神占位': 'Reaper Placeholder',
    '虚空龙': 'Void Dragon',
    '蝴蝶刀': 'Butterfly Knife',
    '逐星': 'Star Chaser',
    '量子矩阵': 'Quantum Matrix',
    '黑金': 'Black Gold',
    '低级': 'Low Grade',
    '功勋战士': 'Merited Warrior',
    '噩梦缠绕': 'Nightmare Coil',
    '天锁斩月': 'Heavenly Chain Zangetsu',
    '御灵炽空': 'Spirit Warden Blaze Sky',
    '德鲁伊占位': 'Druid Placeholder',
    '暗夜紫魅': 'Nightshade Violet',
    '毒液4占位': 'Venom 4 Placeholder',
    '深海之触': 'Touch of the Deep',
    '炽岩之心': 'Heart of Molten Rock',
    '电子恶魔': 'Cyber Demon',
    '碧霄龙霆': 'Azure Dragon Thunder',
    '空间宝石': 'Space Gem',
    '赤蝎蚀烬': 'Crimson Scorpion Ember',
    '铱芒': 'Iridium Glow',
    '骸骨南瓜': 'Skeleton Pumpkin',
    'V7驾驶舱占位': 'V7 Cockpit Placeholder',
    '七大罪联动占位': 'Seven Deadly Sins Crossover Placeholder',
    '丛林探险': 'Jungle Expedition',
    '云烟缥缈': 'Drifting Mist',
    '亡灵占位': 'Undead Placeholder',
    '亡灵节': 'Day of the Dead',
    '光夜双生': 'Twin of Light and Night',
    '几何分色': 'Geometric Color Split',
    '双刀': 'Twin Blades',
    '嘻哈死神': 'Hip-Hop Reaper',
    '圣骑': 'Paladin',
    '圣骸遗枪': 'Sacred Relic Lance',
    '基础款': 'Basic',
    '天工墨甲': 'Heavenly Ink Armor',
    '巫妖王占位': 'Lich King Placeholder',
    '幽冥使者': 'Nether Envoy',
    '幽灵船': 'Ghost Ship',
    '斩魄刀': 'Zanpakuto',
    '无尽空刃': 'Endless Void Blade',
    '旧日低语': 'Whispers of the Old Days',
    '普罗米修斯占位': 'Prometheus Placeholder',
    '暗夜凶兽': 'Night Beast',
    '月光之城': 'City of Moonlight',
    '朽木露琪亚': 'Rukia Kuchiki',
    '棱晶': 'Prism',
    '欢乐祝福': 'Joyful Blessing',
    '武士刀': 'Katana',
    '死星占位': 'Death Star Placeholder',
    '毒液3占位': 'Venom 3 Placeholder',
    '水族馆': 'Aquarium',
    '炼狱伤痕': 'Purgatory Scar',
    '电锯枪占位': 'Chainsaw Gun Placeholder',
    '硬质化结晶': 'Hardened Crystal',
    '碎影': 'Shattered Shadow',
    '科技鹰球星占位': 'Tech Eagle Star Placeholder',
    '紫霄神机': 'Violet Sky Divine Engine',
    '繁星': 'Starfield',
    '红龙': 'Red Dragon',
    '蝮蛇': 'Viper',
    '豹纹': 'Leopard',
    '量子镀层': 'Quantum Plating',
    '雕花': 'Engraved',
    '高级枪身': 'Advanced Body',
    'EMT新': 'EMT New',
    '丈八蛇矛占位': 'Zhangba Serpent Spear Placeholder',
    '低级枪身+低级机瞄': 'Low Grade Body + Low Grade Sight',
    '低阶+检视': 'Low Tier + Inspect',
    '堕落之触': 'Touch of Corruption',
    '多边形': 'Polygon',
    '天启之器': 'Instrument of Apocalypse',
    '天堂': 'Paradise',
    '恶灵骑士': 'Ghost Rider',
    '摇滚': 'Rock',
    '星防巨炮': 'Star Defense Cannon',
    '樱花': 'Sakura',
    '橙味风暴': 'Orange Storm',
    '海神占位': 'Poseidon Placeholder',
    '涂鸦': 'Graffiti',
    '潮汐': 'Tide',
    '燃烧军团': 'Burning Legion',
    '神思测算': 'Mind Reading',
    '科技钓鱼': 'Tech Fishing',
    '立体机动占位': 'Omni-Directional Mobility Placeholder',
    '红黑自发光': 'Red-Black Glow',
    '网络骇客': 'Netrunner',
    '至臻款': 'Zenith Edition',
    '萨满占位': 'Shaman Placeholder',
    '虎纹': 'Tiger',
    '警戒线': 'Cordon Line',
    '量子蜂巢': 'Quantum Hive',
    '镰刀': 'Scythe',
    '闪爆': 'Flash Burst',
    '雷霆万钧': 'Thunderclap',
    '霓虹': 'Neon',
    '霸气外露': 'Domineering',
    '青黛': 'Indigo',
    '马头': 'Horsehead',
    '高级机瞄+击杀计数': 'Advanced Sight + Kill Counter',
    '高级检视': 'Advanced Inspect',
    '鬼影迷踪': 'Phantom Trace',
    '鹰翼': 'Eagle Wing',
    '黑客帝国': 'The Matrix',
    '龙卷': 'Tornado',
    'DJ调音占位': 'DJ Tuning Placeholder',
    '世界杯占位': 'World Cup Placeholder',
    '丛林游侠': 'Jungle Ranger',
    '九尾焚天': 'Nine-Tail Skyburn',
    '云境': 'Cloud Realm',
    '亡灵绽放': 'Undead Bloom',
    '伊丽莎白': 'Elizabeth',
    '低配版外观': 'Low-Spec Appearance',
    '低阶': 'Low Tier',
    '僵尸血怒': 'Zombie Blood Rage',
    '光剑': 'Lightsaber',
    '光辉': 'Radiance',
    '兽之巨人': 'Beast Titan',
    '击杀特效': 'Kill Effect',
    '加速门': 'Boost Gate',
    '占位Blast': 'Placeholder Blast',
    '双龙': 'Twin Dragons',
    '周年庆': 'Anniversary',
    '圣裁': 'Divine Verdict',
    '地狱使者': 'Hell Envoy',
    '埃及占位': 'Egypt Placeholder',
    '埼玉': 'Saitama',
    '夜袭': 'Night Raid',
    '天穹神临': 'Divine Descent',
    '奇点': 'Singularity',
    '奇珍异兽': 'Rare Beast',
    '小丑': 'Joker',
    '巨人联动占位': 'Titan Crossover Placeholder',
    '废墟': 'Ruins',
    '怒火': 'Wrath',
    '惊吓盒': 'Jack-in-the-Box',
    '拳刃': 'Fist Blade',
    '放射性': 'Radioactive',
    '斩月红': 'Zangetsu Red',
    '斩月蓝': 'Zangetsu Blue',
    '无敌的mikey': 'Invincible Mikey',
    '无检视': 'No Inspect',
    '日式风情': 'Japanese Style',
    '时蚀棱镜': 'Time-Eaten Prism',
    '明月终裁': 'Moonlight Verdict',
    '春日花语': 'Spring Blossom',
    '暗月契约': 'Dark Moon Pact',
    '暗焰幽魂': 'Dark Flame Wraith',
    '月蚀': 'Eclipse',
    '未来科技': 'Future Tech',
    '杰诺斯': 'Genos',
    '松野千冬': 'Matsuno Chifuyu',
    '松野千冬双生': 'Matsuno Chifuyu Twin',
    '梦幻泡影': 'Illusory Bubble',
    '检视动画': 'Inspect Animation',
    '武士道': 'Bushido',
    '毁灭协议': 'Doom Protocol',
    '毒液2占位': 'Venom 2 Placeholder',
    '毒液占位': 'Venom Placeholder',
    '永昼行者': 'Everday Walker',
    '流炎狐迹': 'Flowing Flame Fox Trace',
    '浮金守护': 'Gilded Guardian',
    '火': 'Fire',
    '灰狂之蛇': 'Grey Mad Serpent',
    '灵狐': 'Spirit Fox',
    '炽焰之心': 'Heart of Blaze',
    '热力冲击': 'Heat Impact',
    '焚心绽放': 'Burning Heart Bloom',
    '爪刀': 'Karambit',
    '特殊机瞄': 'Special Sight',
    '猛兽': 'Beast',
    '猩红古堡': 'Crimson Castle',
    '玄冰青影': 'Dark Ice Azure Shadow',
    '球员联动投影': 'Player Crossover Projection',
    '电弧苦无': 'Arc Kunai',
    '电玩': 'Arcade',
    '白': 'White',
    '白狼': 'White Wolf',
    '终尾巨人': 'Founding Titan',
    '绝域圣剑': 'Forbidden Holy Sword',
    '绝域幻影': 'Forbidden Phantom',
    '绯红风暴': 'Crimson Storm',
    '肉': 'Meat',
    '能源核心': 'Energy Core',
    '腐息': 'Rot Breath',
    '自然之力': 'Force of Nature',
    '致命色彩': 'Lethal Colors',
    '苍炎': 'Pale Flame',
    '苍穹神骥': 'Firmament Steed',
    '荣誉勋章': 'Medal of Honor',
    '蔚蓝潮颂': 'Azure Tide Hymn',
    '螺旋千刃': 'Spiral Thousand Blades',
    '袖白雪': 'Sode no Shirayuki',
    '赏金猎人': 'Bounty Hunter',
    '赤色审判': 'Crimson Judgment',
    '迅疾': 'Swift',
    '邪恶魔神族': 'Evil Demon Clan',
    '银红': 'Silver Red',
    '阿斯加德': 'Asgard',
    '雄狮': 'Lion',
    '雪花': 'Snowflake',
    '雷电核心': 'Lightning Core',
    '霜蝎掠袭': 'Frost Scorpion Raid',
    '青冥': 'Azure Void',
    '骨': 'Bone',
    '骨噬': 'Bone Devour',
    '高级款': 'Advanced Edition',
    '高阶': 'High Tier',
    '鲜血部落': 'Blood Tribe',
    '鲨鱼季': 'Shark Season',
    '黄金': 'Gold',
    '黑': 'Black',
    '3倍镜': '3x Scope',
    'DJ手雷占位': 'DJ Grenade Placeholder',
    'EVA占位8号机': 'EVA Unit-08 Placeholder',
    'EVA占位Mark06': 'EVA Mark.06 Placeholder',
    'EVA占位初号机': 'EVA Unit-01 Placeholder',
    'EVA占位明日香': 'EVA Asuka Placeholder',
    'EVA占位绫波丽': 'EVA Rei Placeholder',
    'EVA占位零号机': 'EVA Unit-00 Placeholder',
    'HANK指挥战车': 'HANK Command Vehicle',
    'P90占位': 'P90 Placeholder',
    'bouncingcat占位': 'Bouncingcat Placeholder',
    'emtmega射线': 'EMT Mega Ray',
    'eva占位初号机v7': 'EVA Unit-01 V7 Placeholder',
    '一拳联动占位': 'One Punch Crossover Placeholder',
    '万象裁断': 'Manifest Severance',
    '丈八蛇矛': 'Zhangba Serpent Spear',
    '丈八蛇矛野牛': 'Zhangba Serpent Spear Bison',
    '九尾天狐': 'Nine-Tail Celestial Fox',
    '低级有BC': 'Low Grade + BC',
    '低级枪身': 'Low Grade Body',
    '低级检视': 'Low Grade Inspect',
    '低配': 'Low Spec',
    '低阶+计数器': 'Low Tier + Counter',
    '低阶模型': 'Low Tier Model',
    '低阶模型+子弹计数': 'Low Tier Model + Bullet Counter',
    '佐野万次郎': 'Sano Manjiro',
    '侵蚀': 'Erosion',
    '信念之战': 'Battle of Faith',
    '修罗': 'Shura',
    '僵尸召唤': 'Zombie Summon',
    '僵尸巨拳': 'Zombie Giant Fist',
    '僵尸污染': 'Zombie Contamination',
    '僵尸蓄力大跳': 'Zombie Charged Leap',
    '僵尸酸雾': 'Zombie Acid Mist',
    '光': 'Light',
    '兔子特工队占位': 'Bunny Task Force Placeholder',
    '兵长': 'Captain',
    '冬日秘境': 'Winter Wonderland',
    '冰': 'Ice',
    '冰晶利刃': 'Ice Crystal Blade',
    '冰火交响曲': 'Symphony of Ice and Fire',
    '冰雪节冰墙': 'Winter Festival Ice Wall',
    '凤羽': 'Phoenix Feather',
    '凤翔天舞': 'Phoenix Soaring Dance',
    '击中效果': 'Hit Effect',
    '击杀技术+高级机瞄': 'Kill Tech + Advanced Sight',
    '击杀播报': 'Kill Feed',
    '击杀计数': 'Kill Counter',
    '分裂炸弹': 'Splinter Bomb',
    '初代副总长': 'First-Gen Deputy Chief',
    '利威尔占位': 'Levi Placeholder',
    '卍解': 'Bankai',
    '单手斧': 'One-Handed Axe',
    '南瓜娃娃占位': 'Pumpkin Doll Placeholder',
    '南瓜恶灵': 'Pumpkin Wraith',
    '南瓜爆破者': 'Pumpkin Bomber',
    '占位Kraken': 'Placeholder Kraken',
    '占位MegaBlast': 'Placeholder MegaBlast',
    '占位MegaEthan': 'Placeholder MegaEthan',
    '占位MegaKainda': 'Placeholder MegaKainda',
    '占位MegaNOVA': 'Placeholder MegaNOVA',
    '占位MegaNacho': 'Placeholder MegaNacho',
    '占位MegaRAN': 'Placeholder MegaRAN',
    '占位MegaVolt': 'Placeholder MegaVolt',
    '占位MegaZERO': 'Placeholder MegaZERO',
    '卡皮巴拉占位': 'Capybara Placeholder',
    '印象迷宫': 'Impression Maze',
    '双生hank占位': 'Twin HANK Placeholder',
    '古堡惊魂': 'Castle Horror',
    '吞金兽占位': 'Gold-Eater Placeholder',
    '哥特图腾复活': 'Gothic Totem Revival',
    '哥特复活图腾': 'Gothic Revival Totem',
    '哥特扫描': 'Gothic Scan',
    '喜庆龙吟': 'Festive Dragon Roar',
    '噬魂利爪': 'Soul-Devouring Claw',
    '土': 'Earth',
    '圣冕': 'Sacred Crown',
    '圣堂': 'Sanctum',
    '圣诞': 'Christmas',
    '圣诞列车': 'Christmas Train',
    '地狱边缘': 'Edge of Hell',
    '塔奇克马': 'Tachikoma',
    '墨西哥占位': 'Mexico Placeholder',
    '夏日逐浪': 'Summer Wavechase',
    '大剑': 'Greatsword',
    '大和': 'Yamato',
    '大头EMMA占位': 'Big-Head EMMA Placeholder',
    '太空战舰': 'Space Battleship',
    '失落灾厄': 'Lost Calamity',
    '夺金狂潮': 'Gold Rush',
    '女巨人': 'Female Titan',
    '妖刀般若': 'Demon Blade Hannya',
    '嫉妒之罪': 'Sin of Envy',
    '封印状态': 'Sealed State',
    '尼泊尔军刀': 'Nepalese Kukri',
    '巨人联动': 'Titan Crossover',
    '巨剑': 'Giant Sword',
    '巴西': 'Brazil',
    '常暗之棺': 'Coffin of Eternal Darkness',
    '幻码獠牙': 'Phantom Code Fang',
    '幻象，传送JOKER': 'Illusion, Teleport JOKER',
    '幻面魅影': 'Phantom Mask',
    '幽冥使者占位': 'Nether Envoy Placeholder',
    '幽冥行者': 'Nether Walker',
    '幽械之喉': 'Throat of the Phantom Gun',
    '弹容量计数': 'Magazine Counter',
    '影武者': 'Shadow Warrior',
    '影面刺客': 'Shadow Assassin',
    '怠惰之罪': 'Sin of Sloth',
    '恩佐联动占位': 'Enzo Crossover Placeholder',
    '悖论逆转': 'Paradox Reversal',
    '战场': 'Battlefield',
    '手里剑': 'Shuriken',
    '执妄空花': 'Delusion Blossom',
    '技能1': 'Skill 1',
    '技能2': 'Skill 2',
    '技能3': 'Skill 3',
    '拖鞋': 'Slipper',
    '拳套': 'Knuckles',
    '指向': 'Pointing',
    '换弹动画': 'Reload Animation',
    '换弹变色': 'Reload Color Shift',
    '摔跤手Psycho占位': 'Wrestler Psycho Placeholder',
    '支援领域': 'Support Field',
    '放射狂潮': 'Radiation Surge',
    '斩月': 'Zangetsu',
    '旋枢启明': 'Pivot Dawn',
    '无子弹计数': 'No Bullet Counter',
    '无尽': 'Endless',
    '无证骑士': 'Unlicensed Rider',
    '无间狱火': 'Ceaseless Hellfire',
    '时间守护者': 'Time Keeper',
    '星云巨像': 'Nebula Colossus',
    '星座': 'Constellation',
    '星河圣歌': 'Galaxy Hymn',
    '星辰陨落': 'Falling Stars',
    '显卡': 'Graphics Card',
    '普攻': 'Normal Attack',
    '普罗米修斯': 'Prometheus',
    '暗夜男爵': 'Night Baron',
    '曳光弹': 'Tracer',
    '月夜男爵': 'Moonlit Baron',
    '月影断罪': 'Moon Shadow Conviction',
    '有子弹计数': 'Bullet Counter',
    '朗基努斯枪': 'Spear of Longinus',
    '木乃伊': 'Mummy',
    '木棍人占位': 'Stickman Placeholder',
    '未元物质': 'Unformed Matter',
    '未来幻影': 'Future Phantom',
    '机甲': 'Mech',
    '极寒之刃': 'Blade of Extreme Cold',
    '枪口火焰': 'Muzzle Flash',
    '核爆': 'Nuclear Blast',
    '核聚变': 'Nuclear Fusion',
    '检视': 'Inspect',
    '棱刃极锋': 'Prism Edge Apex',
    '棱彩幻境': 'Prismatic Illusion',
    '死亡宣告': 'Death Sentence',
    '毁灭阴影': 'Shadow of Ruin',
    '水晶破坏者': 'Crystal Breaker',
    '治疗手雷': 'Healing Grenade',
    '泳池BP': 'Pool BP',
    '浅海轻唱': 'Shallow Sea Serenade',
    '浪人': 'Ronin',
    '浪花朵朵': 'Dancing Waves',
    '浮游炮': 'Drone Cannon',
    '涂鸦手雷': 'Graffiti Grenade',
    '深渊骑士': 'Abyss Knight',
    '渊海裂锋': 'Abyssal Rift Edge',
    '湍流': 'Turbulence',
    '湮灭利爪': 'Annihilation Claw',
    '滞喧': 'Stagnant Roar',
    '激情回响': 'Passion Echo',
    '火箭滑铲': 'Rocket Slide',
    '灾厄收割者': 'Calamity Reaper',
    '炉芯融解': 'Core Meltdown',
    '炫彩': 'Dazzling',
    '炽星猎手': 'Blazing Star Hunter',
    '炽羽涅槃': 'Blazing Wing Rebirth',
    '烈火精神': 'Flame Spirit',
    '热狗枪': 'Hot Dog Gun',
    '焚天之刃': 'Sky-Burning Blade',
    '焰灵蛇舞': 'Flame Spirit Serpent Dance',
    '牛仔': 'Cowboy',
    '狂吼占位': 'Howling Placeholder',
    '狂欢终结者': 'Carnival Terminator',
    '狂沙侵袭': 'Sandstorm Assault',
    '狗占位': 'Dog Placeholder',
    '狮心王': 'Lionheart King',
    '猩红收割者': 'Crimson Reaper',
    '猫猫': 'Kitty',
    '玉面玲珑': 'Jade Elegance',
    '球星卡': 'Star Card',
    '电子恶魔至臻': 'Cyber Demon Zenith',
    '电子恶龙': 'Cyber Wyvern',
    '电玩时代': 'Arcade Era',
    '电锯': 'Chainsaw',
    '白金': 'Platinum',
    '白银': 'Silver',
    '皓月凌空': 'Bright Moon Aloft',
    '相位裂解': 'Phase Fracture',
    '碧海怨灵': 'Emerald Sea Wraith',
    '神圣裁决者': 'Holy Adjudicator',
    '神斧利塔': 'Divine Axe Rita',
    '福瑞': 'Furry',
    '糟糕的未来': 'Terrible Future',
    '紫晶蔷薇': 'Amethyst Rose',
    '紫瑶': 'Violet Jade',
    '紫电波': 'Violet Lightning Wave',
    '红蜘蛛': 'Red Spider',
    '纪元浪潮': 'Epoch Tide',
    '纸板枪AK47': 'Cardboard AK47',
    '织田信长': 'Oda Nobunaga',
    '绝域秘刃': 'Forbidden Secret Blade',
    '绿辉': 'Green Glow',
    '绿铜': 'Green Bronze',
    '胧浪铁潮': 'Hazy Wave Iron Tide',
    '脉冲': 'Pulse',
    '苍穹神骥占位': 'Firmament Steed Placeholder',
    '苍翠尖晶': 'Verdant Spinel',
    '苍雷': 'Pale Thunder',
    '荣光': 'Glory',
    '荣耀迭代占位': 'Glory Iteration Placeholder',
    '荧光机械': 'Fluorescent Machine',
    '荧光机甲': 'Fluorescent Mech',
    '葡萄牙': 'Portugal',
    '蓄力拳': 'Charged Punch',
    '蓝白自发光': 'Blue-White Glow',
    '蕉皮能量': 'Banana Peel Energy',
    '虚空吞噬者': 'Void Devourer',
    '蛇面魍魉': 'Serpent-Faced Demon',
    '蜂女': 'Wasp Woman',
    '血晶占位': 'Blood Crystal Placeholder',
    '血晶大剑': 'Blood Crystal Greatsword',
    '血晶拳刃': 'Blood Crystal Fist Blade',
    '血晶稳定剂': 'Blood Crystal Stabilizer',
    '裁决定论': 'Verdict Determinism',
    '解锁配件': 'Unlock Attachment',
    '贪婪之罪': 'Sin of Greed',
    '赛博': 'Cyber',
    '赠送表情+迷彩': 'Bonus Emote + Camo',
    '赤夜叉': 'Crimson Yaksha',
    '赤晶': 'Crimson Crystal',
    '超大巨人': 'Colossal Titan',
    '超新星': 'Supernova',
    '超硬质刀': 'Ultra-Hard Blade',
    '超载脉冲': 'Overload Pulse',
    '超音速引擎': 'Supersonic Engine',
    '超频': 'Overclock',
    '超频律动': 'Overclock Rhythm',
    '跳舞达人': 'Dance Master',
    '躲猫猫技能': 'Hide and Seek Skill',
    '辉绿秘境': 'Radiant Emerald Realm',
    '进击的巨人': 'Attack on Titan',
    '追猎占位': 'Pursuit Placeholder',
    '重生之道': 'Path of Rebirth',
    '重金属': 'Heavy Metal',
    '量子风暴': 'Quantum Storm',
    '鎏金占位': 'Gilded Placeholder',
    '钞票手枪': 'Money Pistol',
    '钢铁合剂': 'Steel Potion',
    '铁血猎手': 'Iron Blood Hunter',
    '银液': 'Silver Liquid',
    '银蓝': 'Silver Blue',
    '银蛇': 'Silver Serpent',
    '链刃': 'Chain Blade',
    '锦绣龙舞': 'Splendid Dragon Dance',
    '镀罪者': 'Sin Plater',
    '长剑': 'Longsword',
    '长枪': 'Spear',
    '防护领域': 'Protection Field',
    '阿根廷': 'Argentina',
    '雷': 'Thunder',
    '雷枪': 'Lightning Spear',
    '雷霆': 'Thunderous',
    '雷鸣破晓': 'Thunder Dawn',
    '霜烬轮回': 'Frost Ember Cycle',
    '霜雪冰锋': 'Frost Snow Ice Edge',
    '青面獠牙': 'Green Faced Fangs',
    '面具斗士': 'Masked Fighter',
    '饿狼': 'Hungry Wolf',
    '骇面枪客': 'Terror Mask Gunner',
    '骑士精神': 'Chivalry',
    '高级': 'Advanced',
    '高级外观+特殊机瞄': 'Advanced Appearance + Special Sight',
    '高级机瞄': 'Advanced Sight',
    '高级枪身+检视': 'Advanced Body + Inspect',
    '高阶模型': 'High Tier Model',
    '鬼面将军': 'Ghost General',
    '鬼魅缠身': 'Haunted',
    '魔法少女': 'Magical Girl',
    '鲨鱼': 'Shark',
    '鲨鱼玩偶占位': 'Shark Plush Placeholder',
    '黑暗力量': 'Dark Power',
    '黑曜': 'Obsidian',
    '黯然终章': 'Dim Finale',
    '龙宫寺坚': 'Ryuguji Ken',
    '龙怒': 'Dragon Wrath',
    '龙焰南瓜': 'Dragon Flame Pumpkin',
}

# ---- Researched official weapon-skin names (v2.19) -----------------------
# Official Blood Strike releases provide the English display names.  Direct
# bilingual release pairs are preferred; later official-English matches stay
# scoped to their exact weapon/source label.  No skin IDs, ordering, levels,
# ownership, or selection state are changed by this display-only table.
_OFFICIAL_WEAPON_SKIN_NAMES = {('AK47', 'EVA占位明日香'): 'Asuka',
 ('AK47', '宿命钟摆'): 'Pendulum of Fate',
 ('AK47', '恶灵骑士'): 'Hellride',
 ('AK47', '明日香'): 'Asuka',
 ('AK47', '昼夜同辉'): 'Chiaroscuro',
 ('AK47', '未元物质'): 'Dark Matter',
 ('AK47', '硬质化之力'): 'Power of Hardening',
 ('AK47', '神斧利塔'): 'Sacred Axe Rhitta',
 ('AK47', '虚空'): 'Void',
 ('AK47', '超载脉冲'): 'Overload',
 ('AR97', 'EVA Mark06'): 'EVA Mk.06',
 ('AR97', 'EVA占位Mark06'): 'EVA Mk.06',
 ('AR97', '升华'): 'Ascendant',
 ('AR97', '地狱犬'): 'Hellhound',
 ('AR97', '奇珍异兽'): 'Mythical Beast',
 ('AR97', '星河圣歌'): 'Starry Hymn',
 ('AR97', '浮金守护'): 'Gilded',
 ('AR97', '量子矩阵'): 'Quantum Grid',
 ('AUG', 'EVA占位绫波丽'): 'Rei',
 ('AUG', '宿命钟摆'): 'Pendulum of Fate',
 ('AUG', '末磐'): 'Requiem',
 ('AUG', '流炎狐迹'): 'Flame Fox',
 ('AUG', '湍流'): 'Riptide',
 ('AUG', '破晓'): 'Sunburst',
 ('AUG', '绫波丽'): 'Rei',
 ('AUG', '蕉皮能量'): 'Peel Power',
 ('AUG', '金阁雷鸣'): 'Aureate',
 ('AUG', '青黛'): 'Lapis Lazuli',
 ('BIZON', '灰狂之蛇'): 'The Mad Serpent of Ash',
 ('BIZON', '神思测算'): 'Mind Calculation',
 ('BIZON', '铜头蛇'): 'Copperhead',
 ('BUTTERFLY KNIFE', '合成波'): 'Synthwave',
 ('BUTTERFLY KNIFE', '死星'): 'Deathstar',
 ('BUTTERFLY KNIFE', '死星占位'): 'Deathstar',
 ('DAGGER', '永劫'): 'Perdition',
 ('DESERT EAGLE', '福狮'): 'Fortune Lion',
 ('DESERT EAGLE', '网络骇客'): 'Hacker',
 ('DUAL BLADES', '霜烬轮回'): 'Frozen Rebirth',
 ('FAL', '兽之巨人'): 'Beast Titan',
 ('FAL', '功勋战士'): 'warrior',
 ('FAL', '摔跤手'): 'Luchador',
 ('FAL', '暗潮'): 'Undercurrent',
 ('FAL', '荣耀杯'): 'Glory Cup',
 ('FAL', '进化天龙'): 'Evolved Draco',
 ('FAL', '青黛'): 'Lapis Lazuli',
 ('FIST BLADE', '湮灭利爪'): 'Claw of Oblivion',
 ('GALIL', '地狱犬'): 'Hellhound',
 ('GALIL', '暗月契约'): 'Reaper',
 ('GALIL', '枯萎之拥'): "Blight's Embrace",
 ('GALIL', '腐息'): 'Noxdra',
 ('GALIL', '量子矩阵'): 'Quantum Grid',
 ('GALIL', '霜狼啸'): 'Frosthowl',
 ('GALIL', '霜狼嚎'): 'Frosthowl',
 ('GALIL', '骑士'): 'Knight',
 ('GLOCK', '钞票手枪'): 'Money Shot',
 ('INP-9', '暗夜凶兽'): 'Vicious Beast',
 ('INP-9', '炽岩之心'): 'Molten Core',
 ('INP-9', '电玩时代'): 'Arcade Era',
 ('INP-9', '金色挽歌'): 'Golden Elegy',
 ('INP-9', '龙怒'): 'Dragon Wrath',
 ('KAG-6', '兽之巨人'): 'Beast Titan',
 ('KAG-6', '悖论逆转'): 'Matrix',
 ('KAG-6', '指挥官'): 'Comandante',
 ('KAG-6', '科技钓鱼'): 'Tech Angler',
 ('KAG-6', '终尾巨人'): 'Doomsday Titan',
 ('KAG-6', '闪爆'): 'Dynamite',
 ('KAG-6', '鬼面冥具'): 'Specterstrike',
 ('KAR98K', '冰川'): 'Glacier',
 ('KAR98K', '双弓哈里特'): 'Double Bow Harlit',
 ('KAR98K', '地狱犬'): 'Hellhound',
 ('KAR98K', '灵狐'): 'Fox',
 ('KAR98K', '炽星猎手'): 'Star Hunter',
 ('KAR98K', '紫宝石'): 'Amethyst',
 ('KAR98K', '绝域幻影'): 'Netherflame',
 ('KATANA', '地狱战争'): 'Infernal War',
 ('KATANA', '重生之道'): 'The Path of Rebirth',
 ('KUKRI', '棱刃极锋'): 'Nexora',
 ('LONGSWORD', '绝域秘刃'): 'Voidedge',
 ('M1887', '地狱犬'): 'Hellhound',
 ('M1887', '恐惧束缚'): 'Dreadbind',
 ('M1887', '毁灭者'): 'Destroyer',
 ('M1887', '碎影'): 'Phantomrift',
 ('M1887', '绝域幻影'): 'Netherflame Phantom',
 ('M1887', '鬼面冥具'): 'Specterstrike',
 ('M4A1', '命运终焉'): 'Tiadraco',
 ('M4A1', '天启之器'): 'Apocalypse',
 ('M4A1', '恶魔'): 'Demon',
 ('M4A1', '暗夜凶兽'): 'Vicious Beast',
 ('M4A1', '暮光'): 'Twilight',
 ('M4A1', '皇家'): 'Royal',
 ('M4A1', '碧海怨灵'): 'Sea Wraith',
 ('M4A1', '超大型巨人'): 'Colossus Titan',
 ('M4A1', '钢铁革命'): 'Ironsurgency',
 ('M4A1', '锦绣龙舞'): 'Dragon Dance',
 ('M4A1', '饿狼'): 'Garou',
 ('M4A1', '龙与地下城'): 'Tiadraco',
 ('M700', '圣裁'): 'Seraph',
 ('M700', '术士'): 'Warlock',
 ('M700', '焰灵蛇舞'): 'Boitatá',
 ('M700', '铜头蛇'): 'Copperhead',
 ('M700', '雷枪'): 'Thunder Gun',
 ('M700', '雷霆万钧'): 'Power Surge',
 ('M82', '初代副总长'): 'The First Generation Vice-President',
 ('M82', '天锁斩月'): 'Tensa Zangetsu',
 ('M82', '放射性'): 'Fallux',
 ('M82', '骸骨南瓜'): 'Pumpknight',
 ('MCX', 'EVA占位零号机'): 'EVA-00',
 ('MCX', 'EVA零号机'): 'EVA-00',
 ('MP5', 'EVA初号机'): 'EVA-01',
 ('MP5', 'EVA占位初号机'): 'EVA-01',
 ('MP5', '嗜血狂徒'): 'Blood Vengeance',
 ('MP5', '埼玉'): 'Saitama Vanguard Edition',
 ('MP5', '奇珍异兽'): 'Mythical Beast',
 ('MP5', '守卫'): 'Guard',
 ('MP5', '毁灭协议'): 'Cataclysm',
 ('MP5', '流畅'): 'Sleek',
 ('MP5', '潮汐'): 'Rising Tide',
 ('MP5', '热浪'): 'Heatwave',
 ('MP5', '白霞罚'): 'Hakka no Togame',
 ('MP5', '血晶裂影'): 'Bloodrift',
 ('MP5', '黯然终章'): 'Dominator',
 ('MP7', '松野千冬双生'): 'Keisuke Baji × Chifuyu Matsuno',
 ('MP7', '碧霄龙霆'): 'JadeTempest',
 ('MP7', '蔚蓝潮颂'): 'Tidesong',
 ('MP7', '鬼面冥具'): 'Specterstrike',
 ('ONE-HANDED AXE', '暴风雪'): 'Snowstorm',
 ('ORIGIN-12', '南瓜爆破者'): 'Jack Blaster',
 ('ORIGIN-12', '放射性'): 'Fallux',
 ('ORIGIN-12', '组织核心'): 'Playmaker',
 ('P90', '大师'): 'Maestro',
 ('P90', '天圣界'): 'Elysian',
 ('P90', '獠牙南瓜'): 'Fang Pumpkin',
 ('P90', '碎影'): 'Phantomrift',
 ('P90', '至高天'): 'Empyrean',
 ('P90', '霓虹碎片'): 'Neon Shard',
 ('PKM', '暗潮'): 'Undercurrent',
 ('PKM', '黑钢'): 'Black Steel',
 ('QBZ95', 'EVA初号机'): 'EVA-01',
 ('QBZ95', 'EVA占位初号机'): 'EVA-01',
 ('QBZ95', '旧日低语'): 'Whisper',
 ('QBZ95', '毒液'): 'Venom',
 ('QBZ95', '白霞罚'): 'Hakka no Togame',
 ('QBZ95', '穿透者'): 'Penetrator',
 ('RPK', '朱红寂静'): 'Vermilion Silence',
 ('RPK', '繁花'): 'Flourish',
 ('SCAR', 'EVA8号机'): 'EVA-08',
 ('SCAR', 'EVA占位8号机'): 'EVA-08',
 ('SCAR', '冰川'): 'Glacier',
 ('SCAR', '星骸悲鸣'): 'Stellar',
 ('SCAR', '朱红烈焰'): 'Scarlet Inferno',
 ('SCAR', '霜冻'): 'Frostbite',
 ('SCAR', '霜雪冰封'): 'Frostbound',
 ('SCAR', '青穹极光'): 'Frostbeam',
 ('SCAR', '魔面剑豪'): 'Demonblade',
 ('SCYTHE', '灾厄收割者'): 'Harvester',
 ('SCYTHE', '狂沙侵袭'): 'Sandstorm',
 ('SHURIKEN', '苍雷'): 'AZURE THUNDER',
 ('SKS', '天堂'): 'Elysium',
 ('SKS', '无证骑士'): 'Mumen Rider',
 ('SKS', '黎明'): 'Sunrise',
 ('SPEAR', '冰川'): 'Glacier',
 ('SPEAR', '冻结'): 'Freeze',
 ('SPEAR', '圣骸遗枪'): 'Relic',
 ('SPEAR', '宿命钟摆'): 'Pendulum of Fate',
 ('SPEAR', '铱芒'): 'Iridian',
 ('SPEAR', '龙卷'): 'Terrible Tornado',
 ('SVD', '功勋战士'): 'Warrior of Merit',
 ('SVD', '地狱犬'): 'Hellhound',
 ('SVD', '宿命钟摆'): 'Pendulum of Fate',
 ('THOMPSON', '不插电'): 'Unplugged',
 ('UMP45', '兔子特工队'): 'Bunny Ops',
 ('UMP45', '兔子特工队占位'): 'Bunny Ops',
 ('UMP45', '宿命钟摆'): 'Pendulum of Fate',
 ('UMP45', '时间守护者'): 'Infinite',
 ('UMP45', '遗弃者'): 'Forsaken',
 ('UMP45', '量子镀层'): 'QuantumShell',
 ('UMP45', '飞升'): 'Ascension',
 ('URB', '修罗'): 'Asura',
 ('URB', '古堡历险'): 'Castle Adventure',
 ('URB', '幻蝰之影'): 'Evolved Viper',
 ('URB', '灵狐'): 'Fox',
 ('URB', '紫宝石'): 'Amethyst',
 ('UZI', '嗜血狂徒'): 'Blood Vengeance',
 ('UZI', '毁灭协议'): 'Cataclysm',
 ('UZI', '赤蝎蚀烬'): 'Scorpius',
 ('UZI', '逐星'): 'Star Chaser',
 ('VAL', '圣诞'): 'Holiday',
 ('VAL', '埃及艳后'): 'Cleopatra',
 ('VAL', '樱粉'): 'Sakura Pink',
 ('VECTOR', '暗夜紫魅'): 'Violet Wraith',
 ('VECTOR', '曲速霓虹'): 'Warp Neon',
 ('VECTOR', '极性'): 'Polarity',
 ('VECTOR', '流炎狐迹'): 'Flame Fox',
 ('VECTOR', '虚空龙影'): 'Shadowdrake',
 ('VECTOR', '邪能侵袭'): 'Demonwrath',
 ('VSS', '宿命钟摆'): 'Pendulum of Fate',
 ('VSS', '影武者'): 'Ghost Blade'}

_OFFICIAL_SKIN_NAMES = {'修罗': 'Asura',
 '兽之巨人': 'Beast Titan',
 '南瓜爆破者': 'Jack Blaster',
 '命运终焉': 'Tiadraco',
 '嗜血狂徒': 'Blood Vengeance',
 '圣裁': 'Seraph',
 '地狱犬': 'Hellhound',
 '天圣界': 'Elysian',
 '奇珍异兽': 'Mythical Beast',
 '宿命钟摆': 'Pendulum of Fate',
 '幻蝰之影': 'Evolved Viper',
 '影武者': 'Ghost Blade',
 '悖论逆转': 'Matrix',
 '放射性': 'Fallux',
 '旧日低语': 'Whisper',
 '时间守护者': 'Infinite',
 '星骸悲鸣': 'Stellar',
 '昼夜同辉': 'Chiaroscuro',
 '暗夜紫魅': 'Violet Wraith',
 '暗月契约': 'Reaper',
 '暗潮': 'Undercurrent',
 '曲速霓虹': 'Warp Neon',
 '末磐': 'Requiem',
 '朱红烈焰': 'Scarlet Inferno',
 '棱刃极锋': 'Nexora',
 '樱粉': 'Sakura Pink',
 '毁灭协议': 'Cataclysm',
 '毒液': 'Venom',
 '浮金守护': 'Gilded',
 '湮灭利爪': 'Claw of Oblivion',
 '灾厄收割者': 'Harvester',
 '炽岩之心': 'Molten Core',
 '炽星猎手': 'Star Hunter',
 '狂沙侵袭': 'Sandstorm',
 '电玩时代': 'Arcade Era',
 '破晓': 'Sunburst',
 '硬质化之力': 'Power of Hardening',
 '碎影': 'Phantomrift',
 '紫宝石': 'Amethyst',
 '腐息': 'Noxdra',
 '至高天': 'Empyrean',
 '苍雷': 'AZURE THUNDER',
 '虚空龙影': 'Shadowdrake',
 '血晶裂影': 'Bloodrift',
 '赤蝎蚀烬': 'Scorpius',
 '超大型巨人': 'Colossus Titan',
 '超载脉冲': 'Overload',
 '进化天龙': 'Evolved Draco',
 '逐星': 'Star Chaser',
 '邪能侵袭': 'Demonwrath',
 '量子矩阵': 'Quantum Grid',
 '金阁雷鸣': 'Aureate',
 '钢铁革命': 'Ironsurgency',
 '铱芒': 'Iridian',
 '闪爆': 'Dynamite',
 '雷枪': 'Thunder Gun',
 '雷霆万钧': 'Power Surge',
 '霜烬轮回': 'Frozen Rebirth',
 '霜雪冰封': 'Frostbound',
 '青穹极光': 'Frostbeam',
 '骑士': 'Knight',
 '骸骨南瓜': 'Pumpknight',
 '鬼面冥具': 'Specterstrike',
 '魔面剑豪': 'Demonblade',
 '黑钢': 'Black Steel',
 '黯然终章': 'Dominator',
 '龙与地下城': 'Tiadraco',
 '龙怒': 'Dragon Wrath'}

# Generic values are direct bilingual matches only.  Weapon-specific entries
# remain separate so labels such as 绝域幻影 and 功勋战士 cannot cross-apply.
_NAME_SEGMENTS.update(_OFFICIAL_SKIN_NAMES)

def _official_name_key(value):
    text = str(value or '').strip()
    for dash in ('\u2013', '\u2014', '\u2212', '\uff0d'):
        text = text.replace(dash, '-')
    return re.sub(r'\s+', '', text).casefold()

# Canonical complete labels and aliases for names that an earlier paint/lang
# pass may already have translated literally.  Weapon aliases are always
# scoped; source-only aliases come only from unambiguous direct matches.
_OFFICIAL_EXACT_NAMES = {}
_OFFICIAL_WEAPON_SOURCE_ORDER = []
for (_official_weapon, _official_source), _official_name in sorted(
        _OFFICIAL_WEAPON_SKIN_NAMES.items(),
        key=lambda item: (len(item[0][1]), len(item[0][0])),
        reverse=True):
    _canonical = _official_weapon + ' \u2013 ' + _official_name
    _OFFICIAL_EXACT_NAMES[_official_name_key(
        _official_weapon + '-' + _official_source)] = _canonical
    _literal = _NAME_SEGMENTS.get(_official_source)
    # _NAME_SEGMENTS was updated above, so recover the prior literal only when
    # it differs from the official value through the explicit legacy table
    # installed just below.  The replacement itself is used for partial names.
    _OFFICIAL_WEAPON_SOURCE_ORDER.append(
        (_official_weapon, _official_source, _official_name))

# Preserve the pre-override literals as alias inputs; these are never emitted
# as the final answer when an official match exists.
_OFFICIAL_LEGACY_LITERALS = {
 'EVA占位8号机': 'EVA Unit-08 Placeholder',
 'EVA占位Mark06': 'EVA Mark.06 Placeholder',
 'EVA占位初号机': 'EVA Unit-01 Placeholder',
 'EVA占位明日香': 'EVA Asuka Placeholder',
 'EVA占位绫波丽': 'EVA Rei Placeholder',
 'EVA占位零号机': 'EVA Unit-00 Placeholder',
 '修罗': 'Shura',
 '兔子特工队占位': 'Bunny Task Force Placeholder',
 '初代副总长': 'First-Gen Deputy Chief',
 '功勋战士': 'Merited Warrior',
 '南瓜爆破者': 'Pumpkin Bomber',
 '嗜血狂徒': 'Bloodthirsty',
 '圣裁': 'Divine Verdict',
 '圣诞': 'Christmas',
 '圣骸遗枪': 'Sacred Relic Lance',
 '地狱犬': 'Cerberus',
 '埼玉': 'Saitama',
 '天启之器': 'Instrument of Apocalypse',
 '天堂': 'Paradise',
 '天锁斩月': 'Heavenly Chain Zangetsu',
 '奇珍异兽': 'Rare Beast',
 '宿命钟摆': 'Doom Pendulum',
 '影武者': 'Shadow Warrior',
 '恶灵骑士': 'Ghost Rider',
 '悖论逆转': 'Paradox Reversal',
 '放射性': 'Radioactive',
 '无证骑士': 'Unlicensed Rider',
 '旧日低语': 'Whispers of the Old Days',
 '时间守护者': 'Time Keeper',
 '星河圣歌': 'Galaxy Hymn',
 '暗夜凶兽': 'Night Beast',
 '暗夜紫魅': 'Nightshade Violet',
 '暗月契约': 'Dark Moon Pact',
 '暗潮': 'Undertow',
 '未元物质': 'Unformed Matter',
 '末磐': 'Last Bastion',
 '松野千冬双生': 'Matsuno Chifuyu Twin',
 '棱刃极锋': 'Prism Edge Apex',
 '死星占位': 'Death Star Placeholder',
 '毁灭协议': 'Doom Protocol',
 '流炎狐迹': 'Flowing Flame Fox Trace',
 '浮金守护': 'Gilded Guardian',
 '湍流': 'Turbulence',
 '湮灭利爪': 'Annihilation Claw',
 '潮汐': 'Tide',
 '灰狂之蛇': 'Grey Mad Serpent',
 '灵狐': 'Spirit Fox',
 '灾厄收割者': 'Calamity Reaper',
 '炽岩之心': 'Heart of Molten Rock',
 '炽星猎手': 'Blazing Star Hunter',
 '焰灵蛇舞': 'Flame Spirit Serpent Dance',
 '狂沙侵袭': 'Sandstorm Assault',
 '碎影': 'Shattered Shadow',
 '碧海怨灵': 'Emerald Sea Wraith',
 '碧霄龙霆': 'Azure Dragon Thunder',
 '神思测算': 'Mind Reading',
 '神斧利塔': 'Divine Axe Rita',
 '科技钓鱼': 'Tech Fishing',
 '终尾巨人': 'Founding Titan',
 '绝域幻影': 'Forbidden Phantom',
 '绝域秘刃': 'Forbidden Secret Blade',
 '网络骇客': 'Netrunner',
 '腐息': 'Rot Breath',
 '苍雷': 'Pale Thunder',
 '蔚蓝潮颂': 'Azure Tide Hymn',
 '蕉皮能量': 'Banana Peel Energy',
 '赤蝎蚀烬': 'Crimson Scorpion Ember',
 '超载脉冲': 'Overload Pulse',
 '重生之道': 'Path of Rebirth',
 '量子矩阵': 'Quantum Matrix',
 '量子镀层': 'Quantum Plating',
 '钞票手枪': 'Money Pistol',
 '铱芒': 'Iridium Glow',
 '锦绣龙舞': 'Splendid Dragon Dance',
 '闪爆': 'Flash Burst',
 '雷枪': 'Lightning Spear',
 '雷霆万钧': 'Thunderclap',
 '霜烬轮回': 'Frost Ember Cycle',
 '青黛': 'Indigo',
 '饿狼': 'Hungry Wolf',
 '骸骨南瓜': 'Skeleton Pumpkin',
 '鬼面冥具': 'Ghostface Shroud',
 '黎明': 'Dawn',
 '黯然终章': 'Dim Finale',
 '龙与地下城': 'Dungeons & Dragons',
 '龙卷': 'Tornado'}

for (_official_weapon, _official_source), _official_name in (
        _OFFICIAL_WEAPON_SKIN_NAMES.items()):
    _literal = _OFFICIAL_LEGACY_LITERALS.get(_official_source)
    if _literal and _literal != _official_name:
        _OFFICIAL_EXACT_NAMES[_official_name_key(
            _official_weapon + '-' + _literal)] = (
                _official_weapon + ' \u2013 ' + _official_name)
for _official_source, _official_name in _OFFICIAL_SKIN_NAMES.items():
    _OFFICIAL_EXACT_NAMES.setdefault(
        _official_name_key(_official_source), _official_name)
    _literal = _OFFICIAL_LEGACY_LITERALS.get(_official_source)
    if _literal and _literal != _official_name:
        _OFFICIAL_EXACT_NAMES.setdefault(
            _official_name_key(_literal), _official_name)

def _official_exact_name(raw):
    return _OFFICIAL_EXACT_NAMES.get(_official_name_key(raw), '')

def _official_replace_weapon_source(raw):
    # Partial labels may carry LVn or another authentic suffix.  Replace only
    # the exact source span for the matching weapon, then let the normal layout
    # preserving translator finish the remainder.
    folded = str(raw or '').casefold()
    for weapon, source, official in _OFFICIAL_WEAPON_SOURCE_ORDER:
        if source in raw and weapon.casefold() in folded:
            raw = raw.replace(source, official)
            folded = raw.casefold()
    return raw

_NAME_SEGMENT_MAX = max(len(_k) for _k in _NAME_SEGMENTS)
_NAME_PARTS = re.compile(r'([()\uff08\uff09]|[\s\u3000]+|[-\u2013\u2014])')
_NAME_CJK_CHARS = re.compile(r'[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\u3040-\u30ff\uac00-\ud7af]')
_name_translate_stats = [0, 0]          # [translated, untouched]
_name_overrides_loaded = [0]
_name_unresolved_chars = set()

def _name_scan_segments(part):
    """Longest-match over the segment table; only matches spans that
    actually contain CJK so pure-ASCII runs are never eaten."""
    out = []
    i = 0
    n = len(part)
    while i < n:
        hit = None
        upper = min(_NAME_SEGMENT_MAX, n - i)
        for length in range(upper, 0, -1):
            cand = part[i:i + length]
            if cand in _NAME_SEGMENTS and _NAME_CJK_CHARS.search(cand):
                hit = cand
                break
        if hit is not None:
            out.append(_NAME_SEGMENTS[hit])
            i += len(hit)
            continue
        ch = part[i]
        if _NAME_CJK_CHARS.match(ch):
            _name_unresolved_chars.add(ch)
        out.append(ch)
        i += 1
    return ''.join(out)

def _name_translate_part(part):
    if not _NAME_CJK_CHARS.search(part):
        return part
    whole = _NAME_SEGMENTS.get(part.strip())
    if whole is not None:
        return whole
    if '+' in part:
        return ' + '.join(
            _name_scan_segments(sub) if _NAME_CJK_CHARS.search(sub) else sub
            for sub in part.split('+'))
    return _name_scan_segments(part)

def translate_name(text, fallback=None):
    """CJK skin/weapon name -> English, preserving the game's own layout
    ('WEAPON - SKIN (note) LVn'). Returns ASCII-safe text only; never a raw
    numeric id (callers pass fallback for that)."""
    try:
        if text is None:
            return fallback if fallback is not None else ''
        raw = _display_text(text, '')
        if not raw:
            return fallback if fallback is not None else ''
        official = _official_exact_name(raw)
        if official:
            _name_translate_stats[0] += 1
            return official
        raw = _official_replace_weapon_source(raw)
        if not _contains_cjk(raw):
            return raw
        whole = _NAME_SEGMENTS.get(raw.strip())
        if whole is not None:
            _name_translate_stats[0] += 1
            return whole
        pieces = []
        for piece in _NAME_PARTS.split(raw):
            if not piece:
                continue
            pieces.append(piece if not _NAME_CJK_CHARS.search(piece)
                          else _name_translate_part(piece))
        out = ''.join(pieces)
        out = out.replace('\uff08', '(').replace('\uff09', ')').replace('\uff0c', ',')
        out = ' '.join(out.split())
        if _contains_cjk(out):
            # Could not fully resolve: never leak CJK or an id to the menu.
            _name_translate_stats[1] += 1
            return fallback if fallback is not None else ''
        _name_translate_stats[0] += 1
        return out
    except Exception:
        return fallback if fallback is not None else ''

def _name_load_overrides():
    """Merge an optional JSON name table over the built-in segments."""
    global _NAME_SEGMENT_MAX
    loaded = 0
    paths = []
    try:
        paths.append('/sdcard/levi_names.json')
    except Exception:
        pass
    try:
        import os as _os
        paths.append(_os.path.join(_os.getcwd(), 'levi_names.json'))
    except Exception:
        pass
    for path in paths:
        try:
            import json as _json
            with open(path, 'r', encoding='utf-8') as fh:
                table = _json.load(fh)
        except Exception:
            continue
        if not isinstance(table, dict):
            continue
        try:
            add = 0
            for key, value in table.items():
                if not key or not isinstance(value, str) or not value.strip():
                    continue
                _NAME_SEGMENTS[str(key)] = value.strip()
                add += 1
            loaded += add
            _plog('[NAME] overrides %s entries=%d' % (path, add))
        except Exception:
            continue
    if loaded:
        _NAME_SEGMENT_MAX = max(len(_k) for _k in _NAME_SEGMENTS)
    return loaded

def _display_text(value, fallback='', _depth=0):
    if value is None or _depth > 3:
        return fallback
    if isinstance(value, bytes):
        try:
            value = value.decode('utf-8', 'replace')
        except Exception:
            return fallback
    if isinstance(value, str):
        text = _clean_catalog_text(value)
        return text if text else fallback
    if isinstance(value, bool):
        return fallback
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, (list, tuple)):
        first_text = ''
        for item in value:
            text = _display_text(item, '', _depth + 1)
            if text and not _contains_cjk(text):
                return text
            if text and not first_text:
                first_text = text
        return first_text if first_text else fallback
    # Mapping/taggeddict/localization record: extract a real text field;
    # never stringify the whole record.
    for key in ('en', 'en_US', 'en-US', 'English', 'english',
                'name', 'text', 'value', 'zh', 'zh_CN', 'cn'):
        nested = _proto_get(value, key, None)
        if nested is not None:
            text = _display_text(nested, '', _depth + 1)
            if text:
                return text
    first_text = ''
    for _k, nested in _data_items(value)[:80]:
        text = _display_text(nested, '', _depth + 1)
        if text and not _contains_cjk(text):
            return text
        if text and not first_text:
            first_text = text
    return first_text if first_text else fallback

def _proto_display_name(proto, keys, fallback=''):
    for key in keys:
        text = _display_text(_proto_get(proto, key, None), '')
        if text:
            return text
    return fallback

# ---- English catalog names (v2.5) ------------------------------------
# Some gun-template `skin_name` fields are the Chinese design/source
# name. The display name the global client shows normally lives on the
# matching lobby item proto (handled in the catalog builder). As a
# first pass, also ask the game's own gclient.lang / string-message
# tables to translate a plain CJK source string. Every lookup is
# optional and cached; failure leaves the original text untouched.
_lang_module = None
_lang_module_checked = False
_lang_pair_map = None
_lang_text_cache = {}

def _collect_proto_strings(value, out, _depth=0):
    if _depth > 3 or len(out) >= 24:
        return
    if isinstance(value, bytes):
        try:
            value = value.decode('utf-8', 'replace')
        except Exception:
            return
    if isinstance(value, str):
        text = _clean_catalog_text(value)
        if text:
            out.append(text)
        return
    if isinstance(value, (list, tuple)):
        for item in value[:24]:
            _collect_proto_strings(item, out, _depth + 1)
        return
    for _k, nested in _data_items(value)[:32]:
        _collect_proto_strings(nested, out, _depth + 1)

def _build_lang_pair_map():
    global _lang_pair_map
    if _lang_pair_map is not None:
        return _lang_pair_map
    pairs = {}
    for module_name in (
        'gclient.data.string_message_data',
        'gclient.data.text_message_data',
    ):
        try:
            mod = _import_module(module_name)
            # _import_module is defined below this helper; by call time the
            # whole payload has executed, so the global exists. During the
            # first catalog build it also exists because this helper is
            # only invoked from build code further down.
            for _key, record in _data_items(getattr(mod, 'data', None)):
                strings = []
                _collect_proto_strings(record, strings)
                cjk = [x for x in strings if _contains_cjk(x)]
                eng = [x for x in strings if _is_english_text(x)]
                if len(cjk) == 1 and eng:
                    pairs.setdefault(cjk[0], eng[0])
        except Exception:
            pass
    _lang_pair_map = pairs
    return pairs

def _lang_translate(text):
    global _lang_module, _lang_module_checked
    text = _clean_catalog_text(text)
    if not text or not _contains_cjk(text):
        return text
    if text in _lang_text_cache:
        return _lang_text_cache[text]
    result = ''
    try:
        if not _lang_module_checked:
            _lang_module_checked = True
            try:
                _lang_module = _import_module('gclient.lang')
            except Exception:
                _lang_module = None
            if _lang_module is None:
                for _lm_name in ('gclient.data.lang_data',
                                 'gclient.data.text_data',
                                 'gclient.data.i18n_data',
                                 'gclient.lang_data'):
                    try:
                        _lang_module = _import_module(_lm_name)
                        if _lang_module is not None:
                            break
                    except Exception:
                        _lang_module = None
        mod = _lang_module
        if mod is not None:
            for attr in ('data', 'strings', 'string_dict', 'lang_dict',
                         'text_dict', 'translations', 'en', 'en_US', 'english'):
                try:
                    table = getattr(mod, attr, None)
                    val = _proto_get(table, text, None) if table is not None else None
                    val = _display_text(val, '')
                    if _is_english_text(val):
                        result = val
                        break
                except Exception:
                    pass
            if not result:
                for fn_name in ('gettext', 'GetText', 'get_text', 'translate',
                                'Translate', 'GetLangText', 'get_lang_text',
                                'GetString', 'get_string', 'LoadString', '_'):
                    try:
                        fn = getattr(mod, fn_name, None)
                        if not callable(fn):
                            continue
                        val = _display_text(fn(text), '')
                        if _is_english_text(val) and val != text:
                            result = val
                            break
                    except Exception:
                        pass
            if not result:
                try:
                    for _attr, table in list(vars(mod).items())[:200]:
                        try:
                            val = _display_text(_proto_get(table, text, None), '')
                        except Exception:
                            continue
                        if _is_english_text(val):
                            result = val
                            break
                except Exception:
                    pass
    except Exception:
        pass
    if not result:
        try:
            result = _build_lang_pair_map().get(text, '')
        except Exception:
            result = ''
    _lang_text_cache[text] = result
    return result

def _reset_lang_caches_if_empty():
    global _lang_pair_map
    try:
        if _lang_pair_map == {}:
            _lang_pair_map = None
        for _key in [k for k, v in list(_lang_text_cache.items()) if not v]:
            _lang_text_cache.pop(_key, None)
    except Exception:
        pass

def _english_display_text(value, fallback=''):
    text = _display_text(value, fallback)
    if _contains_cjk(text):
        translated = _lang_translate(text)
        if translated:
            return translated
    return text

def _proto_english_name(proto, keys, fallback=''):
    candidates = []
    for key in keys:
        text = _display_text(_proto_get(proto, key, None), '')
        if not text:
            continue
        if not _contains_cjk(text):
            return text
        candidates.append(text)
    for text in candidates:
        translated = _lang_translate(text)
        if translated:
            return translated
    return candidates[0] if candidates else fallback

def _import_module(module_name):
    mod = sys.modules.get(module_name)
    if mod is not None:
        return mod
    return __import__(module_name, globals(), locals(), ['__name__'], 0)

def _exc_text():
    try:
        import traceback
        return traceback.format_exc(limit=10)
    except Exception:
        try:
            return repr(sys.exc_info()[1])
        except Exception:
            return '<unknown exception>'

_v8_repaint_retired = [True]   # v8.03: R23 force mode RETIRED

class _SyncAttrsDict(dict):
    """v7.30R19: per-scene striker buttons. The ORIGINAL BSB block reads
    sync_attrs.get('bHeroSkinHack') in every hook - this subclass keeps the
    stored value as the MASTER switch and answers it per scene: match /
    emote / lobby each have their own button (default on). The block stays
    byte-verbatim; this only decides when its hooks may force. Everything
    else behaves exactly like a plain dict."""

    def get(self, key, default=None):
        if key == 'bStrikerRepaint':
            # v8.03: RETIRED. The v8.02 device log: a toggle saved ON
            # from older testing was restored at boot and re-armed the
            # whole legacy force pile (refresh retries + lobby paint +
            # Load/Reload model force) - the lobby model reloaded and
            # re-animated over and over until the third replay
            # segfaulted the engine. The skin now lives in the game's
            # own state (the equip landed there), so nothing needs
            # forcing: the saved value is ignored, the mode stays down.
            if _v8_repaint_retired[0]:
                return False
            return dict.get(self, 'bStrikerRepaint', False)
        if key == 'bHeroSkinHack':
            if not dict.get(self, 'bHeroSkinHack', False):
                return default if default is not None else False
            try:
                return bool(_striker_scene_gate())
            except Exception:
                return True
        return dict.get(self, key, default)

    def __getitem__(self, key):
        if key == 'bHeroSkinHack':
            return self.get(key, False)
        return dict.__getitem__(self, key)

sync_attrs = _SyncAttrsDict({
    'bSkinHack': True,       # rev 21 (vc251): vault unlock + FX identity
    'bUnlockMelee': True,    # v2.100 port: scoped native melee skin vault
    'bUnlockWeapons': True,  # rev 21 (vc251): V2132/V2133 weapon vault
    'bCosmeticUnlockStriker': True,  # rev 21 (vc251): striker vault (V2109)
    'bAttachmentHack': False,
    'bForceFX': False,
    'iHeroEquipNonce': 0,
    'iSkinEquipNonce': 0,
    'iAttachmentWeapon': 0,
    'iAttachmentCatalogNonce': 0,
    'iAttachmentInjectNonce': 0,
    'iAttachmentMaxNonce': 0,
    'bSpecialOpticHack': False,
    'iSpecialOpticWeapon': 0,
    'iSpecialOpticCatalogNonce': 0,
    'iSpecialOpticApplyNonce': 0,
    'iSpecialOpticRestoreNonce': 0,
    'bStrikerHack': True,    # master striker switch (menu alias)
    'bHeroSkinHack': True,   # master striker switch; untick = fully off
    'bStrikerLobby': True,   # v7.30R19: per-scene striker buttons. All ON
    'bStrikerEmote': True,   # = exactly the single original switch; flip
    'bStrikerMatch': True,   # each to isolate what triggers the Ethan card.
    # rev 39: the ESP "[W]" tag flag is gone with the rest of ESP.
    'bIdsScan': False,       # v7.30R5: live ID scan -> BS_IDs.py
    'bEmoteHack': False,     # emotes (executions removed in v6.1, BACK in v8.24)
    'bUnlockEmotes': True,   # v8.30: emote ownership unlock (vault/wheel list)
    'iEmoteSel': 0,
    'bExecHack': False,     # v8.24: executions (hero_execution_data feed)
    # dynamic int keys arrive from the menu: iSkin_<equip_id>
})

try:
    _plog('[V8] R23 force mode retired - saved toggle value is ignored')
except Exception:
    pass

def _read_udp_thread():
    if not _udp_initialized:
        _init_udp()
    while True:
        try:
            data, _addr = _recv_sock.recvfrom(65536)
            if data:
                parsed = json.loads(data.decode('utf-8'))
                if isinstance(parsed, dict):
                    sync_attrs.update(parsed)
                    # v7.30R17: mirror REMOVED - the ORIGINAL BSB block
                    # reads bHeroSkinHack live on every hook call, so the
                    # menu toggle is a REAL on/off again (default on).
                    fn = globals().get('_load_skinsel')
                    if fn:
                        try: fn()
                        except Exception: pass
        except socket.timeout:
            pass
        except Exception:
            pass

if not _ALREADY_LOADED:
    _init_udp()
    threading.Thread(target=_read_udp_thread, daemon=True).start()

_stage('config', 'ok')
_stage('imports', 'start')
# Game class imports (skin targets only). Missing classes
# become dummies so HOOK v2 logs them instead of dying.
class _Missing:
    pass

try:
    from gclient.framework.entities.space import Space
except Exception as _e:
    Space = _Missing
    _plog("[IMPORT] Space failed: %r" % (_e,))

try:
    from gclient.gameplay.logic_base.equips.equip_case import EquipCaseFactory
except Exception as _e:
    EquipCaseFactory = _Missing
    _plog("[IMPORT] EquipCaseFactory failed: %r" % (_e,))

try:
    from gclient.gamesystem.entities.hall_doll import Doll
except Exception as _e:
    Doll = _Missing
    _plog("[IMPORT] Doll failed: %r" % (_e,))

try:
    from gclient.gamesystem.models.hall_show_model import HallShowModel
except Exception as _e:
    HallShowModel = _Missing
    _plog("[IMPORT] HallShowModel failed: %r" % (_e,))
