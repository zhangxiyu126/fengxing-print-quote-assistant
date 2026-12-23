# -*- coding: utf-8 -*-
"""风行印务印刷报价小秘书 —— 扩展页签（联单报价 / 不干胶 / 开度计算器）

三个页签的界面与交互集中在此，App 通过继承复用：
  _tab_lian() / _tab_label() / _tab_opening()   建界面
  _collect_lian() / update_lian() ...           取数 + 计算 + 刷新
"""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import os

from engine import (calc_label, calc_opening, calc_envelope, ENVELOPE_TYPES,
                    MACHINES, OPENING_LIST, ENV_OPENINGS, envelope_types)
from engine_lian import (OPENINGS as LIAN_OPENINGS,
                         OPTION_KEYS as LIAN_OPTIONS,
                         PERF_OPENINGS,
                         quote as lian_quote)

C_BG = "#eef1f6"; C_CARD = "#ffffff"; C_TEXT = "#1f2937"; C_MUTE = "#8a94a6"
C_LINE = "#e3e8ef"; C_ACCENT = "#2563eb"; C_GREEN = "#15803d"; C_MONEY = "#b45309"

# 后道工序默认单价（工价表可在「工价参数设置 → 联单工价」修改）
OPT_DEFAULTS = {"胶头": 2.0, "包本": 0.5, "封面印字": 0.2, "垫卡纸": 0.2, "配联": 5.0}


class MoreTabs:
    """扩展页签：联单报价 / 不干胶 / 开度计算器"""

    def _mini_combo(self, parent, key, values, default, width=6):
        """行内紧凑下拉（无独立标签，用于一行放多个选项）"""
        var = tk.StringVar(value=str(default))
        self.v[key] = var
        c = ttk.Combobox(parent, textvariable=var, values=[str(x) for x in values],
                         width=width, state="readonly", font=("微软雅黑", 9))
        c.pack(side="left", padx=2)
        c.bind("<<ComboboxSelected>>", lambda _e: self._recalc())
        return c

    # ==================== ③ 联单报价 ====================
    def _tab_lian(self):
        tab = tk.Frame(self.nb, bg=C_BG)
        self.nb.add(tab, text="   联单   ")
        self.tab_lian = tab
        for i, wt in ((0, 8), (1, 9), (2, 10)):
            tab.columnconfigure(i, weight=wt, uniform="lian")
        tab.rowconfigure(0, weight=1)

        col1 = tk.Frame(tab, bg=C_BG)
        col1.grid(row=0, column=0, sticky="nsew", padx=(6, 2), pady=6)
        _, c1 = self._card(col1, "① 基本信息")
        self._row(c1, "客户名称", "l_cust", "示例客户", 10)
        self._row(c1, "品名", "l_name", "联单", 10)
        self._combo(c1, "产品类型", "l_prod",
                    ["无碳纸联单", "双胶纸单联单"], "无碳纸联单", 12)
        self._row(c1, "成品长(mm)", "l_len", 210)
        self._row(c1, "成品宽(mm)", "l_wid", 140)
        self._row(c1, "联数", "l_plies", 3)
        self._row(c1, "每本份数", "l_cpb", 100, 8)
        self._row(c1, "本数", "l_books", 100, 8)
        self._row(c1, "版费(元)", "l_plate", 0, 8, 12)
        self._row(c1, "利润率 %", "l_rate", self.prices.get("利润率", 20), 6, 12)

        col2 = tk.Frame(tab, bg=C_BG)
        col2.grid(row=0, column=1, sticky="nsew", padx=2, pady=6)
        _, c2 = self._card(col2, "② 纸张 / 印刷（机型与工费按书刊本册）")
        self._combo(c2, "纸张规格", "l_spec",
                    ["自动(跟随成品)", "大度", "正度"], "自动(跟随成品)", 8)
        self._combo(c2, "成品开数", "l_pnod",
                    ["自动", 1, 2, 3, 4, 6, 8, 12, 16, 24, 32], "自动", 8)
        self._combo(c2, "上机开度", "l_open", LIAN_OPENINGS, "自动", 10,
                    editable=True)
        self._row(c2, "联拼数(空=自动)", "l_lay", "", 6, 14)
        self._combo(c2, "机型", "l_mach",
                    ["自动(最低价)"] + [m["name"] for m in MACHINES],
                    "自动(最低价)", 16, 6)
        self._row(c2, "正面色数", "l_fc", 1, 5, 8)
        self._row(c2, "背面色数", "l_bc", 0, 5, 8)
        self._row(c2, "顶部纸价(元/令)", "l_p1", 600, 8, 14)
        self._row(c2, "中间纸价(元/令)", "l_p2", 550, 8, 14)
        self.l_lab = tk.Label(c2, text="", bg="#ecfdf5", fg=C_GREEN,
                              font=("微软雅黑", 8), justify="left")
        self.l_lab.pack(anchor="w", padx=8, pady=2, fill="x")
        self._wrap_fit(self.l_lab)

        _, c3 = self._card(col2, "③ 后道工序（勾选计价）")
        grid = tk.Frame(c3, bg=C_CARD)
        grid.pack(anchor="w", fill="x", padx=6, pady=2)
        for i, key in enumerate(LIAN_OPTIONS):
            f = tk.Frame(grid, bg=C_CARD)
            f.grid(row=i // 2, column=i % 2, sticky="w", padx=(0, 10), pady=1)
            self._chk(f, "l_on_" + key, key)
            if key == "扎点线":
                # 扎点线按开度取工价（同书刊模切），不需要手填单价
                tk.Label(f, text="开度", bg=C_CARD, fg=C_MUTE,
                         font=("微软雅黑", 8)).pack(side="left", padx=(4, 0))
                zk = tk.StringVar(value="自动")
                self.v["l_zk_kai"] = zk
                cb = ttk.Combobox(f, textvariable=zk, values=PERF_OPENINGS,
                                  width=6, state="readonly", font=("微软雅黑", 9))
                cb.pack(side="left", padx=2)
                cb.bind("<<ComboboxSelected>>", lambda _e: self._recalc())
                continue
            var = tk.StringVar(value=str(OPT_DEFAULTS.get(key, 0)))
            self.v["l_price_" + key] = var
            e = tk.Entry(f, textvariable=var, width=6, justify="center",
                         relief="solid", bd=1, font=("微软雅黑", 9))
            e.pack(side="left", padx=2)
            e.bind("<KeyRelease>", lambda _e: self._recalc())
            tk.Label(f, text=("元/千印张" if key in ("胶头", "配联") else "元/本"),
                     bg=C_CARD, fg=C_MUTE, font=("微软雅黑", 8)).pack(side="left")
        zf = tk.Frame(c3, bg=C_CARD)
        zf.pack(anchor="w", fill="x", padx=6, pady=(3, 0))
        self._chk(zf, "l_zk_plate_on", "点线版费")
        self.v["l_zk_plate"] = tk.StringVar(value=0)
        ze = tk.Entry(zf, textvariable=self.v["l_zk_plate"], width=7,
                      justify="center", relief="solid", bd=1,
                      font=("微软雅黑", 9))
        ze.pack(side="left", padx=2, ipady=2)
        ze.bind("<KeyRelease>", lambda _e: self._recalc())
        tk.Label(zf, text="元", bg=C_CARD, fg=C_MUTE,
                 font=("微软雅黑", 8)).pack(side="left")
        tk.Label(c3, text="点线版费手动输入，无需制版/已有版=不勾选或填0",
                 bg=C_CARD, fg=C_MUTE, font=("微软雅黑", 8)).pack(
                     anchor="w", padx=8, pady=(2, 0))
        tk.Label(c3, text="扎点线单价在 工价参数设置→联单工价 修改",
                 bg=C_CARD, fg=C_MUTE, font=("微软雅黑", 8)).pack(
                     anchor="w", padx=8, pady=(2, 0))

        col3 = tk.Frame(tab, bg=C_BG)
        col3.grid(row=0, column=2, sticky="nsew", padx=(2, 6), pady=6)
        _, c4 = self._card(col3, "报价明细（实时计算）", expand=True)
        self.l_detail = tk.Text(c4, font=("Consolas", 9), bg="white",
                                relief="flat", wrap="char", state="disabled")
        self.l_detail.pack(fill="both", expand=True, padx=6, pady=4)
        big = tk.Frame(col3, bg="#eff6ff", highlightthickness=1,
                       highlightbackground="#bfdbfe")
        big.pack(fill="x", pady=(0, 4))
        self.l_cost = tk.Label(big, text="成本合计 -", bg="#eff6ff", fg=C_TEXT,
                               font=("微软雅黑", 10, "bold"), anchor="w")
        self.l_cost.pack(fill="x", padx=12, pady=(8, 0))
        self.l_total = tk.Label(big, text="报价 -", bg="#eff6ff", fg=C_ACCENT,
                                font=("微软雅黑", 16, "bold"), anchor="w")
        self.l_total.pack(fill="x", padx=12)
        self.l_unit = tk.Label(big, text="单本价 -", bg="#eff6ff", fg=C_MONEY,
                               font=("微软雅黑", 12, "bold"), anchor="w")
        self.l_unit.pack(fill="x", padx=12, pady=(0, 8))

    def _collect_lian(self):
        s = self.v

        def num(k, d=0):
            t = s[k].get().strip()
            return t if t else d

        procs = {}
        for key in LIAN_OPTIONS:
            pv = s.get("l_price_" + key)
            procs[key] = {"on": bool(s["l_on_" + key].get()),
                          "price": (pv.get().strip() or 0) if pv is not None else 0}
        mv = str(s["l_mach"].get() or "").strip()
        names = [m["name"] for m in MACHINES]
        mach = names.index(mv) if mv in names else None
        return {
            "product": s["l_prod"].get(),
            "length": num("l_len"), "width": num("l_wid"),
            "plies": num("l_plies", 1),
            "copies_per_book": num("l_cpb", 1), "books": num("l_books", 1),
            "product_opening": 0 if s["l_pnod"].get() == "自动"
            else int(float(s["l_pnod"].get())),
            "paper_spec": s["l_spec"].get(), "mach": mach,
            "machine": mv,
            "opening": s["l_open"].get(), "layouts_per_sheet": num("l_lay", 0),
            "front_colors": num("l_fc", 1), "back_colors": num("l_bc", 0),
            "top_paper_price": num("l_p1", 0), "mid_paper_price": num("l_p2", 0),
            "processes": procs,
            "perf_opening": (s["l_zk_kai"].get() if s.get("l_zk_kai") else "自动"),
            "perf_plate_on": bool(s["l_zk_plate_on"].get()),
            "perf_plate": num("l_zk_plate", 0),
            "plate_fee": num("l_plate", 0),
            "profit_rate": float(num("l_rate", 0) or 0) / 100.0,
        }

    def update_lian(self):
        if not getattr(self, "ready", False):
            return
        try:
            r = lian_quote(self._collect_lian(), self.prices)
            self.l_last = r
            if r.get("error"):
                self.l_detail.config(state="normal")
                self.l_detail.delete("1.0", "end")
                self.l_detail.insert("end", "⚠ %s\n" % r["error"], ("e",))
                self.l_detail.tag_config("e", foreground="#dc2626",
                                         font=("微软雅黑", 9))
                self.l_detail.config(state="disabled")
                return
            self.l_lab.config(text=(
                "上机 %s ｜ 成品%s%d开 ｜ 开切 %gx%gmm ｜ 联拼%d个/张 ｜ 上机%.1f张 ｜ 每联%.3f令") % (
                r["opening"], r.get("product_spec") or s["l_spec"], r["product_opening"], r["sheet_w"], r["sheet_h"],
                r["layouts"], r["sheets"], r["reams_per_ply"]))
            lines = [
                ("纸张费用", r["paper_desc"], r["paper_cost"]),
                ("印刷费", "%s 版套数%d x 每套%g = %.2f元（每套版印次%d=上机%.0f张x%d联）" % (
                    r["mach_name"], r["sets"], r["set_fee"],
                    r["press_cost"], r["passes"],
                    r["sheets_with_waste"], int(self.v["l_plies"].get() or 1)),
                    r["press_cost"]),
            ]
            for name, fee in r["proc_detail"]:
                lines.append((name, "后道工序（计入装订）", fee))
            lines.append(("版费", "手动输入", r["plate"]))
            self.l_rows = lines
            self.l_detail.config(state="normal")
            self.l_detail.delete("1.0", "end")
            for name, proc, amt in lines:
                self.l_detail.insert("end", "%s\n" % name, ("n",))
                self.l_detail.insert("end", "  %s\n" % proc, ("p",))
                self.l_detail.insert("end", "  {:,.2f} 元\n".format(amt), ("a",))
            self.l_detail.tag_config("n", font=("微软雅黑", 9, "bold"),
                                     foreground=C_TEXT)
            self.l_detail.tag_config("p", font=("微软雅黑", 8), foreground=C_MUTE)
            self.l_detail.tag_config("a", font=("Consolas", 9, "bold"),
                                     foreground=C_MONEY)
            self.l_detail.config(state="disabled")
            self.l_cost.config(text="成本合计 {:,.2f} 元".format(r["total_cost"]))
            self.l_total.config(text="报价 {:,.2f} 元".format(r["quote_price"]))
            self.l_unit.config(text="单本价 ¥{:,.4f} / 本".format(r["unit_price"]))
        except Exception:
            import traceback
            self.l_detail.config(state="normal")
            self.l_detail.delete("1.0", "end")
            self.l_detail.insert("end", "⚠ %s\n" % traceback.format_exc(limit=2),
                                 ("e",))
            self.l_detail.config(state="disabled")

    def copy_lian(self):
        r = getattr(self, "l_last", None)
        if not r or r.get("error"):
            messagebox.showwarning("复制报价单", "暂无可复制的报价结果")
            return
        lines = ["【联单报价单】",
                 "客户：%s    品名：%s" % (self.v["l_cust"].get(),
                                         self.v["l_name"].get()),
                 "产品：%s    %sx%smm    %s联    每本%s份" % (
                     self.v["l_prod"].get(), self.v["l_len"].get(),
                     self.v["l_wid"].get(), self.v["l_plies"].get(),
                     self.v["l_cpb"].get()),
                 "数量：%s本    上机：%s 联拼%d个/张" % (
                     self.v["l_books"].get(), r["opening"], r["layouts"]),
                 "-" * 56,
                 "纸张费用：%.2f 元（%s）" % (r["paper_cost"], r["paper_desc"]),
                 "印刷费：%.2f 元（%s 版套数%d，每套版印次%d=上机%.0f张x联数）" % (
                     r["press_cost"], r["mach_name"], r["sets"],
                     r["passes"], r["sheets_with_waste"])]
        for name, fee in r["proc_detail"]:
            lines.append("%s：%.2f 元" % (name, fee))
        lines.append("版费：%.2f 元" % r["plate"])
        lines.append("-" * 56)
        lines.append("成本合计：%.2f 元" % r["total_cost"])
        lines.append("报价：%.2f 元    单本：%.4f 元/本" % (
            r["quote_price"], r["unit_price"]))
        self.root.clipboard_clear()
        self.root.clipboard_append("\n".join(lines))
        self.save_tip.config(text="报价单已复制到剪贴板")
        self.root.after(3000, lambda: self.save_tip.config(text=""))

    # ==================== 联单 / 不干胶 导出 Excel ====================
    def export_excel_simple(self):
        """联单 / 不干胶页签导出：客户/品名/项目/计算过程/金额 明细表"""
        from app import write_xlsx
        t = self._tab()
        if t == 2:
            r = getattr(self, "l_last", None)
            rows = getattr(self, "l_rows", None)
            title, name = "联单报价", "联单报价"
            cust, prod = self.v["l_cust"].get(), self.v["l_name"].get()
            extra = ["产品：%s  %sx%smm  %s联  每本%s份" % (
                        self.v["l_prod"].get(), self.v["l_len"].get(),
                        self.v["l_wid"].get(), self.v["l_plies"].get(),
                        self.v["l_cpb"].get()),
                     "数量：%s本   上机：%s   联拼%d个/张   每联%.3f令" % (
                        self.v["l_books"].get(), r["opening"] if r else "",
                        r["layouts"] if r else 0,
                        r["reams_per_ply"] if r else 0)]
            tail = [("成本合计", "", r["total_cost"] if r else 0),
                    ("报价", "", r["quote_price"] if r else 0),
                    ("单本价", "元/本", r["unit_price"] if r else 0)]
        elif t == 3:
            r = getattr(self, "e_last", None)
            rows = [(n, p, a) for n, p, a in (r["rows"] if r and not r.get("error") else [])]
            title, name = "信封报价", "信封报价"
            cust, prod = self.v["e_cust"].get(), self.v["e_name"].get()
            extra = ["型号：%s  成品：%sx%smm  展开：%gx%gmm %s%d开" % (
                        self.v["e_env"].get(), self.v["e_cw"].get(),
                        self.v["e_ch"].get(),
                        r["flat_w"] if r else 0, r["flat_h"] if r else 0,
                        r["spec"] if r else "", r["kai"] if r else 0),
                     "数量：%s份   上机：%s   联拼：%s   纸张：%s %sg" % (
                        self.v["e_qty"].get(),
                        r.get("mach_out") or self.v["e_mach"].get() if r else "",
                        self.v["e_layouts"].get(),
                        self.v["e_ptype"].get(), self.v["e_g"].get())]
            tail = [("成本合计", "", r["cost"] if r else 0),
                    ("报价", "", r["quote"] if r else 0),
                    ("单价", "元/份", r["unit"] if r else 0)]
        elif t == 4:
            r = getattr(self, "n_last", None)
            rows = [(n, p, a) for n, p, a in (r["rows"] if r and not r.get("error") else [])]
            title, name = "不干胶报价", "不干胶报价"
            cust, prod = self.v["n_cust"].get(), self.v["n_name"].get()
            extra = ["印张：%sx%smm  材料：%s元/㎡  联拼：%s个/张" % (
                        self.v["n_w"].get(), self.v["n_h"].get(),
                        self.v["n_price"].get(), self.v["n_joint"].get()),
                     "数量：%s个   模切：%s" % (self.v["n_qty"].get(),
                                            r["mode"] if r else "不模切")]
            tail = [("成本合计", "", r["cost"] if r else 0),
                    ("建议报价", "", r["quote"] if r else 0),
                    ("报单价", "元/个", r["unit"] if r else 0)]
        else:
            messagebox.showinfo("导出Excel", "当前页签请使用对应导出方式")
            return
        if not r or r.get("error") or not rows:
            messagebox.showwarning("导出Excel", "暂无可导出的报价结果，请先计算")
            return
        data = [["客户名称", "品名", "项目", "计算过程", "金额"]]
        for nm, proc, amt in rows:
            data.append([cust, prod, nm, proc, round(amt, 2) if amt else ""])
        for nm, proc, amt in tail:
            data.append([cust, prod, nm, proc, round(amt, 2)])
        data.append([cust, prod, "说明", extra[0], ""])
        data.append([cust, prod, "说明", extra[1], ""])
        fn = filedialog.asksaveasfilename(
            title="导出Excel（%s）" % title, defaultextension=".xlsx",
            initialfile="%s_%s.xlsx" % (title, prod or "未命名"),
            filetypes=[("Excel 工作簿", "*.xlsx")])
        if not fn:
            return
        try:
            write_xlsx(fn, title, data, [12, 16, 16, 46, 12])
        except Exception as e:
            messagebox.showerror("导出Excel", str(e))
            return
        self.save_tip.config(text="Excel已导出：%s" % os.path.basename(fn))
        self.root.after(4000, lambda: self.save_tip.config(text=""))

    # ==================== ③b 信封报价 ====================
    def _tab_envelope(self):
        tab = tk.Frame(self.nb, bg=C_BG)
        self.nb.add(tab, text="   信封   ")
        self.tab_env = tab
        for i, wt in ((0, 10), (1, 10), (2, 13)):
            tab.columnconfigure(i, weight=wt, uniform="env")
        tab.rowconfigure(0, weight=1)

        # ---- 第1列：基本信息 ----
        col1 = tk.Frame(tab, bg=C_BG)
        col1.grid(row=0, column=0, sticky="nsew", padx=(6, 2), pady=6)
        _, c = self._card(col1, "① 基本信息")
        self._row(c, "客户名称", "e_cust", "示例客户", 10)
        self._row(c, "品名", "e_name", "5号信封", 10)
        self._combo(c, "信封型号", "e_env",
                    ["自定义(非标)"] + list(ENVELOPE_TYPES.keys()),
                    "5号(DL) 成品220x110", 16, 12)
        self._row(c, "成品宽(mm)", "e_cw", 220, 8, 12)
        self._row(c, "成品高(mm)", "e_ch", 110, 8, 12)
        self._row(c, "展开宽(mm)", "e_w", 235, 8, 12)
        self._row(c, "展开高(mm)", "e_h", 260, 8, 12)
        self._row(c, "数量(份)", "e_qty", 10000, 8, 12)
        tip = ("选标准型号自动填成品/展开尺寸(展开尺寸可在 工价参数设置-信封工价 "
               "中自定义)；展开宽/高可随时手动改，计算以本页填写尺寸为准；"
               "自定义(非标)直接手填展开尺寸")
        t1 = tk.Label(c, text=tip, bg="#f0f7ff", fg="#1d4ed8",
                      font=("微软雅黑", 8), justify="left", wraplength=210)
        t1.pack(anchor="w", padx=10, pady=2, fill="x")
        self.e_rec = tk.Label(c, text="", bg="#ecfdf5", fg=C_GREEN,
                              font=("微软雅黑", 8), justify="left")
        self.e_rec.pack(anchor="w", padx=10, pady=2, fill="x")
        self._wrap_fit(self.e_rec)
        self._env_bind_combo()

        # ---- 第2列：印刷纸张 + 后工序 + 汇总 ----
        col2 = tk.Frame(tab, bg=C_BG)
        col2.grid(row=0, column=1, sticky="nsew", padx=2, pady=6)
        _, c2 = self._card(col2, "② 印刷 / 纸张")
        self._row(c2, "纸张类型", "e_ptype", "双胶纸", 8, 12)
        self._row(c2, "克重 g/m²", "e_g", 120, 6, 12)
        self._row(c2, "吨价 元/吨", "e_price", 7000, 8, 12)
        self._combo(c2, "正面色数", "e_fc", [0, 1, 2, 4], 4, 5)
        self._combo(c2, "机型", "e_mach",
                    ["自动(最低价)"] + [m["name"] for m in MACHINES],
                    "自动(最低价)", 11, 12)
        self._combo(c2, "纸张规格", "e_spec",
                    ["自动(推荐)", "大度", "正度"], "自动(推荐)", 10)
        self._combo(c2, "上机开度", "e_opening", ENV_OPENINGS, "自动", 8, 12,
                    editable=True)
        self._row(c2, "联拼(空=自动)", "e_layouts", "", 6, 14)
        self.e_info = tk.Label(c2, text="", bg="#ecfdf5", fg=C_GREEN,
                               font=("微软雅黑", 8), justify="left")
        self.e_info.pack(anchor="w", padx=8, pady=2, fill="x")
        self._wrap_fit(self.e_info)

        _, c3 = self._card(col2, "③ 后工序（勾选计价）")
        rf = tk.Frame(c3, bg=C_CARD)
        rf.pack(anchor="w", fill="x", padx=6, pady=2)
        self._chk(rf, "e_foil", "烫金")
        self._row(c3, "烫金长x宽mm", "e_foil_l", 60, 5, 12)
        self.v["e_foil_w"] = tk.StringVar(value=40)
        rf2 = tk.Frame(c3, bg=C_CARD)
        rf2.pack(anchor="w", fill="x", padx=6, pady=1)
        tk.Label(rf2, text="", width=11, bg=C_CARD).pack(side="left")
        tk.Label(rf2, text="x", bg=C_CARD, fg=C_MUTE,
                 font=("微软雅黑", 9)).pack(side="left")
        tk.Entry(rf2, textvariable=self.v["e_foil_w"], width=5, relief="solid",
                 bd=1, font=("微软雅黑", 9)).pack(side="left", ipady=2, padx=(0, 6))
        tk.Label(rf2, text="个数", bg=C_CARD, fg=C_MUTE,
                 font=("微软雅黑", 8)).pack(side="left", padx=(0, 2))
        self.v["e_foil_n"] = tk.StringVar(value=1)
        tk.Entry(rf2, textvariable=self.v["e_foil_n"], width=4, relief="solid",
                 bd=1, font=("微软雅黑", 9)).pack(side="left", ipady=2, padx=(0, 6))
        tk.Label(rf2, text="版费", bg=C_CARD, fg=C_MUTE,
                 font=("微软雅黑", 8)).pack(side="left", padx=(0, 2))
        self.v["e_foil_plate"] = tk.StringVar(value=0)
        tk.Entry(rf2, textvariable=self.v["e_foil_plate"], width=6, relief="solid",
                 bd=1, font=("微软雅黑", 9)).pack(side="left", ipady=2)

        df = tk.Frame(c3, bg=C_CARD)
        df.pack(anchor="w", fill="x", padx=6, pady=2)
        self._chk(df, "e_die", "模切")
        tk.Label(df, text="开度", bg=C_CARD, fg=C_MUTE,
                 font=("微软雅黑", 8)).pack(side="left", padx=(8, 2))
        self._mini_combo(df, "e_die_kai", ["对开", "四开", "八开"], "八开", 5)
        self._chk(df, "e_die_fee", "刀模费")
        self.v["e_die_plate"] = tk.StringVar(value=0)
        tk.Entry(df, textvariable=self.v["e_die_plate"], width=6, relief="solid",
                 bd=1, font=("微软雅黑", 9)).pack(side="left", ipady=2, padx=(0, 6))
        tk.Label(df, text="自带/已有=0", bg=C_CARD, fg=C_MUTE,
                 font=("微软雅黑", 8)).pack(side="left")

        uf = tk.Frame(c3, bg=C_CARD)
        uf.pack(anchor="w", fill="x", padx=6, pady=2)
        self._chk(uf, "e_uv", "丝印UV")
        tk.Label(uf, text="开度", bg=C_CARD, fg=C_MUTE,
                 font=("微软雅黑", 8)).pack(side="left", padx=(8, 2))
        self._mini_combo(uf, "e_uv_kai", ["对开", "四开", "八开"], "八开", 5)

        zf = tk.Frame(c3, bg=C_CARD)
        zf.pack(anchor="w", fill="x", padx=6, pady=2)
        self._chk(zf, "e_zf", "信封粘折")
        tk.Label(zf, text="开机费", bg=C_CARD, fg=C_MUTE,
                 font=("微软雅黑", 8)).pack(side="left", padx=(8, 2))
        self.v["e_zf_start"] = tk.StringVar(value="100")
        tk.Entry(zf, textvariable=self.v["e_zf_start"], width=6, relief="solid",
                 bd=1, font=("微软雅黑", 9)).pack(side="left", ipady=2, padx=(0, 6))
        tk.Label(zf, text="元/份", bg=C_CARD, fg=C_MUTE,
                 font=("微软雅黑", 8)).pack(side="left", padx=(0, 2))
        self.v["e_zf_p"] = tk.StringVar(value="0.03")
        tk.Entry(zf, textvariable=self.v["e_zf_p"], width=6, relief="solid",
                 bd=1, font=("微软雅黑", 9)).pack(side="left", ipady=2)
        tk.Label(c3, text="粘折 = max(手动开机费, 份数x手动单价) 取大；"
                          "不同尺寸信封的开机费/单价请手动填写",
                 bg="#f0f7ff", fg="#1d4ed8", font=("微软雅黑", 8),
                 justify="left", wraplength=210).pack(anchor="w", padx=6,
                                                      pady=1, fill="x")

        for key, label, dflt in (("glue2", "带自粘(涂口水胶)", "0.05"),
                                 ("eye", "打鸡眼", "0.10"),
                                 ("window", "开天窗贴胶片", "0.15"),
                                 ("tape", "粘双面胶", "0.03")):
            lf = tk.Frame(c3, bg=C_CARD)
            lf.pack(anchor="w", fill="x", padx=6, pady=1)
            self._chk(lf, "e_p_" + key, label)
            tk.Label(lf, text="元/份", bg=C_CARD, fg=C_MUTE,
                     font=("微软雅黑", 8)).pack(side="left", padx=(8, 2))
            self.v["e_" + key + "_p"] = tk.StringVar(value=dflt)
            tk.Entry(lf, textvariable=self.v["e_" + key + "_p"], width=6,
                     relief="solid", bd=1,
                     font=("微软雅黑", 9)).pack(side="left", ipady=2)

        _, c4 = self._card(col2, "④ 汇总")
        self._row(c4, "配件(元)", "e_parts", 0, 8, 12)
        self._row(c4, "利润率 %", "e_rate", self.prices.get("利润率", 10), 6, 12)

        # ---- 第3列：明细 + 报价 ----
        col3 = tk.Frame(tab, bg=C_BG)
        col3.grid(row=0, column=2, sticky="nsew", padx=(2, 6), pady=6)
        _, c5 = self._card(col3, "报价明细（实时计算）", expand=True)
        self.e_detail = tk.Text(c5, font=("Consolas", 9), bg="white",
                                relief="flat", wrap="char", state="disabled")
        self.e_detail.pack(fill="both", expand=True, padx=6, pady=4)
        big = tk.Frame(col3, bg="#eff6ff", highlightthickness=1,
                       highlightbackground="#bfdbfe")
        big.pack(fill="x", pady=(0, 4))
        self.e_cost = tk.Label(big, text="成本合计 -", bg="#eff6ff", fg=C_TEXT,
                               font=("微软雅黑", 10, "bold"), anchor="w")
        self.e_cost.pack(fill="x", padx=12, pady=(8, 0))
        self.e_total = tk.Label(big, text="报价 -", bg="#eff6ff", fg=C_ACCENT,
                                font=("微软雅黑", 16, "bold"), anchor="w")
        self.e_total.pack(fill="x", padx=12)
        self.e_unit = tk.Label(big, text="单价 -", bg="#eff6ff", fg=C_MONEY,
                               font=("微软雅黑", 12, "bold"), anchor="w")
        self.e_unit.pack(fill="x", padx=12, pady=(0, 8))

    def _env_bind_combo(self):
        """信封型号下拉联动：选择型号自动填成品/展开尺寸（均可手动改）"""
        # _combo 生成的 Combobox 在 ① 卡内，按变量找到控件
        def find_cb(w):
            for ch in w.winfo_children():
                if isinstance(ch, ttk.Combobox) and \
                        str(ch.cget("textvariable")) == str(self.v["e_env"]):
                    return ch
                r = find_cb(ch)
                if r:
                    return r
            return None
        cbx = find_cb(self.tab_env)
        if cbx:
            cbx.bind("<<ComboboxSelected>>", lambda _e: self._env_fill_sizes(),
                     add="+")

    def _env_fill_sizes(self):
        name = self.v["e_env"].get()
        et = envelope_types(self.prices)      # 展开尺寸支持工价表覆盖
        if name in et:
            cw, ch, w, h = et[name]
            self.v["e_cw"].set("%g" % cw); self.v["e_ch"].set("%g" % ch)
            self.v["e_w"].set("%g" % w); self.v["e_h"].set("%g" % h)
        self._recalc()

    def _collect_envelope(self):
        s = self.v

        def auto(key, sentinel):
            return self._is_auto(key, s[key].get(), sentinel)

        lay = s["e_layouts"].get().strip()
        mach_v = s["e_mach"].get()
        return {
            "qty": s["e_qty"].get(),
            "w": s["e_w"].get(), "h": s["e_h"].get(),
            "env_type": s["e_env"].get(),
            "spec": "" if auto("e_spec", "自动(推荐)") else s["e_spec"].get(),
            "kai": "自动",
            "type": s["e_ptype"].get(), "g": s["e_g"].get(),
            "price": s["e_price"].get(),
            "fc": s["e_fc"].get(),
            "mach": None if auto("e_mach", "自动(最低价)")
            else [m["name"] for m in MACHINES].index(mach_v),
            "opening": "自动" if auto("e_opening", "自动") else s["e_opening"].get(),
            "layouts": "" if lay == self._auto_lay.get("e", "") else lay,
            "p_foil": s["e_foil"].get(),
            "foil_l": s["e_foil_l"].get(), "foil_w": s["e_foil_w"].get(),
            "foil_n": s["e_foil_n"].get(), "foil_plate": s["e_foil_plate"].get(),
            "p_die": s["e_die"].get(), "die_kai": s["e_die_kai"].get(),
            "die_plate": s["e_die_plate"].get(),
            "p_die_plate": s["e_die_fee"].get(),
            "p_uv": s["e_uv"].get(), "uv_kai": s["e_uv_kai"].get(),
            "p_zf": s["e_zf"].get(), "zf_start": s["e_zf_start"].get(),
            "zf_p": s["e_zf_p"].get(),
            "p_glue2": s["e_p_glue2"].get(), "glue2_p": s["e_glue2_p"].get(),
            "p_eye": s["e_p_eye"].get(), "eye_p": s["e_eye_p"].get(),
            "p_window": s["e_p_window"].get(), "window_p": s["e_window_p"].get(),
            "p_tape": s["e_p_tape"].get(), "tape_p": s["e_tape_p"].get(),
            "parts": s["e_parts"].get(),
            "rate": s["e_rate"].get(),
        }

    def update_envelope(self):
        if not getattr(self, "ready", False):
            return
        try:
            inp = self._collect_envelope()
            r = calc_envelope(inp, self.prices)
            self.e_last = r
            if r.get("error"):
                self._show_err_env(r["error"])
                return
            self.e_rec.config(text=("自动推荐：%s" % r["spec_note"]) if r.get("spec_note")
                              else "展开 %gx%gmm = %s%d开" % (
                                  r["flat_w"], r["flat_h"], r["spec"], r["kai"]))
            self._fill_auto("e_spec", r.get("spec_out"), "自动(推荐)")
            self._fill_auto("e_mach", r.get("mach_out"), "自动(最低价)")
            self._fill_auto("e_opening", r.get("opening_out"), "自动")
            des = str(r.get("u") or "")
            cur = self.v["e_layouts"].get().strip()
            if des and (cur == "" or cur == self._auto_lay.get("e")):
                self.v["e_layouts"].set(des)
                self._auto_lay["e"] = des
            self.e_info.config(text=(
                "展开 %gx%gmm = %s%d开；上机%s 联拼%d；上机%d张；版套数%d；印次%d(单面)") % (
                r["flat_w"], r["flat_h"], r["spec"], r["kai"],
                (inp["opening"] if inp["opening"] != "自动" else r.get("opening_out") or ""),
                r["u"], r["sheets"], r["sets"], r["passes"]))
            self.e_detail.config(state="normal")
            self.e_detail.delete("1.0", "end")
            for name, proc, amt in r["rows"]:
                self.e_detail.insert("end", "%s\n" % name, ("n",))
                self.e_detail.insert("end", "  %s\n" % proc, ("p",))
                self.e_detail.insert("end", "  {:,.2f} 元\n".format(amt), ("a",))
            self.e_detail.tag_config("n", font=("微软雅黑", 9, "bold"), foreground=C_TEXT)
            self.e_detail.tag_config("p", font=("微软雅黑", 8), foreground=C_MUTE)
            self.e_detail.tag_config("a", font=("Consolas", 9, "bold"), foreground=C_MONEY)
            self.e_detail.config(state="disabled")
            self.e_cost.config(text="成本合计 {:,.2f} 元".format(r["cost"]))
            self.e_total.config(text="报价 {:,.2f} 元".format(r["quote"]))
            self.e_unit.config(text="单价 ¥{:,.3f} / 份".format(r["unit"]))
        except Exception:
            import traceback
            self._show_err_env(traceback.format_exc(limit=2))

    def _show_err_env(self, msg):
        self.e_detail.config(state="normal")
        self.e_detail.delete("1.0", "end")
        self.e_detail.insert("end", "⚠ %s\n" % msg, ("e",))
        self.e_detail.tag_config("e", foreground="#dc2626", font=("微软雅黑", 9))
        self.e_detail.config(state="disabled")

    def copy_envelope(self):
        r = getattr(self, "e_last", None)
        if not r or r.get("error"):
            messagebox.showwarning("复制报价单", "暂无可复制的报价结果")
            return
        lines = ["【信封报价单】",
                 "客户：%s    品名：%s" % (self.v["e_cust"].get(),
                                         self.v["e_name"].get()),
                 "型号：%s    成品：%sx%smm    展开：%gx%gmm %s%d开" % (
                     self.v["e_env"].get(), self.v["e_cw"].get(),
                     self.v["e_ch"].get(), r["flat_w"], r["flat_h"],
                     r["spec"], r["kai"]),
                 "数量：%s份    纸张：%s %sg    印刷：%s" % (
                     self.v["e_qty"].get(), self.v["e_ptype"].get(),
                     self.v["e_g"].get(),
                     [n for n, _, _ in r["rows"] if n.startswith("印刷费")][0]),
                 "-" * 56]
        for i, (name, proc, amt) in enumerate(r["rows"], 1):
            lines.append("%2d. %s   %.2f 元" % (i, name, amt))
            lines.append("    %s" % proc)
        lines.append("-" * 56)
        lines.append("成本合计：%.2f 元" % r["cost"])
        lines.append("报价：%.2f 元    单价：%.3f 元/份" % (r["quote"], r["unit"]))
        self.root.clipboard_clear()
        self.root.clipboard_append("\n".join(lines))
        self.save_tip.config(text="报价单已复制到剪贴板")
        self.root.after(3000, lambda: self.save_tip.config(text=""))

    # ==================== ④ 不干胶 ====================
    def _tab_label(self):
        tab = tk.Frame(self.nb, bg=C_BG)
        self.nb.add(tab, text="   不干胶   ")
        self.tab_label = tab
        for i, wt in ((0, 8), (1, 10), (2, 12)):
            tab.columnconfigure(i, weight=wt, uniform="lab")
        tab.rowconfigure(0, weight=1)

        # ---- 列1：① 材料费 ----
        col1 = tk.Frame(tab, bg=C_BG)
        col1.grid(row=0, column=0, sticky="nsew", padx=(6, 2), pady=6)
        _, c1 = self._card(col1, "① 材料费")
        self._row(c1, "客户名称", "n_cust", "示例客户", 10)
        self._row(c1, "品名", "n_name", "不干胶标签", 10)
        self._row(c1, "印张宽度(mm)", "n_w", 410, 8, 14)
        self._row(c1, "印张高度(mm)", "n_h", 280, 8, 14)
        self._row(c1, "材料平方单价", "n_price", 2.4, 8, 14)
        self._row(c1, "成品数量(个)", "n_qty", 46000, 8, 14)
        self._row(c1, "联拼数量(个/张)", "n_joint", 16, 8, 14)
        self._row(c1, "利润率 %", "n_rate", 30, 6, 14)
        tip = tk.Label(c1, text="材料 = 印张面积x平方单价x(印张+放数80+20/千张)；"
                                "联拼 = 每张印张排几个成品",
                       bg="#ecfdf5", fg=C_GREEN,
                       font=("微软雅黑", 8), justify="left")
        tip.pack(anchor="w", padx=8, pady=2, fill="x")
        self._wrap_fit(tip)

        # ---- 列2：② 印刷费 + ③ 后工序 ----
        col2 = tk.Frame(tab, bg=C_BG)
        col2.grid(row=0, column=1, sticky="nsew", padx=2, pady=6)
        _, c2 = self._card(col2, "② 印刷费（单面印刷，工费按书刊本册机型）")
        self._combo(c2, "机型", "n_mach",
                    ["自动(最低价)"] + [m["name"] for m in MACHINES],
                    "自动(最低价)", 14)
        self._row(c2, "正面色数", "n_fc", 4, 5, 14)
        tip2 = tk.Label(c2, text="印次=上机张数(印张+放数)，单面印刷不乘2；"
                                 "版套数=正面色数/机台色数向上取整；"
                                 "印张须过得去机型最大过纸",
                        bg="#ecfdf5", fg=C_GREEN,
                        font=("微软雅黑", 8), justify="left")
        tip2.pack(anchor="w", padx=8, pady=2, fill="x")
        self._wrap_fit(tip2)

        _, c3 = self._card(col2, "③ 后工序（勾选计价）")
        # 模切：与覆膜一样勾选计价，不勾选=不模切；勾选后可选 划线/钢刀
        cutf = tk.Frame(c3, bg=C_CARD)
        cutf.pack(anchor="w", fill="x", pady=1)
        tk.Label(cutf, text="模切方式", width=14, anchor="e", bg=C_CARD,
                 fg=C_TEXT, font=("微软雅黑", 9)).pack(side="left", padx=(0, 4))
        self._chk(cutf, "n_on_cut", "", default=True)
        self._mini_combo(cutf, "n_mode", ["划线", "钢刀"], "划线", 8)
        self._row(c3, "钢刀模费用", "n_mold", "", 8, 14)
        # 覆膜：工价沿用书刊本册 覆膜_{开度}_{亮/哑膜}
        filmf = tk.Frame(c3, bg=C_CARD)
        filmf.pack(anchor="w", fill="x", pady=1)
        tk.Label(filmf, text="覆膜", width=14, anchor="e", bg=C_CARD,
                 fg=C_TEXT, font=("微软雅黑", 9)).pack(side="left", padx=(0, 4))
        self._chk(filmf, "n_on_film", "")
        self._mini_combo(filmf, "n_film_kai",
                         ["自动", "对开", "三开", "四开", "六开", "八开"], "自动", 6)
        self._mini_combo(filmf, "n_film_type", ["亮膜", "哑膜"], "亮膜", 5)
        self._mini_combo(filmf, "n_film_sides", ["单面", "双面"], "单面", 5)
        # 烫金：工价按书刊本册 max(开机费, 面积cm2 x 单价)，版费另算
        fo = tk.Frame(c3, bg=C_CARD)
        fo.pack(anchor="w", fill="x", pady=1)
        tk.Label(fo, text="烫金", width=14, anchor="e", bg=C_CARD,
                 fg=C_TEXT, font=("微软雅黑", 9)).pack(side="left", padx=(0, 4))
        self._chk(fo, "n_on_foil", "")
        self._mini_entry(fo, "n_foil_l", "", 5)
        tk.Label(fo, text="x", bg=C_CARD, fg=C_MUTE,
                 font=("微软雅黑", 9)).pack(side="left")
        self._mini_entry(fo, "n_foil_w", "", 5)
        tk.Label(fo, text="mm x", bg=C_CARD, fg=C_MUTE,
                 font=("微软雅黑", 9)).pack(side="left")
        self._mini_entry(fo, "n_foil_n", 1, 3)
        tk.Label(fo, text="个/张", bg=C_CARD, fg=C_MUTE,
                 font=("微软雅黑", 9)).pack(side="left")
        fp = tk.Frame(c3, bg=C_CARD)
        fp.pack(anchor="w", fill="x", pady=1)
        tk.Label(fp, text="烫金版费", width=14, anchor="e", bg=C_CARD,
                 fg=C_TEXT, font=("微软雅黑", 9)).pack(side="left", padx=(0, 4))
        self._mini_entry(fp, "n_foil_plate", "", 8)
        tk.Label(fp, text="元(手动输入，不填为0)", bg=C_CARD, fg=C_MUTE,
                 font=("微软雅黑", 8)).pack(side="left")
        tip3 = tk.Label(c3, text="模切不勾选=不模切；勾选后可选：划线只计划线费，"
                                 "钢刀=钢刀模费(手动)+扎钢刀费；"
                                 "烫金=每张面积cm2 x 印张数 x 元/cm2 与开机费取大",
                        bg="#ecfdf5", fg=C_GREEN,
                        font=("微软雅黑", 8), justify="left")
        tip3.pack(anchor="w", padx=8, pady=2, fill="x")
        self._wrap_fit(tip3)

        # ---- 列3：明细 ----
        col3 = tk.Frame(tab, bg=C_BG)
        col3.grid(row=0, column=2, sticky="nsew", padx=(2, 6), pady=6)
        _, c4 = self._card(col3, "报价明细（材料费 / 印刷费 / 后工序费，实时计算）",
                           expand=True)
        self.n_detail = tk.Text(c4, font=("Consolas", 9), bg="white",
                                relief="flat", wrap="char", state="disabled")
        self.n_detail.pack(fill="both", expand=True, padx=6, pady=4)
        big = tk.Frame(col3, bg="#eff6ff", highlightthickness=1,
                       highlightbackground="#bfdbfe")
        big.pack(fill="x", pady=(0, 4))
        self.n_cost = tk.Label(big, text="成本合计 -", bg="#eff6ff", fg=C_TEXT,
                               font=("微软雅黑", 10, "bold"), anchor="w")
        self.n_cost.pack(fill="x", padx=12, pady=(8, 0))
        self.n_total = tk.Label(big, text="建议报价 -", bg="#eff6ff", fg=C_ACCENT,
                                font=("微软雅黑", 16, "bold"), anchor="w")
        self.n_total.pack(fill="x", padx=12)
        self.n_unit = tk.Label(big, text="报单价 -", bg="#eff6ff", fg=C_MONEY,
                               font=("微软雅黑", 12, "bold"), anchor="w")
        self.n_unit.pack(fill="x", padx=12, pady=(0, 8))

    def _mini_entry(self, parent, key, default="", width=6):
        """行内紧凑输入框（无独立标签）"""
        var = tk.StringVar(value=str(default))
        self.v[key] = var
        e = tk.Entry(parent, textvariable=var, width=width, justify="center",
                     relief="solid", bd=1, font=("微软雅黑", 9))
        e.pack(side="left", padx=2)
        e.bind("<KeyRelease>", lambda _e: self._recalc())
        return e

    def _collect_label(self):
        s = self.v
        mv = str(s["n_mach"].get() or "").strip()
        mach = None if (not mv or mv.startswith("自动")) \
            else [m["name"] for m in MACHINES].index(mv)
        return {"w": s["n_w"].get(), "h": s["n_h"].get(),
                "area_price": s["n_price"].get(), "qty": s["n_qty"].get(),
                "joint": s["n_joint"].get(), "mach": mach,
                "fc": s["n_fc"].get(),
                "mode": (s["n_mode"].get() if s["n_on_cut"].get()
                         else "不模切"),
                "die_mold": s["n_mold"].get(),
                "p_film": bool(s["n_on_film"].get()),
                "film_kai": s["n_film_kai"].get(),
                "film_type": s["n_film_type"].get(),
                "film_sides": s["n_film_sides"].get(),
                "p_foil": bool(s["n_on_foil"].get()),
                "foil_l": s["n_foil_l"].get(), "foil_w": s["n_foil_w"].get(),
                "foil_n": s["n_foil_n"].get(),
                "foil_plate": s["n_foil_plate"].get(),
                "rate": s["n_rate"].get()}

    def update_label(self):
        if not getattr(self, "ready", False):
            return
        r = calc_label(self._collect_label(), self.prices)
        self.n_last = r
        self.n_detail.config(state="normal")
        self.n_detail.delete("1.0", "end")
        if r.get("error"):
            self.n_detail.insert("end", "⚠ %s\n" % r["error"], ("e",))
            self.n_detail.tag_config("e", foreground="#dc2626",
                                     font=("微软雅黑", 9))
            self.n_detail.config(state="disabled")
            return
        for name, proc, amt in r["rows"]:
            if amt:
                self.n_detail.insert("end", "%s\n" % name, ("n",))
                self.n_detail.insert("end", "  %s\n" % proc, ("p",))
                self.n_detail.insert("end",
                                     "  {:,.2f} 元\n".format(amt), ("a",))
            else:
                self.n_detail.insert("end", "%s\n" % name, ("n",))
                self.n_detail.insert("end", "  %s\n" % proc, ("p",))
        self.n_detail.tag_config("n", font=("微软雅黑", 9, "bold"),
                                 foreground=C_TEXT)
        self.n_detail.tag_config("p", font=("微软雅黑", 8), foreground=C_MUTE)
        self.n_detail.tag_config("a", font=("Consolas", 9, "bold"),
                                 foreground=C_MONEY)
        self.n_detail.config(state="disabled")
        self.n_cost.config(text="成本合计 {:,.2f} 元 ｜ 利润 {:,.2f} 元".format(
            r["cost"], r["profit"]))
        self.n_total.config(text="建议报价 ¥{:,.2f}".format(r["quote"]))
        self.n_unit.config(text="报单价 ¥{:,.3f} / 个".format(r["unit"]))

    def copy_label(self):
        r = getattr(self, "n_last", None)
        if not r or r.get("error"):
            messagebox.showwarning("复制报价单", "暂无可复制的报价结果")
            return
        lines = ["【不干胶报价单】",
                 "客户：%s    品名：%s" % (self.v["n_cust"].get(),
                                         self.v["n_name"].get()),
                 "印张：%sx%smm    材料：%s元/㎡    联拼：%s个/张" % (
                     self.v["n_w"].get(), self.v["n_h"].get(),
                     self.v["n_price"].get(), self.v["n_joint"].get()),
                 "数量：%s个    模切：%s    覆膜：%s" % (
                     self.v["n_qty"].get(), r["mode"],
                     ("%s·%s·%s" % (r["film_kai"], self.v["n_film_type"].get(),
                                    self.v["n_film_sides"].get()))
                     if r.get("film_kai") else "不覆膜"),
                 "印刷：%s    单面%s色    印工 %.2f 元" % (
                     r.get("mach_name") or "不印",
                     self.v["n_fc"].get(), r.get("printing") or 0),
                 "-" * 56]
        for name, proc, amt in r["rows"]:
            if amt:
                lines.append("%s：%.2f 元   (%s)" % (name, amt, proc))
        lines.append("-" * 56)
        lines.append("成本合计：%.2f 元    利润：%.2f 元" % (r["cost"], r["profit"]))
        lines.append("建议报价：%.2f 元    报单价：%.3f 元/个" % (
            r["quote"], r["unit"]))
        self.root.clipboard_clear()
        self.root.clipboard_append("\n".join(lines))
        self.save_tip.config(text="报价单已复制到剪贴板")
        self.root.after(3000, lambda: self.save_tip.config(text=""))

    # ==================== ⑤ 开度计算器 ====================
    def _tab_opening(self):
        tab = tk.Frame(self.nb, bg=C_BG)
        self.nb.add(tab, text="   开度计算器   ")
        self.tab_opening = tab
        for i, wt in ((0, 7), (1, 12)):
            tab.columnconfigure(i, weight=wt, uniform="opn")
        tab.rowconfigure(0, weight=1)

        col1 = tk.Frame(tab, bg=C_BG)
        col1.grid(row=0, column=0, sticky="nsew", padx=(6, 2), pady=6)
        _, c1 = self._card(col1, "① 成品尺寸")
        self._row(c1, "成品宽(mm)", "o_w", 210, 8, 12)
        self._row(c1, "成品高(mm)", "o_h", 285, 8, 12)
        self._combo(c1, "排版方式", "o_mode",
                    ["自动推荐", "仅正向", "仅旋转90°"], "自动推荐", 12, 12)
        _, c2 = self._card(col1, "② 推荐合理开度")
        self.o_rec = tk.Label(c2, text="输入成品尺寸后自动推荐", bg="#ecfdf5",
                              fg=C_GREEN, font=("微软雅黑", 11, "bold"),
                              justify="left", anchor="w")
        self.o_rec.pack(fill="x", padx=10, pady=(2, 0))
        self._wrap_fit(self.o_rec)
        self.o_rec2 = tk.Label(c2, text="", bg="#ecfdf5", fg=C_TEXT,
                               font=("微软雅黑", 9), justify="left", anchor="w")
        self.o_rec2.pack(fill="x", padx=10, pady=(0, 6))
        self._wrap_fit(self.o_rec2)
        tip = tk.Label(col1, text="固定参数：大度 889×1194 ｜ 正度 787×1092 ｜ "
                                  "咬口 6mm ｜ 四边留边 3mm ｜ 推荐按全张纸利用率最大",
                       bg=C_BG, fg=C_MUTE, font=("微软雅黑", 8), justify="left")
        tip.pack(anchor="w", padx=10, pady=4, fill="x")
        self._wrap_fit(tip)

        col2 = tk.Frame(tab, bg=C_BG)
        col2.grid(row=0, column=1, sticky="nsew", padx=(2, 6), pady=6)
        _, c3 = self._card(col2, "③ 方案比较（利用率由高到低）")
        self.o_cmp = tk.Text(c3, height=8, font=("Consolas", 9), bg="white",
                             relief="flat", wrap="char", state="disabled")
        self.o_cmp.pack(fill="x", padx=6, pady=4)
        _, c4 = self._card(col2, "④ 排版示意图", expand=True)
        self.o_canvas = tk.Canvas(c4, bg="white", highlightthickness=0, height=260)
        self.o_canvas.pack(fill="both", expand=True, padx=6, pady=4)
        self.o_canvas.bind("<Configure>", lambda _e: self.update_opening())

    def update_opening(self):
        if not getattr(self, "ready", False):
            return
        mode_map = {"自动推荐": "auto", "仅正向": "normal", "仅旋转90°": "rotated"}
        r = calc_opening(self.v["o_w"].get(), self.v["o_h"].get(),
                         mode_map.get(self.v["o_mode"].get(), "auto"))
        self.o_last = r
        self.o_cmp.config(state="normal")
        self.o_cmp.delete("1.0", "end")
        if r.get("error"):
            self.o_rec.config(text="参数有误")
            self.o_rec2.config(text=r["error"])
            self.o_cmp.insert("end", "⚠ %s\n" % r["error"], ("e",))
            self.o_cmp.config(state="disabled")
            self.o_canvas.delete("all")
            return
        b = r["best"]
        if not b or b["count"] <= 0:
            self.o_rec.config(text="当前尺寸无法排入全开纸")
            self.o_rec2.config(text="请检查成品尺寸，或切换排版方式")
            self.o_cmp.insert("end", "未找到可排入的方案\n")
            self.o_cmp.config(state="disabled")
            self.o_canvas.delete("all")
            return
        self.o_rec.config(text="推荐印张开度：%s  ｜  成品开度：%s  ｜  %d个/张  ｜  利用率 %.1f%%" % (
            b["press_opening"], b["product_opening"], b["count"], b["util"]))
        self.o_rec2.config(text="%g × %g mm ｜ %s ｜ 排列 %d×%d ｜ 可用区域 %g×%g mm ｜ "
                                "剩余边料 横%.1f / 纵%.1f mm" % (
                                    b["pw"], b["ph"], b["direction"], b["across"],
                                    b["down"], b["uw"], b["uh"], b["remw"], b["remh"]))
        for i, d in enumerate(r["layouts"]):
            flag = "★推荐" if i == 0 and d["count"] > 0 else "      "
            self.o_cmp.insert("end", "%s %s(印开)  %2d个/张  利用率%5.1f%%  %s  %d×%d  "
                                     "余料 横%.1f/纵%.1f mm\n" % (
                                         flag, d["press_opening"], d["count"], d["util"],
                                         d["direction"], d["across"], d["down"],
                                         d["remw"], d["remh"]),
                              ("rec",) if i == 0 else ())
        self.o_cmp.tag_config("rec", foreground=C_GREEN,
                              font=("Consolas", 9, "bold"))
        self.o_cmp.config(state="disabled")
        self._draw_sheet(b)

    def _draw_sheet(self, d):
        """画全开纸 + 成品网格 + 余料（示意，不按真实比例打印）"""
        cv = self.o_canvas
        cv.delete("all")
        cw = max(cv.winfo_width(), 200); ch = max(cv.winfo_height(), 160)
        pad = 26
        avail_w, avail_h = cw - pad * 2, ch - pad * 2
        if avail_w <= 20 or avail_h <= 20:
            return
        scale = min(avail_w / d["pw"], avail_h / d["ph"])
        sw, sh = d["pw"] * scale, d["ph"] * scale
        x0 = (cw - sw) / 2; y0 = (ch - sh) / 2
        x1, y1 = x0 + sw, y0 + sh
        # 纸张
        cv.create_rectangle(x0, y0, x1, y1, outline="#94a3b8", width=2,
                            fill="#f8fafc")
        # 可用区（留边+咬口）
        m = 3 * scale
        ux0, uy0 = x0 + m, y0 + m
        ux1 = x0 + (3 + d["uw"]) * scale
        uy1 = y0 + (3 + d["uh"]) * scale
        cv.create_rectangle(ux0, uy0, ux1, uy1, outline="#cbd5e1", dash=(3, 3))
        # 成品网格
        pw, ph = d["piece_w"] * scale, d["piece_h"] * scale
        n = 0
        for r in range(d["down"]):
            for c in range(d["across"]):
                px, py = ux0 + c * pw, uy0 + r * ph
                cv.create_rectangle(px, py, px + pw, py + ph,
                                    outline="#2563eb", fill="#dbeafe")
                n += 1
                if n > 400:
                    break
        cv.create_text(x0 + 4, y0 - 10, text="%g×%g" % (d["pw"], d["ph"]),
                       anchor="w", fill="#475569", font=("Consolas", 8))
        cv.create_text(cw / 2, ch - 10,
                       text="印开%s ｜ 成品%s ｜ %d个/张 ｜ 利用率 %.1f%% ｜ %s" % (
                           d["press_opening"], d["product_opening"], d["count"], d["util"], d["direction"]),
                       fill="#334155", font=("微软雅黑", 9))
