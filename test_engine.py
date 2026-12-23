# -*- coding: utf-8 -*-
"""书刊本册报价程序 v1.6 计价引擎测试"""
import sys
sys.path.insert(0, ".")
from engine import calc, DEFAULT_PRICES, recommend_product_opening, sheet_layout, \
    split_opening, envelope_types, ton_sheets, calc_envelope, ENVELOPE_TYPES


def base_inp():
    return {
        "qty": 1000, "w": 210, "h": 285, "spec": "大度", "kai": 0,
        "bind": 1, "bind_pp": 16, "rate": 10,
        "cp": 4, "c_mat": "128g铜版纸", "cg": 128, "c_price": 8000,
        "c_mach": 0, "c_fc": 4, "c_bc": 0, "c_kai": "对开", "c_layouts": "",
        "orient": "竖式", "glue": "胶左",
        "p_film": False, "film_kai": "对开", "film_type": "亮膜",
        "p_uv": False, "uv_kai": "对开",
        "p_foil": False, "foil_l": 60, "foil_w": 40, "foil_n": 1, "foil_plate": 80,
        "p_emb": False, "emb_plate": 100,
        "p_die": False, "die_kai": "对开", "die_plate": 150,
        "inner_groups": [{
            "on": True, "name": "正文", "sets": "", "p": 64,
            "type": "胶版纸", "g": 70, "price": 6000,
            "fc": 1, "bc": 1, "opening": "自动", "layouts": "8",
            "mach": 0, "kai": "对开",
        }],
    }


prices = dict(DEFAULT_PRICES)
prices["版费_PS_CTP"] = 30.0   # v1.9.32 默认0，用例内显式设置以验证版费逻辑

# ---- 用例1 封面：210x285 16开 4P 对开机 -> 展开占2P/面, 每面可拼8P 联拼4 上机250 ----
r = calc(base_inp(), prices)
assert not r.get("error"), r.get("error")
assert r["kai"] == 16
assert r["cap_cv"] == 8, r["cap_cv"]
assert r["u_cv"] == 4, r["u_cv"]
assert r["self_flip"] is True
assert r["sets_cv"] == 1, r["sets_cv"]
fee = [a for n, _, a in r["rows"] if n.startswith("封面印刷费")][0]
assert abs(fee - 260.0) < 0.01, fee
plate = [a for n, _, a in r["rows"] if n == "封面版费"][0]
assert abs(plate - 4 * 30) < 0.01, plate
ts = 1000000.0 / (128 * 0.889 * 1.194)
paper = [a for n, _, a in r["rows"] if n.startswith("封面纸费")][0]
assert abs(paper - (250 + 80) / 2.0 * 8000.0 / ts) < 0.5, paper
print("用例1 封面(每面可拼8P/展开占2P/联拼4/上机250/版套数1/印工260/版费120) OK")
for n, pr, a in r["rows"]:
    print("  %-24s %10.2f  %s" % (n, a, pr))

# ---- 用例2 内页(统一机型计价) 64P 每面拼8P -> 版套数8套 x 每套印次1000 ----
r2 = calc(base_inp(), prices)
press = [a for n, _, a in r2["rows"] if "印工" in n][0]
proc = [p for n, p, a in r2["rows"] if "印工" in n][0]
assert "版套数8套" in proc and "每套版印次1000" in proc, proc
assert "总印次8000" in proc, proc                # 1000本x64P/本/每面拼8P/次
assert abs(press - 2080.0) < 0.01, press        # 8套版 x 开机费260(印次1000<=1000)
# 纸费: 上机4000张 + 8套版x加放80张 = 640 -> (4640)/2=2320全开张
ts70 = 1000000.0 / (70 * 0.889 * 1.194)
paper2 = [a for n, _, a in r2["rows"] if "纸费" in n][0]
assert abs(paper2 - 2320.0 * 6000.0 / ts70) < 1.0, (paper2, 2320.0 * 6000.0 / ts70)
# 版费: 每面4套版 x 正背各1色 x 30 = 240
plate2 = [a for n, _, a in r2["rows"] if "版费" in n][0]
assert abs(plate2 - 240.0) < 0.01, plate2
print("用例2 内页(版套数8套x每套印次1000/印工2080/纸费含640加放/版费240) OK")

# ---- 用例3 32P 对开单色机(mach=2)：版套数自动(4套) 版费=版套数xPS ----
inp = base_inp()
inp["inner_groups"][0].update({"p": 32, "mach": 2, "kai": "对开",
                               "g": 70, "price": 6000,
                               "layouts": ""})
r3 = calc(inp, prices)
assert not r3.get("error"), r3.get("error")
plate3 = [a for n, _, a in r3["rows"] if "版费" in n][0]
assert abs(plate3 - 120.0) < 0.01, plate3   # 版套数4 x PS版30
print("用例3 32P自动版套数(版套数4套 x PS版30 = 120) OK")

# ---- 用例4 利润率输入框：报价=成本/(1-利润率%) ----
inp = base_inp(); inp["rate"] = 20
r4 = calc(inp, prices)
cost = sum(a for _, _, a in r4["rows"])
assert abs(r4["quote"] - cost / 0.8) < 0.01, (r4["quote"], cost)
print("用例4 利润率20%%: 成本%.2f -> 报价%.2f OK" % (cost, r4["quote"]))

# ---- 用例5 机型幅面校验：横式胶左展开570x210 六开四色机 -> 报错并提示可用机型 ----
inp = base_inp(); inp["orient"] = "横式"; inp["glue"] = "胶左"
inp["c_mach"] = 4; inp["c_kai"] = "六开"      # 六开四色机
r5 = calc(inp, prices)
assert r5.get("error"), r5
assert "六开四色机" in r5["error"], r5["error"]
print("用例5a 六开机超幅面报错 OK:", r5["error"][:60], "...")
inp["c_mach"] = 0; inp["c_kai"] = "对开"      # 对开四色机 -> 可印
r5b = calc(inp, prices)
assert not r5b.get("error"), r5b.get("error")
assert r5b["u_cv"] == 4, r5b["u_cv"]          # 展开占2P/面, cap=8P -> 联拼4
print("用例5b 对开四色机印570x210 OK (联拼4)")
inp["c_mach"] = 3; inp["c_kai"] = "四开"      # 四开四色机 四开上机 -> 可印
r5c = calc(inp, prices)
assert not r5c.get("error"), r5c.get("error")
assert r5c["u_cv"] == 2, r5c["u_cv"]          # 展开占2P/面, cap=4P -> 联拼2
assert r5c["sets_cv"] == 1, r5c["sets_cv"]    # 4C+0C 只正面1套版
print("用例5c 四开四色机印570x210 OK (联拼2/正面1套版)")

# ---- 用例8 封面联拼口径（用户场景）：展开420x285=8开占2P/面 ----
# 四开上机: 每面可拼4P/2P = 联拼2; 八开上机: 每面可拼2P/2P = 联拼1
inp = base_inp()                               # 竖式胶左 420x285
inp["c_mach"] = 3; inp["c_kai"] = "四开"
r8a = calc(inp, prices)
assert not r8a.get("error"), r8a.get("error")
assert r8a["u_cv"] == 2, r8a["u_cv"]
assert r8a["sheets_cv"] == 500, r8a["sheets_cv"]
print("用例8a 封面420x285 四开上机联拼2(上机500张) OK")
inp["c_kai"] = "八开"
r8b = calc(inp, prices)
assert not r8b.get("error"), r8b.get("error")
assert r8b["u_cv"] == 1, r8b["u_cv"]
assert r8b["sheets_cv"] == 1000, r8b["sheets_cv"]
paper8 = [a for n, _, a in r8b["rows"] if n.startswith("封面纸费")][0]
assert abs(paper8 - (1000 + 80) / 8.0 * 8000.0 / ts) < 0.5, paper8  # 全开135张
print("用例8b 封面420x285 八开上机联拼1(上机1000张/全开135张) OK")

# ---- 用例6 横式/胶头展开尺寸 ----
inp = base_inp(); inp["orient"] = "横式"; inp["glue"] = "胶头"
r6 = calc(inp, prices)
assert (r6["flat_w"], r6["flat_h"]) == (285, 420), (r6["flat_w"], r6["flat_h"])
print("用例6 横式胶头展开285x420 OK")

# ---- 用例7 开数推荐 ----
assert recommend_product_opening("大度", 210, 285) == 16
assert recommend_product_opening("大度", 210, 140) == 16
print("用例7 开数推荐 OK")

# ---- 用例9 版套数手动输入：每套版印次 = 本数 x P数 / 每套版拼P数 / 版套数 ----
# 9a: 64P 每面拼8P 手动版套数4 -> 每套印次=1000x64/8/4=2000 -> 4套x(260+60x1)=1280
inp = base_inp()
inp["inner_groups"][0]["sets"] = "4"
r9 = calc(inp, prices)
assert not r9.get("error"), r9.get("error")
proc9 = [p for n, p, a in r9["rows"] if "印工" in n][0]
press9 = [a for n, _, a in r9["rows"] if "印工" in n][0]
assert "版套数4套(手动4" in proc9 and "每套版印次2000" in proc9, proc9
assert "总印次8000" in proc9, proc9             # 总印次=1000x64/8 与版套数无关
assert abs(press9 - 1280.0) < 0.01, press9     # 4套版 x [印次2000: 260+60x1=320]
plate9 = [a for n, _, a in r9["rows"] if "版费" in n][0]
assert abs(plate9 - 120.0) < 0.01, plate9      # 每面ceil(4/2)=2套版 x 2色 x 30
print("用例9a 手动版套数4(每套印次2000/印工1280/版费120/总印次8000) OK")
# 9b: 手动版套数16 -> 每套印次=500 -> 16套x260=4160
inp["inner_groups"][0]["sets"] = "16"
r9b = calc(inp, prices)
press9b = [a for n, _, a in r9b["rows"] if "印工" in n][0]
assert abs(press9b - 16 * 260.0) < 0.01, press9b
print("用例9b 手动版套数16(每套印次500/印工4160) OK")
# 9c: 两组(30P+34P)各自计版自动版套数 -> (4套+6套) x 260 = 2600
g1 = dict(inp["inner_groups"][0]); g1.update({"p": 30, "name": "正文", "layouts": "8", "sets": ""})
g2 = dict(inp["inner_groups"][0]); g2.update({"p": 34, "name": "彩页", "layouts": "8", "sets": ""})
inp["inner_groups"] = [g1, g2]
r9c = calc(inp, prices)
assert not r9c.get("error"), r9c.get("error")
press9c = sum(a for n, _, a in r9c["rows"] if "印工" in n)
assert abs(press9c - 2600.0) < 0.01, press9c   # 各自计版: (ceil(30/16)x2 + ceil(34/16)x2)=10套 x 260
print("用例9c 两组合各自计版自动版套数(4套+6套=10套 x 260 = 2600) OK")

# ---- 用例10 击凸按开度计价：印张330(250上机+80加放) ----
inp = base_inp(); inp["p_emb"] = True; inp["emb_kai"] = "四开"
r10 = calc(inp, prices)
emb = [a for n, _, a in r10["rows"] if n.startswith("击凸(")][0]
assert abs(emb - 110.0) < 0.01, emb            # max(110, 330x0.10=33) = 110
inp["emb_kai"] = "八开"
r10b = calc(inp, prices)
emb2 = [a for n, _, a in r10b["rows"] if n.startswith("击凸(")][0]
assert abs(emb2 - 80.0) < 0.01, emb2           # max(80, 330x0.06=19.8) = 80
print("用例10 击凸按开度(四开max(110,33)=110 / 八开max(80,19.8)=80) OK")

# ---- 用例11 内容幅面校验（用户场景）：420x285封面 六开四色机 六开上机 -> 可印 ----
# 285x420 < 390x540 内容装得下；每面可拼2P/展开占2P -> 联拼1, 上机1000张
inp = base_inp()
inp["c_mach"] = 4; inp["c_kai"] = "六开"        # 六开四色机
inp["c_bc"] = 4                                 # 正背4色(用户场景) -> 版套数2
r11 = calc(inp, prices)
assert not r11.get("error"), r11.get("error")
assert r11["u_cv"] == 1, r11["u_cv"]
assert r11["sheets_cv"] == 1000, r11["sheets_cv"]
assert r11["sets_cv"] == 2, r11["sets_cv"]
print("用例11 六开四色机印420x285封面 OK (内容校验/联拼1/上机1000张/版套数2)")
# 内容真装不下仍报错：570x210 横式在六开机
inp["orient"] = "横式"; inp["glue"] = "胶左"     # 展开570x210
r11b = calc(inp, prices)
assert r11b.get("error") and "六开四色机" in r11b["error"], r11b.get("error")
print("用例11b 570x210 六开机装不下仍报错 OK")

# ---- 用例12 对开双色机(mach=1)：千印内开机费200，超千每千加30 ----
inp = base_inp()
inp["inner_groups"][0]["mach"] = 1             # 对开双色机
r12 = calc(inp, prices)
assert not r12.get("error"), r12.get("error")
press12 = [a for n, _, a in r12["rows"] if "印工" in n][0]
name12 = [n for n, _, a in r12["rows"] if "印工" in n][0]
assert abs(press12 - 8 * 200.0) < 0.01, press12     # 8套版 x 印次1000<=1000 按开机费200
assert "对开双色机" in name12, name12
# 手动版套数4 -> 每套印次2000 -> 4套x(200+30x1)=920
inp["inner_groups"][0]["sets"] = "4"
r12b = calc(inp, prices)
press12b = [a for n, _, a in r12b["rows"] if "印工" in n][0]
assert abs(press12b - 4 * 230.0) < 0.01, press12b
print("用例12 对开双色机(自动8套x200=1600 / 手动4套x230=920) OK")

# ---- 用例13 纸张规格/成品开数自动(参照开度计算器：件数+利用率) ----
inp = base_inp(); inp["spec"] = ""; inp["kai"] = 0
r13 = calc(inp, prices)
assert not r13.get("error"), r13.get("error")
assert r13["spec"] == "大度" and r13["spec_out"] == "大度", r13.get("spec")
assert r13["kai"] == 16 and r13["kai_out"] == 16, (r13["kai"], r13["kai_out"])
assert "16个/张" in r13["spec_note"], r13["spec_note"]
# 手动规格 + 自动开数：按该规格推荐件数
inp["spec"] = "正度"; inp["kai"] = 0
r13b = calc(inp, prices)
assert r13b["kai"] == int(sheet_layout(787.0, 1092.0, 210, 285)["count"]), r13b["kai"]
print("用例13 规格开数自动(210x285 -> 大度 16开) OK")

# ---- 用例14 内页自动选型(机型/开度 = 印工+纸费最低) ----
inp = base_inp()
inp["inner_groups"][0].update({"mach": None, "opening": "自动", "layouts": ""})
r14 = calc(inp, prices)
assert not r14.get("error"), r14.get("error")
go = r14["groups_out"][0]
proc14 = [p for n, p, a in r14["rows"] if "印工" in n][0]
assert go["mach_auto"] and go["opening_auto"], go
assert go["mach"] == "对开单色机", go            # 默认价下单色机最便宜
assert "自动选型" in proc14, proc14
# 自动选型结果 == 手动固定该组合时的费用(一致性)
inp["inner_groups"][0]["mach"] = [m["name"] for m in
                                  __import__("engine").MACHINES].index(go["mach"])
inp["inner_groups"][0]["opening"] = go["opening"]
r14b = calc(inp, prices)
cost14 = sum(a for _, _, a in r14["rows"])
cost14b = sum(a for _, _, a in r14b["rows"])
assert abs(cost14 - cost14b) < 0.01, (cost14, cost14b)
print("用例14 内页自动选型(%s/%s, 印工960, 与手动一致) OK" % (go["mach"], go["opening"]))

# ---- 用例15 封面自动选型(机型/开度 = 印工+纸费最低) ----
inp = base_inp(); inp["c_mach"] = None; inp["c_kai"] = "自动"
r15 = calc(inp, prices)
assert not r15.get("error"), r15.get("error")
assert r15["c_mach_out"] and r15["c_kai_out"], (r15["c_mach_out"], r15["c_kai_out"])
# 固定自动选出的组合 -> 费用一致
inp["c_mach"] = [m["name"] for m in
                 __import__("engine").MACHINES].index(r15["c_mach_out"])
inp["c_kai"] = r15["c_kai_out"]
r15b = calc(inp, prices)
cost15 = sum(a for _, _, a in r15["rows"])
cost15b = sum(a for _, _, a in r15b["rows"])
assert abs(cost15 - cost15b) < 0.01, (cost15, cost15b)
# 自动组合不劣于手动对开四色
inp0 = base_inp()
cost0 = sum(a for _, _, a in calc(inp0, prices)["rows"])
assert cost15 <= cost0 + 0.01, (cost15, cost0)
print("用例15 封面自动选型(%s/%s, 成本%.2f <= 对开四色%.2f) OK" % (
    r15["c_mach_out"], r15["c_kai_out"], cost15, cost0))

# ---- 用例16 规格推荐按纸费最省(用户场景185x260) ----
# 大度18件(1.0614m2/18=0.0590m2/件) vs 正度16件(0.8594/16=0.0537m2/件) -> 正度16开纸费更低
inp = base_inp()
inp.update({"w": 185, "h": 260, "qty": 1000, "spec": "", "kai": 0})
inp["inner_groups"][0].update({"p": 64, "g": 70, "price": 6000})
r16 = calc(inp, prices)
assert not r16.get("error"), r16.get("error")
assert r16["spec"] == "正度" and r16["kai"] == 16, (r16["spec"], r16["kai"])
# 且正度16开纸费 < 大度18开纸费
inp2 = dict(inp); inp2["spec"] = "大度"; inp2["kai"] = 18
r16b = calc(inp2, prices)
paper16 = [a for n, _, a in r16["rows"] if "纸费" in n and "内页" in n][0]
paper16b = [a for n, _, a in r16b["rows"] if "纸费" in n and "内页" in n][0]
assert paper16 < paper16b, (paper16, paper16b)
print("用例16 规格推荐纸费最省(185x260 -> 正度16开 %.2f < 大度18开 %.2f) OK" % (
    paper16, paper16b))

# ---- 用例17 上机纸过机校验 + 版套数按色组数折算(用户场景) ----
# 17a 内页: 六开单色机 + 四开上机 -> 报错(四开纸444.5x597 > 六开机最大过纸390x540)
inp = base_inp()
inp["inner_groups"][0].update({"mach": 5, "opening": "四开", "layouts": ""})
r17 = calc(inp, prices)
assert r17.get("error") and "过不了机" in r17["error"], r17.get("error")
print("用例17a 六开单色机过不上机四开(报错提示可用机型) OK")
# 17b 封面: 六开单色机 + 四开上机 -> 报错
inp = base_inp()
inp.update({"c_mach": 5, "c_kai": "四开"})
r17b = calc(inp, prices)
assert r17b.get("error") and "过不上机" in r17b["error"], r17b.get("error")
print("用例17b 封面六开单色机过不上机四开 OK")
# 17c 封面 4+4色: 单色机=8套版(印工8x每套版费) > 四色机=2套版 -> 自动选型不选单色机
inp = base_inp()
inp["c_fc"] = 4; inp["c_bc"] = 4
inp["c_mach"] = None; inp["c_kai"] = "自动"
r17c = calc(inp, prices)
assert not r17c.get("error"), r17c.get("error")
cm17 = [n for n, _, _ in r17c["rows"] if n.startswith("封面印刷费")][0]
assert "单色机" not in cm17, cm17
# 手动指定单色机 -> 版套数8
inp["c_mach"] = None
inp["c_mach"] = 5; inp["c_kai"] = "自动"
r17d = calc(inp, prices)
sets17d = [p for n, p, _ in r17d["rows"] if n.startswith("封面印刷费")][0]
assert "版套数8" in sets17d, sets17d
print("用例17c/17d 封面4+4色: 自动避开单色机(%s) / 手动单色机=8套版 OK" %
      cm17.split("(")[1].rstrip(")"))
# 17e 双色机 4+4 自动选型 -> 滚翻版(正背同版) 按max(4,4)/2色=2套版
inp["c_mach"] = 1
r17e = calc(inp, prices)
sets17e = [p for n, p, _ in r17e["rows"] if n.startswith("封面印刷费")][0]
assert "版套数2" in sets17e and "滚翻版" in sets17e, sets17e
assert r17e["roll_flip"] is True and r17e["sets_cv"] == 2
print("用例17e 封面4+4色双色机滚翻版=2套版 OK")

# ---- 用例18 设计排版费/其他费用手动输入计入成本 ----
inp = base_inp()
r18 = calc(inp, prices)
cost18 = sum(a for _, _, a in r18["rows"])
assert not [n for n, _, _ in r18["rows"] if "设计排版费" in n or n == "其他费用"]
inp["design_fee"] = 300; inp["other_fee"] = 50.5
r18b = calc(inp, prices)
cost18b = sum(a for _, _, a in r18b["rows"])
assert abs(cost18b - (cost18 + 350.5)) < 0.01, (cost18, cost18b)
assert abs(r18b["quote"] - cost18b / 0.9) < 0.01, r18b["quote"]
d18 = [a for n, _, a in r18b["rows"] if n == "设计排版费"][0]
o18 = [a for n, _, a in r18b["rows"] if n == "其他费用"][0]
assert abs(d18 - 300) < 0.01 and abs(o18 - 50.5) < 0.01, (d18, o18)
# 填0不产生明细行
inp["design_fee"] = 0; inp["other_fee"] = ""
r18c = calc(inp, prices)
assert abs(sum(a for _, _, a in r18c["rows"]) - cost18) < 0.01
print("用例18 设计排版费300+其他费用50.5计入成本(%.2f -> %.2f)/报价同步/填0不计 OK" % (
    cost18, cost18b))

# ---- 用例19 过油(同开度四色机阶梯, 印次=印张x2正背) ----
# 封面: 对开 上机250 x2=500印次<=1000 -> 开机费260
# 内页: 对开 上机4000 x2=8000印次 -> 260+60xceil(7)=680
inp = base_inp(); inp["c_oil"] = True; inp["inner_groups"][0]["oil"] = True
r19 = calc(inp, prices)
assert not r19.get("error"), r19.get("error")
oil_cv = [a for n, _, a in r19["rows"] if n.startswith("封面过油")][0]
oil_g = [a for n, _, a in r19["rows"] if "过油" in n and "内页" in n][0]
assert abs(oil_cv - 260.0) < 0.01, oil_cv
assert abs(oil_g - 680.0) < 0.01, oil_g
# 六开: 封面六开上机 上机1000 x2=2000印次 -> 110+15x1=125
inp2 = base_inp(); inp2.update({"c_mach": 4, "c_kai": "六开", "c_bc": 4, "c_oil": True})
r19b = calc(inp2, prices)
assert not r19b.get("error"), r19b.get("error")
oil6 = [a for n, _, a in r19b["rows"] if n.startswith("封面过油")][0]
assert abs(oil6 - 125.0) < 0.01, oil6
# 四开: 上机500 x2=1000<=1000 -> 180
inp3 = base_inp(); inp3.update({"c_mach": 3, "c_kai": "四开", "c_oil": True})
r19c = calc(inp3, prices)
oil4 = [a for n, _, a in r19c["rows"] if n.startswith("封面过油")][0]
assert abs(oil4 - 180.0) < 0.01, oil4
# 不勾选不产生过油行
r19d = calc(base_inp(), prices)
assert not [n for n, _, _ in r19d["rows"] if "过油" in n]
print("用例19 过油(封面对开260/内页对开680/六开125/四开180/不勾不计) OK")

# ---- 用例20 导出xlsx(零依赖OpenXML生成) ----
import os, zipfile, tempfile
import xml.etree.ElementTree as ET
from app import write_xlsx, XLSM_HEADER
xp = os.path.join(tempfile.gettempdir(), "_报价测试.xlsx")
write_xlsx(xp, "报价", [XLSM_HEADER,
    ["实验中学", "装配说明书", "80g胶版纸 骑马钉", 0, "20", "210*285",
     1500, 0.79, 1185, "", "", 150, 250, 544.82, "", "", "", "", "", 1181.03]],
    [12] * 20)
with zipfile.ZipFile(xp) as z:
    assert "xl/worksheets/sheet1.xml" in z.namelist(), z.namelist()
    s = z.read("xl/worksheets/sheet1.xml").decode("utf-8")
ET.fromstring(s)                       # XML 合法性
assert "实验中学" in s and "<v>1185</v>" in s and "<v>0.79</v>" in s, s[:500]
assert "客户名称" in s
os.remove(xp)
print("用例20 导出xlsx(20列表头/中文内联字符串/数字单元格/XML合法) OK")

# ---- 用例21 单页折页(展开尺寸/规格开数/印工/折页费/压痕费/过油/自动选型) ----
from engine import calc_fold, process_fee
finp = {"qty": 1000, "w": 210, "h": 285, "folds": 3, "fold_dir": "横向折",
        "spec": "", "kai": 0, "type": "铜版纸", "g": 157, "price": 7000,
        "fc": 4, "bc": 0, "flip": False, "mach": 0, "opening": "对开",
        "layouts": "2", "oil": False, "p_film": False, "p_crease": True,
        "film_kai": "对开", "film_type": "亮膜",
        "design_fee": 0, "other_fee": 0, "rate": 10}
r21 = calc_fold(finp, prices)
assert not r21.get("error"), r21.get("error")
assert (r21["flat_w"], r21["flat_h"]) == (630, 285), (r21["flat_w"], r21["flat_h"])
assert r21["spec"] == "大度" and r21["kai"] == 4, (r21["spec"], r21["kai"])
assert r21["u"] == 2 and r21["sheets"] == 500 and r21["sets"] == 1
fold_fee = [a for n, _, a in r21["rows"] if n.startswith("折页")][0]
crease = [a for n, _, a in r21["rows"] if n.startswith("压痕")][0]
assert abs(fold_fee - 150.0) < 0.01, fold_fee      # 0.05x500x3=75 < 开机150 -> 150
assert abs(crease - 60.0) < 0.01, crease            # 0.02x500=10 < 开机60 -> 60
# 折页: 10000张 x 3折 x 0.05 = 1500 > 150 -> 1500
f21, proc21 = process_fee(10000, 150, 0.05, 3)
assert abs(f21 - 1500.0) < 0.01 and "10000" in proc21, (f21, proc21)
# 折页: 1000张 x 2折 x 0.05 = 100 < 150 -> 150
f21b, _ = process_fee(1000, 150, 0.05, 2)
assert abs(f21b - 150.0) < 0.01, f21b
# 压痕: 5000张 x 0.02 = 100 > 60 -> 100 (不乘道数)
f21c, _ = process_fee(5000, 60, 0.02, 1)
assert abs(f21c - 100.0) < 0.01, f21c
# 纵向折: 展开 210x855
finp2 = dict(finp); finp2.update({"fold_dir": "纵向折", "mach": None,
                                  "opening": "自动", "layouts": ""})
r21b = calc_fold(finp2, prices)
assert (r21b["flat_w"], r21b["flat_h"]) == (210, 855), (r21b["flat_w"], r21b["flat_h"])
# 过油: 对开 张数500x2=1000印次 -> 260
finp3 = dict(finp); finp3["oil"] = True
r21c = calc_fold(finp3, prices)
oil21 = [a for n, _, a in r21c["rows"] if n.startswith("过油")][0]
assert abs(oil21 - 260.0) < 0.01, oil21
# 自动选型(机型/开度) 不劣于手动对开四色
finp4 = dict(finp); finp4.update({"mach": None, "opening": "自动", "layouts": ""})
r21d = calc_fold(finp4, prices)
assert r21d["cost"] <= r21["cost"] + 0.01, (r21d["cost"], r21["cost"])
assert r21d["mach_out"], r21d
print("用例21 单页折页(3折展开630x285/大度4开/联拼2/折页150/压痕60/过油260/自动选型%s) OK"
      % r21d["mach_out"])

# ---- 用例21b 折页：成品开数可手动填写 + 正背同图自翻印次=印张x2 ----
finp5 = dict(finp); finp5.update({"kai": "10"})       # 手动填写成品开数
r21k = calc_fold(finp5, prices)
assert not r21k.get("error"), r21k.get("error")
assert r21k["kai"] == 10, r21k["kai"]
assert calc_fold(dict(finp, kai="abc"), prices).get("error")   # 非数字报错
# 4000份/联拼2 = 2000张；非自翻 4+0: 印次2000 -> 260+60x1=320
finp6 = dict(finp); finp6.update({"qty": 4000})
r21n = calc_fold(finp6, prices)
assert r21n["sheets"] == 2000 and r21n["passes"] == 2000
fee_n = [a for n, _, a in r21n["rows"] if n.startswith("印刷费")][0]
assert abs(fee_n - 320) < 0.01, fee_n
# 正背同图自翻(4/4色)：1套版，印次=2000张x2=4000 -> 260+60x3=440
finp7 = dict(finp6); finp7.update({"flip": True, "bc": 4})
r21f = calc_fold(finp7, prices)
assert r21f["sets"] == 1 and r21f["passes"] == 4000, (r21f["sets"], r21f["passes"])
fee_f = [a for n, _, a in r21f["rows"] if n.startswith("印刷费")][0]
assert abs(fee_f - 440) < 0.01, fee_f
proc_f = [p for n, p, _ in r21f["rows"] if n.startswith("印刷费")][0]
assert "x2" in proc_f, proc_f
# 非自翻 4/4：2套版 x 每套(印次2000:260+60x1=320) = 640（对照）
finp8 = dict(finp6); finp8.update({"bc": 4})
r21s = calc_fold(finp8, prices)
fee_s = [a for n, _, a in r21s["rows"] if n.startswith("印刷费")][0]
assert r21s["sets"] == 2 and abs(fee_s - 640) < 0.01, (r21s["sets"], fee_s)
print("用例21b 折页(成品开数手填10/非数字报错；4000份非自翻印次2000印工320；"
      "自翻4+4印次4000印工440；非自翻4+4=640) OK")

# ---- 用例21c 折页拼版按有效印刷面积 + 机型幅面可外置设置 ----
from engine import machine_params, parse_size
# 210x285(大度16开) 联拼2 -> 内容432x291(旋转291x432) 在 六开机印刷面积380x530 内放得下
# 旧逻辑要求大度六开整纸(398x444.5)装进最大过纸390x540 而误判"装不下"
finp9 = {"qty": "10000", "w": "210", "h": "285", "folds": "0", "fold_dir": "横折",
         "spec": "大度", "kai": "16", "type": "双胶纸", "g": "80", "price": "6500",
         "fc": "4", "bc": "0", "flip": False, "mach": 5, "opening": "六开",
         "layouts": "2", "oil": "", "p_film": False, "film_kai": "对开",
         "film_type": "亮膜", "film_sides": "单面", "p_crease": False,
         "design_fee": "0", "other_fee": "0", "rate": "0.1"}
r21x = calc_fold(finp9, prices)
assert not r21x.get("error"), r21x.get("error")
assert r21x["u"] == 2 and r21x["sheets"] == 5000
# 幅面覆盖：工价键 机型_*_最大过纸 / 机型_*_印刷面积 (宽x高)；引擎不写死幅面，
# 出厂值在 DEFAULT_PRICES(与工价参数设置一致，六开单色机=470x365/450x345)
p21 = dict(prices); p21["机型_六开单色机_印刷面积"] = "370×520"
assert machine_params(p21, 5)["print"] == (370.0, 520.0)
assert machine_params(p21, 5)["max_sheet"] == (470.0, 365.0)   # 未覆盖项回落出厂值
assert calc_fold(finp9, p21).get("error") is None          # 370x520 内 210x285 仍可排2
p21["机型_六开单色机_最大过纸"] = "不合法"
assert machine_params(p21, 5)["max_sheet"] == (470.0, 365.0)   # 非法格式回落出厂值
assert parse_size(" 380 * 530 ", None) == (380.0, 530.0) and parse_size("", (1, 2)) == (1, 2)
print("用例21c 折页(210x285联拼2上六开单色机不再误判；幅面可外置设置/非法回落) OK")

# ---- 用例22 折页覆膜 单面/双面(双面数量=印张x2) ----
def _film(finp, sides):
    fi = dict(finp); fi.update({"p_film": True, "film_sides": sides})
    r = calc_fold(fi, prices)
    assert not r.get("error"), r.get("error")
    rows = [(n, a) for n, _, a in r["rows"] if n.startswith("覆膜")]
    assert len(rows) == 1, rows
    return rows[0]

n1, a1 = _film(finp, "单面")
n2, a2 = _film(finp, "双面")
assert "单面" in n1 and "双面" in n2, (n1, n2)
# v1.9.28 起工艺按正数印张：上机500张(不含放数)；对开亮膜 开机120 / 0.22元(v1.9.32)
base22 = 500
assert abs(a1 - max(120, base22 * 0.22)) < 0.01, a1
assert abs(a2 - max(120, base22 * 2 * 0.22)) < 0.01, a2
assert abs(a1 - 120) < 0.01 and abs(a2 - 220) < 0.01, (a1, a2)  # 单面=开机费120；双面=500x2x0.22
# 不勾覆膜不出行
r22c = calc_fold(dict(finp, p_film=False), prices)
assert not [n for n, _, _ in r22c["rows"] if n.startswith("覆膜")]
print("用例22 折页覆膜单面%.0f / 双面%.0f(印张%d x2) OK" % (a1, a2, base22))

# ---- 用例23 不干胶（材料=印张面积x平方单价；印工按书刊机型、单面印刷） ----
from engine import calc_label
linp = {"w": 410, "h": 280, "area_price": 2.4, "qty": 46000,
        "joint": 16, "mode": "划线", "die_mold": "", "rate": 30,
        "mach": None, "fc": 4}
r23 = calc_label(linp, prices)
assert not r23.get("error"), r23.get("error")
assert abs(r23["single"] - 410 * 280 * 2.4 / 1000000) < 1e-9
assert abs(r23["sheets"] - 46000 / 16) < 1e-6
assert r23["padded"] == 2875 + 86, r23["padded"]   # v1.9.32 放数按机型: 1套版x(80+3x2)=86
# 印工按书刊机型（单面4色）：六开四色机装得下(280x410旋转)，1套版x(110+15x2)=140 最低
assert r23["mach_name"] == "六开四色机", r23["mach_name"]
assert abs(r23["printing"] - 140) < 1e-6, r23["printing"]
assert abs(r23["line_fee"] - max(50, 2875 * 0.03)) < 1e-6
assert r23["mold_fee"] == 0 and r23["knife_fee"] == 0
assert abs(r23["cost"] - (r23["material"] + 140 + 86.25)) < 0.01, r23["cost"]
assert r23["unit"] == round((r23["material"] + 140 + 86.25) / 0.7 / 46000, 3), r23["unit"]
# 手动指定对开单色机：4色/1色机=4套版 x (100+20x2)=560(v1.9.32出厂值)
r23m = calc_label(dict(linp, mach=2), prices)
assert r23m["mach_name"] == "对开单色机" and abs(r23m["printing"] - 560) < 1e-6
# 0 色：不产生印工与印工明细行
r23z = calc_label(dict(linp, fc=0), prices)
assert r23z["printing"] == 0 and not any(
    n.startswith("印刷费") for n, _p, _a in r23z["rows"])
# 印张超过手动机型最大过纸 -> 报错；790x560 自动只可能选对开机
assert calc_label(dict(linp, w=790, h=560, mach=4), prices).get("error")
r23big = calc_label(dict(linp, w=790, h=560), prices)
assert r23big["mach_name"] == "对开四色机" and abs(r23big["printing"] - 380) < 1e-6
# 钢刀模式：钢刀模手动 + 扎钢刀 80+30x(ceil(2875/1000)-1)=140，不计划线
r23b = calc_label(dict(linp, mode="钢刀", die_mold="200"), prices)
assert not r23b.get("error"), r23b.get("error")
assert r23b["line_fee"] == 0 and r23b["mold_fee"] == 200
assert abs(r23b["knife_fee"] - 140) < 1e-6, r23b["knife_fee"]
assert abs(r23b["cost"] - (r23b["material"] + r23b["printing"] + 340)) < 0.01
# 钢刀模式未填钢刀模费用 -> 报错
assert calc_label(dict(linp, mode="钢刀", die_mold=""), prices).get("error")
# 不模切(不勾选)：无划线/钢刀费；空/非法值也按不模切
r23n = calc_label(dict(linp, mode="不模切"), prices)
assert not r23n.get("error"), r23n.get("error")
assert r23n["line_fee"] == 0 and r23n["mold_fee"] == 0 and r23n["knife_fee"] == 0
assert abs(r23n["cost"] - (r23n["material"] + r23n["printing"])) < 0.01
r23n2 = calc_label(dict(linp, mode=""), prices)
assert r23n2["mode"] == "不模切" and r23n2["line_fee"] == 0
print("用例23 不干胶(材料%.2f(放数86按机型)+印工%.0f(六开四色/单面)+划线86.25=成本%.2f/单价%.3f；"
      "手动单色机560；0色不印) OK" % (r23["material"], r23["printing"],
                                    r23["cost"], r23["unit"]))

# ---- 用例23b 不干胶覆膜（沿用书刊工价；双面=印张x2；自动取最细开度） ----
from engine import film_opening_for
assert film_opening_for(410, 280) == "八开", film_opening_for(410, 280)
assert film_opening_for(620, 300) == "三开", film_opening_for(620, 300)
r23c = calc_label(dict(linp, p_film=True, film_kai="自动", film_type="亮膜",
                       film_sides="单面"), prices)
assert not r23c.get("error"), r23c.get("error")
p8 = prices["覆膜_八开_亮膜"]
base8 = int(r23c["sheets"])   # v1.9.28 工艺按正数印张(不含放数)
assert abs(r23c["film_fee"] - max(p8[0], base8 * p8[1])) < 1e-6, r23c["film_fee"]
assert abs(r23c["cost"] - r23["cost"] - r23c["film_fee"]) < 0.01
# 双面：数量按印张 x2，金额正好为单面两倍（本例远超开机费）
r23d = calc_label(dict(linp, p_film=True, film_kai="自动", film_type="亮膜",
                       film_sides="双面"), prices)
assert abs(r23d["film_fee"] - r23c["film_fee"] * 2) < 1e-6, (r23c["film_fee"], r23d["film_fee"])
# 手动指定对开+哑膜：取 覆膜_对开_哑膜 工价
r23e = calc_label(dict(linp, p_film=True, film_kai="对开", film_type="哑膜",
                       film_sides="单面"), prices)
pj = prices["覆膜_对开_哑膜"]
assert abs(r23e["film_fee"] - max(pj[0], base8 * pj[1])) < 1e-6, r23e["film_fee"]
assert any(n.startswith("覆膜(对开·哑膜·单面)") for n, _p, _a in r23e["rows"])
# 不勾覆膜：无覆膜行、费用为 0
assert r23["film_fee"] == 0 and not any(n.startswith("覆膜") for n, _p, _a in r23["rows"])
print("用例23b 不干胶覆膜(八开单面%.2f / 双面%.2f=2倍 / 对开哑膜%.2f) OK"
      % (r23c["film_fee"], r23d["film_fee"], r23e["film_fee"]))

# ---- 用例23c 不干胶烫金（工价按书刊本册：面积cm2x印张x单价 vs 开机费取大；版费另算） ----
r23f = calc_label(dict(linp, p_foil=True, foil_l=50, foil_w=30, foil_n=2,
                       foil_plate=100), prices)
assert not r23f.get("error"), r23f.get("error")
area_one = 50 * 30 / 100.0 * 2                     # 每张 30cm2
area = area_one * r23["sheets"]                    # x 2875张(正数,v1.9.28)
assert abs(r23f["foil_fee"] - max(prices["烫金_开机费"],
                                  area * prices["烫金_元每cm2"])) < 1e-6
assert abs(r23f["foil_fee"] - 1725) < 0.01, r23f["foil_fee"]   # 30x2875x0.02
assert r23f["foil_plate"] == 100
assert abs(r23f["cost"] - r23["cost"] - 1725 - 100) < 0.01
assert any(n.startswith("烫金版费") for n, _p, _a in r23f["rows"])
# 勾选烫金但未填长宽 -> 报错；不勾 -> 无烫金行
assert calc_label(dict(linp, p_foil=True), prices).get("error")
assert not any(n.startswith("烫金") for n, _p, _a in r23["rows"])
print("用例23c 不干胶烫金(30cm2/张 x2875张正数 -> %.2f + 版费100) OK" % r23f["foil_fee"])

# ---- 用例24 开度计算器：推荐必须是「利用率最大」（旧版按件数会推错） ----
from engine import calc_opening
r24 = calc_opening(260, 185)
assert not r24.get("error"), r24.get("error")
utils = [d["util"] for d in r24["layouts"]]
counts = [d["count"] for d in r24["layouts"]]
assert abs(r24["best"]["util"] - max(utils)) < 1e-9, (r24["best"]["util"], utils)
# 本例：正度16个/张 利用率91.6% > 大度18个/张 83.2%，旧逻辑(按件数)会误推大度
assert r24["best"]["name"] == "正度" and r24["best"]["count"] == 16, r24["best"]
assert utils == sorted(utils, reverse=True)      # 方案比较按利用率降序
assert max(counts) == 18     # 件数最多的确实是大度，但推荐不选它
# v1.9.33 全张纸面积利用率：364x270 正度8开91.5% > 大度9开83.3%
r24d = calc_opening(364, 270)
assert r24d["best"]["name"] == "正度" and r24d["best"]["count"] == 8
assert r24d["product_spec"] == "正度" and r24d["product_opening"] == 8
assert r24d["best"]["press_opening"] == "正度8开"
assert abs(r24d["best"]["util"] - 8 * 364 * 270 / (787 * 1092) * 100) < 1e-9
_d9 = [d for d in r24d["layouts"] if d["name"] == "大度"][0]
assert _d9["count"] == 9 and _d9["press_opening"] == "大度9开"
assert abs(_d9["util"] - 9 * 364 * 270 / (1194 * 889) * 100) < 1e-9
assert calc_opening(0, 100).get("error")
r24b = calc_opening(210, 285, "normal")
assert r24b["best"]["direction"] == "正向"
r24c = calc_opening(210, 285, "rotated")
assert all(d["direction"] == "旋转90°" for d in r24c["layouts"])
print("用例24 开度推荐按利用率最大(260x185 -> %s %d个/张 %.1f%%，大度18个仅%.1f%%) OK"
      % (r24["best"]["name"], r24["best"]["count"], r24["best"]["util"],
         [d for d in r24["layouts"] if d["name"] == "大度"][0]["util"]))

# ---- 用例25 联单报价（机型/工费与书刊一致：版套数x每套阶梯费，印次=上机张数x联数） ----
import engine_lian
linp25 = {"product": "无碳纸联单", "length": 210, "width": 140, "plies": 3,
          "copies_per_book": 100, "books": 100, "product_opening": 0,
          "paper_spec": "大度", "mach": None, "machine": "自动(最低价)",
          "opening": "自动", "layouts_per_sheet": 0,
          "front_colors": 1, "back_colors": 0,
          "top_paper_price": 600, "mid_paper_price": 550,
          "processes": {"胶头": {"on": True, "price": 2.0}},
          "plate_fee": 50, "profit_rate": 0.2}
r25 = engine_lian.quote(linp25, prices)
assert not r25.get("error"), r25.get("error")
assert r25["total_copies"] == 10000
assert abs(r25["sheets"] - 10000 / r25["layouts"]) < 1e-6
assert abs(r25["reams_per_ply"] - (r25["sheets"] + r25["waste"]) / r25["machine_opening"] / 500) < 1e-9
# 自动选型(印工+纸费最低)：六开单色机+八开 4个/张 -> 正数2500x3联=7500印次(v1.9.28不含放数)
assert r25["mach_name"] == "六开单色机" and r25["opening"] == "八开(自动)", (
    r25["mach_name"], r25["opening"])
assert r25["layouts"] == 4 and r25["sets"] == 1 and r25["passes"] == 7500
assert r25["waste"] == 80 + 3 * 2          # 机型加放: 印次2500>1000 -> 80+3x2(共加,不乘联数)
assert abs(r25["set_fee"] - 11.5 * 7500 / 1000) < 1e-6      # flat: 千印x11.5
assert abs(r25["press_cost"] - 11.5 * 7500 / 1000) < 1e-6
assert abs(r25["reams_per_ply"] - 2586 / 8 / 500) < 1e-9
assert abs(r25["paper_cost"] - 2586 / 8 / 500 * 1750) < 1e-6
# 胶头 = 合计印张/1000 x 2
assert abs(r25["proc_cost"] - r25["total_press_sheets"] / 1000 * 2) < 1e-6
assert abs(r25["total_cost"] - (r25["paper_cost"] + r25["press_cost"]
                               + r25["proc_cost"] + 50)) < 0.01
assert abs(r25["quote_price"] - r25["total_cost"] / 0.8) < 0.01
# 手动对开四色机+上机开度对开：大度对开889x597旋向上机，16个/张 -> 正数625x3联=1875印次
r25m = engine_lian.quote(dict(linp25, mach=0, opening="对开"), prices)
assert not r25m.get("error"), r25m.get("error")
assert r25m["mach_name"] == "对开四色机" and r25m["layouts"] == 16
assert r25m["sets"] == 1 and r25m["passes"] == 1875 and r25m["waste"] == 80
assert abs(r25m["set_fee"] - 320) < 1e-6 and abs(r25m["press_cost"] - 320) < 1e-6
assert abs(r25m["reams_per_ply"] - 705 / 2 / 500) < 1e-9
# 手动机型+开度自动 -> 联拼最多的可行开度(大度对开889x597旋转16个/张)
r25a = engine_lian.quote(dict(linp25, mach=0, opening="自动"), prices)
assert not r25a.get("error") and r25a["layouts"] == 16, r25a.get("error")
assert r25a["opening"] == "对开(自动)", r25a["opening"]
# 整张(全开)超过全部书刊机型最大过纸 -> 报错
assert engine_lian.quote(dict(linp25, opening="整张(全开)"), prices).get("error")
# v1.9.33 成品开度按尺寸跨规格匹配：182x90 -> 正度48开；上机仍随纸张规格
r25p = engine_lian.quote(dict(linp25, length=182, width=90, plies=1,
                              copies_per_book=100, books=100, opening="八开",
                              processes={}, plate_fee=0), prices)
assert not r25p.get("error"), r25p.get("error")
assert r25p["product_spec"] == "正度" and r25p["product_opening"] == 48, (
    r25p["product_spec"], r25p["product_opening"])
assert "成品约正度48开(182x90mm)" in r25p["paper_desc"]
assert "上机大度八开联拼6" in r25p["paper_desc"], r25p["paper_desc"]
# 兼容：旧字符串机型名匹配不到书刊机型 -> 自动
r25l = engine_lian.quote(dict(linp25, mach=None, machine="八开胶印机 (8K)"), prices)
assert not r25l.get("error") and r25l["mach_name"] == "六开单色机"
print("用例25 联单(%d个/张 %s/八开 上机%.0f张 每联%.3f令 纸费%.0f 印工%.2f 报价%.0f；"
      "手动机型开度、整张报错、旧机型名兼容) OK"
      % (r25["layouts"], r25["mach_name"], r25["sheets"], r25["reams_per_ply"],
         r25["paper_cost"], r25["press_cost"], r25["quote_price"]))

# ---- 用例26 封面可选(无封面不计价) + 机型"不印刷(只算纸)" ----
b26 = base_inp(); b26.update({"p_film": True, "c_oil": False})
r26a = calc(b26, prices)
assert not r26a.get("error") and r26a["has_cover"] is True
# 无封面：封面纸费/印刷/版费/过油/工艺 全部不出现
r26b = calc(dict(b26, cover=False), prices)
assert not r26b.get("error"), r26b.get("error")
n26b = [n for n, _, _ in r26b["rows"]]
assert r26b["has_cover"] is False
assert not [n for n in n26b if n.startswith(("封面", "覆膜", "丝印UV", "烫金",
                                            "击凸", "模切"))], n26b
assert r26b["flat_w"] == 0 and r26b["cover_kai"] == 0 and r26b["sets_cv"] == 0
cov26 = sum(a for n, _, a in r26a["rows"]
            if n.startswith(("封面", "覆膜", "丝印UV", "烫金", "击凸", "模切")))
assert abs((r26a["cost"] - r26b["cost"]) - cov26) < 0.01
# 封面机型=不印刷：只留封面纸费>0，无印刷/版费/过油/工艺
r26c = calc(dict(b26, c_mach=-1), prices)
assert not r26c.get("error"), r26c.get("error")
n26c = [n for n, _, a in r26c["rows"]]
assert not [n for n in n26c if n.startswith(("封面印刷费", "封面版费",
                                            "封面过油", "覆膜"))], n26c
assert [a for n, _, a in r26c["rows"] if n.startswith("封面纸费")][0] > 0
# 内页机型=不印刷：内页只算纸费，无印工/版费/过油
g26 = dict(b26["inner_groups"][0]); g26["mach"] = -1; g26["oil"] = True
r26d = calc(dict(b26, inner_groups=[g26]), prices)
assert not r26d.get("error"), r26d.get("error")
n26d = [n for n, _, _ in r26d["rows"] if n.startswith("内页")]
assert n26d and all(("纸费" in n) for n in n26d), n26d
assert [a for n, _, a in r26d["rows"] if n.startswith("内页[正文] 纸费")][0] > 0
print("用例26 封面可选(无封面少%.2f元) + 机型不印刷(封面只纸费%.2f/内页只纸费%.2f) OK"
      % (cov26, [a for n, _, a in r26c["rows"] if n.startswith("封面纸费")][0],
         [a for n, _, a in r26d["rows"] if n.startswith("内页[正文] 纸费")][0]))

# ---- 用例27 封面滚翻版(正背不同图+联拼偶数 -> 1套版正背同版, 印次=张数x2) ----
inp27 = base_inp()
inp27["qty"] = 100
inp27["c_mach"] = 3; inp27["c_fc"] = 4; inp27["c_bc"] = 4
inp27["c_kai"] = "四开"; inp27["c_layouts"] = "2"
r27 = calc(inp27, prices)
assert not r27.get("error"), r27.get("error")
assert r27["roll_flip"] is True and r27["sets_cv"] == 1 and r27["u_cv"] == 2
sets27 = [p for n, p, _ in r27["rows"] if n.startswith("封面印刷费")][0]
assert "滚翻版" in sets27 and "版套数1" in sets27 and "x2双面" in sets27, sets27
fee27 = [a for n, _, a in r27["rows"] if n.startswith("封面印刷费")][0]
assert abs(fee27 - prices["机型_四开四色机_开机费"]) < 1e-6  # 印次100<=1000 开机费
# 版费: 滚翻每套版色块 = max(正,背)色数
assert r27["sets_cv"] == 1
# 对照: 联拼1(奇数) -> 普通2套版, 印工翻倍
r27b = calc(dict(inp27, c_layouts="1"), prices)
assert r27b["roll_flip"] is False and r27b["sets_cv"] == 2
fee27b = [a for n, _, a in r27b["rows"] if n.startswith("封面印刷费")][0]
assert abs(fee27b - 2 * fee27) < 1e-6
# 对照: 背0色(单面) -> 不滚翻
r27c = calc(dict(inp27, c_bc=0), prices)
assert r27c["roll_flip"] is False
print("用例27 封面滚翻版(联拼2四开四色机 1套版印工%.0f/联拼1普通2套版%.0f/单面不滚翻) OK"
      % (fee27, fee27b))

# ---- 用例28 信封报价(型号展开/折页同引擎印工/后工序/刀模费手动) ----
from engine import calc_envelope, ENVELOPE_TYPES
assert "5号(DL) 成品220x110" in ENVELOPE_TYPES
einp = {"qty": "10000", "w": "235", "h": "260", "env_type": "5号(DL) 成品220x110",
        "spec": "自动", "kai": "自动", "type": "双胶纸", "g": "120", "price": "7000",
        "fc": "1", "mach": None, "opening": "自动", "layouts": "",
        "p_foil": True, "foil_l": "60", "foil_w": "40", "foil_n": "1", "foil_plate": "80",
        "p_die": True, "die_kai": "八开", "p_die_plate": True, "die_plate": "100",
        "p_uv": False, "uv_kai": "八开",
        "p_glue2": True, "glue2_p": "0.05", "p_eye": False, "eye_p": "0.1",
        "p_window": False, "window_p": "0.15", "p_tape": True, "tape_p": "0.03",
        "parts": "50", "rate": "10"}
r28 = calc_envelope(einp, prices)
assert not r28.get("error"), r28.get("error")
names28 = [n for n, _, _ in r28["rows"]]
assert "烫金" in names28 and "烫金版费" in names28
assert "模切(八开)" in names28 and "刀模费" in names28
assert "带自粘(涂口水胶)" in names28 and "粘双面胶" in names28 and "配件" in names28
# 纸张+印工+版费 与 calc_fold 同口径（235x260, folds=1）
finp28 = dict(einp, p_foil=False, p_die=False, p_glue2=False, p_tape=False, parts=0)
f28 = calc_fold(dict(finp28, qty=float(einp["qty"]), w=235, h=260,
                     kai=0, spec="", rate="10"), prices)
base28 = sum(a for n, _, a in f28["rows"])
proc28 = r28["cost"] - base28
assert abs(proc28 - (r28["proc_cost"])) < 0.01
# 不勾刀模费(自带/已有) -> 无刀模费行；勾选但金额0/负数 -> 报错或免收
r28b = calc_envelope(dict(einp, p_die_plate=False), prices)
assert not [n for n, _, _ in r28b["rows"] if "刀模费" in n]
assert not [n for n, _, _ in calc_envelope(dict(einp, die_plate="0"), prices)["rows"] if "刀模费" in n]
assert calc_envelope(dict(einp, die_plate="-5"), prices).get("error")
assert calc_envelope(dict(einp, die_plate="abc"), prices).get("error")
# 非标手填展开
r28c = calc_envelope(dict(einp, env_type="自定义(非标)", w="300", h="200"), prices)
assert not r28c.get("error") and r28c["flat_w"] == 300
# 勾烫金缺尺寸 -> 报错
assert calc_envelope(dict(einp, foil_l="", foil_w=""), prices).get("error")
print("用例28 信封(5号DL展开235x260 后工序%.2f 刀模费独立勾选/负数与非数字报错/非标300x200/烫金缺尺寸报错) OK"
      % r28["proc_cost"])

# ---- 用例29 信封 v1.9.10(开度区分大度正度/手动联拼生效/展开覆盖/信封粘折) ----
# 机型幅面按工价表出厂值(六开单色机印刷面积450x345)：250x285展开联拼2(510x285)排不下，
# 改用六开四色机(505x345)验证手动联拼
assert split_opening("正度六开") == ("正度", "六开") and split_opening("六开") == (None, "六开")
einp29 = dict(einp, qty="1000", w="250", h="285",
              env_type="6号(ZL) 成品230x120", mach=4, opening="正度六开",
              layouts="2", die_kai="八开", die_plate="100",
              p_zf=True, zf_start="100", zf_p="0.03",
              p_glue2=False, p_tape=False, p_window=False, p_eye=False, parts=0)
r29 = calc_envelope(einp29, prices)
assert not r29.get("error"), r29.get("error")
assert r29["spec"] == "正度" and r29["u"] == 2 and r29["sheets"] == 500
# 纸费含放数：上机500张 + 套版x每套放数（阶梯机型也要放数，v1.9.13）
padded29 = 500 + r29["addon"] * r29["sets"]
assert r29["addon"] > 0
assert abs(r29["rows"][0][2]
           - padded29 / 6.0 * 7000 / ton_sheets(120, "正度")) < 0.01
assert "手工联拼2 超过标准开数面积口径" in r29["rows"][0][1]
assert abs([a for n, _, a in r29["rows"] if n == "信封粘折"][0] - 100) < 1e-6
# 纸张规格与开度前缀矛盾 -> 报错
assert calc_envelope(dict(einp29, spec="正度", opening="大度六开"), prices).get("error")
# 手动联拼超印刷面积上限 -> 报错
assert calc_envelope(dict(einp29, layouts="5"), prices).get("error")
# 大度前缀 + 规格自动 -> spec=大度
r29b = calc_envelope(dict(einp29, opening="大度六开", spec="自动"), prices)
assert not r29b.get("error") and r29b["spec"] == "大度"
# 展开尺寸工价覆盖
p29 = dict(prices); p29["信封_展开_6号(ZL) 成品230x120"] = "240x270"
assert envelope_types(p29)["6号(ZL) 成品230x120"] == (230, 120, 240.0, 270.0)
print("用例29 信封开度前缀/手动联拼生效+提示/矛盾报错/超上限报错/展开覆盖/粘折max取大 OK")

# ---- 用例30 纸张放数(v1.9.13)：阶梯机型也有放数；全局放数覆盖所有机型 ----
finp30 = dict(w=250, h=285, folds=1, qty=1000, type="双胶纸", g=80, price=7000,
              fc=1, bc=0, spec="正度", kai=9, opening="六开", layouts="1",
              mach=5, flip=False)          # 六开单色机 = 阶梯计价(flat)
r30 = calc_fold(finp30, prices)
assert r30["addon"] == 80, r30["addon"]           # 千印内放数80张，不再为0
paper30 = [a for n, _, a in r30["rows"] if "纸张" in n][0]
assert abs(paper30 - (1000 + 80) / 6.0 * 7000 / ton_sheets(80, "正度")) < 0.01
assert "放数80张" in [t for n, t, _ in r30["rows"] if "纸张" in n][0]
# 全局放数：60张 + 每超千印5张
p30 = dict(prices); p30["纸张放数_张"] = 60.0; p30["纸张放数_每千张"] = 5.0
assert calc_fold(finp30, p30)["addon"] == 60
assert calc_fold(dict(finp30, qty=2500), p30)["addon"] == 70       # 60+5x2千
# 信封同口径
r30e = calc_envelope(dict(einp29, qty="1000"), p30)
assert r30e["addon"] == 60, r30e["addon"]
# 留空=按机型(不影响书刊其他机型)
assert machine_params(prices, 5)["loss_base"] == 80
assert machine_params(prices, 1)["loss_base"] == 40
print("用例30 纸张放数(阶梯机型有放数80/全局60+5每千=70/信封同口径/留空按机型) OK")

# ---- 用例31 上机开度统一口径 + 手填(v1.9.15) ----
from engine import OPENING_LIST, ENV_OPENINGS, opening_pieces
assert OPENING_LIST == ["自动", "对开", "三开", "四开", "六开", "八开",
                        "十二开", "十六开"], OPENING_LIST
assert opening_pieces("对开") == 2 and opening_pieces("三开") == 3
assert opening_pieces("十二开") == 12 and opening_pieces("十六开") == 16
assert opening_pieces("10开") == 10 and opening_pieces("10") == 10
assert opening_pieces("大度十六开") == 16 and opening_pieces("瞎写") == 0
# 信封开度与其它页签完全一致(v1.9.16)，不再区分大度/正度
assert ENV_OPENINGS == OPENING_LIST, ENV_OPENINGS
# 旧参数兼容："正度六开"等带前缀写法仍可解析且规格随前缀
assert opening_pieces("正度六开") == 6
from engine import split_opening
assert split_opening("正度六开") == ("正度", "六开")
# 手填 10 开可正常算（正度 787x1092 十开，六开单色机）
r31 = calc_fold(dict(finp30, opening="10开"), prices)
assert not r31.get("error"), r31.get("error")
assert r31["opening_out"] in ("10开", "十开") or r31["u"] >= 1
# 联单手填十二开可用
r31b = engine_lian.quote(dict(linp25, opening="十二开"), prices)
assert not r31b.get("error"), r31b.get("error")
# 非法手填 -> 联单明确报错
assert engine_lian.quote(dict(linp25, opening="乱填"), prices).get("error")
print("用例31 开度统一(对开/三开/四开/六开/八开/十二开/十六开)+手填10开/大度十六开/十二开联单 OK")

# ---- 用例32 书刊内页/封面 纸张规格覆盖(v1.9.17) ----
def _paper(r, tag):
    return [t for t in r["rows"] if "纸费" in t[0] and tag in t[0]][0][2]
def _b32(**kw):
    b = base_inp()
    if "spec" in kw: b["spec"] = kw.pop("spec")
    if "c_spec" in kw: b["c_spec"] = kw.pop("c_spec")
    if "g1_spec" in kw: b["inner_groups"][0]["spec"] = kw.pop("g1_spec")
    return b
r32a = calc(_b32(), prices)
r32b = calc(_b32(g1_spec="正度"), prices)
assert _paper(r32a, "内页") != _paper(r32b, "内页"), "内页规格覆盖应改变纸费"
r32c = calc(_b32(c_spec="正度"), prices)
assert _paper(r32a, "封面") != _paper(r32c, "封面"), "封面规格覆盖应改变纸费"
r32d = calc(_b32(spec="正度", g1_spec="大度"), prices)
assert not r32d.get("error"), r32d.get("error")
print("用例32 书刊内页/封面纸张规格覆盖(默认跟随全书/内页正度/封面正度/反向覆盖) OK")

# ---- 用例33 联单纸张明细说明+全局放数覆盖(v1.9.20) ----
linp33 = dict(linp25)
r33a = engine_lian.quote(linp33, prices)
assert "放数" in r33a["paper_desc"] and linp33["paper_spec"] in r33a["paper_desc"]
assert "上机%s%s联拼%d" % (r33a["product_spec"] if False else linp33["paper_spec"],
                              r33a["opening"].replace("(自动)", ""), r33a["layouts"]) in r33a["paper_desc"]
r33b = engine_lian.quote(linp33, dict(prices, 纸张放数_张=60))
assert r33b["waste"] == 60 and r33b["paper_cost"] != r33a["paper_cost"]
r33c = engine_lian.quote(linp33, dict(prices, **{"联单_放数_张": 30}))
assert r33c["waste"] == 30
# v1.9.26：联单放数默认按机型加放规则（每套版：千印内加基数、超出每千印加每千张；合计=套版数x每套加放）
from engine import MACHINES as _M33_ALL
_m33 = [m for m in _M33_ALL if m["name"] == r33a["mach_name"]]
if _m33:
    import math as _math
    _lb = _m33[0].get("loss_base", 0); _lp = _m33[0].get("loss_perk", 0)
    _s33 = int(round(r33a["sheets"]))
    _exp33 = r33a["sets"] * (_lb if _s33 <= 1000 else _lb + _lp * int(_math.ceil((_s33 - 1000) / 1000.0)))
    assert r33a["waste"] == _exp33, (r33a["waste"], _exp33)
    assert "[放数按%s" % r33a["mach_name"] in r33a["paper_desc"], r33a["paper_desc"]
assert "放数按" not in r33b["paper_desc"] and "放数按" not in r33c["paper_desc"]
print("用例33 联单纸张明细(规格/每开尺寸/上机联拼/放数/全开/令) + 默认机型加放(套版数x每套) + 全局放数60覆盖 + 联单_放数_张=30 OK")

# ---- 用例34 客户确认单一行式摘要(v1.9.21) ----
import confirm_sheet as CS
csinp = base_inp()
csinp.update({"w": 210, "h": 285, "qty": 100, "orient": "竖式", "glue": "胶左",
              "cp": 4, "c_mat": "250g铜版纸", "cg": 250, "c_fc": 4, "c_bc": 4,
              "c_mach": None, "c_kai": "自动", "c_layouts": "",
              "p_film": True, "film_type": "哑膜",
              "inner_groups": [{"on": True, "name": "内页", "p": 40, "type": "铜版纸",
                                "g": 157, "price": 7000, "fc": 4, "bc": 4,
                                "opening": "自动", "layouts": "", "sets": "",
                                "mach": 0, "oil": False}],
              "spec": "大度", "kai": 0, "p_foil": False, "p_emb": False,
              "p_die": False, "p_uv": False, "c_oil": False})
csr = calc(csinp, prices)
assert not csr.get("error"), csr.get("error")
css = {"name": "胶装画册", "w": 210, "h": 285, "qty": 100, "bind": "无线胶装",
       "orient": "竖式", "glue": "胶左", "c_mat": "250g铜版纸", "cg": 250}
line34 = CS.build_book(css, csinp, csr, prices)
head34 = ("胶装画册-装订边285X宽210-款式[竖版左翻]-装订[无线胶装]-"
          "文件设计顺序[翻书顺序]-书脊[自行调整][厚度4MM]-#封皮-铜版纸250克-"
          "双面-彩色-单面哑膜-4P-#内页-铜版纸157克-双面-彩色-传统胶印-40P-共44P-100本-1款-总价")
assert line34.startswith(head34), line34
assert line34.endswith("元") and ("%.2f" % csr["quote"]) in line34, line34
# 无封面：不出现 #封皮，共X P只算内页
cs_nc = dict(csinp, cover=False)
line34b = CS.build_book(css, cs_nc, calc(cs_nc, prices), prices)
assert "#封皮" not in line34b and "共40P" in line34b, line34b
# 双内页：出现 #内页2
cs_2g = dict(csinp)
cs_2g["inner_groups"] = [dict(csinp["inner_groups"][0]),
                         dict(csinp["inner_groups"][0], name="彩页", p=8)]
line34c = CS.build_book(css, cs_2g, calc(cs_2g, prices), prices)
assert "#内页2-铜版纸157克" in line34c and "共52P" in line34c, line34c
# 内页印色取自实际排的机型（界面无正/背色数输入）：单色机 -> 单色
cs_1c = dict(csinp)
cs_1c["inner_groups"] = [dict(csinp["inner_groups"][0], mach=5)]
csr_1c = calc(cs_1c, prices)
assert not csr_1c.get("error"), csr_1c.get("error")
line34d = CS.build_book(css, cs_1c, csr_1c, prices)
assert "#内页-铜版纸157克-双面-单色-传统胶印-40P" in line34d, line34d
# 内页机型选「不印刷(只算纸)」：只写不印刷，不出现双面/彩色/胶印
cs_np = dict(csinp)
cs_np["inner_groups"] = [dict(csinp["inner_groups"][0], mach=-1)]
csr_np = calc(cs_np, prices)
assert not csr_np.get("error"), csr_np.get("error")
line34e = CS.build_book(css, cs_np, csr_np, prices)
assert "#内页-铜版纸157克-不印刷-40P" in line34e, line34e
assert "不印刷-传统胶印" not in line34e, line34e
# 封皮机型选「不印刷(只算纸)」：封皮也写不印刷（即使填了色数）
cs_cnp = dict(csinp, c_mach=-1)
csr_cnp = calc(cs_cnp, prices)
assert not csr_cnp.get("error"), csr_cnp.get("error")
line34f = CS.build_book(css, cs_cnp, csr_cnp, prices)
assert "#封皮-铜版纸250克-不印刷-" in line34f, line34f
# 折页 / 联单 / 信封 / 不干胶
cs_f = dict(finp)
csfl = CS.build_fold({"f_name": "宣传单(三折)", "f_w": 210, "f_h": 285, "f_qty": 1000,
                      "f_dir": "横向折", "f_type": "铜版纸", "f_g": 157,
                      "f_film_sides": "单面"}, cs_f, calc_fold(cs_f, prices))
assert "宣传单(三折)-成品285X210-折法[横向折x3]" in csfl and "总价" in csfl, csfl
cs_l = CS.build_lian({"l_name": "送货单", "l_prod": "无碳纸联单", "l_len": 210,
                      "l_wid": 140, "l_books": 2000, "l_spec": "正度"},
                     linp25, engine_lian.quote(linp25, prices))
assert "送货单-无碳纸联单-成品210X140-3联" in cs_l and "总价" in cs_l, cs_l
assert "无碳复写纸" in cs_l and "上机" not in cs_l, cs_l   # v1.9.23 纸张按产品类型，去上机联拼
cs_l2 = CS.build_lian({"l_name": "表单", "l_prod": "双胶纸单联单", "l_len": 210,
                       "l_wid": 140, "l_books": 2000, "l_spec": "正度"},
                      linp25, engine_lian.quote(linp25, prices))
assert "#纸张-双胶纸" in cs_l2 and "无碳" not in cs_l2, cs_l2
cs_einp = dict(einp, env_type="6号(ZL) 成品230x120", qty="1000", w="250", h="285")
cs_e = CS.build_envelope({"e_name": "信封", "e_env": "6号(ZL) 成品230x120",
                          "e_cw": 120, "e_ch": 230, "e_ptype": "双胶纸",
                          "e_g": 80, "e_qty": 1000}, cs_einp,
                         calc_envelope(cs_einp, prices))
assert "型号[6号(ZL)]-成品230X120" in cs_e and "展开" in cs_e and "总价" in cs_e, cs_e
cs_n = CS.build_label({"n_name": "不干胶标签", "n_w": 410, "n_h": 280}, linp,
                      calc_label(linp, prices))
assert "不干胶标签-印张410X280-联拼16个/张" in cs_n and "总价" in cs_n, cs_n
print("用例34 客户确认单(书刊示例逐字匹配/无封面/双内页/内页印色随机型/不印刷/折页/联单/信封/不干胶) OK")

# ---- 用例35 联单后道「扎点线」：按开度取 max(开机费, 印张x单价)，与书刊模切同口径 ----
linp35 = dict(linp25, processes={"胶头": {"on": True, "price": 2.0},
                                 "扎点线": {"on": True, "price": 0}},
              perf_opening="自动")
r35 = engine_lian.quote(linp35, prices)
assert not r35.get("error"), r35.get("error")
assert r35["perf_kai"] == "八开", r35["perf_kai"]        # 上机八开 -> 八开档
zd35 = [f for n, f in r35["proc_detail"] if n.startswith("扎点线")]
assert len(zd35) == 1, r35["proc_detail"]
assert abs(zd35[0] - max(60.0, r35["total_press_sheets"] * 0.03)) < 1e-6, zd35
# 手选对开档：100 + 0.08元/印张
r35b = engine_lian.quote(dict(linp35, perf_opening="对开"), prices)
assert r35b["perf_kai"] == "对开", r35b["perf_kai"]
zd35b = [f for n, f in r35b["proc_detail"] if n.startswith("扎点线")][0]
assert abs(zd35b - max(100.0, r35b["total_press_sheets"] * 0.08)) < 1e-6, zd35b
# 工价表覆盖 联单_扎点线_八开 生效
p35 = dict(prices)
p35["联单_扎点线_八开"] = [500.0, 0.5]
r35c = engine_lian.quote(dict(linp25, processes={"扎点线": {"on": True, "price": 0}},
                              perf_opening="自动"), p35)
zd35c = [f for n, f in r35c["proc_detail"] if n.startswith("扎点线")][0]
assert abs(zd35c - max(500.0, r35c["total_press_sheets"] * 0.5)) < 1e-6, zd35c
# 不勾选 -> 不产生费用
r35d = engine_lian.quote(dict(linp25, processes={"扎点线": {"on": False, "price": 0}}), prices)
assert not [n for n, _ in r35d["proc_detail"] if n.startswith("扎点线")], r35d["proc_detail"]
# 上机四开 -> 四开档；确认单工艺只列工序名(去掉"印张=..x..联"计算过程)
r35e = engine_lian.quote(dict(linp25, mach=0, opening="四开",
                              processes={"扎点线": {"on": True, "price": 0}},
                              perf_opening="自动"), prices)
assert not r35e.get("error"), r35e.get("error")
assert r35e["perf_kai"] == "四开", (r35e["perf_kai"], r35e["opening"])
cs_l35 = CS.build_lian({"l_name": "送货单", "l_prod": "无碳纸联单", "l_len": 210,
                        "l_wid": 140, "l_books": 100, "l_spec": "大度"}, linp35, r35)
assert "工艺[胶头/扎点线]" in cs_l35, cs_l35
# 点线版费：勾选且填金额才计；不勾/填0=免；负数报错；确认单写成「点线版费X元」
r35f = engine_lian.quote(dict(linp35, perf_plate_on=True, perf_plate="300"), prices)
assert not r35f.get("error"), r35f.get("error")
pf35 = [f for n, f in r35f["proc_detail"] if n == "点线版费"]
assert len(pf35) == 1 and abs(pf35[0] - 300.0) < 1e-6, r35f["proc_detail"]
assert abs(r35f["total_cost"] - (r35["total_cost"] + 300.0)) < 1e-6, \
    (r35f["total_cost"], r35["total_cost"])
assert abs(r35f["perf_plate"] - 300.0) < 1e-6, r35f["perf_plate"]
cs_l35f = CS.build(2, {"l_name": "送货单", "l_prod": "无碳纸联单", "l_len": 210,
                       "l_wid": 140, "l_books": 100, "l_spec": "大度"}, linp35, r35f)
assert "点线版费300元" in cs_l35f and "工艺[胶头/扎点线/点线版费300元]" in cs_l35f, cs_l35f
# 不勾选 或 勾选但填0 -> 不计
r35g = engine_lian.quote(dict(linp35, perf_plate_on=False, perf_plate="300"), prices)
assert not [n for n, _ in r35g["proc_detail"] if n == "点线版费"], r35g["proc_detail"]
r35h = engine_lian.quote(dict(linp35, perf_plate_on=True, perf_plate="0"), prices)
assert not [n for n, _ in r35h["proc_detail"] if n == "点线版费"], r35h["proc_detail"]
# 非数字 / 负数 -> 报错
assert "点线版费" in engine_lian.quote(
    dict(linp35, perf_plate_on=True, perf_plate="abc"), prices).get("error", "")
assert "点线版费" in engine_lian.quote(
    dict(linp35, perf_plate_on=True, perf_plate="-5"), prices).get("error", "")
print("用例35 联单扎点线(八开档60+0.03/对开档100+0.08/四开档/工价表覆盖/不勾不计"
      "+点线版费手动输入/不勾或0不计/非数字负数报错/确认单工艺去计算过程) OK")

# ---- 用例36 开切方向选择须优先能过机(v1.9.27)：65x55 大度八开 联拼30 ----
# 旧行为：先命中 889x149.2 细长条(拼30)但六开单色机最大过纸390x540过不了 -> 误报"没有可用机型"
linp36 = {"product": "无碳纸联单", "length": 65, "width": 55, "plies": 1,
          "copies_per_book": 100, "books": 10, "product_opening": 0,
          "paper_spec": "大度", "mach": 5, "machine": "", "opening": "八开",
          "layouts_per_sheet": 30, "front_colors": 1, "back_colors": 0,
          "top_paper_price": 241, "mid_paper_price": 285,
          "processes": {}, "plate_fee": 0, "profit_rate": 0.2}
r36 = engine_lian.quote(linp36, prices)
assert not r36.get("error"), r36.get("error")
# 边距0后选中 325x330(仍排30个且能过机)；边距5时是444.5x298.5。断言本质：联拼30+能过机
assert r36["layouts"] == 30 and r36["machine"] == "六开单色机" \
    and r36["sheet_w"] * r36["sheet_h"] >= 65 * 55 * 30 - 1, \
    (r36["layouts"], r36["sheet_w"], r36["sheet_h"])
r36b = engine_lian.quote(dict(linp36, layouts_per_sheet=0), prices)          # 联拼自动
# 边距0排得更满=32(边距5时为30)
assert not r36b.get("error") and r36b["layouts"] >= 30, r36b.get("error")
r36c = engine_lian.quote(dict(linp36, opening="自动", layouts_per_sheet=0), prices)  # 全自动
assert not r36c.get("error") and "八开" in r36c["opening"], r36c.get("error")
# 反向验证：确实过不了机时要报错（整张 全开 > 六开单色机最大过纸）
assert engine_lian.quote(dict(linp36, opening="整张(全开)"), prices).get("error")
print("用例36 开切方向优先过机(65x55八开联拼30: 边距0选325x330仍能过机/联拼自动/开度自动) OK")

print("ALL TESTS PASSED")
# ---- 用例37 上机用纸规格跟随成品(v1.9.34)：成品正度48开不应上机大度 ----
linp37 = {"product": "无碳纸联单", "length": 192, "width": 90, "plies": 1,
          "copies_per_book": 90, "books": 100, "product_opening": 0,
          "paper_spec": "自动(跟随成品)", "mach": None, "machine": "", "opening": "十六开",
          "layouts_per_sheet": 0, "front_colors": 1, "back_colors": 0,
          "top_paper_price": 100, "mid_paper_price": 100,
          "processes": {}, "plate_fee": 0, "perf_opening": "自动",
          "perf_plate_on": False, "perf_plate": 0, "profit_rate": 0}
r37 = engine_lian.quote(linp37, prices)
assert not r37.get("error"), r37.get("error")
assert r37["product_spec"] == "正度" and r37["product_opening"] == 48, (
    r37["product_spec"], r37["product_opening"])
assert r37["paper_spec_used"] == "正度", r37["paper_spec_used"]   # 上机跟随成品正度
assert "上机正度十六开联拼" in r37["paper_desc"], r37["paper_desc"]
# 手动强制大度 -> 上机规格=大度(尊重用户), 明细写明上机大度
r37m = engine_lian.quote(dict(linp37, paper_spec="大度"), prices)
assert not r37m.get("error") and r37m["paper_spec_used"] == "大度"
assert "上机大度十六开联拼" in r37m["paper_desc"], r37m["paper_desc"]
# 空值/自动 同样跟随成品
for _sp in ("自动", ""):
    assert engine_lian.quote(dict(linp37, paper_spec=_sp), prices)["paper_spec_used"] == "正度"
print("用例37 上机用纸规格跟随成品(自动->正度48开上机正度/手动大度尊重/空值跟随) OK")

# ---- 用例38 手动联拼按内容排列可过机(v1.9.35)：182x90 正度八开联拼6 六开单色机 ----
linp38 = {"product": "无碳纸联单", "length": 182, "width": 90, "plies": 1,
          "copies_per_book": 100, "books": 100, "product_opening": 0,
          "paper_spec": "正度", "mach": 5, "machine": "六开单色机", "opening": "八开",
          "layouts_per_sheet": 6, "front_colors": 1, "back_colors": 0,
          "top_paper_price": 190, "mid_paper_price": 550, "processes": {},
          "plate_fee": 0, "perf_opening": "自动", "perf_plate_on": False,
          "perf_plate": 0, "profit_rate": 0}
r38 = engine_lian.quote(linp38, prices)
assert not r38.get("error"), r38.get("error")   # 旧版报"没有可用机型"，实为内容可裁364x270
assert r38["layouts"] == 6 and r38["machine"] == "六开单色机"
# 边距0时标准八开393.5x273已能排6个(2x3)，直接采用；边距5时才用内容裁切374x280
assert abs(r38["sheet_w"] - 393.5) < 1 and abs(r38["sheet_h"] - 273) < 1, (r38["sheet_w"], r38["sheet_h"])
# quote 不报错即已通过 content_fit(393.5x273 <= 470x365)
# 开度与内容尺寸严重不符时仍报错(全开纸只拼30个65x55 -> 等效9开, 不该按全开计)
assert engine_lian.quote(dict(linp36, opening="整张(全开)"), prices).get("error")
print("用例38 手动联拼按内容排列可过机(182x90正度八开联拼6: 边距0用393.5x273过六开机/严重不符仍报错) OK")

print("ALL TESTS PASSED")
