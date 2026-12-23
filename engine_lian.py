# -*- coding: utf-8 -*-
"""联单印刷报价 - 计算引擎（并入「风行印务印刷报价小秘书」联单报价页签）

工价键在 工价表.json 中以 "联单_" 前缀保存，与本程序其他工价共用一份文件

核心规则：
- 纸张按令采购（500张/令），大度/正度均支持
- 成品开数 N 开（成品尺寸对应全张的 1/N），上机开度 M 开 → 联拼数 = 该开度内最大几何拼数
- 印刷：各联统一印刷，**机型与工费计算方式与书刊本册一致**：
  机型 = 书刊 MACHINES（对开四色/双色/单色、四开四色、六开四色/单色，工价键 机型_*）；
  版套数 = ceil(正面色数/机台色数) + ceil(背面色数/机台色数)；
  每套版印次 = 上机正数张数 x 联数（不含放数，v1.9.28 起印工只按正数计）；
  印工 = 版套数 x machine_set_fee(机型, 每套版印次)（与书刊同一阶梯/加放算法）；
  上机纸开切尺寸须过得去机型最大过纸(content_fit)；自动机型=印工+纸费合计最低
- 放数：与书刊同口径按机型加放（每套版 印次<=1000 加 机型_加放千印内 张、
  超出每千印再加 机型_加放每千印 张；合计 = 套版数 x 每套加放，共加不乘联数）；
  全局 纸张放数_张 或 联单_放数_张(>0) 设置了则固定覆盖；**放数只计入纸费**，
  印工/配联/胶头/扎点线等一律按正数印张计（不乘放数）
- 配联费：正数印张数/1000 × 5元/千印张（后道，计入装订，不含放数）
- 扎点线：与书刊本册模切同口径——按开度(对开/四开/八开)取 max(开机费, 印张数×印张单价)，
  开机费/单价存 联单_扎点线_对开/四开/八开（工价参数设置→联单工价）；
  开度"自动"=按联单上机开度折算（<=2对开 / <=4四开 / 其余八开），也可手选
- 装订费 = 后道工序合计（胶头/包本/封面印字/垫卡纸/配联/扎点线），不单列
"""
import math

from engine import (_r1, MACHINES as BK_MACHINES, machine_params,
                    machine_set_fee, content_fit, opening_pieces,
                    guess_product_opening)

PAPER_SPECS = {
    "大度": (889.0, 1194.0),
    "正度": (787.0, 1092.0),
}

# 机型（仅作参考信息，不做幅面拦截）
MACHINES = ["八开胶印机 (8K)", "六开胶印机 (6K)", "四开胶印机 (4K)",
            "对开胶印机 (2K)", "全张胶印机 (1K)", "数字印刷机 (数码)"]

# 开度 → 该开度包含的成品份数（1开=整张）
# 上机开度与书刊本册统一：对开/三开/四开/六开/八开/十二开/十六开，界面可手填(如 10开)
OPENING_PIECES = {
    "整张(全开)": 1, "对开": 2, "三开": 3, "四开": 4,
    "六开": 6, "八开": 8, "十二开": 12, "十六开": 16,
}
OPENINGS = ["自动"] + [k for k in OPENING_PIECES if k != "整张(全开)"]

DEFAULT_PRICES = {
    # 印工统一按机型 machine_set_fee（与书刊同口径），无独立联单印工价(v1.9.31)
    "配联_元每千印张": 5.0,          # 配联费，按印张
    "胶头_元每千印张": 2.0,          # 胶头，按印张计
    "包本_元每本": 0.5,
    "封面印字_元每本": 0.2,
    "垫卡纸_元每本": 0.2,
    # 扎点线：与书刊本册模切同口径——按开度档位 max(开机费, 印张数 x 印张单价)
    "扎点线_对开": [100.0, 0.08],
    "扎点线_四开": [80.0, 0.05],
    "扎点线_八开": [60.0, 0.03],
    "放数_张": 0.0,   # 联单放数覆盖(张)；0=按机型加放规则(每套版: 千印内加基数、超出每千印加每千张)
    "拼版边距_mm": 0.0,
}

# 后道工序（均计入装订费）
OPTION_KEYS = ["胶头", "包本", "封面印字", "垫卡纸", "配联", "扎点线"]

# 扎点线开度档位（与书刊本册模切同一套三档）
PERF_OPENINGS = ["自动", "对开", "四开", "八开"]


def opening_sizes(spec, opening):
    """上机纸张所有实际开切尺寸(mm)。N开 = 全张切成N份，枚举整数网格切法。
    例：大度8开 → (889/2)×(1194/4)=444.5×298.5 和 (889/4)×(1194/2)=222.3×597。"""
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


def opening_size(spec, opening):
    """兼容接口：返回第一个开切尺寸。"""
    return opening_sizes(spec, opening)[0]


def best_layout_for_opening(spec, opening, L, W, margin, fit=None):
    """在指定开度的所有开切尺寸中找最大拼数。
    fit(可选)=(纸宽,纸高)->bool 谓词，给了则只在能过机的开切尺寸里选（否则同拼数时
    可能先命中细长条方向导致"过不了机"误报）。返回 (拼数, 纸宽, 纸高, 排法列表)；
    无则 (0,0,0,[])。"""
    best = None
    for sw, sh in opening_sizes(spec, opening):
        if fit is not None and not fit(sw, sh):
            continue
        opts = recommend_layout(sw, sh, L, W, margin)
        if opts and (best is None or opts[0][0] > best[0]):
            best = (opts[0][0], sw, sh, opts)
    if best is None:
        return 0, 0, 0, []
    return best


def recommend_layout(sheet_w, sheet_h, w, h, margin):
    """几何排版：给定纸张与成品尺寸，返回 [(拼数, 横, 纵, 旋转), ...] 按拼数降序。"""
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


def content_cut_sizes(n, w, h, margin):
    """按 n 个成品紧密排列所需的实际开切尺寸(mm)，枚举整数网格 a×b=n。
    手动联拼时上机纸可按内容实际裁切(不必是整张纸的标准N开切法)，
    例 182x90 联拼6 -> (182x2,90x3)=364x270 等。
    返回 [(开切宽, 开切高, 横, 纵), ...]。"""
    out = []
    for a in range(1, n + 1):
        if n % a:
            continue
        b = n // a
        for cw, ch, na, nb in ((w, h, a, b), (h, w, a, b)):
            out.append((_r1(na * cw + 2 * margin),
                        _r1(nb * ch + 2 * margin), na, nb, cw != w))
    return out


def quote(inputs, prices):
    """核心报价计算。

    inputs:
        product: '无碳纸联单'|'双胶纸单联单'
        length, width: 成品尺寸(mm); plies: 联数
        product_opening: 成品开数(1/2/4/8/16/32...)，0=按尺寸自动推算
        copies_per_book / books: 每本份数 / 本数
        paper_spec: '大度'|'正度'
        mach: 书刊机型下标(None=自动最低价)；machine: 旧机型名(兼容，匹配不到=自动)
        opening: 上机开度(OPENING_PIECES 键 或 '自动')
        layouts_per_sheet: 联拼数(0=自动取该开度最大几何拼数)
        front_colors / back_colors: 正/背色数
        top_paper_price / mid_paper_price: 纸价(元/令)
        processes: {工序: {'on': bool, 'price': 单价}}
        plate_fee / profit_rate
    印刷费：与书刊本册同一套机型与算法（见模块 docstring）
    """
    # 工价：优先取 "联单_" 前缀键（工价表），否则回落本模块默认值
    P = {k: prices.get("联单_" + k, prices.get(k, v))
         for k, v in DEFAULT_PRICES.items()}
    try:
        L = float(inputs["length"]); W = float(inputs["width"])
        plies = int(inputs["plies"]); cpb = float(inputs["copies_per_book"])
        books = float(inputs["books"])
        fc = int(inputs.get("front_colors", 1) or 0)
        bc = int(inputs.get("back_colors", 0) or 0)
    except Exception as e:
        return {"error": f"输入格式错误：{e}"}

    if L <= 0 or W <= 0 or plies < 1 or cpb <= 0 or books <= 0:
        return {"error": "尺寸、联数、份数、本数必须为正数"}
    if fc + bc < 1:
        return {"error": "正/背面色数至少为 1（至少要印一色）"}

    spec_in = str(inputs.get("paper_spec") or "")
    auto_spec = spec_in in ("自动", "自动(跟随成品)", "")
    margin = float(P["拼版边距_mm"])

    # 成品开数/规格：开数指定优先，否则按尺寸推算；规格始终按成品尺寸客观推算
    # (这是成品自身的纸张属性，与最终用哪种全张纸印无关)
    guess_spec, guess_n = guess_product_opening(L, W)
    prod_n = int(inputs.get("product_opening") or 0)
    if prod_n <= 0:
        prod_n = guess_n
    prod_spec = guess_spec
    # 上机用纸规格："自动(跟随成品)"时跟随成品规格(成品正度->上机正度)，
    # 不再出现"成品正度、上机大度"的观感矛盾；手动选 大度/正度 则尊重用户选择
    spec = prod_spec if auto_spec else spec_in

    total_copies = cpb * books
    top_p = float(inputs["top_paper_price"] or 0)
    mid_p = float(inputs.get("mid_paper_price") or 0)
    if inputs["product"] == "双胶纸单联单":
        per_ream = top_p
    else:
        # 首末联各用首末纸价，中间联用中纸价（按令）
        per_ream = (2 if plies >= 2 else 1) * top_p + max(plies - 2, 0) * mid_p

    # 机型：mach(None=自动) 优先；兼容旧字符串机型名(匹配书刊机型，匹配不到=自动)
    def _resolve_mi(v):
        if v is None or v == "" or isinstance(v, bool):
            return None
        if isinstance(v, int):
            return v if 0 <= v < len(BK_MACHINES) else None
        try:
            return [m["name"] for m in BK_MACHINES].index(str(v))
        except ValueError:
            return None

    mi_fixed = _resolve_mi(inputs.get("mach", inputs.get("machine")))
    opening_in = inputs.get("opening") or "自动"
    if opening_in != "自动" and opening_pieces(opening_in) <= 0:
        return {"error": f"未知上机开度：{opening_in}"}
    layouts_manual = float(inputs.get("layouts_per_sheet") or 0)
    # 放数优先级：
    # 1) 全局 纸张放数_张（设置了则固定覆盖，与书刊/折页/信封同一全局参数）
    # 2) 联单_放数_张 > 0（联单固定放数覆盖）
    # 3) 默认按机型加放规则：每套版 印次<=1000 加 机型_加放千印内 张，
    #    超出部分每千印再加 机型_加放每千印 张；合计 = 套版数 x 每套加放（共加，不乘联数）
    _gw = prices.get("纸张放数_张")
    _lf = P["放数_张"]
    waste_fixed = None
    try:
        if _gw not in (None, "") and float(_gw) >= 0:
            waste_fixed = float(_gw)
    except (TypeError, ValueError):
        pass
    if waste_fixed is None:
        try:
            if float(_lf) > 0:
                waste_fixed = float(_lf)
        except (TypeError, ValueError):
            pass

    def color_sets(m):
        """版套数按机台色组数折算（与书刊一致）：四色机1套版/面、双色机2、单色机按色数"""
        mcv = int(m.get("colors") or 4)
        pf = int(math.ceil(fc / float(mcv))) if fc > 0 else 0
        pb = int(math.ceil(bc / float(mcv))) if bc > 0 else 0
        return max(pf + pb, 1)

    def build_combo(mi, op):
        """该 机型+上机开度 组合的纸费/印工；不可行(拼不下/过不了机)返回 None"""
        m = machine_params(prices, mi)
        if layouts_manual > 0:
            lay = layouts_manual
            # 候选开切尺寸：①上机开度的标准切法 ②按手填联拼数紧密排列的实际切法
            # (上机纸可按内容实际裁切，不必卡标准N开整张切法；如 182x90 联拼6=364x270)
            _cands = []
            for a_, b_ in opening_sizes(spec, op):
                o_ = recommend_layout(a_, b_, L, W, margin)
                if o_ and o_[0][0] == lay:
                    _cands.append((a_, b_))
            # 内容裁切尺寸只在"等效开数≈所选上机开度"时采用，否则纸费按开度折算会失真
            _full_w, _full_h = PAPER_SPECS[spec]
            _full_area = _full_w * _full_h
            _op_n = opening_pieces(op) or 1
            for cw_, ch_, _na, _nb, _rot in content_cut_sizes(int(lay), L, W, margin):
                _eq_n = _full_area / (cw_ * ch_) if cw_ * ch_ > 0 else 0
                if _eq_n > 0 and abs(_eq_n - _op_n) <= max(1, _op_n * 0.5):
                    _cands.append((cw_, ch_))
            # 去重，优先能过机的；都不行退回几何第一个匹配(content_fit 随后给准确报错)
            _fit = _any = None
            _seen = set()
            for a_, b_ in _cands:
                if (a_, b_) in _seen:
                    continue
                _seen.add((a_, b_))
                if _any is None:
                    _any = (a_, b_)
                if content_fit(m, a_, b_):
                    _fit = (a_, b_)
                    break
            if _fit:
                sw_, sh_ = _fit
            elif _any:
                sw_, sh_ = _any
            else:
                sw_, sh_ = opening_sizes(spec, op)[0]
        else:
            lay, sw_, sh_, _opts = best_layout_for_opening(
                spec, op, L, W, margin,
                fit=lambda a_, b_: content_fit(m, a_, b_))
        if lay <= 0 or not content_fit(m, sw_, sh_):
            return None
        sheets_ = total_copies / lay
        sets_ = color_sets(m)
        if waste_fixed is not None:
            waste_ = waste_fixed
            addon_ = 0.0
        else:
            _sf_, addon_, _sp_ = machine_set_fee(m, sheets_)   # 印次=上机张数(每套)
            waste_ = sets_ * addon_
        padded_ = sheets_ + waste_                      # 上机纸含放数
        reams_ = padded_ / (opening_pieces(op) or 1) / 500.0
        paper_ = reams_ * per_ream
        # 印工印次只按正数上机张数x联数（不含放数）；放数只计入纸费
        sfee_, _addon, sproc_ = machine_set_fee(m, sheets_ * plies)
        return {"mi": mi, "m": m, "opening": op, "lay": lay,
                "sheet_w": sw_, "sheet_h": sh_, "sheets": sheets_,
                "waste": waste_, "addon": addon_, "padded": padded_, "reams": reams_,
                "paper": paper_, "sets": sets_, "set_fee": sfee_,
                "set_proc": sproc_,
                "passes": int(round(sheets_ * plies)),
                "press": sets_ * sfee_}

    mi_list = [mi_fixed] if mi_fixed is not None else range(len(BK_MACHINES))
    op_list = list(OPENING_PIECES) if opening_in == "自动" else [opening_in]
    combos = []
    for mi_ in mi_list:
        for op_ in op_list:
            c_ = build_combo(mi_, op_)
            if c_:
                combos.append(c_)
    if not combos:
        return {"error": "没有可用的书刊机型能印该上机开度"
                         "（开切尺寸超过机型最大过纸），请改小上机开度"}

    # 选择：上机开度手动 -> 印工最低机型；机型手动+开度自动 -> 联拼最多(并列取合计低)；
    #       都自动 -> 印工+纸费合计最低（与书刊自动选型同口径）
    if opening_in != "自动":
        best = min(combos, key=lambda c: (c["press"], c["paper"]))
    elif mi_fixed is not None:
        best = min(combos, key=lambda c: (-c["lay"], c["paper"] + c["press"]))
    else:
        best = min(combos, key=lambda c: c["paper"] + c["press"])

    opening = best["opening"]
    opening_used = opening + "(自动)" if opening_in == "自动" else opening
    machine_n = opening_pieces(opening) or 1
    layouts = best["lay"]
    sheet_w, sheet_h = best["sheet_w"], best["sheet_h"]
    sheets = best["sheets"]                            # 上机纸张数（N开）
    sheets_with_waste = best["padded"]                 # 上机纸含放数
    full_sheets_with_waste = sheets_with_waste / machine_n   # 折算成全开张数
    reams_per_ply = full_sheets_with_waste / 500.0     # 每联用纸（令，按全开）
    paper_cost = best["paper"]
    press_sheets = sheets                              # 单联印张（上机N开纸）
    total_press_sheets = sheets * plies                # 各联合计印张（胶头/配联计价基数）

    # 纸张明细（与单页折页同风格：规格/每开尺寸/上机/放数/全开折算）
    waste = best["waste"]
    paper_desc = (
        "成品约%s%d开(%gx%gmm), 上机%s%s联拼%d: 上机%g张+放数%g张"
        " -> 全开%.1f张 = %.3f令/联 x 各联纸价(元/令) = %.2f元"
    ) % (prod_spec, prod_n, L, W, spec, opening, layouts, sheets, waste,
         full_sheets_with_waste, reams_per_ply, paper_cost)
    if waste_fixed is None:
        paper_desc += " [放数按%s: %d套版x每套%g张]" % (
            best["m"]["name"], best["sets"], best["addon"])

    # 印工：与书刊本册一致（版套数 x 每套版阶梯费，每套版印次=上机张数x联数）
    press_cost = best["press"]
    sets = best["sets"]
    set_fee = best["set_fee"]
    passes = best["passes"]

    # 后道工序（含配联/胶头等，全部计入装订费）
    processes = inputs.get("processes") or {}
    peilian_on = bool((processes.get("配联") or {}).get("on"))
    proc_detail = []
    proc_cost = 0.0
    # 扎点线开度档位：手选优先；自动=按联单上机开度折算（<=2对开 / <=4四开 / 其余八开）
    perf_in = str(inputs.get("perf_opening") or "自动")
    perf_kai = perf_in if perf_in in ("对开", "四开", "八开") else (
        "对开" if machine_n <= 2 else ("四开" if machine_n <= 4 else "八开"))
    for key in OPTION_KEYS:
        cfg = processes.get(key)
        if cfg and cfg.get("on"):
            if key == "扎点线":
                pr = P.get("扎点线_%s" % perf_kai) or [100.0, 0.08]
                try:
                    zd_start, zd_unit = float(pr[0]), float(pr[1])
                except (TypeError, ValueError, IndexError):
                    zd_start, zd_unit = 100.0, 0.08
                zd_var = total_press_sheets * zd_unit
                fee = max(zd_start, zd_var)
                proc_detail.append(("扎点线(%s: 印张%g x %g = %.2f, 开机费%g 取大)" % (
                    perf_kai, total_press_sheets, zd_unit, zd_var, zd_start), fee))
            elif key in ("配联", "胶头"):
                # 按全联印张合计计价：单联印张 × 联数 ÷ 1000 × 元/千印张
                fee = total_press_sheets / 1000.0 * float(cfg.get("price") or 0)
                proc_detail.append((f"{key}({total_press_sheets:g}印张={sheets:g}×{plies}联)", fee))
            else:
                fee = books * float(cfg.get("price") or 0)
                proc_detail.append((key, fee))
            proc_cost += fee

    # 点线版费：手动输入，勾选且>0 才计（无需制版/已有版=不勾选或填0）
    perf_plate = 0.0
    if inputs.get("perf_plate_on"):
        try:
            perf_plate = float(inputs.get("perf_plate") or 0)
        except (TypeError, ValueError):
            return {"error": "点线版费请填写数字（无需制版/已有版=不勾选或填0）"}
        if perf_plate < 0:
            return {"error": "点线版费不能为负数"}
        if perf_plate > 0:
            proc_detail.append(("点线版费", perf_plate))
            proc_cost += perf_plate

    plate = float(inputs.get("plate_fee") or 0)
    total_cost = paper_cost + press_cost + proc_cost + plate
    rate = float(inputs["profit_rate"])
    quote_price = total_cost / (1 - rate) if rate < 1 else float("inf")

    return {
        "error": None,
        "machine": best["m"]["name"], "mach_name": best["m"]["name"],
        "mach_colors": int(best["m"].get("colors") or 4),
        "opening": opening_used,
        "product_opening": prod_n, "product_spec": prod_spec,
        "paper_spec_used": spec, "paper_spec_input": spec_in,
        "machine_opening": machine_n,
        "sheet_w": sheet_w, "sheet_h": sheet_h,
        "layouts": layouts,
        "total_copies": total_copies, "sheets": sheets,
        "sheets_with_waste": sheets_with_waste,
        "full_sheets_with_waste": full_sheets_with_waste,
        "reams_per_ply": reams_per_ply, "press_sheets": press_sheets,
        "total_press_sheets": total_press_sheets,
        "sets": sets, "passes": passes,
        "set_fee": set_fee, "set_proc": best["set_proc"],
        "peilian_on": peilian_on, "press_cost": press_cost,
        "perf_kai": perf_kai, "perf_on": bool((processes.get("扎点线") or {}).get("on")),
        "perf_plate": perf_plate,
        "paper_cost": paper_cost,
        "waste": waste, "paper_desc": paper_desc,
        "proc_detail": proc_detail, "proc_cost": proc_cost,
        "plate": plate, "total_cost": total_cost,
        "quote_price": quote_price, "unit_price": quote_price / books,
    }
