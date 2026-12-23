# -*- coding: utf-8 -*-
"""客户确认单（一行式规格摘要）生成。

把「材质 / 工艺 / 成品尺寸 / 成品数量 / 总价」压成一条可直接发客户确认的文字，
样式示例（书刊本册·胶装画册）：

胶装画册-装订边285X宽210-款式[竖版左翻]-装订[无线胶装]-文件设计顺序[翻书顺序]-
书脊[自行调整][厚度4MM]-#封皮-铜版纸250克-双面-彩色-单面哑膜-4P-
#内页-铜版纸157克-双面-彩色-传统胶印-40P-共44P-100本-1款-总价1689元

各页签（书刊本册 / 单页折页 / 联单 / 信封 / 不干胶）都有自己的 build_* 生成器，
只依赖「界面取值 dict + 引擎输入 + 引擎结果」，不碰 tkinter，方便单测。
"""

import re

# 每克纸对应的单张厚度(mm)：铜版纸 157g≈0.157mm，胶版/双胶 70g≈0.0875mm
SHEET_MM = {
    "铜版纸": 0.00100, "哑粉纸": 0.00100, "白卡纸": 0.00095,
    "胶版纸": 0.00125, "双胶纸": 0.00125, "书写纸": 0.00125,
    "轻型纸": 0.00160, "牛皮纸": 0.00110, "不干胶": 0.00100,
}
DEFAULT_SHEET_MM = 0.0011


def _f(x, d=0.0):
    try:
        t = str(x).strip()
        return float(t) if t else float(d)
    except (TypeError, ValueError):
        return float(d)


def _n(x):
    """数字显示：整数不带小数，否则最多1位小数"""
    try:
        v = float(x)
    except (TypeError, ValueError):
        return str(x)
    if abs(v - round(v)) < 0.05:
        return "%d" % int(round(v))
    return ("%.1f" % v).rstrip("0").rstrip(".")


def _money(x):
    """金额：整数直接显示，否则2位小数"""
    v = _f(x)
    if abs(v - round(v)) < 0.005:
        return "%d" % int(round(v))
    return "%.2f" % v


def _clean_paper(mat):
    """'250g铜版纸' / '铜版纸250克' -> '铜版纸'"""
    t = re.sub(r"\d+(\.\d+)?\s*(g|G|克|g/m2|g/m²)", "", str(mat or ""))
    t = t.replace("/", "").replace("㎡", "").strip()
    return t or str(mat or "").strip()


def paper_label(mat, g):
    """材质+克重 -> '铜版纸250克'"""
    base = _clean_paper(mat)
    gv = _n(g) if _f(g) > 0 else ""
    if not base:
        return ("%s克" % gv) if gv else "纸张"
    if not gv:
        return base
    if base.endswith("克"):
        return base
    return "%s%s克" % (base, gv)


def side_word(fc, bc):
    if _f(fc) > 0 and _f(bc) > 0:
        return "双面"
    return "单面"


def color_word(fc, bc):
    m = max(_f(fc), _f(bc))
    if m >= 4:
        return "彩色"
    if m >= 3:
        return "三色"
    if m >= 2:
        return "双色"
    if m >= 1:
        return "单色"
    return "不印刷"


def press_word(mach_name):
    m = str(mach_name or "")
    if not m or m.startswith("自动"):
        return "传统胶印"
    if "不印刷" in m:
        return "不印刷"
    return "传统胶印"


def color_by_mach(mach_name):
    """机型 -> 印色文案：四色机=彩色，双色机=双色，单色机=单色。
    内页界面没有「正面/背面色数」输入，印色只能由所排机型体现。"""
    m = str(mach_name or "")
    if "四色" in m:
        return "彩色"
    if "双色" in m:
        return "双色"
    if "单色" in m:
        return "单色"
    return "彩色"


def is_no_press(mach_name):
    return "不印刷" in str(mach_name or "")


def _thick(g, kind):
    k = DEFAULT_SHEET_MM
    base = _clean_paper(kind)
    for key, val in SHEET_MM.items():
        if key and key in base:
            k = val
            break
    return _f(g) * k


def spine_thickness(inp, cover=True):
    """书脊厚度估算：内页各帖单张厚度合计 + 封面2张 + 胶层0.3mm，取整毫米"""
    total = 0.0
    for g in inp.get("inner_groups") or []:
        if not g.get("on"):
            continue
        pages = _f(g.get("p"))
        total += pages / 2.0 * _thick(g.get("g"), g.get("type"))
    if cover:
        total += 2 * _thick(inp.get("cg"), inp.get("c_mat"))
        total += 0.3
    return max(0, int(round(total)))


def _join(parts):
    """拼接：过滤空项，用 - 连接"""
    return "-".join([str(p) for p in parts if str(p).strip()])


# ============================ 书刊本册 ============================
def build_book(s, inp, r, prices=None):
    cover = bool(inp.get("cover", True))
    parts = [s.get("name") or "书刊画册"]
    # 竖式：装订边=高；横式：宽高互换（装订边=成品宽）
    _w, _h = _f(s.get("w")), _f(s.get("h"))
    if (s.get("orient") or "竖式") == "横式":
        _w, _h = _h, _w
    parts.append("装订边%sX宽%s" % (_n(_h), _n(_w)))
    parts.append("款式[%s%s]" % (
        "竖版" if (s.get("orient") or "竖式") == "竖式" else "横版",
        "左翻" if (s.get("glue") or "胶左") == "胶左" else "头翻"))
    parts.append("装订[%s]" % (s.get("bind") or ""))
    parts.append("文件设计顺序[翻书顺序]")
    th = spine_thickness(inp, cover)
    if th:
        parts.append("书脊[自行调整][厚度%dMM]" % th)

    if cover:
        parts.append("#封皮")
        parts.append(paper_label(s.get("c_mat"), inp.get("cg")))
        fc, bc = inp.get("c_fc"), inp.get("c_bc")
        if is_no_press(r.get("c_mach_name")):
            parts.append("不印刷")
        elif _f(fc) or _f(bc):
            parts.append(side_word(fc, bc))
            parts.append(color_word(fc, bc))
        else:
            parts.append("不印刷")
        if inp.get("p_film"):
            parts.append("单面%s" % (inp.get("film_type") or "亮膜"))
        if inp.get("c_oil"):
            parts.append("过油")
        if inp.get("p_uv"):
            parts.append("丝印UV")
        if inp.get("p_foil"):
            parts.append("烫金")
        if inp.get("p_emb"):
            parts.append("击凸")
        if inp.get("p_die"):
            parts.append("模切")
        parts.append("%sP" % _n(inp.get("cp") or 4))

    out_mach = {g.get("name"): g.get("mach") for g in (r.get("groups_out") or [])}
    gi = 0
    for g in inp.get("inner_groups") or []:
        if not g.get("on"):
            continue
        gi += 1
        parts.append("#内页" if gi == 1 else "#内页%d" % gi)
        parts.append(paper_label(g.get("type"), g.get("g")))
        g_mach = out_mach.get(g.get("name"))
        if is_no_press(g_mach):
            # 内页选了「不印刷(只算纸)」：确实只计纸费
            parts.append("不印刷")
        elif g_mach:
            # 印色由实际排的机型决定（界面无正/背色数输入）
            parts.append("双面")
            parts.append(color_by_mach(g_mach))
            parts.append(press_word(g_mach))
        elif _f(g.get("fc")) or _f(g.get("bc")):
            parts.append(side_word(g.get("fc"), g.get("bc")))
            parts.append(color_word(g.get("fc"), g.get("bc")))
            parts.append(press_word(g_mach))
        else:
            parts.append("不印刷")
        if g.get("oil"):
            parts.append("过油")
        parts.append("%sP" % _n(g.get("p")))

    total_p = _f(r.get("total_p"))
    if cover:
        total_p += _f(inp.get("cp") or 4)
    parts.append("共%sP" % _n(total_p))
    parts.append("%s本" % _n(s.get("qty")))
    parts.append("1款")
    parts.append("总价%s元" % _money(r.get("quote")))
    return _join(parts)


# ============================ 单页折页 ============================
def build_fold(s, inp, r):
    parts = [s.get("f_name") or "单页"]
    parts.append("成品%sX%s" % (_n(s.get("f_h")), _n(s.get("f_w"))))
    parts.append("折法[%s折x%d]" % (
        (s.get("f_dir") or "横向折").replace("折", ""), int(_f(inp.get("folds"), 1))))
    parts.append("展开%sx%smm" % (_n(r.get("flat_w")), _n(r.get("flat_h"))))
    parts.append("%s%d开" % (r.get("spec") or "", int(_f(r.get("kai"), 1))))
    parts.append("#纸张")
    parts.append(paper_label(s.get("f_type"), s.get("f_g")))
    if _f(inp.get("fc")) or _f(inp.get("bc")):
        parts.append(side_word(inp.get("fc"), inp.get("bc")))
        parts.append(color_word(inp.get("fc"), inp.get("bc")))
    else:
        parts.append("不印刷")
    if inp.get("flip"):
        parts.append("正背同图(自翻)")
    parts.append(press_word(r.get("mach_out") or s.get("f_mach")))
    proc = []
    if inp.get("p_crease"):
        proc.append("压痕")
    if inp.get("p_film"):
        proc.append("%s%s" % (s.get("f_film_sides") or "单面",
                              inp.get("film_type") or "亮膜"))
    if inp.get("oil"):
        proc.append("过油")
    if proc:
        parts.append("工艺[%s]" % "/".join(proc))
    parts.append("%s份" % _n(s.get("f_qty")))
    parts.append("1款")
    parts.append("总价%s元" % _money(r.get("quote")))
    return _join(parts)


# ============================ 联单 ============================
def build_lian(s, inp, r):
    parts = [s.get("l_name") or "联单"]
    parts.append(s.get("l_prod") or "")
    parts.append("成品%sX%s" % (_n(s.get("l_len")), _n(s.get("l_wid"))))
    parts.append("%s联" % _n(inp.get("plies") or 1))
    parts.append("每本%s份" % _n(inp.get("copies_per_book") or 1))
    parts.append("共%s份" % _n(r.get("total_copies")))
    parts.append("#纸张")
    # 联单纸张按产品类型：无碳纸联单=无碳复写纸，双胶纸单联单=双胶纸
    parts.append("无碳复写纸" if "无碳" in str(s.get("l_prod") or "") else "双胶纸")
    parts.append("%s%d开" % (r.get("product_spec") or s.get("l_spec") or "",
                              int(_f(r.get("product_opening"), 1))))
    parts.append(side_word(inp.get("front_colors"), inp.get("back_colors")))
    parts.append(color_word(inp.get("front_colors"), inp.get("back_colors")))
    parts.append(press_word(r.get("mach_name")))
    # 工艺只列工序名：去掉报价明细里的计算过程前缀（如 "胶头(1125印张=375×3联)"）；
    # 点线版费是费用不是工序，单独写成「点线版费X元」（与信封刀模费同风格）
    proc = []
    zk_plate = 0.0
    for n, fee in (r.get("proc_detail") or []):
        nm = str(n).split("(")[0]
        if nm == "点线版费":
            zk_plate = _f(fee)
        else:
            proc.append(nm)
    if zk_plate > 0:
        proc.append("点线版费%s元" % _money(zk_plate))
    if proc:
        parts.append("工艺[%s]" % "/".join(proc))
    parts.append("%s本" % _n(s.get("l_books")))
    parts.append("1款")
    parts.append("总价%s元" % _money(r.get("quote_price")))
    return _join(parts)


# ============================ 信封 ============================
def build_envelope(s, inp, r):
    parts = [s.get("e_name") or "信封"]
    model = str(s.get("e_env") or "").split(" ")[0]
    if model:
        parts.append("型号[%s]" % model)
    parts.append("成品%sX%s" % (_n(s.get("e_ch")), _n(s.get("e_cw"))))
    parts.append("展开%sx%smm" % (_n(r.get("flat_w")), _n(r.get("flat_h"))))
    parts.append("%s%d开" % (r.get("spec") or "", int(_f(r.get("kai"), 1))))
    parts.append("#纸张")
    parts.append(paper_label(s.get("e_ptype"), s.get("e_g")))
    parts.append("单面")
    parts.append(color_word(inp.get("fc"), 0))
    parts.append(press_word(r.get("mach_out") or s.get("e_mach")))
    proc = []
    if inp.get("p_foil"):
        proc.append("烫金")
    if inp.get("p_die"):
        proc.append("模切")
    if inp.get("p_die_plate") and _f(inp.get("die_plate")) > 0:
        proc.append("刀模费%s元" % _money(inp.get("die_plate")))
    if inp.get("p_uv"):
        proc.append("丝印UV")
    if inp.get("p_zf"):
        proc.append("信封粘折")
    if inp.get("p_glue2"):
        proc.append("粘双面胶")
    if inp.get("p_eye"):
        proc.append("打鸡眼")
    if inp.get("p_window"):
        proc.append("开天窗")
    pv = str(inp.get("parts") or "").strip()
    if pv and _f(pv) != 0:
        proc.append("配件[%s]" % pv)
    if proc:
        parts.append("工艺[%s]" % "/".join(proc))
    parts.append("%s个" % _n(s.get("e_qty")))
    parts.append("1款")
    parts.append("总价%s元" % _money(r.get("quote")))
    return _join(parts)


# ============================ 不干胶 ============================
def build_label(s, inp, r):
    parts = [s.get("n_name") or "不干胶标签"]
    parts.append("印张%sX%s" % (_n(s.get("n_w")), _n(s.get("n_h"))))
    parts.append("联拼%s个/张" % _n(inp.get("joint")))
    parts.append("材料%s元/㎡" % _n(inp.get("area_price")))
    parts.append("%s色单面" % _n(inp.get("fc")))
    parts.append(press_word(r.get("mach_name")))
    proc = []
    mode = inp.get("mode") or "不模切"
    if mode != "不模切":
        proc.append(mode)
        if mode == "钢刀" and _f(inp.get("die_mold")) > 0:
            proc.append("钢刀模费%s元" % _money(inp.get("die_mold")))
    if inp.get("p_film"):
        proc.append("%s%s" % (inp.get("film_sides") or "单面",
                              inp.get("film_type") or "亮膜"))
    if inp.get("p_foil"):
        proc.append("烫金")
    if proc:
        parts.append("工艺[%s]" % "/".join(proc))
    parts.append("%s个" % _n(inp.get("qty")))
    parts.append("1款")
    parts.append("总价%s元" % _money(r.get("quote")))
    return _join(parts)


BUILDERS = {0: build_book, 1: build_fold, 2: build_lian,
            3: build_envelope, 4: build_label}


def build(tab, s, inp, r, prices=None):
    fn = BUILDERS.get(tab)
    if not fn:
        return ""
    if tab == 0:
        return fn(s, inp, r, prices)
    return fn(s, inp, r)
