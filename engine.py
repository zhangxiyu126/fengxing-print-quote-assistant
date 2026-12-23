# -*- coding: utf-8 -*-
"""书刊本册报价程序 - 计价引擎 v1.6

规则：
- 按本报价；大度(889x1194)/正度(787x1092)双支持；成品开数自动推荐可手动改
- 装订四方式：装订费 = max(开机费, 帖数x每帖单价x本数, 单本起步价x本数)
- 印刷按机型"每套版"计价(一套版=一个印面)：
  常规机型: 每套版 印次<=1000 按开机费; >1000 = 开机费+千印单价x超出千印数(不足千按千取整)
  六开单色机: 每套版 印次<=5000 按开机费57.5; >5000 = 11.5 x 千印次
  加放印张每套版: <=1000印次 加放基数张; >1000 = 基数 + 每千印加放张 x 超出千数(取整)
- 版套数(正背合计) = ceil(总P数 / 每面上机纸可拼P数)，如内页64P 每面拼8P -> 8套版
  每套版印次 = 成品本数(每本书每套版各印1次)；印工 = 版套数 x 每套版费(按其印次阶梯)
  总印次 = 本数 x P数/本 / 每面拼P数/次 (如64P 每面拼8P 1000本 -> 总印次 = 1000x64/8 = 8000印次)
  加放印张 = 版套数 x 每套版加放；版费 = 版套数 x PS版价
  内页64P 对开(每面8P) 1000本 -> 总印次8000 = 8套版 x 印次1000(按开机费260) = 2080元
  封面4P 成品16开 对开上机可拼8P -> 4/8=1/2 -> 对开自翻联2(1套版翻面印)
- 机型印刷幅面校验(拼版前置条件)：幅面不写死在引擎里，随工价表
  (工价键 机型_*_最大过纸 / 机型_*_印刷面积，参数设置-印刷机型 可改)。
  出厂值(mm 最大过纸/有效印刷面积)：
  对开四色机  720x1030 / 705x1020
  对开双色机  920x650  / 900x640
  对开单色机  920x650  / 900x640
  四开四色机  660x480  / 650x470
  六开四色机  520x360  / 505x345
  六开单色机  470x365  / 450x345
  印刷内容(封面展开/成品页尺寸,任一朝向)须<=机型最大过纸(留2%余量)；
  上机纸过机校验：标准开数纸装得进最大过纸，或 上机开数不细于机型设计开数
  (六开机可过六开/八开纸按内容裁小；四开纸比六开机最大过纸大 -> 过不了)；
  拼版内容须<=有效印刷面积；
  每面拼P数 = min(有效面积内几何拼数, 成品开数/上机开度)；不满足时报错并提示可用机型
  封面版套数按机台色组数折算：四色机印4色=1套版/面、双色机=2、单色机=4
  (单色机印正背4+4色=8套版，费用高于四色机，自动选型据此比较)
- 内页(内页1/内页2，备注可改，各组单独计价)：
  联拼几何自动(可手动改)；版套数手动输入(空=自动推荐)；
  每套版印次 = 本数 x 内页P数 / 每套版拼P数 / 版套数；
  总印次 = 版套数 x 每套版印次 = 本数 x P数/本 / 每面拼P/次(与版套数无关)；
  纸费 = (上机张数+版套数x每套加放)/上机开数 x 吨价/每吨张数；
  印工 = 版套数 x 每套版费(按每套印次阶梯)；版费 = 版套数 x PS版价
- 封面：横式/竖式 + 胶左/胶头 -> 展开尺寸 -> 封面开数 ->
  展开单面占用成品P数 = 成品开数/封面开数(如420x285=8开 -> 占2P)；
  联拼 = min(每面可拼P数/展开占P, 有效面积内几何拼数)；
  如 210x285 4P 封面(展开8开占2P): 对开->联拼4、四开->联拼2、八开->联拼1
  印次 = 上机张数；版费 = 版套数 x 每套色块 x PS版价
- 封面工艺：丝印UV/覆膜/模切/击凸 按开度 max(开机费,印张数x单价)；
  烫金 max(开机费,面积cm2x单价)；版费手动输入另算；覆膜 亮膜/哑膜 分开计价
- 报价 = 成本 ÷ (1-利润率%)，利润率由界面输入框给定（参数设置中的利润率为默认值）
- 设计排版费/其他费用：界面手动输入，>0 时计入成本合计
- 过油：封面/内页可勾选，按同样上机开度的四色机阶梯计价，印次=上机张数x2(正背过油)：
  对开: 印张x2/1000<=1 按开机费260; >1 = 260 + ceil(印张x2/1000-1) x 60
  四开: 同口径 180/30；六开(含八开): 同口径 110/15（费率取自工价表对应四色机）
"""
import math

def _r1(x):
    """四舍五入到1位小数(round half up, 与 JS Math.round 一致)。"""
    return math.floor(x * 10 + 0.5) / 10.0

PAPER_SPECS = {"大度": (889.0, 1194.0), "正度": (787.0, 1092.0)}
# 成品开度：按成品尺寸匹配标准开张(同时比较长宽，避免只按面积误判)
STANDARD_PRODUCT_OPENINGS = (1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64, 96, 128)


def guess_product_opening(L, W):
    """成品尺寸 -> 最接近的标准成品开度，返回 (规格, 开数)。
    枚举各开度的整数切法并比较长宽尺寸，而不是只比较面积：
    例 364x270 -> 正度8开；182x90 -> 正度48开。"""
    try:
        L, W = float(L), float(W)
    except (TypeError, ValueError):
        return "大度", 1
    if L <= 0 or W <= 0:
        return "大度", 1
    best = None
    for spec, (pw, ph) in PAPER_SPECS.items():
        for n in STANDARD_PRODUCT_OPENINGS:
            for a in range(1, int(math.sqrt(n)) + 1):
                if n % a:
                    continue
                b = n // a
                for cw, ch in ((pw / a, ph / b), (pw / b, ph / a)):
                    err = abs(math.log(cw / L)) + abs(math.log(ch / W))
                    if best is None or err < best[0]:
                        best = (err, spec, n)
    return best[1], best[2]


OPENING_PIECES = {"整张(全开)": 1, "对开": 2, "三开": 3, "四开": 4,
                  "六开": 6, "八开": 8, "十二开": 12, "十六开": 16}
# 上机开度统一口径：对开/三开/四开/六开/八开/十二开/十六开（界面可手填，如 10开）
OPENING_LIST = ["自动", "对开", "三开", "四开", "六开", "八开", "十二开", "十六开"]
_CN_NUM = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7,
           "八": 8, "九": 9, "十": 10, "对": 2}


def opening_pieces(op):
    """上机开度 -> 全开纸每张可开份数。
    支持标准名(对开…十六开)与手填写法："10开"/"10"/"十二开"/"大度十六开"；
    无法识别返回 0"""
    t = str(op or "").strip()
    for sp in ("大度", "正度"):
        if t.startswith(sp):
            t = t[len(sp):]
            break
    tb = t.replace("（", "(").replace("）", ")")
    if tb in ("整张(全开)", "整张", "全张", "全开"):
        return 1
    t = t.replace("开", "").strip()
    if t in ("整张", "全张", "全"):          # "全开"去"开"后剩"全"
        return 1
    if not t or t in ("自动",):
        return 0
    if t.isdigit():
        return int(t)
    if "十" in t:                     # 十二/十六/二十/二十四…
        a, _, b = t.partition("十")
        return (_CN_NUM.get(a, 1) if a else 1) * 10 + (_CN_NUM.get(b, 0) if b else 0)
    return _CN_NUM.get(t, 0)

# 信封页签：上机开度与其它页签统一（不再区分大度/正度）；
# 旧参数里的"正度六开"等带前缀写法仍可被 opening_pieces/split_opening 解析
ENV_OPENINGS = list(OPENING_LIST)


def split_opening(op):
    """解析带规格前缀的上机开度："正度六开" -> ("正度", "六开")；无前缀 -> (None, 原值)"""
    t = str(op or "").strip()
    for sp in ("大度", "正度"):
        if t.startswith(sp):
            return sp, t[len(sp):]
    return None, t


def envelope_types(prices):
    """标准信封表(成品宽, 成品高, 展开宽, 展开高)；
    展开尺寸可用工价键 信封_展开_<型号> 手动覆盖(格式 宽x高，留空=程序内置)"""
    out = {}
    for name, (cw, ch, w, h) in ENVELOPE_TYPES.items():
        ov = parse_size(prices.get("信封_展开_" + name), None)
        out[name] = (cw, ch, ov[0], ov[1]) if ov else (cw, ch, w, h)
    return out

# mode="std":  每套版 <=1000印次按开机费; >1000 = 开机费+千印x超出千数(不足千按千)
#              加放: <=1000印次 加loss_base张; >1000 加 loss_base+loss_perk x 超出千数
# mode="flat": 每套版 <=flat_k印次按开机费; >flat_k = 千印单价 x 千印次
# 机型幅面(最大过纸/有效印刷面积)不在此写死：统一放在 MACHINE_SIZES -> DEFAULT_PRICES，
# 引擎一律按工价表取值(工价键 机型_*_最大过纸 / 机型_*_印刷面积)
MACHINES = [
    {"name": "对开四色机", "kai": 2, "colors": 4, "start": 260, "perK": 60,
     "loss_base": 80, "loss_perk": 3, "mode": "std"},
    {"name": "对开双色机", "kai": 2, "colors": 2, "start": 200, "perK": 30,
     "loss_base": 40, "loss_perk": 2, "mode": "std"},
    {"name": "对开单色机", "kai": 2, "colors": 1, "start": 100, "perK": 20,
     "loss_base": 40, "loss_perk": 2, "mode": "std"},
    {"name": "四开四色机", "kai": 4, "colors": 4, "start": 180, "perK": 40,
     "loss_base": 80, "loss_perk": 3, "mode": "std"},
    {"name": "六开四色机", "kai": 6, "colors": 4, "start": 110, "perK": 15,
     "loss_base": 80, "loss_perk": 3, "mode": "std"},
    {"name": "六开单色机", "kai": 6, "colors": 1, "start": 57.5, "perK": 11.5,
     "loss_base": 80, "loss_perk": 3, "mode": "flat", "flat_k": 5000},
]

# 机型幅面出厂值(mm)：写入 DEFAULT_PRICES(即工价参数设置的出厂数据)，
# 引擎校验严格按工价表数值执行；界面留空/非法回落到此出厂值
MACHINE_SIZES = {
    "对开四色机": ("720x1030", "705x1020"),
    "对开双色机": ("920x650", "900x640"),
    "对开单色机": ("920x650", "900x640"),
    "四开四色机": ("660x480", "650x470"),
    "六开四色机": ("520x360", "505x345"),
    "六开单色机": ("470x365", "450x345"),
}

SHEET_TOL = 1.02     # 最大过纸尺寸允许约2%余量(幅面为常见约数)

# ---- 开度计算器(参照 开度计算器.exe)：四边留边各3mm + 咬口10mm；
#      规格推荐按 每件成品用纸面积最小(纸费最省)，开数=整张可排件数 ----
KAI_EDGE = 3.0
KAI_BITE = 10.0


def sheet_layout(pw, ph, w, h):
    """全开纸上排成品：正向/旋转90°取件数多者。返回 dict(count, util, ...)"""
    uw = pw - KAI_EDGE * 2
    uh = ph - KAI_EDGE * 2 - KAI_BITE
    normal = int(uw // w) * int(uh // h)
    rotated = int(uw // h) * int(uh // w)
    if rotated > normal:
        direction, count = "旋转90°", rotated
        across, down = int(uw // h), int(uh // w)
        piece_w, piece_h = h, w
    else:
        direction, count = "正向", normal
        across, down = int(uw // w), int(uh // h)
        piece_w, piece_h = w, h
    util = count * w * h / (uw * uh) * 100 if uw * uh else 0.0
    return {"pw": pw, "ph": ph, "uw": uw, "uh": uh, "count": count,
            "direction": direction, "across": across, "down": down,
            "remw": uw - across * piece_w, "remh": uh - down * piece_h,
            "util": util}


def recommend_spec_kai(w, h):
    """比较 大度/正度：按 每件成品占用全开纸面积最小 选规格（=纸费最省）。
    注意不能只比件数：如185x260 大度18件(面积/件0.0590m2) vs 正度16件(0.0537m2)，
    件数少但每件用纸更省、纸费更低，应选正度16开。
    返回(规格, 开数, 布局dict)"""
    best = None
    for spec in ("大度", "正度"):
        pw, ph = PAPER_SPECS[spec]
        lay = sheet_layout(pw, ph, w, h)
        if lay["count"] <= 0:
            continue
        area_pp = pw * ph / float(lay["count"])      # 每件成品摊到的全开纸面积
        key = (area_pp, -lay["count"], -lay["util"])
        if best is None or key < best[0]:
            best = (key, spec, lay)
    if best is None:
        return "大度", 16, sheet_layout(*PAPER_SPECS["大度"], w, h)
    return best[1], int(best[2]["count"]), best[2]


def _default_prices():
    p = {
        # 开度工艺 [开机费, 印张单价]
        "UV_对开": [150, 0.50], "UV_四开": [100, 0.25], "UV_八开": [80, 0.12],
        # 覆膜 亮膜/哑膜 分开计价 [开机费, 印张单价]
        "覆膜_对开_亮膜": [120.0, 0.22], "覆膜_对开_哑膜": [120.0, 0.22],
        "覆膜_四开_亮膜": [80, 0.18], "覆膜_四开_哑膜": [80, 0.25],
        "覆膜_八开_亮膜": [60, 0.10], "覆膜_八开_哑膜": [60.0, 0.12],
        "模切_对开": [200, 0.20], "模切_四开": [150, 0.12], "模切_八开": [100, 0.06],
        "击凸_对开": [150, 0.15], "击凸_四开": [110, 0.10], "击凸_八开": [80, 0.06],
        "烫金_开机费": 200, "烫金_元每cm2": 0.02,
        "版费_PS_CTP": 0.0, "版费_烫金版": 80, "版费_击凸版": 100, "版费_模切版": 150,
        "内页_拼版边距_mm": 0.0,
        # 单页折页：折页机/压痕机 千张内开机费 + 超千每千单价（按折次/压痕道数累加）
        "折页_开机费": 150.0, "折页_每折每张": 0.05,
        "压痕_开机费": 60.0, "压痕_每张": 0.02,
        # 不干胶（材料按印张面积x平方单价；印工按机型machine_set_fee、放数按机型加放,v1.9.32；
        # 划线/扎钢刀 = 开机费 + 每千张 x (千张数-1)）
        "不干胶_划线_开机费": 50.0, "不干胶_划线_每张": 0.03,
        "不干胶_扎钢刀_开机费": 80.0, "不干胶_扎钢刀_每千张": 30.0,
        # 联单（详见 engine_lian.py）；印工统一按机型 machine_set_fee，无独立联单印工价(v1.9.31)
        "联单_配联_元每千印张": 2.0, "联单_胶头_元每千印张": 1.5,
        "联单_包本_元每本": 0.1, "联单_封面印字_元每本": 0.0,
        "联单_垫卡纸_元每本": 0.15, "联单_放数_张": 0.0,
        "联单_拼版边距_mm": 0.0,
        "利润率": 10.0, "税费": 0.0, "运费": 0.0, "修边_mm": 6.0,
        # 信封展开尺寸出厂值(mm)：留空回落 ENVELOPE_TYPES 内置
        "信封_展开_2号(B6) 成品176x110": "215x235",
        "信封_展开_5号(DL) 成品220x110": "230x255",
        "信封_展开_6号(ZL) 成品230x120": "255x266",
        "信封_展开_7号(C5) 成品229x162": "339x264",
        "信封_展开_9号(C4) 成品324x229": "364x473",
    }
    for m in MACHINES:
        p["机型_%s_开机费" % m["name"]] = m["start"]
        p["机型_%s_千印" % m["name"]] = m["perK"]
        p["机型_%s_加放千印内" % m["name"]] = m.get("loss_base", 0)
        p["机型_%s_加放每千印" % m["name"]] = m.get("loss_perk", 0)
        ms, ps = MACHINE_SIZES.get(m["name"], ("", ""))
        p["机型_%s_最大过纸" % m["name"]] = ms
        p["机型_%s_印刷面积" % m["name"]] = ps
        if m.get("mode") == "flat":
            p["机型_%s_门槛印次" % m["name"]] = m.get("flat_k", 5000)
    for b in BINDINGS_SRC:
        p["装订_%s_每帖页数" % b["name"]] = b["pp"]
        p["装订_%s_开机费" % b["name"]] = b["start"]
        p["装订_%s_每帖单价" % b["name"]] = b["perTie"]
        p["装订_%s_单本起步价" % b["name"]] = b["perBook"]
    return p


BINDINGS = [
    {"name": "骑马钉",   "pp": 8,  "start": 150, "perTie": 0.035, "perBook": 0.10},
    {"name": "无线胶装", "pp": 16, "start": 350, "perTie": 0.035, "perBook": 0.30},
    {"name": "锁线胶装", "pp": 16, "start": 450, "perTie": 0.08, "perBook": 1.50},
    {"name": "硬壳精装", "pp": 16, "start": 500, "perTie": 0.08, "perBook": 10.0},
]
BINDINGS_SRC = BINDINGS

DEFAULT_PRICES = _default_prices()


def parse_size(s, default):
    """解析 "宽x高" 尺寸字符串（容忍 ×/*/X/空格），非法或空返回 default"""
    if s is None or str(s).strip() == "":
        return default
    t = str(s).strip().lower().replace("×", "x").replace("*", "x")
    for sep in ("x", ","):
        if sep in t:
            try:
                a, b = t.split(sep, 1)
                fw, fh = float(a.strip()), float(b.strip())
                if fw > 0 and fh > 0:
                    return (fw, fh)
            except ValueError:
                pass
            break
    return default


NO_PRESS_IDX = -1                    # 机型"不印刷(只算纸)"的索引
NO_PRESS_NAME = "不印刷(只算纸)"


def machine_params(prices, idx):
    # 机型"无"：不印刷，只算纸张费用（无开机费/千印/加放，幅面不限）
    if idx is not None and int(idx) == NO_PRESS_IDX:
        return {"name": NO_PRESS_NAME, "kai": 1, "colors": 4, "mode": "std",
                "max_sheet": None, "print": (99999.0, 99999.0),
                "start": 0.0, "perK": 0.0, "loss_base": 0.0, "loss_perk": 0.0,
                "flat_k": 0.0, "no_press": True}
    m = MACHINES[int(idx)]
    d = {"name": m["name"], "kai": m["kai"], "colors": int(m.get("colors", 4)),
         "mode": m.get("mode", "std"),
         "no_press": False,
         "start": float(prices.get("机型_%s_开机费" % m["name"], m["start"])),
         "perK": float(prices.get("机型_%s_千印" % m["name"], m["perK"])),
         "loss_base": float(prices.get("机型_%s_加放千印内" % m["name"],
                                       m.get("loss_base", 0))),
         "loss_perk": float(prices.get("机型_%s_加放每千印" % m["name"],
                                       m.get("loss_perk", 0))),
         "flat_k": float(prices.get("机型_%s_门槛印次" % m["name"],
                                    m.get("flat_k", 5000)))}
    # 幅面严格按工价表取值：工价键 "机型_×××_最大过纸" / "机型_×××_印刷面积"，
    # 格式 "宽x高"（如 "470x365"）；留空/非法回落 DEFAULT_PRICES 出厂值(也是工价数据)
    d["max_sheet"] = parse_size(
        prices.get("机型_%s_最大过纸" % m["name"]),
        parse_size(DEFAULT_PRICES.get("机型_%s_最大过纸" % m["name"]), None))
    d["print"] = parse_size(
        prices.get("机型_%s_印刷面积" % m["name"]),
        parse_size(DEFAULT_PRICES.get("机型_%s_印刷面积" % m["name"]), None))
    # 全局纸张放数：工价键 纸张放数_张 / 纸张放数_每千张（全软件统一，覆盖各机型）；
    # 留空=按各机型自己的加放（工价键 机型_×××_加放千印内 / 加放每千印）
    gb = prices.get("纸张放数_张")
    gp = prices.get("纸张放数_每千张")
    try:
        if gb not in (None, ""):
            d["loss_base"] = float(gb)
    except (TypeError, ValueError):
        pass
    try:
        if gp not in (None, ""):
            d["loss_perk"] = float(gp)
    except (TypeError, ValueError):
        pass
    return d


def machine_set_fee(mach, sheets):
    """一套版的印工费与加放印张(印次=上机张数, 超出千印数不足千按千取整)
    返回 (每套版印工费, 每套版加放张数, 过程文本)"""
    s = int(round(sheets))
    # 纸张放数(加放)按机型统一：<=1000印次加 loss_base 张；超出部分每千印再加 loss_perk 张。
    # 阶梯计价机型(flat)同样要放数，否则纸费会少算（以前 flat 直接返回0）
    if s <= 1000:
        addon = mach.get("loss_base", 0)
    else:
        extra = int(math.ceil((s - 1000) / 1000.0))
        addon = mach.get("loss_base", 0) + mach.get("loss_perk", 0) * extra
    if mach.get("mode") == "flat":
        k = int(mach.get("flat_k", 5000))
        if s <= k:
            return mach["start"], addon, "印次%d<=%d 按开机费%g，放数%g张" % (
                s, k, mach["start"], addon)
        fee = mach["perK"] * s / 1000.0
        return fee, addon, "印次%d>%d: %g元x%.1f千印，放数%g张" % (
            s, k, mach["perK"], s / 1000.0, addon)
    if s <= 1000:
        fee = mach["start"]
        proc = "印次%d<=1000 按开机费%g" % (s, mach["start"])
    else:
        fee = mach["start"] + mach["perK"] * extra
        proc = "印次%d>1000: 开机费%g+千印%gx%d千(不足千按千)" % (
            s, mach["start"], mach["perK"], extra)
    return fee, addon, proc


def binding_params(prices, idx):
    b = BINDINGS[int(idx)]
    return {"name": b["name"],
            "pp": float(prices.get("装订_%s_每帖页数" % b["name"], b["pp"])),
            "start": float(prices.get("装订_%s_开机费" % b["name"], b["start"])),
            "perTie": float(prices.get("装订_%s_每帖单价" % b["name"], b["perTie"])),
            "perBook": float(prices.get("装订_%s_单本起步价" % b["name"], b["perBook"]))}


def opening_sizes(spec, opening):
    w, h = PAPER_SPECS[spec]
    k = opening_pieces(opening) or 1
    if k <= 1:
        return [(w, h)]
    out = []
    for a in range(1, k + 1):
        if k % a:
            continue
        b = k // a
        out.append((_r1(w / a), _r1(h / b)))
        if (a, b) != (b, a):
            out.append((_r1(w / b), _r1(h / a)))
    return out


def recommend_layout(sheet_w, sheet_h, w, h, margin):
    uw, uh = sheet_w - 2 * margin, sheet_h - 2 * margin
    if uw <= 0 or uh <= 0:
        return []
    options = []
    for rot in (False, True):
        pw, ph = (h, w) if rot else (w, h)
        if pw <= 0 or ph <= 0:
            continue
        nx, ny = int(uw // pw), int(uh // ph)
        if nx * ny > 0:
            options.append((nx * ny, nx, ny, rot))
    seen, result = set(), []
    for o in sorted(options, key=lambda x: -x[0]):
        if o[0] not in seen:
            seen.add(o[0])
            result.append(o)
    return result


def best_layout_for_opening(spec, opening, L, W, margin):
    best = None
    for sw, sh in opening_sizes(spec, opening):
        opts = recommend_layout(sw, sh, L, W, margin)
        if opts and (best is None or opts[0][0] > best[0]):
            best = (opts[0][0], sw, sh, opts)
    if best is None:
        return 0, 0, 0, []
    return best


def recommend_product_opening(spec, w, h, trim=6.0):
    pw, ph = PAPER_SPECS[spec]
    for k in sorted(OPENING_PIECES.values(), reverse=True):
        for a in range(1, k + 1):
            if k % a:
                continue
            b = k // a
            cw, ch = pw / a - trim, ph / b - trim
            if (w <= cw and h <= ch) or (w <= ch and h <= cw):
                return k
    return 16


def ton_sheets(g, spec):
    if g <= 0:
        return 0.0
    w, h = PAPER_SPECS[spec]
    return 1000000.0 / (g * (w / 1000.0) * (h / 1000.0))


def cover_flat_size(cp, bw, bh, glue="胶左"):
    """封面展开尺寸(mm，不含背脊厚度与出血)
    cp<=2 单页不展开；胶左=2宽x高；胶头=宽x2高
    bw,bh 为成品方向修正后的宽高(横式已互换)"""
    if cp <= 2:
        return bw, bh
    if glue == "胶头":
        return bw, 2.0 * bh
    return 2.0 * bw, bh


def cover_opening(spec, flat_w, flat_h, trim=6.0):
    """按展开尺寸推荐封面开数(最大开数优先，放得下即可)"""
    return recommend_product_opening(spec, flat_w, flat_h, trim)


def kai_val(x):
    try:
        return int(x)
    except (TypeError, ValueError):
        return opening_pieces(str(x)) or 2


def kai_name(k):
    for n, v in OPENING_PIECES.items():
        if v == k:
            return n
    return "%s开" % k


def oil_machine_idx(opening):
    """过油按"同样开度的四色机"费率计价：对开→对开四色机(0)、四开→四开四色机(3)、
    六开/八开→六开四色机(4)；印次=上机张数x2(正背过油)，阶梯同四色机开机费/千印"""
    kv = kai_val(opening)
    if kv <= 2:
        return 0
    if kv <= 4:
        return 3
    return 4


def sheet_fit(mach, spec, opening):
    """上机纸按整张纸标准开数裁切(任一朝向)是否装进机型最大过纸(留SHEET_TOL余量)。
    仅用于"上机开度自动"优先排序；手动开度用 content_fit 按内容实际裁切"""
    ms = mach.get("max_sheet")
    if not ms:
        return True
    mw, mh = ms
    for sw, sh in opening_sizes(spec, opening):
        if (sw <= mw * SHEET_TOL and sh <= mh * SHEET_TOL) or \
           (sw <= mh * SHEET_TOL and sh <= mw * SHEET_TOL):
            return True
    return False


def opening_fits(mach, spec, opening):
    """上机纸能否过机：
    - 标准开数裁切纸(任一朝向,不留余量)装得进机型最大过纸 -> 可；
    - 或 上机开数不细于机型设计开数(数字>=机型kai) -> 可
      (六开机过六开/八开纸可按内容裁小)；
    - 四开纸(444.5x597)比六开机最大过纸(出厂470x365)高的一边大且开数细于机型 -> 不可"""
    ms = mach.get("max_sheet")
    if ms:
        mw, mh = ms
        ok_sz = any((sw <= mw and sh <= mh) or (sw <= mh and sh <= mw)
                    for sw, sh in opening_sizes(spec, opening))
    else:
        ok_sz = True
    return ok_sz or kai_val(opening) >= int(mach.get("kai") or 2)


def sheet_ok(mach, spec, opening, w, h):
    """必须存在同一张上机纸：裁切尺寸过得进机型最大过纸，且装得下印刷内容(任一朝向)。
    防止"纸比内容小"或"两个条件各由不同朝向满足"的误判"""
    ms = mach.get("max_sheet")
    for sw, sh in opening_sizes(spec, opening):
        fits = True if not ms else (
            (sw <= ms[0] and sh <= ms[1]) or (sw <= ms[1] and sh <= ms[0]))
        if not fits:
            continue
        if (sw >= w and sh >= h) or (sw >= h and sh >= w):
            return True
    return False


def content_fit(mach, w, h):
    """印刷内容(封面展开/成品页尺寸,任一朝向)是否不超过机型最大过纸尺寸(留SHEET_TOL余量)。
    上机纸可按内容实际需要裁切，不再按整张纸开数裁切尺寸卡机器"""
    ms = mach.get("max_sheet")
    if not ms:
        return True
    mw, mh = ms
    return (w <= mw * SHEET_TOL and h <= mh * SHEET_TOL) or \
           (w <= mh * SHEET_TOL and h <= mw * SHEET_TOL)


def machines_fitting_content(w, h):
    return [m["name"] for m in MACHINES if content_fit(m, w, h)]


def inner_layout(mach, spec, opening, w, h, kai, margin, strict=True):
    """内页：该机型+上机开度 每面可拼P数。返回 (拼数, 失败原因)；失败拼数=0
    strict=True(自动选开度)：上机纸须按整张纸标准裁切装进机器；
    strict=False(手动开度)：上机纸可按内容实际裁切，内容装得下机器即可"""
    if not (sheet_fit(mach, spec, opening) if strict
            else (content_fit(mach, w, h) and opening_fits(mach, spec, opening))):
        return 0, "sheet"
    cap = kai // kai_val(opening)
    if cap <= 0:
        return 0, "cap"
    pw, ph = mach.get("print") or (99999, 99999)
    opts = recommend_layout(pw, ph, w, h, margin)
    geo = opts[0][0] if opts else 0
    if geo <= 0:
        return 0, "print"
    return min(geo, cap), None


def _group_quote(gname, g, qty, w, h, spec, kai, prices, item):
    """内页单组计价（按所选机型每套版）。
    机型/上机开度可自动(g["mach"]=None 或 g["opening"]="自动")：遍历可行组合
    取 印工+纸费 合计最低；版套数手动输入(g["sets"]，空/非法=自动推荐)；
    每套版印次 = 本数 x P数 / 每套版拼P数 / 版套数。
    返回 dict(p, layouts, sets, mach, opening, mach_auto, opening_auto, err)"""
    def fail(err):
        return {"p": None, "layouts": 0, "sets": 0, "mach": None,
                "opening": None, "mach_auto": False, "opening_auto": False,
                "err": err}

    ip = float(g.get("p") or 0)
    if ip <= 0:
        return fail("内页[%s] 请填写P数" % gname)
    margin = float(prices.get("内页_拼版边距_mm", 0.0))
    mach_in = g.get("mach")
    mach_in = None if mach_in is None or mach_in == "" else int(mach_in)
    opening_in = g.get("opening") or "自动"
    if opening_in != "自动" and opening_pieces(opening_in) <= 0:
        return fail("内页[%s] 上机开度「%s」无法识别；请选下拉项或手填如「10开」" % (
            gname, opening_in))
    manual = str(g.get("layouts") or "").strip()
    sets_manual = str(g.get("sets") or "").strip()
    ts = ton_sheets(float(g.get("g") or 0), spec)
    gprice = float(g.get("price") or 0)

    def lay_of(m, op):
        return inner_layout(m, spec, op, w, h, kai, margin, strict=False)

    def eff_lay(m, op):
        """计费用拼数：手动联拼优先但不超过该机型/开度物理上限，否则几何自动"""
        l, _r = lay_of(m, op)
        if l <= 0:
            return 0
        if manual:
            try:
                return max(1, min(int(float(manual)), l))
            except ValueError:
                pass
        return l

    def eval_cost(m, op, lay):
        """给定机型/开度/拼数 -> 计价要素与印工+纸费合计"""
        mn = opening_pieces(op) or 1
        auto_side = int(math.ceil(ip / (2.0 * lay)))
        auto_sets = auto_side * 2
        sheets = math.ceil(qty * (ip / 2.0) / lay)
        sets_total, sets_note = auto_sets, "自动推荐%d" % auto_sets
        if sets_manual:
            try:
                sv = int(float(sets_manual))
                if sv > 0:
                    sets_total, sets_note = sv, "手动%d" % sv
            except ValueError:
                pass
        imp_per_set = qty * ip / lay / sets_total
        set_fee, addon, set_proc = machine_set_fee(m, imp_per_set)
        fee = sets_total * set_fee
        addon_total = sets_total * addon
        full = (sheets + addon_total) / mn
        paper = full * gprice / ts if ts else 0.0
        return {"auto_side": auto_side, "auto_sets": auto_sets,
                "sets_total": sets_total, "sets_note": sets_note,
                "sheets": sheets, "imp_per_set": imp_per_set,
                "set_fee": set_fee, "addon": addon, "addon_total": addon_total,
                "set_proc": set_proc, "fee": fee, "full": full,
                "paper": paper, "total": fee + paper}

    def fixed_errors(m, op, reason):
        if not opening_fits(m, spec, op):
            ok = [x["name"] for x in MACHINES
                  if opening_fits(x, spec, op) and content_fit(x, w, h)]
            sz = max(opening_sizes(spec, op), key=lambda t: min(t))
            return ("内页[%s] 上机%s(%s纸约%gx%gmm) 超过 %s 最大过纸%gx%gmm 过不了机；"
                    "该开度可用机型：%s" % (
                        gname, op, spec, sz[0], sz[1], m["name"],
                        m["max_sheet"][0], m["max_sheet"][1],
                        "、".join(ok) or "无（请改上机开度或机型）"))
        if reason == "sheet":
            ok = machines_fitting_content(w, h)
            return ("内页[%s] %s 最大过纸%gx%gmm 装不下成品%gx%gmm；"
                    "该成品可用机型：%s" % (
                        gname, m["name"], m["max_sheet"][0],
                        m["max_sheet"][1], w, h,
                        "、".join(ok) or "无（请改成品尺寸或开数）"))
        pw, ph = m.get("print") or (0, 0)
        return ("内页[%s] %s 有效印刷面积%gx%gmm 放不下成品%gx%gmm，请改选机型" % (
            gname, m["name"], pw, ph, w, h))

    mach_auto = mach_in is None
    opening_auto = opening_in == "自动"
    if not mach_auto and not opening_auto:
        mach = machine_params(prices, mach_in)
        layouts, reason = lay_of(mach, opening_in)
        if layouts <= 0:
            return fail(fixed_errors(mach, opening_in, reason))
        layouts = eff_lay(mach, opening_in)
        cost = eval_cost(mach, opening_in, layouts)
        sel_mach, sel_op = mach, opening_in
    else:
        cands = []
        mis = range(len(MACHINES)) if mach_auto else [mach_in]
        for mi in mis:
            m = machine_params(prices, mi)
            for op in (OPENING_LIST[1:] if opening_auto else [opening_in]):
                lay = eff_lay(m, op)
                if lay <= 0:
                    continue
                c = eval_cost(m, op, lay)
                cands.append((c["total"], c["fee"], c["paper"], mi, op, lay, c))
        if not cands:
            if not mach_auto:
                m = machine_params(prices, mach_in)
                pw, ph = m.get("print") or (0, 0)
                return fail("内页[%s] %s(最大过纸%gx%gmm/有效印刷%gx%gmm)放不下成品%gx%gmm，"
                            "请改选机型或上机开度" % (
                                gname, m["name"], m["max_sheet"][0],
                                m["max_sheet"][1], pw, ph, w, h))
            ok = machines_fitting_content(w, h)
            return fail("内页[%s] 成品%gx%gmm 无可行机型/开度组合；该成品可用机型：%s" % (
                gname, w, h, "、".join(ok) or "无"))
        cands.sort(key=lambda c: (c[0], c[1], c[2], c[3], c[4]))
        _, _, _, mi_sel, op_sel, layouts, cost = cands[0]
        sel_mach = machine_params(prices, mi_sel)
        sel_op = op_sel
    mach, opening = sel_mach, sel_op
    opening_show = opening + ("(自动)" if opening_auto else "")
    mn = opening_pieces(opening) or 1
    auto_side = int(math.ceil(ip / (2.0 * layouts)))
    auto_sets = auto_side * 2
    sheets = cost["sheets"]
    sets_total = cost["sets_total"]
    sets_note = cost["sets_note"]
    imp_per_set = cost["imp_per_set"]
    set_fee, addon, set_proc = cost["set_fee"], cost["addon"], cost["set_proc"]
    fee, addon_total, full, paper = (cost["fee"], cost["addon_total"],
                                     cost["full"], cost["paper"])
    auto_txt = "；自动选型(印工+纸费最低: %s/%s)" % (mach["name"], opening) \
        if (mach_auto or opening_auto) else ""
    no_press = bool(mach.get("no_press"))
    plate = 0.0 if no_press else sets_total * float(prices["版费_PS_CTP"])
    item("内页[%s] 纸费(%s)" % (gname, g.get("type") or ""), paper,
         "%s 每面拼%dP: 上机%d张+放数%g张(%d套版x每套%g张) -> 全开%.1f张 x %s元/吨 / 每吨%.0f张%s" % (
             opening_show, int(layouts), sheets, addon_total,
             sets_total, addon, full, g.get("price"), ts,
             "（机型=不印刷：只算纸费，不计印工/版费/过油）" if no_press else ""))
    imp_total = int(round(sets_total * imp_per_set))   # 总印次 = 本数 x P/每面拼P
    imp_show = int(imp_per_set) if abs(imp_per_set - round(imp_per_set)) < 1e-9 \
        else round(imp_per_set, 1)
    if not no_press:
        item("内页[%s] 印工(%s)" % (gname, mach["name"]), fee,
             "总印次%d = %g本 x %gP/本 / 每面拼%dP/次；版套数%d套(%s, 正背各%d套) x "
             "[每套版印次%g = %g本 x %gP / 每套版拼%dP / 版套数%d: %s] = %.2f元%s" % (
                 imp_total, qty, ip, int(layouts), sets_total, sets_note,
                 auto_side,
                 imp_show, qty, ip, int(layouts), sets_total, set_proc, fee,
                 auto_txt))
        item("内页[%s] 版费" % gname, plate,
             "版套数%d套(正背合计) x PS/CTP版%g元/块" % (
                 sets_total, prices["版费_PS_CTP"]))
    if g.get("oil") and not no_press:
        m4 = machine_params(prices, oil_machine_idx(opening))
        ofee4, _oa, oproc = machine_set_fee(m4, sheets * 2)
        item("内页[%s] 过油(%s/%s)" % (gname, m4["name"], opening_show),
             ofee4, "印张%d x 2 = %d印次(正背过油)，按同开度%s阶梯计 [%s]" % (
                 sheets, sheets * 2, m4["name"], oproc))
    return {"p": ip, "layouts": int(layouts), "sets": auto_sets,
            "mach": mach["name"], "opening": opening,
            "mach_auto": mach_auto, "opening_auto": opening_auto,
            "err": None}


def calc(inp, prices):
    rows = []

    def item(name, amt, proc):
        rows.append((name, proc, amt))
        return amt

    try:
        qty = float(inp["qty"]); w = float(inp["w"]); h = float(inp["h"])
    except Exception:
        return {"error": "尺寸/数量输入有误"}
    if qty <= 0 or w <= 0 or h <= 0:
        return {"error": "成品尺寸与订单数量必须为正数"}

    # 纸张规格自动=每件成品用纸面积最小(纸费最省)；开数自动=该规格整张可排件数；手动选择优先
    spec_in = inp.get("spec")
    spec_auto = spec_in not in PAPER_SPECS
    trim = float(prices.get("修边_mm", 6.0))
    kai = int(inp.get("kai") or 0)
    kai_auto = kai <= 0
    spec_note = ""
    if spec_auto:
        spec, cnt, spec_lay = recommend_spec_kai(w, h)
        spec_note = "%s全开%d个/张(每件用纸%.0fcm2最省, 利用率%.1f%%, %s)" % (
            spec, cnt, spec_lay["pw"] * spec_lay["ph"] / cnt / 100.0,
            spec_lay["util"], spec_lay["direction"])
        if kai_auto:
            kai = max(1, cnt)
    elif kai_auto:
        spec = spec_in
        kai = max(1, int(sheet_layout(*PAPER_SPECS[spec], w, h)["count"]))
    else:
        spec = spec_in

    # ---------- 内页分组（各组单独计价，版套数手动输入）----------
    total_p = 0.0
    group_desc = []
    groups_out = []
    for g in inp.get("inner_groups") or []:
        if not g.get("on"):
            continue
        gname = g.get("name") or "内页"
        # 内页组纸张规格覆盖："大度"/"正度"手动选择优先，否则用全书规格
        gspec = g.get("spec")
        gspec = gspec if gspec in PAPER_SPECS else spec
        gkai = kai
        if gspec != spec and kai_auto:
            gkai = max(1, int(sheet_layout(*PAPER_SPECS[gspec], w, h)["count"]))
        res = _group_quote(gname, g, qty, w, h, gspec, gkai, prices, item)
        if res["err"]:
            return {"error": res["err"]}
        if res["p"] <= 0:
            return {"error": "内页[%s] 请填写P数" % gname}
        total_p += res["p"]
        group_desc.append("%s(%gP)" % (gname, res["p"]))
        groups_out.append({"name": gname, "layouts": res["layouts"],
                           "sets": res["sets"], "mach": res["mach"],
                           "opening": res["opening"],
                           "mach_auto": res["mach_auto"],
                           "opening_auto": res["opening_auto"]})
    if total_p <= 0:
        return {"error": "请至少启用一个内页并填写P数"}

    # ---------- 装订 ----------
    b = binding_params(prices, int(inp.get("bind") or 0))
    pp = float(inp.get("bind_pp") or 0) or b["pp"]
    ties = math.ceil(total_p / pp)
    b_amt = max(b["start"], ties * b["perTie"] * qty, b["perBook"] * qty)
    item("装订费(%s)" % b["name"], b_amt,
         "共%gP=%d帖 max(开机费%g, %d帖x%gx%d=%g, 起步%gx%d=%g) 取大" % (
             total_p, ties, b["start"], ties, b["perTie"], int(qty),
             ties * b["perTie"] * qty, b["perBook"], int(qty), b["perBook"] * qty))

    has_cover = bool(inp.get("cover", True))
    if has_cover:
        # ---------- 封面 ----------
        cp = float(inp.get("cp") or 4)
        c_fc = int(inp.get("c_fc") or 1); c_bc = int(inp.get("c_bc") or 0)
        orient = inp.get("orient") or "竖式"
        glue = inp.get("glue") or "胶左"
        bw, bh = (h, w) if orient == "横式" else (w, h)     # 横式=宽高互换
        flat_w, flat_h = cover_flat_size(cp, bw, bh, glue)
        # 封面纸张规格覆盖："大度"/"正度"手动选择优先，否则用全书规格
        cspec_in = inp.get("c_spec")
        cspec = cspec_in if cspec_in in PAPER_SPECS else spec
        cover_kai = cover_opening(cspec, flat_w, flat_h, trim)
        if cover_kai > 16:
            return {"error": "封面展开 %gx%g mm 超出纸张开数范围" % (flat_w, flat_h)}
        sides_cv = (1 if c_fc > 0 else 0) + (1 if c_bc > 0 else 0)
        ts_cv = ton_sheets(float(inp.get("cg") or 0), cspec)
        c_price_cv = float(inp.get("c_price") or 0)

        def cover_lay(mach, opening):
            """该机型+上机开度 可拼封面数(0=不可)
            联拼 = min(每面可拼P数/展开单面占P, 有效面积内几何拼数)
            展开单面占P = 成品开数/封面开数 (如展开8开 = 2个成品P)"""
            if not content_fit(mach, flat_w, flat_h):
                return 0
            if not opening_fits(mach, cspec, opening):
                return 0
            cap = kai // kai_val(opening)
            if cap <= 0:
                return 0
            flat_p = kai / float(cover_kai)          # 展开单面占用成品P数
            by_p = int(cap // flat_p)
            if by_p <= 0:
                return 0
            pw, ph = mach.get("print") or (0, 0)
            opts = recommend_layout(pw, ph, flat_w, flat_h, 2.0)
            geo = opts[0][0] if opts else 0
            if geo <= 0:
                return 0
            return min(by_p, geo)

        def color_sets(m, flip):
            """印工口径版套数按机台色组数折算：
            四色机印4色=1套版/面；双色机=2套版/面；单色机=4套版/面。
            自翻版正背同版 -> 取 max(正面色数,背面色数) 折算"""
            mcv = int(m.get("colors") or 4)
            if flip:
                return max(int(math.ceil(max(c_fc, c_bc) / float(mcv))), 1)
            pf = int(math.ceil(c_fc / float(mcv))) if c_fc > 0 else 0
            pb = int(math.ceil(c_bc / float(mcv))) if c_bc > 0 else 0
            return max(pf + pb, 1)

        def cover_cost(mi, op):
            """该机型+开度的 印工+纸费 合计(不可行=None)"""
            m = machine_params(prices, mi)
            u = cover_lay(m, op)
            if u <= 0:
                return None
            cap = kai // kai_val(op)
            sf_ = 2.0 * cp <= cap
            roll_ = (not sf_ and c_fc > 0 and c_bc > 0
                     and u >= 2 and u % 2 == 0)
            sf = color_sets(m, sf_ or roll_)
            sh = math.ceil(qty / u)
            sfee, addon, _p = machine_set_fee(
                m, sh * (2 if (sf_ or roll_) else 1))
            fee = sf * sfee
            fullp = (sh + sf * addon) / kai_val(op)
            paper = fullp * c_price_cv / ts_cv if ts_cv else 0.0
            return {"m": m, "op": op, "u": u, "fee": fee, "paper": paper,
                    "total": fee + paper}

        c_mach_in = inp.get("c_mach")
        c_mach_auto = c_mach_in is None
        c_kai_in = inp.get("c_kai") or "自动"
        if c_kai_in != "自动" and opening_pieces(c_kai_in) <= 0:
            return {"error": "封面上机开度「%s」无法识别；请选下拉项或手填如「10开」"
                             % c_kai_in}
        c_kai_auto = c_kai_in == "自动"
        if c_mach_auto or c_kai_auto:
            cands = []
            for mi in (range(len(MACHINES)) if c_mach_auto else [c_mach_in]):
                for op in (OPENING_LIST[1:] if c_kai_auto else [c_kai_in]):
                    c = cover_cost(mi, op)
                    if c:
                        cands.append(c)
            if not cands:
                ok = machines_fitting_content(flat_w, flat_h)
                return {"error": "封面展开%gx%gmm 无可行机型/上机开度组合；该封面可用机型：%s" % (
                    flat_w, flat_h, "、".join(ok) or "无（请改成品尺寸或开数）")}
            cands.sort(key=lambda c: (c["total"], c["fee"], c["paper"]))
            bestc = cands[0]
            cm, c_kai_name, u_auto = bestc["m"], bestc["op"], bestc["u"]
            c_auto_txt = " (自动选型: %s/%s, 印工+纸费最低)" % (cm["name"], c_kai_name)
        else:
            cm = machine_params(prices, c_mach_in)
            c_kai_name = c_kai_in
            u_auto = cover_lay(cm, c_kai_name)
            c_auto_txt = ""
            if u_auto <= 0:
                if not content_fit(cm, flat_w, flat_h):
                    ok = machines_fitting_content(flat_w, flat_h)
                    err = ("%s 最大过纸%gx%gmm 装不下封面展开%gx%gmm；该封面可用机型：%s" % (
                        cm["name"], cm["max_sheet"][0], cm["max_sheet"][1],
                        flat_w, flat_h,
                        "、".join(ok) or "无（请改成品尺寸或开数）"))
                elif not opening_fits(cm, cspec, c_kai_name):
                    ok = [x["name"] for x in MACHINES
                          if opening_fits(x, cspec, c_kai_name) and
                          content_fit(x, flat_w, flat_h)]
                    sz = max(opening_sizes(cspec, c_kai_name), key=lambda t: min(t))
                    err = ("%s 为%d开机(最大过纸%gx%gmm)，过不上机%s(%s纸约%gx%gmm)；"
                           "该开度可用机型：%s" % (
                               cm["name"], int(cm.get("kai") or 2),
                               cm["max_sheet"][0], cm["max_sheet"][1],
                               c_kai_name, cspec, sz[0], sz[1],
                               "、".join(ok) or "无（请改上机开度或机型）"))
                else:
                    sug = []
                    for m in MACHINES:
                        for op in OPENING_LIST[1:]:
                            if cover_lay(m, op) > 0:
                                sug.append("%s(%s)" % (m["name"], op))
                                break
                    pw, ph = cm.get("print") or (0, 0)
                    err = ("封面展开%gx%gmm(占%gP/面) 上机%s每面仅可拼%dP，%s 有效印刷面积%gx%gmm(最大过纸%gx%gmm)放不下；"
                           "可改用：%s" % (
                               flat_w, flat_h, kai / float(cover_kai), c_kai_name,
                               kai // kai_val(c_kai_name), cm["name"], pw, ph,
                               cm["max_sheet"][0], cm["max_sheet"][1],
                               "、".join(dict.fromkeys(sug)) or "无"))
                return {"error": err}
        c_kai = kai_val(c_kai_name)

        manual_cv = str(inp.get("c_layouts") or "").strip()
        u_cv = float(manual_cv) if manual_cv else float(u_auto)
        cap_cv = kai // c_kai                               # 每面可拼P数
        self_flip = 2.0 * cp <= cap_cv                      # 自翻版(正背同图1套版)
        # 滚翻版：正背都印(非自翻)且上机纸每面成对拼放(联拼>=2且为偶数)
        # -> 1套版正背同版，纸张双面滚印，每套版印次 = 上机张数x2
        roll_flip = (not self_flip and c_fc > 0 and c_bc > 0
                     and u_cv >= 2 and u_cv % 2 == 0)
        sets_cv = color_sets(cm, self_flip or roll_flip)    # 版套数(按机台色组数折算)
        sheets_cv = math.ceil(qty / u_cv)
        imp_cv = sheets_cv * (2 if (self_flip or roll_flip) else 1)  # 印次
        set_fee, addon, set_proc = machine_set_fee(cm, imp_cv)
        print_cv = sets_cv * set_fee
        addon_cv = sets_cv * addon
        full_cv = (sheets_cv + addon_cv) / c_kai
        ts_cv = ton_sheets(float(inp.get("cg") or 0), cspec)
        paper_cv = full_cv * float(inp.get("c_price") or 0) / ts_cv if ts_cv else 0.0
        blocks_cv = (c_fc if self_flip else
                     max(c_fc, c_bc) if roll_flip else c_fc + c_bc)  # 每套版色块数
        no_press_cv = bool(cm.get("no_press"))              # 机型=不印刷：只算纸费
        plate_cv = 0.0 if no_press_cv else blocks_cv * float(prices["版费_PS_CTP"])
        print_cv = 0.0 if no_press_cv else print_cv
        addon_cv = 0.0 if no_press_cv else addon_cv
        cnt_cv = math.ceil(sheets_cv)                       # 工艺计价用印张数(正数,不含放数)
        if self_flip:
            flip_txt = "自翻版(1套版翻面印)"
        elif roll_flip:
            flip_txt = "滚翻版(1套版正背同版,双面滚印)"
        else:
            flip_txt = "正%d色x每色%d版+背%d色x每色%d版=%d套版" % (
                c_fc, int(math.ceil(c_fc / float(cm.get("colors") or 4))),
                c_bc, int(math.ceil(c_bc / float(cm.get("colors") or 4))), sets_cv)
        if (self_flip or roll_flip) and sets_cv > 1:
            flip_txt += "，按%d色折算%d套版" % (max(c_fc, c_bc), sets_cv)
        item("封面纸费(%s)" % (inp.get("c_mat") or ""), paper_cv,
             "%s展开%gx%gmm=%d开(占%gP/面), 上机%s联拼%d(每面可拼%dP): 上机%d张+放数%g张 -> 全开%.1f张 x %s元/吨 / 每吨%.0f张%s" % (
                 glue if cp > 2 else "单页", flat_w, flat_h, cover_kai,
                 kai / float(cover_kai), kai_name(c_kai), int(u_cv), cap_cv,
                 sheets_cv, addon_cv, full_cv,
                 inp.get("c_price"), ts_cv,
                 "（机型=不印刷：只算纸费，不计印刷/版费/过油/工艺）" if no_press_cv else ""))
        if not no_press_cv:
            item("封面印刷费(%s)" % cm["name"], print_cv,
                 "版套数%d x [%s] = %.2f元 (%s, 印次%d=%s)%s" % (
                     sets_cv, set_proc, print_cv, flip_txt, imp_cv,
                     "上机%d张x2双面" % sheets_cv if (self_flip or roll_flip)
                     else "上机张数", c_auto_txt))
            item("封面版费", plate_cv,
                 "版套数%d x %d色块 x PS/CTP版%g元" % (sets_cv, blocks_cv, prices["版费_PS_CTP"]))
        if inp.get("c_oil") and not no_press_cv:
            m4 = machine_params(prices, oil_machine_idx(c_kai_name))
            ofee4, _oa, oproc = machine_set_fee(m4, sheets_cv * 2)
            item("封面过油(%s/%s)" % (m4["name"], kai_name(c_kai)), ofee4,
                 "印张%d x 2 = %d印次(正背过油)，按同开度%s阶梯计 [%s]" % (
                     sheets_cv, sheets_cv * 2, m4["name"], oproc))

        # ---------- 工艺 ----------
        if inp.get("p_uv") and not no_press_cv:
            key = "UV_%s" % kai_name(kai_val(inp.get("uv_kai") or 2))
            pr = prices.get(key) or [150, 0.5]
            a = max(pr[0], cnt_cv * pr[1])
            item("丝印UV(%s)" % kai_name(kai_val(inp.get("uv_kai") or 2)), a,
                 "max(开机费%g, 印张%d x %s = %.2f) 取大" % (pr[0], cnt_cv, pr[1], cnt_cv * pr[1]))
        if inp.get("p_foil") and not no_press_cv:
            area = float(inp.get("foil_l") or 0) * float(inp.get("foil_w") or 0) / 100.0 \
                * float(inp.get("foil_n") or 1) * cnt_cv
            a = max(float(prices["烫金_开机费"]), area * float(prices["烫金_元每cm2"]))
            item("烫金", a,
                 "面积%.0fcm2 x %g元/cm2=%.2f vs 开机费%g 取大" % (
                     area, prices["烫金_元每cm2"], area * float(prices["烫金_元每cm2"]),
                     prices["烫金_开机费"]))
            item("烫金版费", float(inp.get("foil_plate") or 0), "版费另算")
        if inp.get("p_emb") and not no_press_cv:
            ek = kai_name(kai_val(inp.get("emb_kai") or 2))
            pr = prices.get("击凸_%s" % ek) or [150, 0.15]
            a = max(pr[0], cnt_cv * pr[1])
            item("击凸(%s)" % ek, a,
                 "max(开机费%g, 印张%d x %g=%.2f) 取大" % (pr[0], cnt_cv, pr[1], cnt_cv * pr[1]))
            item("击凸版费", float(inp.get("emb_plate") or 0), "版费另算")
        if inp.get("p_film") and not no_press_cv:
            fk = kai_name(kai_val(inp.get("film_kai") or 2))
            ft = inp.get("film_type") or "亮膜"
            pr = (prices.get("覆膜_%s_%s" % (fk, ft))
                  or prices.get("覆膜_%s" % fk) or [100, 0.35])
            a = max(pr[0], cnt_cv * pr[1])
            item("覆膜(%s·%s)" % (fk, ft), a,
                 "max(开机费%g, 印张%d x %s = %.2f) 取大" % (pr[0], cnt_cv, pr[1], cnt_cv * pr[1]))
        if inp.get("p_die") and not no_press_cv:
            key = "模切_%s" % kai_name(kai_val(inp.get("die_kai") or 2))
            pr = prices.get(key) or [200, 0.2]
            a = max(pr[0], cnt_cv * pr[1])
            item("模切(%s)" % kai_name(kai_val(inp.get("die_kai") or 2)), a,
                 "max(开机费%g, 印张%d x %s = %.2f) 取大" % (pr[0], cnt_cv, pr[1], cnt_cv * pr[1]))
            item("模切版费", float(inp.get("die_plate") or 0), "版费另算")

    else:
        # 无封面：封面纸费/印刷/版费/工艺全部不计，只算内页+装订
        flat_w = flat_h = 0.0
        cover_kai = 0
        u_cv = sheets_cv = cap_cv = sets_cv = 0
        self_flip = False
        roll_flip = False
        sides_cv = 0
        cnt_cv = 0
        c_kai = 1
        paper_cv = print_cv = plate_cv = 0.0
        no_press_cv = False
        c_mach_auto = c_kai_auto = False
        cm = {"name": "-"}
    # ---------- 手动输入的其他成本 ----------
    dfee = float(inp.get("design_fee") or 0)
    if dfee > 0:
        item("设计排版费", dfee, "手动输入")
    ofee = float(inp.get("other_fee") or 0)
    if ofee > 0:
        item("其他费用", ofee, "手动输入")

    cost = sum(r[2] for r in rows)
    rate = float(inp.get("rate") if str(inp.get("rate") or "").strip()
                 else prices.get("利润率", 10.0))
    quote = cost / (1 - rate / 100.0) if rate < 100 else cost
    quote += float(prices.get("税费", 0) or 0) + float(prices.get("运费", 0) or 0)

    return {
        "error": None, "rows": rows, "cost": cost, "quote": quote,
        "unit": quote / qty, "kai": kai, "ties": ties, "has_cover": has_cover,
        "cover_kai": cover_kai, "u_cv": int(u_cv), "sheets_cv": sheets_cv,
        "cap_cv": cap_cv, "sets_cv": sets_cv, "self_flip": self_flip,
        "roll_flip": roll_flip,
        "flat_w": flat_w, "flat_h": flat_h, "sides_cv": sides_cv,
        "group_desc": group_desc, "groups_out": groups_out, "total_p": total_p,
        "spec": spec, "spec_out": spec if spec_auto else None,
        "kai_out": kai if kai_auto else None, "spec_note": spec_note,
        "c_mach_out": cm["name"] if c_mach_auto else None,
        "c_mach_name": cm["name"],
        "c_kai_out": c_kai_name if c_kai_auto else None,
    }


# ==================== 单页 / 折页报价 ====================
def process_fee(sheets, start, unit, times=1):
    """折页机/压痕机：费用 = max(开机费, 每张单价 x 张数 x 折数/道数)
    - 开机费固定，不随折数/道数变化（折页默认150、压痕默认60）
    - 超过开机费按 单价x张数x折数 计：折页 0.05元/张/折、压痕 0.02元/张（压痕不乘道数）"""
    s = int(round(sheets))
    t = max(int(times), 1)
    var = float(unit) * s * t
    if var <= float(start):
        return float(start), "张数%d x %g元 x %d = %.2f <= 开机费%g，按开机费计" % (
            s, unit, t, var, start)
    return var, "张数%d x %g元 x %d = %.2f > 开机费%g，按实计" % (
        s, unit, t, var, start)


def calc_fold(inp, prices):
    """单页/折页报价
    成品(折后)宽高 x 折数/折向 -> 展开尺寸 -> 纸张规格/成品开数(可手动填写，空=按每件用纸面积最省)
    -> 上机开度与联拼(可自动，取 印工+纸费 最低) -> 印工按机型每套版(色组折算/千印阶梯/加放)
    拼版可行性(v1.9.6)：内容任一朝向过得去机型最大过纸 + 在有效印刷面积内排得下；
    上机纸按内容实际裁切，不再要求标准开数整纸同时装进机器；幅面可在工价表覆盖(机型_*_最大过纸/印刷面积)
    正背同图(自翻版)：一副版双面自翻，印次 = 上机张数 x 2（版套数按 max(正面色数,背面色数) 折算）
    折页费 = max(开机费150, 0.05元/张/折 x 折数 x 张数)；
    压痕费 = max(开机费60, 0.02元/张 x 张数)（不乘道数）
    过油 = 同上机开度四色机阶梯(张数x2 双面过油)；覆膜 = max(开机费, 印张x单价)，
    覆膜分单面/双面：双面时印张数 = 上机张数(正数,不含放数) x 2；
    印工/过油/工艺(覆膜/UV/模切/击凸/烫金)一律按正数印张计，放数只计入纸费(v1.9.28)"""
    rows = []

    def item(name, amt, proc):
        rows.append((name, proc, amt))
        return amt

    try:
        qty = float(inp["qty"]); w = float(inp["w"]); h = float(inp["h"])
        folds = int(float(inp.get("folds") or 1))
    except Exception:
        return {"error": "尺寸/数量/折数输入有误"}
    if qty <= 0 or w <= 0 or h <= 0:
        return {"error": "成品尺寸与数量必须为正数"}
    folds = max(1, min(folds, 6))
    fold_dir = inp.get("fold_dir") or "横向折"
    flat_w, flat_h = (w * folds, h) if fold_dir == "横向折" else (w, h * folds)

    # ---- 纸张规格 / 成品开数（按展开尺寸，每件用纸面积最小=纸费最省）----
    spec_in = inp.get("spec")
    # 上机开度带规格前缀（如"正度六开"）：买纸/开切规格随开度；与手动纸张规格矛盾则报错
    op_raw = str(inp.get("opening") or "自动").strip()
    op_spec, op_core = split_opening(op_raw)
    if op_spec:
        if spec_in in PAPER_SPECS and spec_in != op_spec:
            return {"error": "纸张规格(%s)与上机开度(%s)矛盾，请统一规格或将纸张规格选为「自动(推荐)」"
                    % (spec_in, op_raw)}
        spec_in = op_spec
    spec_auto = spec_in not in PAPER_SPECS
    trim = float(prices.get("修边_mm", 6.0))
    try:                                # 成品开数支持手动填写（"自动"/空=0）
        kai = int(float(str(inp.get("kai") or 0).strip() or 0))
    except ValueError:
        return {"error": "成品开数请填写数字（或选「自动」）"}
    if kai < 0:
        return {"error": "成品开数必须为正数（或选「自动」）"}
    kai_auto = kai <= 0
    spec_note = ""
    if spec_auto:
        spec, cnt, spec_lay = recommend_spec_kai(flat_w, flat_h)
        spec_note = "%s全开%d个/张(每件用纸%.0fcm2最省, 利用率%.1f%%, %s)" % (
            spec, cnt, spec_lay["pw"] * spec_lay["ph"] / cnt / 100.0,
            spec_lay["util"], spec_lay["direction"])
        if kai_auto:
            kai = max(1, cnt)
    elif kai_auto:
        spec = spec_in
        kai = max(1, int(sheet_layout(*PAPER_SPECS[spec], flat_w, flat_h)["count"]))
    else:
        spec = spec_in

    ts = ton_sheets(float(inp.get("g") or 0), spec)
    gprice = float(inp.get("price") or 0)
    fc = int(inp.get("fc") or 0)
    bc = int(inp.get("bc") or 0)
    if fc <= 0 and bc <= 0:
        return {"error": "请至少填写正面色数（或背面色数）"}
    same_img = bool(inp.get("flip"))

    def lay_of(m, op, use_cap=True):
        """该机型+上机开度 每面可排展开件数(0=不可)
        可行 = 内容(任一朝向)过得去机型最大过纸 + 在有效印刷面积内能排下；
        use_cap=True 时再按标准开数面积口径限制(每张N开纸至多 kai/N 个成品，
        用于自动选型防止纸费低估)；手动联拼 use_cap=False 以输入为准"""
        if not content_fit(m, flat_w, flat_h):
            return 0
        pw, ph = m.get("print") or (99999, 99999)
        opts = recommend_layout(pw, ph, flat_w, flat_h, 2.0)
        geo = opts[0][0] if opts else 0
        if geo <= 0:
            return 0
        if use_cap:
            cap = kai // kai_val(op)
            if cap <= 0:
                return 0
            geo = min(geo, cap)
        return geo

    def color_sets2(m):
        """版套数按机台色组数折算（正背同图自翻=取max色数）"""
        mcv = int(m.get("colors") or 4)
        if same_img:
            return max(int(math.ceil(max(fc, bc) / float(mcv))), 1)
        pf = int(math.ceil(fc / float(mcv))) if fc > 0 else 0
        pb = int(math.ceil(bc / float(mcv))) if bc > 0 else 0
        return max(pf + pb, 1)

    def cost_of(mi, op, lay):
        m = machine_params(prices, mi)
        sets = color_sets2(m)
        sh = math.ceil(qty / float(lay))
        # 正背同图(自翻版)：一副版双面自翻印刷，印次 = 上机张数 x 2
        passes = sh * 2 if same_img else sh
        sfee, addon, sproc = machine_set_fee(m, passes)
        fee = sets * sfee
        full = (sh + sets * addon) / float(kai_val(op))
        paper = full * gprice / ts if ts else 0.0
        return {"mi": mi, "op": op, "lay": lay, "m": m, "sets": sets,
                "sheets": sh, "passes": passes,
                "set_fee": sfee, "set_proc": sproc, "addon": addon,
                "fee": fee, "full": full, "paper": paper,
                "total": fee + paper}

    manual_lay = str(inp.get("layouts") or "").strip()
    mach_in = inp.get("mach")
    mach_in = None if mach_in is None or mach_in == "" else int(mach_in)
    op_in = op_core if op_spec else op_raw           # 核心开度名（去规格前缀）
    mach_auto = mach_in is None
    op_auto = op_in == "自动"

    def eff_lay(mi, op):
        """自动选型用：按标准开数面积口径(cap)与有效印刷面积(geo)取小，防纸费低估"""
        return lay_of(machine_params(prices, mi), op)

    if not mach_auto and not op_auto:
        m = machine_params(prices, mach_in)
        if not content_fit(m, flat_w, flat_h):
            ok = machines_fitting_content(flat_w, flat_h)
            return {"error": "%s 最大过纸%gx%gmm 装不下展开%gx%gmm；该尺寸可用机型：%s" % (
                m["name"], m["max_sheet"][0], m["max_sheet"][1], flat_w, flat_h,
                "、".join(ok) or "无（请改成品尺寸或折数）")}
        if not opening_fits(m, spec, op_in):
            ok = [x["name"] for x in MACHINES
                  if opening_fits(x, spec, op_in) and content_fit(x, flat_w, flat_h)]
            sz = max(opening_sizes(spec, op_in), key=lambda t: min(t))
            return {"error": "上机%s(%s纸约%gx%gmm) 超过 %s 最大过纸%gx%gmm 过不了机；"
                             "该开度可用机型：%s" % (
                                 op_raw, spec, sz[0], sz[1], m["name"],
                                 m["max_sheet"][0], m["max_sheet"][1],
                                 "、".join(ok) or "无")}
        lay = lay_of(m, op_in, use_cap=False)        # 手动联拼以输入为准：仅受印刷面积限制
        if lay <= 0:
            pw, ph = m.get("print") or (0, 0)
            if kai // kai_val(op_in) <= 0:
                return {"error": "成品%d开 比 上机%s开 更小(开数不配)，上机纸每张拼不出1个成品，"
                                 "请改选更细的上机开度" % (kai, kai_val(op_in))}
            return {"error": "展开%gx%gmm 在 %s(有效印刷面积%gx%gmm)内排不下，"
                             "请在参数设置-印刷机型中核对印刷面积，或改选机型/开度" % (
                                 flat_w, flat_h, m["name"], pw, ph)}
        if manual_lay:
            try:
                mv = int(float(manual_lay))
            except ValueError:
                mv = lay
            if mv > lay:
                pw, ph = m.get("print") or (0, 0)
                return {"error": "上机%s 在 %s 有效印刷面积%gx%gmm 内最多联拼%d个，"
                                 "手动联拼%d 排不下；请核对展开尺寸，或改大上机开度/机型" % (
                                     op_raw, m["name"], pw, ph, lay, mv)}
            lay = max(mv, 1)
        else:
            cap_lay = lay_of(m, op_in)               # 未手填：按标准开数面积口径限制
            lay = min(lay, cap_lay) if cap_lay > 0 else 0
            if lay <= 0:
                pw, ph = m.get("print") or (0, 0)
                if kai // kai_val(op_in) <= 0:
                    return {"error": "成品%d开 比 上机%s开 更小(开数不配)，上机纸每张拼不出1个成品，"
                                     "请改选更细的上机开度" % (kai, kai_val(op_in))}
                return {"error": "展开%gx%gmm 在 %s(有效印刷面积%gx%gmm)内排不下，"
                                 "请在参数设置-印刷机型中核对印刷面积，或改选机型/开度" % (
                                     flat_w, flat_h, m["name"], pw, ph)}
        best = cost_of(mach_in, op_in, lay)
    else:
        cands = []
        for mi in (range(len(MACHINES)) if mach_auto else [mach_in]):
            for op in (OPENING_LIST[1:] if op_auto else [op_in]):
                lay = eff_lay(mi, op)
                if lay > 0:
                    cands.append(cost_of(mi, op, lay))
        if not cands:
            ok = machines_fitting_content(flat_w, flat_h)
            return {"error": "展开%gx%gmm 无可行机型/上机开度组合；该尺寸可用机型：%s" % (
                flat_w, flat_h, "、".join(ok) or "无（请改成品尺寸或折数）")}
        cands.sort(key=lambda c: (c["total"], c["fee"], c["paper"], c["mi"], c["op"]))
        best = cands[0]

    m, op, lay = best["m"], best["op"], best["lay"]
    sets, sheets = best["sets"], best["sheets"]
    auto_txt = ""
    if mach_auto or op_auto:
        auto_txt = " (自动选型: %s/%s, 印工+纸费最低)" % (m["name"], op)
    man_note = ""
    if manual_lay:
        try:
            mv_ = int(float(manual_lay))
            capn = kai // kai_val(op)
            if mv_ > capn:
                man_note = "（手工联拼%d 超过标准开数面积口径%d个，纸费按上机开数折算，请自行核对）" % (mv_, capn)
        except ValueError:
            pass
    item("纸张费用(%s)" % (inp.get("type") or ""), best["paper"],
         "%s%d开 展开%gx%gmm, 上机%s联拼%d: 上机%d张+放数%g张(%d套版x每套%g张) -> 全开%.1f张 x %s元/吨 / 每吨%.0f张%s" % (
             spec, kai, flat_w, flat_h, op_raw if not op_auto else op, lay, sheets,
             sets * best["addon"], sets, best["addon"], best["full"],
             inp.get("price"), ts, man_note))
    item("印刷费(%s)" % m["name"], best["fee"],
         "版套数%d(正%d色/背%d色%s, %s色机) x [每套版: %s%s] = %.2f元%s" % (
             sets, fc, bc, "·正背同图自翻" if same_img else "",
             m.get("colors"), best["set_proc"],
             "，自翻双面印次=上机%d张x2" % sheets if same_img else "",
             best["fee"], auto_txt))
    blocks = fc if same_img else fc + bc
    item("版费", blocks * float(prices["版费_PS_CTP"]),
         "%d色块(自翻正背同版)" % blocks if same_img else
         "正%d色+背%d色=%d块 x PS/CTP版%g元" % (fc, bc, blocks, prices["版费_PS_CTP"]))
    if folds > 1:
        fb, fp = process_fee(sheets, prices["折页_开机费"],
                             prices["折页_每折每张"], folds)
        item("折页(%d折)" % folds, fb, "%s（开机费不分折数）" % fp)
        if inp.get("p_crease"):
            cn = max(folds - 1, 1)
            cb, cp = process_fee(sheets, prices["压痕_开机费"],
                                 prices["压痕_每张"], 1)
            item("压痕(%d道)" % cn, cb,
                 "%s（不乘道数，共%d道）" % (cp, cn))
    if inp.get("oil"):
        m4 = machine_params(prices, oil_machine_idx(op))
        ofee4, _oa, oproc = machine_set_fee(m4, sheets * 2)
        item("过油(%s/%s)" % (m4["name"], op), ofee4,
             "张数%d x 2 = %d印次(双面过油)，按同开度%s阶梯计 [%s]" % (
                 sheets, sheets * 2, m4["name"], oproc))
    if inp.get("p_film"):
        fk = kai_name(kai_val(inp.get("film_kai") or 2))
        ft = inp.get("film_type") or "亮膜"
        pr = (prices.get("覆膜_%s_%s" % (fk, ft))
              or prices.get("覆膜_%s" % fk) or [100, 0.35])
        sides = inp.get("film_sides") or "单面"
        times = 2 if str(sides).startswith("双") else 1
        base = math.ceil(sheets)                            # 工艺计价用正数上机张数(不含放数)
        cnt = base * times
        a = max(float(pr[0]), cnt * float(pr[1]))
        proc = ("max(开机费%g, 印张%d x %s = %.2f) 取大" % (
            pr[0], cnt, pr[1], cnt * float(pr[1]))) if times == 1 else \
            ("max(开机费%g, 上机%d张 x 2面 = 印张%d x %s = %.2f) 取大" % (
                pr[0], base, cnt, pr[1], cnt * float(pr[1])))
        item("覆膜(%s·%s·%s)" % (fk, ft, sides), a, proc)
    dfee = float(inp.get("design_fee") or 0)
    if dfee > 0:
        item("设计排版费", dfee, "手动输入")
    ofee = float(inp.get("other_fee") or 0)
    if ofee > 0:
        item("其他费用", ofee, "手动输入")

    cost = sum(r[2] for r in rows)
    rate = float(inp.get("rate") if str(inp.get("rate") or "").strip()
                 else prices.get("利润率", 10.0))
    quote = cost / (1 - rate / 100.0) if rate < 100 else cost
    quote += float(prices.get("税费", 0) or 0) + float(prices.get("运费", 0) or 0)
    return {
        "error": None, "rows": rows, "cost": cost, "quote": quote,
        "unit": quote / qty, "qty": qty, "folds": folds,
        "flat_w": flat_w, "flat_h": flat_h, "spec": spec, "kai": kai,
        "spec_out": spec if spec_auto else None,
        "kai_out": kai if kai_auto else None, "spec_note": spec_note,
        "mach_out": m["name"] if mach_auto else None,
        "opening_out": op if op_auto else None,
        "u": lay, "sheets": sheets, "sets": sets,
        "addon": best["addon"],
        "passes": best["passes"], "same_img": same_img,
    }


# ==================== 信封报价 ====================
# 标准信封（GB/T 1416）型号 -> (成品宽, 成品高, 展开宽, 展开高)
# 展开尺寸为行业通用刀版(带粘口)，界面可手动修改
ENVELOPE_TYPES = {
    "2号(B6) 成品176x110": (176, 110, 191, 260),
    "5号(DL) 成品220x110": (220, 110, 235, 260),
    "6号(ZL) 成品230x120": (230, 120, 250, 285),
    "7号(C5) 成品229x162": (229, 162, 335, 265),
    "9号(C4) 成品324x229": (324, 229, 370, 470),
}


def calc_envelope(inp, prices):
    """信封报价：展开尺寸 -> 纸张/印工与「单页折页」同一套引擎
    （规格/开数自动、机型每套版阶梯、色组折算、过机校验、自动选型=印工+纸费最低），
    单面印刷（印次=上机张数）。标准型号在界面选择后自动填展开尺寸，可手动改；
    非标手动填展开尺寸。后工序：
      烫金 = max(开机费, 面积cm2 x 印张 x 元/cm2) + 版费(手动)
      模切 = max(开机费, 印张 x 单价) 按开度；刀模费手动输入，自带/已有刀模填0
      丝印UV = max(开机费, 印张 x 单价) 按开度
      带自粘(涂口水胶)/打鸡眼/开天窗贴胶片/粘双面胶 = 单价元/份 x 数量
      信封粘折 = max(手动开机费, 数量 x 手动单价元/份) 取大
      配件 = 手动金额"""
    env_type = str(inp.get("env_type") or "")
    finp = dict(inp)
    finp["folds"] = 1; finp["fold_dir"] = "横向折"   # 展开尺寸即"成品"，不折
    finp["bc"] = 0; finp["flip"] = False              # 信封单面印刷
    finp["oil"] = False; finp["p_film"] = False; finp["p_crease"] = False
    finp["design_fee"] = ""; finp["other_fee"] = ""
    if str(finp.get("kai") or "").strip() in ("", "自动", "自动(推荐)"):
        finp["kai"] = 0
    r = calc_fold(finp, prices)
    if r.get("error"):
        r["env_type"] = env_type
        return r
    rows = list(r["rows"])
    qty = r["qty"]
    cnt = int(math.ceil(r["sheets"]))   # 后工序用正数印张(不含放数)

    def item(name, amt, proc):
        rows.append((name, proc, amt))
        return amt

    proc_cost = 0.0
    if inp.get("p_foil"):
        try:
            fl = float(inp.get("foil_l") or 0); fw = float(inp.get("foil_w") or 0)
            fn = float(inp.get("foil_n") or 1)
            plate = float(inp.get("foil_plate") or 0)
        except Exception:
            return {"error": "烫金长/宽/个数/版费必须是数字"}
        if fl <= 0 or fw <= 0:
            return {"error": "已勾选烫金，请填写烫金长、宽(mm)"}
        area = fl * fw / 100.0 * fn * cnt
        a = max(float(prices["烫金_开机费"]), area * float(prices["烫金_元每cm2"]))
        item("烫金", a,
             "面积%.0fcm2(单次%.1fcm2 x %d印张) x %g元/cm2=%.2f vs 开机费%g 取大" % (
                 area, fl * fw / 100.0 * fn, cnt, prices["烫金_元每cm2"],
                 area * float(prices["烫金_元每cm2"]), prices["烫金_开机费"]))
        proc_cost += a
        if plate > 0:
            item("烫金版费", plate, "版费另算")
            proc_cost += plate
    if inp.get("p_die"):
        dk = kai_name(kai_val(inp.get("die_kai") or 2))
        pr = prices.get("模切_%s" % dk) or [200, 0.2]
        a = max(float(pr[0]), cnt * float(pr[1]))
        item("模切(%s)" % dk, a,
             "max(开机费%g, 印张%d x %g=%.2f) 取大" % (
                 pr[0], cnt, pr[1], cnt * float(pr[1])))
        proc_cost += a
    # 刀模费与模切分别单独勾选：勾「刀模费」且金额>0 才计；不勾或自带/已有填0=免
    if inp.get("p_die_plate"):
        try:
            plate = float(inp.get("die_plate") or 0)
        except (TypeError, ValueError):
            return {"error": "刀模费请填写数字（自带/已有刀模=不勾选或填0）"}
        if plate < 0:
            return {"error": "刀模费不能为负数"}
        if plate > 0:
            item("刀模费", plate, "手动输入(勾选刀模费才计, 自带/已有刀模不勾)")
            proc_cost += plate
    if inp.get("p_uv"):
        uk = kai_name(kai_val(inp.get("uv_kai") or 2))
        pr = prices.get("UV_%s" % uk) or [150, 0.5]
        a = max(float(pr[0]), cnt * float(pr[1]))
        item("丝印UV(%s)" % uk, a,
             "max(开机费%g, 印张%d x %g=%.2f) 取大" % (
                 pr[0], cnt, pr[1], cnt * float(pr[1])))
        proc_cost += a
    if inp.get("p_zf"):
        try:
            zs = float(inp.get("zf_start") or 0)
            zp = float(inp.get("zf_p") or 0)
        except Exception:
            return {"error": "粘折开机费/单价必须是数字"}
        a = max(zs, qty * zp)
        item("信封粘折", a,
             "max(开机费%g, %g份 x %g元/份=%.2f) 取大（不同尺寸信封的开机费/单价请手动填写）" % (
                 zs, qty, zp, qty * zp))
        proc_cost += a
    for key, label in (("glue2", "带自粘(涂口水胶)"), ("eye", "打鸡眼"),
                       ("window", "开天窗贴胶片"), ("tape", "粘双面胶")):
        if inp.get("p_" + key):
            try:
                up = float(inp.get(key + "_p") or 0)
            except Exception:
                return {"error": "%s 单价必须是数字" % label}
            fee = qty * up
            item(label, fee, "%g份 x %g元/份 = %.2f元" % (qty, up, fee))
            proc_cost += fee
    try:
        parts = float(inp.get("parts") or 0)
    except Exception:
        return {"error": "配件金额必须是数字"}
    if parts > 0:
        item("配件", parts, "手动输入")
        proc_cost += parts

    cost = r["cost"] + proc_cost
    rate = float(inp.get("rate") if str(inp.get("rate") or "").strip()
                 else prices.get("利润率", 10.0))
    quote = cost / (1 - rate / 100.0) if rate < 100 else cost
    quote += float(prices.get("税费", 0) or 0) + float(prices.get("运费", 0) or 0)
    out = dict(r)
    out.update({"error": None, "rows": rows, "cost": cost, "quote": quote,
                "unit": quote / qty, "proc_cost": proc_cost,
                "env_type": env_type, "qty": qty})
    return out


# ==================== 不干胶报价（对标 不干胶报价助手） ====================
def film_opening_for(w, h):
    """覆膜开度自动匹配：取装得下 w x h 的最细开度（开数最大、单价最低）。
    大度或正度任一规格能容纳即可；全部装不下时按对开计"""
    best = None
    for op in OPENING_LIST[2:]:          # 对开/三开/四开/六开/八开
        ok = False
        for spec in ("大度", "正度"):
            for sw, sh in opening_sizes(spec, op):
                if (sw >= w and sh >= h) or (sw >= h and sh >= w):
                    ok = True
                    break
            if ok:
                break
        if ok and (best is None or kai_val(op) > kai_val(best)):
            best = op
    return best or "对开"


def calc_label(inp, prices):
    """不干胶报价（费用分三大块：材料费 / 印刷费 / 后工序费）
    输入：印张宽/高(mm) w,h；材料平方单价 元/㎡ area_price；成品数量 qty；
          联拼数量(个/印张) joint；机型 mach(None=自动最低价, 或机型下标)；
          正面色数 fc（单面印刷，无背面）；利润率 rate(%)；
          模切方式 mode('不模切'/'划线'/'钢刀')；钢刀模费用 die_mold；
          覆膜 p_film/film_kai/film_type/film_sides；烫金 p_foil/foil_l/foil_w/foil_n/foil_plate
    计算：
      材料费：单个印张价 = w x h x 平方单价 / 1000000；印张数 = qty / joint；
              放数按机型加放规则(套版数x每套加放, 全局 纸张放数_张 可覆盖)；
              材料成本 = (印张数+放数) x 单张价
      印刷费（按书刊本册机型每套版计价，单面）：印次 = 正数上机张数(不含放数)，不乘2；
              版套数 = ceil(正面色数 / 机台色数)；印工 = 套版 x machine_set_fee(机型, 上机张数)；
              印张必须过得去机型最大过纸(content_fit)；"自动"遍历可行机型取印工最低
      后工序费：划线费 = max(划线开机费, 印张数 x 划线每张)        [仅勾选模切+划线]
               钢刀模费 = 手动输入；扎钢刀费 = 开机费+每千张x(ceil(印张数/1000)-1)  [仅勾选模切+钢刀]
               不勾选模切 = 不模切，不计划线/钢刀费用
               覆膜 = max(开机费, 含放数印张x面数x单价)，工价取书刊本册 覆膜_{开度}_{亮/哑膜}
               烫金 = max(开机费, 每张面积cm2x印张x单价)，版费手动另算（工价按书刊本册）
      成本 = 材料+印工+后工序；报价 = 成本/(1-利润率)；单价 = round(报价/数量,3)
    """
    rows = []

    def item(name, amt, proc):
        rows.append((name, proc, amt))
        return amt

    try:
        w = float(inp["w"]); h = float(inp["h"])
        area_price = float(inp["area_price"])
        qty = float(inp["qty"]); joint = float(inp["joint"])
    except Exception:
        return {"error": "印张尺寸、成品数量、联拼数量必须为正数"}
    if w <= 0 or h <= 0 or qty <= 0 or joint <= 0:
        return {"error": "印张尺寸、成品数量和联拼数量必须大于 0"}
    if area_price < 0:
        return {"error": "材料平方单价不能为负数"}
    # 模切方式：不模切(不勾选) / 划线 / 钢刀，其余值一律按不模切处理
    mode = str(inp.get("mode") or "").strip()
    if mode not in ("划线", "钢刀"):
        mode = "不模切"
    rate = float(inp.get("rate") if str(inp.get("rate") or "").strip()
                 else prices.get("利润率", 30.0))
    if not (0 <= rate < 100):
        return {"error": "利润率必须大于或等于 0%，且小于 100%"}
    mold = 0.0
    if mode == "钢刀":
        if not str(inp.get("die_mold") or "").strip():
            return {"error": "已选择「钢刀模 + 扎钢刀」，请手动输入钢刀模费用"}
        try:
            mold = float(inp["die_mold"])
        except Exception:
            return {"error": "钢刀模费用必须是数字"}
        if mold < 0:
            return {"error": "钢刀模费用不能为负数"}

    single = w * h * area_price / 1000000.0
    item("单个印张价", single, "%gx%gmm x %g元/㎡ / 1000000 = %.6f 元/张" % (
        w, h, area_price, single))
    sheets = qty / joint
    item("印张数", 0, "%g个 / %g个每张 = %.2f 张" % (qty, joint, sheets))

    # ---------- 印刷费（书刊机型，单面印刷，印次=上机张数，不乘2） ----------
    fc = int(str(inp.get("fc") or 0) or 0)
    sh = int(math.ceil(sheets))    # 印工印次按正数印张(不含放数)；放数只计入材料成本
    mach_name = ""
    printing = 0.0
    if fc > 0:
        def cand_of(mi):
            m = machine_params(prices, mi)
            if not content_fit(m, w, h):
                return None
            sets = max(int(math.ceil(fc / float(int(m.get("colors") or 4)))), 1)
            sfee, _addon, sproc = machine_set_fee(m, sh)
            return {"mi": mi, "m": m, "sets": sets, "sfee": sfee,
                    "fee": sets * sfee, "proc": sproc}

        mach_in = inp.get("mach")
        if mach_in in (None, "", "自动(最低价)"):
            cands = [c for c in (cand_of(i) for i in range(len(MACHINES)))
                     if c]
            if not cands:
                return {"error": "印张 %gx%gmm 超过所有机型最大过纸尺寸" % (w, h)}
            best_m = min(cands, key=lambda c: c["fee"])
            mach_auto = True
        else:
            try:
                mi = int(mach_in)
            except Exception:
                return {"error": "机型选择无效"}
            m = machine_params(prices, mi)
            if not content_fit(m, w, h):
                return {"error": "%s 最大过纸%sx%s，装不下印张 %gx%gmm" % (
                    m["name"], m["max_sheet"][0], m["max_sheet"][1], w, h)}
            sets = max(int(math.ceil(fc / float(int(m.get("colors") or 4)))), 1)
            sfee, _addon, sproc = machine_set_fee(m, sh)
            best_m = {"mi": mi, "m": m, "sets": sets, "sfee": sfee,
                      "fee": sets * sfee, "proc": sproc}
            mach_auto = False
        printing = best_m["fee"]
        mach_name = best_m["m"]["name"]
        item("印刷费(%s)" % mach_name, printing,
             "单面%d色 x %d色机 = %d套版 x [%s] = %.2f元；印次=上机%d张(正数,不含放数)，"
             "单面印刷不乘2%s" % (
                 fc, int(best_m["m"].get("colors") or 4), best_m["sets"],
                 best_m["proc"], printing, sh,
                 "，自动选印工最低机型" if mach_auto else ""))

    # 放数按机型加放规则：套版数 x 每套加放(机型_加放千印内/加放每千印，
    # 全局 纸张放数_张 经 machine_params 覆盖机型值)；与书刊/联单同口径(v1.9.32)
    lose = 0.0
    addon_note = ""
    if fc > 0:
        _fee1, addon_m, _proc1 = machine_set_fee(best_m["m"], sh)
        lose = best_m["sets"] * addon_m
        addon_note = "[放数按%s: %d套版x每套%g张]" % (
            mach_name, best_m["sets"], addon_m)
    padded = sheets + lose
    item("印张含放数", 0, "%.2f + 放数%.2f = %.2f 张 %s" % (
        sheets, lose, padded, addon_note))
    material = padded * single
    item("材料成本", material, "%.2f张 x %.6f元 = %.2f元" % (padded, single, material))

    line_fee = 0.0
    if mode == "划线":
        line_fee = max(prices["不干胶_划线_开机费"],
                       sheets * prices["不干胶_划线_每张"])
        item("划线费", line_fee, "max(开机费%g, %.2f张 x %g元 = %.2f) 取大" % (
            prices["不干胶_划线_开机费"], sheets,
            prices["不干胶_划线_每张"], sheets * prices["不干胶_划线_每张"]))
    mold_fee = mold if mode == "钢刀" else 0.0
    if mode == "钢刀":
        item("钢刀模费", mold_fee, "手动输入")
    knife_fee = 0.0
    if mode == "钢刀":
        knife_fee = prices["不干胶_扎钢刀_开机费"] + prices["不干胶_扎钢刀_每千张"] * (
            math.ceil(sheets / 1000.0) - 1)
        item("扎钢刀费", knife_fee,
             "开机费%g + %g x (ceil(%.2f/1000)-1) = %.2f元" % (
                 prices["不干胶_扎钢刀_开机费"], prices["不干胶_扎钢刀_每千张"],
                 sheets, knife_fee))

    film_fee = 0.0
    film_kai = ""
    if inp.get("p_film"):
        ft = inp.get("film_type") or "亮膜"
        sides = inp.get("film_sides") or "单面"
        times = 2 if str(sides).startswith("双") else 1
        fk = str(inp.get("film_kai") or "自动").strip()
        if not fk or fk.startswith("自动"):
            fk = film_opening_for(w, h)
        pr = (prices.get("覆膜_%s_%s" % (fk, ft))
              or prices.get("覆膜_%s" % fk) or [100, 0.35])
        base = int(math.ceil(sheets))   # 覆膜按正数印张(不含放数)
        cnt = base * times
        film_fee = max(float(pr[0]), cnt * float(pr[1]))
        if times == 1:
            proc = "max(开机费%g, 印张%d x %g元 = %.2f) 取大" % (
                pr[0], cnt, float(pr[1]), cnt * float(pr[1]))
        else:
            proc = "max(开机费%g, 上机%d张 x 2面 = 印张%d x %g元 = %.2f) 取大" % (
                pr[0], base, cnt, float(pr[1]), cnt * float(pr[1]))
        proc += " ｜工价同书刊本册 覆膜_%s_%s" % (fk, ft)
        item("覆膜(%s·%s·%s)" % (fk, ft, sides), film_fee, proc)
        film_kai = fk

    # ---------- 后工序：烫金（工价按书刊本册：面积cm2 x 单价 vs 开机费 取大） ----------
    foil_fee = 0.0
    foil_plate = 0.0
    if inp.get("p_foil"):
        try:
            fl = float(inp.get("foil_l") or 0)
            fw = float(inp.get("foil_w") or 0)
        except Exception:
            return {"error": "烫金长宽必须是数字(mm)"}
        if fl <= 0 or fw <= 0:
            return {"error": "已勾选烫金，请填写烫金长、宽(mm)"}
        try:
            fn = float(inp.get("foil_n") or 1)
            foil_plate = float(inp.get("foil_plate") or 0)
        except Exception:
            return {"error": "烫金个数/版费必须是数字"}
        if foil_plate < 0:
            return {"error": "烫金版费不能为负数"}
        area_one = fl * fw / 100.0 * max(fn, 0)
        area = area_one * sheets            # 烫金按正数印张(不含放数)
        foil_fee = max(float(prices["烫金_开机费"]),
                       area * float(prices["烫金_元每cm2"]))
        item("烫金", foil_fee,
             "每张%.1fcm2 x %g元/cm2 vs 开机费%g 取大（%.1fcm2/张 x %.0f张(正数) = %.0fcm2）" % (
                 area_one, prices["烫金_元每cm2"], prices["烫金_开机费"],
                 area_one, sheets, area))
        if foil_plate:
            item("烫金版费", foil_plate, "版费另算（手动输入）")

    cost = (material + printing + line_fee + mold_fee + knife_fee
            + film_fee + foil_fee + foil_plate)
    quote = cost / (1 - rate / 100.0)
    unit = round(quote / qty, 3)
    return {"error": None, "rows": rows, "mode": mode,
            "single": single, "sheets": sheets, "padded": padded,
            "material": material, "printing": printing, "mach_name": mach_name,
            "fc": fc,
            "line_fee": line_fee, "mold_fee": mold_fee, "knife_fee": knife_fee,
            "film_fee": film_fee, "film_kai": film_kai,
            "foil_fee": foil_fee, "foil_plate": foil_plate,
            "cost": cost, "quote": quote, "unit": unit,
            "profit": quote - cost, "qty": qty, "joint": joint, "rate": rate}


# ==================== 开度计算器（对标 开度计算器） ====================
OPENING_PAPERS = {"大度": (889.0, 1194.0), "正度": (787.0, 1092.0)}
OPENING_BITE = 6.0         # 咬口(开度计算器按6mm，正度8开2x4正好排下)
OPENING_EDGE = 3.0         # 四边留边


def layout_for_sheet(pw, ph, w, h, mode="auto"):
    """单张全开纸的排版结果。可用区 = 纸宽-2x留边，纸高-2x留边-咬口"""
    uw = pw - OPENING_EDGE * 2
    uh = ph - OPENING_EDGE * 2 - OPENING_BITE
    normal = int(uw // w) * int(uh // h)
    rotated = int(uw // h) * int(uh // w)
    if mode == "normal":
        direction, count = "正向", normal
    elif mode == "rotated":
        direction, count = "旋转90°", rotated
    else:
        if rotated > normal:
            direction, count = "旋转90°", rotated
        else:
            direction, count = "正向", normal
    if direction == "正向":
        across, down = int(uw // w), int(uh // h)
        piece_w, piece_h = w, h
    else:
        across, down = int(uw // h), int(uh // w)
        piece_w, piece_h = h, w
    count = across * down
    remw = uw - across * piece_w
    remh = uh - down * piece_h
    # 利用率按全张纸面积计算(成品面积x排数/全张面积)，不扣边距/咬口
    util = (count * w * h / (pw * ph) * 100.0) if pw > 0 and ph > 0 else 0.0
    return {"pw": pw, "ph": ph, "uw": uw, "uh": uh, "count": count,
            "direction": direction, "across": across, "down": down,
            "piece_w": piece_w, "piece_h": piece_h,
            "remw": remw, "remh": remh, "util": util,
            "normal": normal, "rotated": rotated}


def calc_opening(w, h, mode="auto"):
    """开度计算：比较大度/正度，推荐「利用率最大」的开度
    （旧版按件数排序，件数多但纸大时利用率反而低，此处改为利用率优先、件数次之）"""
    try:
        w = float(w); h = float(h)
    except Exception:
        return {"error": "请在成品宽、高中输入大于 0 的数字（单位 mm）"}
    if w <= 0 or h <= 0:
        return {"error": "请在成品宽、高中输入大于 0 的数字（单位 mm）"}
    layouts = []
    prod_spec, prod_n = guess_product_opening(w, h)
    for name, (pw, ph) in OPENING_PAPERS.items():
        d = layout_for_sheet(pw, ph, w, h, mode)
        d["name"] = name
        d["press_opening"] = "%s%d开" % (name, d["count"])   # 印张开度=实际排几个
        d["product_opening"] = "%s%d开" % (prod_spec, prod_n)  # 成品开度=尺寸匹配
        layouts.append(d)
    # 利用率最大优先；利用率相同再比件数
    layouts.sort(key=lambda d: (round(d["util"], 3), d["count"]), reverse=True)
    best = layouts[0] if layouts and layouts[0]["count"] > 0 else None
    return {"error": None, "layouts": layouts, "best": best,
            "w": w, "h": h, "mode": mode,
            "product_spec": prod_spec, "product_opening": prod_n}
