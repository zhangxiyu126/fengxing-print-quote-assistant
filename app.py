# -*- coding: utf-8 -*-
"""风行印务印刷报价小秘书 v1.9.36（Windows 单文件版）
六个标签页：书刊本册 / 单页折页 / 联单 / 信封 / 不干胶 / 开度计算器（共用工价表、参数保存）
菜单栏：报价（计算报价/复制报价单/导出Excel报价表/保存默认工价/退出）+ 工价参数设置（各项开机费/印次单价可改 + 导出/导入工价）
工价：程序内"工价参数设置"直接修改；"保存默认工价"存入 工价表.json（v1.9.31 起统一为单一文件，旧 修改工价表.json 首次启动自动合并迁移）；支持导出/导入
参数：关闭时自动保存全部界面参数到 上次参数.json，下次打开自动恢复
内页：内页1/内页2（备注名可改），各组单独计价；版套数手动输入(空=自动推荐)；每套版印次=本数xP数/每套版拼P数/版套数
封面可选：③封面"含封面"勾选，取消勾选=无封面，封面纸费/印刷/版费/工艺全部不计
封面版式：正背同图=自翻版(1套版)；正背不同图且联拼为偶数(>=2)=滚翻版(1套版正背同版，双面滚印，
          每套版印次=上机张数x2)；联拼为奇数或单面印=普通正背分开制版(2套版)
机型"不印刷(只算纸)"：封面与内页的机型下拉均可选，只算纸张费用(无印工/版费/过油)，工艺不发生
自动选型：纸张规格/成品开数按开度计算器逻辑(件数+利用率)；封面/内页机型与上机开度默认"自动(最低价)"(印工+纸费合计最低，可手动改)
击凸/模切/UV/覆膜：按开度(对开/四开/八开) max(开机费, 印张x单价)
过油：封面/内页勾选，按同样上机开度的四色机印工计价(印次=张数x2)
单页折页：成品(折后)尺寸x折数->展开尺寸->规格/开数(成品开数可手动填写)；印刷沿用机型每套版计价；
          拼版可行性按**有效印刷面积**排版+内容过得去最大过纸(上机纸按内容实际裁切，v1.9.6)；
          正背同图(自翻版)=一副版双面自翻，印次=上机张数x2；
          折页费 = max(开机费150, 0.05元/张/折 x 折数 x 张数)；压痕费 = max(开机费60, 0.02元/张 x 张数)
          覆膜分单面/双面，双面时覆膜数量=上机张数(正数,不含放数)x2；
          印工/后工序(覆膜/UV/模切/击凸/烫金/扎点线)一律按正数印张计，放数只计入纸费(v1.9.29重大修改)
机型幅面：不写死在引擎里，出厂值随工价表(机型_*_最大过纸/印刷面积)；参数设置-印刷机型 可改，留空=出厂值；引擎校验严格按工价表数值执行
信封报价：选标准型号(2/5/6/7/9号)自动填成品+展开尺寸(展开尺寸可在 参数设置-信封工价 自定义，宽x高)，非标手填展开尺寸；界面手填尺寸优先；
          上机开度全软件统一(自动/对开/三开/四开/六开/八开/十二开/十六开，可手填如"10开"；旧参数"正度六开"写法仍兼容)；纸张/印工与单页折页同一套引擎，单面印刷印次=上机张数；手动联拼以输入为准(仅受印刷面积限制)；
          后工序：烫金(面积阶梯+版费)/模切(按开度阶梯,刀模费手动输入,自带/已有=0)/丝印UV(按开度阶梯)/
          信封粘折=max(手动开机费, 份数x手动单价)取大/带自粘(涂口水胶)/打鸡眼/开天窗贴胶片/粘双面胶(均元每份x数量)/配件(手动金额)
汇总：利润率输入框 + 设计排版费/其他费用手动输入(计入成本)，报价=成本/(1-利润率%)
联单报价：纸张按令(500张/令)采购，联拼数=该开度最大几何拼数；**机型与工费计算与书刊本册一致**
          （版套数=色组折算，每套版印次=上机含放数张数x联数，过机校验content_fit，自动=印工+纸费最低）；
          后道 胶头/包本/封面印字/垫卡纸/配联 勾选计价（全部计入装订）
不干胶（费用分区：材料费/印刷费/后工序费）：印工按机型、放数按机型加放(套版数x每套加放)；
        印刷费按书刊机型每套版计价，单面印刷(印次=上机张数不乘2)，版套数=正面色数/机台色数，机型可自动(最低价)/手动；
        后工序：模切勾选计价(不勾选=不模切；划线 max(50, 张数x0.03)；钢刀=钢刀模(手动)+扎钢刀)；覆膜与烫金工价均沿用书刊本册
开度计算器：大度/正度排版比较，**推荐按利用率最大**（旧版按件数，件数多但利用率低），含排版示意图
客户确认单（F11/工具栏按钮）：把 材质/工艺/成品尺寸/数量/总价 压成一行文字
（如 胶装画册-装订边285X宽210-款式[竖版左翻]-装订[无线胶装]-书脊[自行调整][厚度4MM]-
#封皮-铜版纸250克-双面-彩色-单面哑膜-4P-#内页-铜版纸157克-双面-彩色-传统胶印-40P-
共44P-100本-1款-总价1689元），书刊/折页/联单/信封/不干胶各自生成，弹窗可改、可复制、可存TXT
        内页印色取自实际所排机型(四色机=彩色/双色机=双色/单色机=单色)，机型为"不印刷(只算纸)"才写"不印刷"(v1.9.22修复内页误报不印刷)
        联单确认单：纸张按产品类型(无碳纸联单=无碳复写纸/双胶纸单联单=双胶纸)，不再列"上机X开联拼N"(v1.9.23)
        联单后道工序新增「扎点线」：与书刊本册模切同口径，按开度(对开/四开/八开)取 max(开机费, 印张x印张单价)，
        开度可选 自动(按联单上机开度折算)/对开/四开/八开，单价在 工价参数设置→联单工价 改(v1.9.24)
        联单扎点线新增「点线版费」可勾选项：金额界面直接输入，勾选且>0 才计入成本，
        无需制版/已有版=不勾选或填0；确认单工艺里写「点线版费X元」(v1.9.25)
        联单放数与书刊同口径按机型加放(每套版: 千印内加基数/超出每千印加每千张, 合计=套版数x每套, 不乘联数)；
        全局 纸张放数_张 或 联单_放数_张(>0) 仍可固定覆盖(联单_放数_张 默认0=按机型, v1.9.26)
        联单开切方向选择优先"能过机"的尺寸：同拼数下不再误选细长条方向导致"没有可用机型"误报(v1.9.27)
导出Excel：按固定模板列生成 .xlsx（书刊/折页各一套列），未覆盖费用归入"其它"
布局：四列 uniform 等比例缩放(7:8:8:9)，窗口拉伸/缩小时各列保持比例
"""
import json, math, os, sys, traceback, tkinter as tk
from tkinter import ttk, messagebox, filedialog
from engine import (calc, calc_fold, calc_label, calc_opening,
                    MACHINES, BINDINGS, OPENING_LIST,
                    DEFAULT_PRICES, recommend_product_opening, PAPER_SPECS,
                    ENVELOPE_TYPES)
from tabs_more import MoreTabs
import confirm_sheet

APP_DIR = os.path.dirname(os.path.abspath(sys.argv[0]))
PRICE_FILE = os.path.join(APP_DIR, "工价表.json")
MODIFIED_FILE = os.path.join(APP_DIR, "修改工价表.json")
STATE_FILE = os.path.join(APP_DIR, "上次参数.json")

C_BG = "#eef1f6"; C_HEADER = "#1e3a5f"; C_ACCENT = "#2563eb"
C_CARD = "#ffffff"; C_TEXT = "#1f2937"; C_MUTE = "#8a94a6"; C_LINE = "#e3e8ef"
C_GREEN = "#15803d"; C_MONEY = "#b45309"

XLSM_HEADER = ["客户名称", "品名", "要求", "封面页数", "内页页数", "成品尺寸",
               "数量", "单价", "金额", "封面纸", "封面印工", "装钉",
               "内彩印工", "内彩纸", "内黑印工", "内黑纸",
               "封面膜", "硫酸纸", "扎凹凸", "其它"]


def write_xlsx(path, sheet_name, rows, widths=None):
    """零依赖生成 .xlsx（OpenXML 内联字符串 + 数字），rows 为二维列表，
    第1行加粗表头；widths 为各列宽度(字符)列表"""
    import zipfile
    from xml.sax.saxutils import escape

    def col_letter(i):
        s = ""
        i += 1
        while i:
            i, r = divmod(i - 1, 26)
            s = chr(65 + r) + s
        return s

    srows = []
    for ri, row in enumerate(rows, 1):
        cells = []
        for ci, val in enumerate(row):
            ref = "%s%d" % (col_letter(ci), ri)
            sty = ' s="1"' if ri == 1 else ""
            if val is None or val == "":
                continue
            if isinstance(val, (int, float)) and not isinstance(val, bool):
                cells.append('<c r="%s"%s><v>%s</v></c>' % (ref, sty, val))
            else:
                cells.append('<c r="%s"%s t="inlineStr"><is><t>%s</t></is></c>'
                             % (ref, sty, escape(str(val))))
        srows.append('<row r="%d">%s</row>' % (ri, "".join(cells)))
    cols = ""
    if widths:
        cols = "<cols>%s</cols>" % "".join(
            '<col min="%d" max="%d" width="%g" customWidth="1"/>' % (i + 1, i + 1, w)
            for i, w in enumerate(widths))
    ns = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    parts = {
        "[Content_Types].xml":
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
            '</Types>',
        "_rels/.rels":
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
            '</Relationships>',
        "xl/workbook.xml":
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<workbook xmlns="%s" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            '<sheets><sheet name="%s" sheetId="1" r:id="rId1"/></sheets></workbook>'
            % (ns, escape(sheet_name)),
        "xl/_rels/workbook.xml.rels":
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
            '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
            '</Relationships>',
        "xl/styles.xml":
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<styleSheet xmlns="%s">'
            '<fonts count="2"><font><sz val="11"/><name val="微软雅黑"/></font>'
            '<font><b/><sz val="11"/><name val="微软雅黑"/></font></fonts>'
            '<fills count="2"><fill><patternFill patternType="none"/></fill>'
            '<fill><patternFill patternType="gray125"/></fill></fills>'
            '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
            '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
            '<cellXfs count="2"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
            '<xf numFmtId="0" fontId="1" fillId="0" borderId="0" xfId="0" applyFont="1"/></cellXfs>'
            '</styleSheet>' % ns,
        "xl/worksheets/sheet1.xml":
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<worksheet xmlns="%s">%s<sheetData>%s</sheetData></worksheet>'
            % (ns, cols, "".join(srows)),
    }
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in parts.items():
            z.writestr(name, data)


def load_prices():
    p = dict(DEFAULT_PRICES)
    # v1.9.31 起统一为单一 工价表.json；旧版 修改工价表.json 若存在仍生效，
    # 并在启动时自动把合并结果写回 工价表.json、旧文件改名备份
    legacy = os.path.exists(MODIFIED_FILE)
    for f in (PRICE_FILE, MODIFIED_FILE):
        if os.path.exists(f):
            try:
                p.update(json.load(open(f, encoding="utf-8")))
            except Exception:
                pass
    if legacy:
        try:
            json.dump(p, open(PRICE_FILE, "w", encoding="utf-8"),
                      ensure_ascii=False, indent=2)
            os.replace(MODIFIED_FILE, MODIFIED_FILE + ".已合并.bak")
        except Exception:
            pass
    for k in ("折页_每千张", "压痕_每千张"):     # v1.8.2 起改 每折每张/每张 单价，旧键弃用
        p.pop(k, None)
    return p


class App(MoreTabs):
    def __init__(self, root):
        self.root = root
        root.title("风行印务印刷报价小秘书 v1.9.36")
        root.geometry("1280x780")
        root.configure(bg=C_BG)
        self.prices = load_prices()
        self.v = {}
        self._auto_lay = {}
        self._auto_sets = {}
        self._auto_sel = {}   # 规格/开数/机型/开度 的"上次自动值"（自动刷新判据）
        self.last = None
        self.f_last = None
        self.ready = False
        self._menu()
        self._head()
        self._body()
        self.ready = True
        self._load_state()          # 恢复上次关闭时的全部参数
        root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.update()
        self.update_fold()

    def _on_close(self):
        self._save_state()
        self.root.destroy()

    # ================= 参数自动存储 / 恢复 =================
    def _save_state(self):
        try:
            st = {}
            for k, var in self.v.items():
                try:
                    st[k] = var.get()
                except Exception:
                    pass
            try:
                st["_geometry"] = self.root.winfo_geometry()
            except Exception:
                pass
            json.dump(st, open(STATE_FILE, "w", encoding="utf-8"),
                      ensure_ascii=False, indent=1)
        except Exception:
            pass

    def _load_state(self):
        try:
            st = json.load(open(STATE_FILE, encoding="utf-8"))
        except Exception:
            return
        if not isinstance(st, dict):
            return
        for k, val in st.items():
            if k == "_geometry":
                continue
            var = self.v.get(k)
            if var is None:
                continue
            try:
                if isinstance(val, bool):
                    var.set(bool(val))
                else:
                    var.set(str(val))
            except Exception:
                pass
        # 恢复的联拼/版套数值记为"上次自动值"：仍可被自动刷新，避免改P数后沿用旧值
        for key in ("c_layouts", "g1_layouts", "g2_layouts", "f_layouts",
                    "e_layouts"):
            val = str(st.get(key, "") or "").strip()
            if val and key in self.v:
                self._auto_lay["c" if key == "c_layouts" else
                               ("f" if key == "f_layouts" else
                                ("e" if key == "e_layouts" else key))] = val
        for key in ("g1_sets", "g2_sets"):
            val = str(st.get(key, "") or "").strip()
            if val and key in self.v:
                self._auto_sets[key] = val
        # 恢复的规格/开数/机型/开度记为"上次自动值"：仍可被自动刷新
        for key in ("spec", "kai_disp", "c_mach", "c_kai",
                    "g1_mach", "g2_mach", "g1_opening", "g2_opening",
                    "f_spec", "f_kai", "f_mach", "f_opening"):
            val = st.get(key)
            if val is None or key not in self.v:
                continue
            if str(val) in ("自动(推荐)", "自动(最低价)", "自动", ""):
                continue
            self._auto_sel[key] = val
        geo = st.get("_geometry")
        if geo:
            try:
                self.root.geometry(geo)
            except Exception:
                pass

    # ================= 菜单栏 =================
    def _menu(self):
        mb = tk.Menu(self.root)
        m_q = tk.Menu(mb, tearoff=0)
        m_q.add_command(label="计算报价", command=self._recalc, accelerator="F9")
        m_q.add_command(label="复制报价单", command=self.copy_quote_any, accelerator="F10")
        m_q.add_command(label="客户确认单（发客户）…", command=self.confirm_sheet_any,
                        accelerator="F11")
        m_q.add_command(label="导出Excel报价表…", command=self.export_excel_any)
        m_q.add_command(label="保存默认工价", command=self.save_prices)
        m_q.add_separator()
        m_q.add_command(label="退出", command=self.root.destroy)
        mb.add_cascade(label="报价", menu=m_q)

        m_c = tk.Menu(mb, tearoff=0)
        for tab in ("印刷机型", "装订工价", "工艺工价", "版费",
                    "标准信封展开尺寸", "内页拼版参数",
                    "联单工价", "不干胶工价", "汇总参数"):
            m_c.add_command(label=tab + "…",
                            command=lambda t=tab: self.open_settings(t))
        m_c.add_separator()
        m_c.add_command(label="导出工价…", command=self.export_prices)
        m_c.add_command(label="导入工价…", command=self.import_prices)
        mb.add_cascade(label="工价参数设置", menu=m_c)
        self.root.config(menu=mb)
        self.root.bind("<F9>", lambda e: self._recalc())
        self.root.bind("<F10>", lambda e: self.copy_quote_any())
        self.root.bind("<F11>", lambda e: self.confirm_sheet_any())

    # ================= 顶栏 + 按钮 =================
    def _head(self):
        head = tk.Frame(self.root, bg=C_HEADER)
        head.pack(fill="x")
        tk.Label(head, text="风行印务印刷报价小秘书", bg=C_HEADER, fg="white",
                 font=("微软雅黑", 13, "bold")).pack(side="left", padx=16, pady=8)
        tk.Label(head, text="书刊本册 ｜ 单页折页 ｜ 联单 ｜ 不干胶 ｜ 开度计算 ｜ 工价在“工价参数设置”中改，保存默认工价→工价表.json",
                 bg=C_HEADER, fg="#c7d4e8", font=("微软雅黑", 9)).pack(side="left", padx=8)

        bar = tk.Frame(self.root, bg="#f5f7fb")
        bar.pack(fill="x")
        for text, cmd, color in (("计算报价", self._recalc, C_ACCENT),
                                 ("复制报价单", self.copy_quote_any, C_GREEN),
                                 ("客户确认单", self.confirm_sheet_any, "#7c3aed"),
                                 ("保存默认工价", self.save_prices, "#64748b")):
            tk.Button(bar, text=text, command=cmd, bg=color, fg="white",
                      relief="flat", font=("微软雅黑", 10, "bold"),
                      width=12, padx=6, pady=2, cursor="hand2").pack(
                side="left", padx=8, pady=6)
        self.save_tip = tk.Label(bar, text="", bg="#f5f7fb", fg=C_GREEN,
                                 font=("微软雅黑", 9))
        self.save_tip.pack(side="left", padx=6)

    # ================= 控件工具 =================
    def _card(self, parent, title, expand=False):
        outer = tk.Frame(parent, bg=C_BG)
        outer.pack(fill="both" if expand else "x", expand=expand, padx=2, pady=4)
        card = tk.Frame(outer, bg=C_CARD, highlightthickness=1,
                        highlightbackground=C_LINE)
        card.pack(fill="both", expand=True)
        tk.Label(card, text=title, bg=C_CARD, fg=C_ACCENT,
                 font=("微软雅黑", 10, "bold"), anchor="w").pack(
            fill="x", padx=10, pady=(8, 2))
        return outer, card

    def _row(self, parent, label, key, default="", width=7, lab_w=11):
        f = tk.Frame(parent, bg=parent["bg"])
        f.pack(anchor="w", pady=1, fill="x")
        tk.Label(f, text=label, width=lab_w, anchor="e", bg=parent["bg"],
                 fg=C_TEXT, font=("微软雅黑", 9)).pack(side="left", padx=(0, 4))
        var = tk.StringVar(value=str(default))
        self.v[key] = var
        e = tk.Entry(f, textvariable=var, width=width, justify="center",
                     relief="solid", bd=1, font=("微软雅黑", 9))
        e.pack(side="left", ipady=2)
        e.bind("<KeyRelease>", lambda _e: self._recalc())
        return f

    def _combo(self, parent, label, key, values, default="", width=10, lab_w=11,
               editable=False):
        f = tk.Frame(parent, bg=parent["bg"])
        f.pack(anchor="w", pady=1, fill="x")
        tk.Label(f, text=label, width=lab_w, anchor="e", bg=parent["bg"],
                 fg=C_TEXT, font=("微软雅黑", 9)).pack(side="left", padx=(0, 4))
        var = tk.StringVar(value=str(default))
        self.v[key] = var
        c = ttk.Combobox(f, textvariable=var, values=[str(x) for x in values],
                         width=width,
                         state=("normal" if editable else "readonly"),
                         font=("微软雅黑", 9))
        c.pack(side="left")
        c.bind("<<ComboboxSelected>>", lambda _e: self._recalc())
        if editable:                      # 手动填写同样触发重算
            c.bind("<KeyRelease>", lambda _e: self._recalc())
        return c

    def _chk(self, parent, key, text, default=False, cmd=None):
        var = tk.BooleanVar(value=default)
        self.v[key] = var
        ck = tk.Checkbutton(parent, text=text, variable=var, bg=parent["bg"],
                            fg=C_TEXT, font=("微软雅黑", 9),
                            command=lambda: (cmd() if cmd else None, self._recalc()))
        ck.pack(side="left")
        return ck

    def _wrap_fit(self, w, pad=18):
        """提示文字随卡片实际宽度自动换行（自动折成多行），避免显示不全"""
        w.bind("<Configure>", lambda _e: w.config(
            wraplength=max(120, w.winfo_width() - pad)))

    # ================= 主体（书刊本册 / 单页折页 双标签页） =================
    def _body(self):
        self.nb = ttk.Notebook(self.root)
        self.nb.pack(fill="both", expand=True)
        self.tab_book = tk.Frame(self.nb, bg=C_BG)
        self.nb.add(self.tab_book, text="   书刊本册   ")
        body = tk.Frame(self.tab_book, bg=C_BG)
        body.pack(fill="both", expand=True)
        # 列宽加权：左侧输入列收窄，报价明细列加宽；
        # uniform 令四列严格按 7:8:8:9 等比例缩放（窗口拉大/缩小比例恒定）
        for i, wt in ((0, 7), (1, 8), (2, 8), (3, 9)):
            body.columnconfigure(i, weight=wt, uniform="cols")
        body.rowconfigure(0, weight=1)

        # ---- 第1列：基本信息 + 装订 ----
        col1 = tk.Frame(body, bg=C_BG)
        col1.grid(row=0, column=0, sticky="nsew", padx=(6, 2), pady=6)
        _, c = self._card(col1, "① 基本信息")
        self._row(c, "客户名称", "cust", "示例客户", 10)
        self._row(c, "品名", "name", "工作手册", 10)
        self._row(c, "成品宽(mm)", "w", 210)
        self._row(c, "成品高(mm)", "h", 285)
        self._row(c, "订单数量(本)", "qty", 1000, 8, 12)
        self._combo(c, "纸张规格", "spec",
                    ["自动(推荐)", "大度", "正度"], "自动(推荐)", 10)
        self._combo(c, "成品开数", "kai_disp",
                    ["自动", 2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64], "自动", 8)
        self.kai_rec = tk.Label(c, text="", bg="#ecfdf5", fg=C_GREEN,
                                font=("微软雅黑", 8), justify="left")
        self.kai_rec.pack(anchor="w", padx=10, pady=2, fill="x")
        self._wrap_fit(self.kai_rec)

        _, c2 = self._card(col1, "④ 装订 / 汇总")
        self._combo(c2, "装订方式", "bind", [b["name"] for b in BINDINGS],
                    BINDINGS[1]["name"], 10)
        self._row(c2, "每帖页数", "bind_pp", BINDINGS[1]["pp"])
        self.tie_lab = tk.Label(c2, text="", bg="#ecfdf5", fg=C_GREEN,
                                font=("微软雅黑", 8))
        self.tie_lab.pack(anchor="w", padx=10, pady=2)
        self._row(c2, "利润率 %", "rate", self.prices.get("利润率", 10), 6, 12)
        self._row(c2, "设计排版费", "design_fee", 0, 8, 12)
        self._row(c2, "其他费用", "other_fee", 0, 8, 12)

        # ---- 第2列：内页1 / 内页2 ----
        col2 = tk.Frame(body, bg=C_BG)
        col2.grid(row=0, column=1, sticky="nsew", padx=2, pady=6)
        self._inner_group(col2, 1, "黑白页", True)
        self._inner_group(col2, 2, "彩页", False)

        # ---- 第3列：封面 + 工艺 ----
        col3 = tk.Frame(body, bg=C_BG)
        col3.grid(row=0, column=2, sticky="nsew", padx=2, pady=6)
        _, c5 = self._card(col3, "③ 封面（可取消=无封面）")
        ctop = tk.Frame(c5, bg=C_CARD)
        ctop.pack(anchor="w", pady=1, fill="x")
        self._chk(ctop, "has_cover", "含封面（取消勾选=无封面，封面不参与计价）",
                  True)
        self._row(c5, "封面材料", "c_mat", "250g铜版纸", 10)
        self._row(c5, "封面P数", "cp", 4, 6)
        self._combo(c5, "成品方向", "orient", ["竖式", "横式"], "竖式", 6, 11)
        self._combo(c5, "胶位", "glue", ["胶左", "胶头"], "胶左", 6, 11)
        self.cover_lab = tk.Label(c5, text="", bg="#ecfdf5", fg=C_GREEN,
                                  font=("微软雅黑", 8), justify="left")
        self.cover_lab.pack(anchor="w", padx=8, pady=1, fill="x")
        self._wrap_fit(self.cover_lab)
        self._row(c5, "克重 g/m²", "cg", 250)
        self._row(c5, "吨价 元/吨", "c_price", 8000, 8)
        self._combo(c5, "机型", "c_mach",
                    ["自动(最低价)", "不印刷(只算纸)"] + [m["name"] for m in MACHINES],
                    "自动(最低价)", 11)
        self._combo(c5, "正面色数", "c_fc", [0, 1, 2, 4], 4, 5)
        self._combo(c5, "背面色数", "c_bc", [0, 1, 2, 4], 4, 5)
        self._combo(c5, "纸张规格", "c_spec",
                    ["自动(跟随全书)", "大度", "正度"], "自动(跟随全书)", 12, 10)
        self._combo(c5, "上机开度", "c_kai", OPENING_LIST, "自动", 8, 12,
                    editable=True)
        self._row(c5, "联拼数(空=自动)", "c_layouts", "", 7, 16)
        fo = tk.Frame(c5, bg=C_CARD)
        fo.pack(anchor="w", pady=1, fill="x")
        tk.Label(fo, text="过油", width=8, anchor="e", bg=C_CARD,
                 fg=C_TEXT, font=("微软雅黑", 9)).pack(side="left", padx=(0, 4))
        self._chk(fo, "c_oil", "过油(按同开度四色机印工计价)")

        _, c6 = self._card(col3, "封面工艺（版费手动输入，另算）")
        grid = tk.Frame(c6, bg=C_CARD)
        grid.pack(fill="x", padx=6, pady=4)

        def gchk(r, c, key, text, default=False):
            var = tk.BooleanVar(value=default)
            self.v[key] = var
            tk.Checkbutton(grid, text=text, variable=var, bg=C_CARD,
                           fg=C_TEXT, font=("微软雅黑", 9),
                           command=self._recalc).grid(row=r, column=c,
                                                     sticky="w", padx=(4, 2), pady=3)

        def glab(r, c, text):
            tk.Label(grid, text=text, bg=C_CARD, fg=C_MUTE,
                     font=("微软雅黑", 8)).grid(row=r, column=c, sticky="e",
                                               padx=(6, 2))

        def gent(r, c, key, default, width=6):
            var = tk.StringVar(value=str(default))
            self.v[key] = var
            e = tk.Entry(grid, textvariable=var, width=width, justify="center",
                         relief="solid", bd=1, font=("微软雅黑", 9))
            e.grid(row=r, column=c, sticky="w", pady=1, ipady=2)
            e.bind("<KeyRelease>", lambda _e: self._recalc())

        def gcombo(r, c, key, values, default, width=7):
            var = tk.StringVar(value=str(default))
            self.v[key] = var
            cb = ttk.Combobox(grid, textvariable=var,
                              values=[str(x) for x in values], width=width,
                              state="readonly", font=("微软雅黑", 9))
            cb.grid(row=r, column=c, sticky="w", pady=1)
            cb.bind("<<ComboboxSelected>>", lambda _e: self._recalc())

        # 第0列统一放勾选框，各工艺纵向对齐
        gchk(0, 0, "p_film", "覆膜")
        glab(0, 1, "开度");  gcombo(0, 2, "film_kai", ["对开", "四开", "八开"], "对开")
        glab(0, 3, "膜");    gcombo(0, 4, "film_type", ["亮膜", "哑膜"], "亮膜")

        gchk(1, 0, "p_uv", "丝印UV")
        glab(1, 1, "开度");  gcombo(1, 2, "uv_kai", ["对开", "四开", "八开"], "对开")

        gchk(2, 0, "p_foil", "烫金")
        glab(2, 1, "版长");  gent(2, 2, "foil_l", 60, 4)
        glab(2, 3, "版宽");  gent(2, 4, "foil_w", 40, 4)
        glab(2, 5, "次/张");  gent(2, 6, "foil_n", 1, 3)
        glab(3, 1, "烫金版费"); gent(3, 2, "foil_plate", self.prices["版费_烫金版"], 6)

        gchk(4, 0, "p_emb", "击凸")
        glab(4, 1, "开度");  gcombo(4, 2, "emb_kai", ["对开", "四开", "八开"], "对开")
        glab(4, 3, "击凸版费"); gent(4, 4, "emb_plate", self.prices["版费_击凸版"], 6)

        gchk(5, 0, "p_die", "模切")
        glab(5, 1, "开度");  gcombo(5, 2, "die_kai", ["对开", "四开", "八开"], "对开")
        glab(5, 3, "模切版费"); gent(5, 4, "die_plate", self.prices["版费_模切版"], 6)

        # ---- 第4列：明细 + 报价 ----
        col4 = tk.Frame(body, bg=C_BG)
        col4.grid(row=0, column=3, sticky="nsew", padx=(2, 6), pady=6)
        _, c7 = self._card(col4, "报价明细（实时计算）", expand=True)
        self.detail = tk.Text(c7, font=("Consolas", 9), bg="white", relief="flat",
                              wrap="char", state="disabled")
        self.detail.pack(fill="both", expand=True, padx=6, pady=4)
        big = tk.Frame(col4, bg="#eff6ff", highlightthickness=1,
                       highlightbackground="#bfdbfe")
        big.pack(fill="x", pady=(0, 4))
        self.lbl_cost = tk.Label(big, text="成本合计 -", bg="#eff6ff", fg=C_TEXT,
                                 font=("微软雅黑", 10, "bold"), anchor="w")
        self.lbl_cost.pack(fill="x", padx=12, pady=(8, 0))
        self.lbl_total = tk.Label(big, text="报价 -", bg="#eff6ff", fg=C_ACCENT,
                                  font=("微软雅黑", 16, "bold"), anchor="w")
        self.lbl_total.pack(fill="x", padx=12)
        self.lbl_unit = tk.Label(big, text="单本价 -", bg="#eff6ff", fg=C_MONEY,
                                 font=("微软雅黑", 12, "bold"), anchor="w")
        self.lbl_unit.pack(fill="x", padx=12, pady=(0, 8))

        self._tab_fold()
        self._tab_lian()
        self._tab_envelope()
        self._tab_label()
        self._tab_opening()
        self.nb.bind("<<NotebookTabChanged>>", lambda _e: self._recalc())

    # ================= 标签页分发 =================
    def _tab(self):
        try:
            return self.nb.index("current")
        except Exception:
            return 0

    def _recalc(self):
        if not getattr(self, "ready", False):
            return
        t = self._tab()
        if t == 1:
            self.update_fold()
        elif t == 2:
            self.update_lian()
        elif t == 3:
            self.update_envelope()
        elif t == 4:
            self.update_label()
        elif t == 5:
            self.update_opening()
        else:
            self.update()

    def copy_quote_any(self):
        t = self._tab()
        if t == 1:
            self.copy_fold()
        elif t == 2:
            self.copy_lian()
        elif t == 3:
            self.copy_envelope()
        elif t == 4:
            self.copy_label()
        elif t == 5:
            messagebox.showinfo("复制报价单", "开度计算器页签无报价单，"
                                "可查看右上「方案比较」与示意图")
        else:
            self.copy_quote()

    def export_excel_any(self):
        t = self._tab()
        if t == 1:
            self.export_excel_fold()
        elif t in (2, 3, 4):
            self.export_excel_simple()
        else:
            self.export_excel()

    # ================= 客户确认单（材质/工艺/尺寸/数量 一行式摘要） =================
    def confirm_sheet_any(self):
        """按当前页签生成一行式客户确认单，弹窗可改、可复制、可存TXT"""
        t = self._tab()
        if t == 5:
            messagebox.showinfo("客户确认单", "开度计算器页签没有报价，"
                                "请切到 书刊本册/单页折页/联单/信封/不干胶 页签再导出")
            return
        try:
            s = {}
            for k, var in self.v.items():
                try:
                    s[k] = var.get()
                except Exception:
                    s[k] = ""
            if t == 0:
                r, inp = self.last, self._collect()
            elif t == 1:
                r, inp = self.f_last, self._collect_fold()
            elif t == 2:
                r, inp = self.l_last, self._collect_lian()
            elif t == 3:
                r, inp = self.e_last, self._collect_envelope()
            else:
                r, inp = self.n_last, self._collect_label()
            if not r or r.get("error"):
                messagebox.showwarning("客户确认单",
                                       "暂无可导出的报价结果，请先点「计算报价」")
                return
            text = confirm_sheet.build(t, s, inp, r, self.prices)
        except Exception:
            messagebox.showerror("客户确认单", traceback.format_exc(limit=2))
            return
        if not text:
            messagebox.showwarning("客户确认单", "当前页签暂不支持客户确认单")
            return
        self._show_confirm(text)

    def _show_confirm(self, text):
        """确认单预览窗口：文字可直接改，复制到剪贴板或存 .txt"""
        win = tk.Toplevel(self.root)
        win.title("客户确认单（发客户前可修改）")
        win.configure(bg=C_BG)
        win.transient(self.root)
        win.grab_set()
        w, h = 1000, 300
        x = self.root.winfo_rootx() + max(0, (self.root.winfo_width() - w) // 2)
        y = self.root.winfo_rooty() + max(0, (self.root.winfo_height() - h) // 3)
        win.geometry("%dx%d+%d+%d" % (w, h, x, y))
        tk.Label(win, text="客户确认单（材质 / 工艺 / 成品尺寸 / 数量 / 总价）",
                 bg=C_BG, fg=C_TEXT, font=("微软雅黑", 10, "bold")).pack(
            anchor="w", padx=12, pady=(10, 2))
        tk.Label(win, text="下面文字可直接修改（如改款式、书脊厚度、数量），改好点复制或保存即可发客户",
                 bg=C_BG, fg=C_MUTE, font=("微软雅黑", 8)).pack(anchor="w", padx=12)
        box = tk.Frame(win, bg=C_BG)
        box.pack(fill="both", expand=True, padx=12, pady=6)
        txt = tk.Text(box, height=6, wrap="word", font=("微软雅黑", 10),
                      bg="white", relief="solid", bd=1)
        txt.pack(fill="both", expand=True)
        txt.insert("1.0", text)
        txt.focus_set()

        bar = tk.Frame(win, bg=C_BG)
        bar.pack(fill="x", padx=12, pady=(0, 10))

        def _value():
            return txt.get("1.0", "end").strip()

        def copy():
            v = _value()
            win.clipboard_clear()
            win.clipboard_append(v)
            tip.config(text="已复制 %d 字到剪贴板" % len(v))

        def save():
            v = _value()
            head = v.split("-")[0][:20] or "客户确认单"
            default = "客户确认单_%s_%s.txt" % (head, self._today())
            path = filedialog.asksaveasfilename(
                parent=win, title="保存客户确认单", defaultextension=".txt",
                initialfile=default, filetypes=[("文本文件", "*.txt")])
            if not path:
                return
            try:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(v + "\n")
            except Exception:
                messagebox.showerror("保存客户确认单", traceback.format_exc(limit=1),
                                     parent=win)
                return
            tip.config(text="已保存：%s" % os.path.basename(path))

        for text_, cmd_, color_ in (("复制到剪贴板", copy, C_GREEN),
                                    ("保存为TXT…", save, C_ACCENT)):
            tk.Button(bar, text=text_, command=cmd_, bg=color_, fg="white",
                      relief="flat", font=("微软雅黑", 10, "bold"), width=12,
                      pady=3, cursor="hand2").pack(side="left", padx=(0, 8))
        tk.Button(bar, text="关闭", command=win.destroy, bg="#64748b", fg="white",
                  relief="flat", font=("微软雅黑", 10), width=8, pady=3,
                  cursor="hand2").pack(side="right")
        tip = tk.Label(bar, text="", bg=C_BG, fg=C_GREEN, font=("微软雅黑", 9))
        tip.pack(side="left", padx=8)

    @staticmethod
    def _today():
        import datetime
        return datetime.date.today().strftime("%Y%m%d")

    # ================= ② 单页折页 标签页 =================
    def _tab_fold(self):
        tab = tk.Frame(self.nb, bg=C_BG)
        self.nb.add(tab, text="   单页折页   ")
        self.tab_fold = tab
        for i, wt in ((0, 10), (1, 10), (2, 13)):
            tab.columnconfigure(i, weight=wt, uniform="fold")
        tab.rowconfigure(0, weight=1)

        # ---- 第1列：基本信息 ----
        col1 = tk.Frame(tab, bg=C_BG)
        col1.grid(row=0, column=0, sticky="nsew", padx=(6, 2), pady=6)
        _, c = self._card(col1, "① 基本信息")
        self._row(c, "客户名称", "f_cust", "示例客户", 10)
        self._row(c, "品名", "f_name", "宣传单(三折)", 10)
        self._row(c, "成品宽(mm)", "f_w", 210)
        self._row(c, "成品高(mm)", "f_h", 285)
        self._combo(c, "折数", "f_folds", [1, 2, 3, 4], 3, 6)
        self._combo(c, "折向", "f_dir", ["横向折", "纵向折"], "横向折", 8)
        self._row(c, "数量(份)", "f_qty", 1000, 8, 12)
        self._combo(c, "成品开数", "f_kai",
                    ["自动", 2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64], "自动", 8,
                    editable=True)      # 可直接手动填写（如 5、10、20、28…）
        self.f_rec = tk.Label(c, text="", bg="#ecfdf5", fg=C_GREEN,
                              font=("微软雅黑", 8), justify="left")
        self.f_rec.pack(anchor="w", padx=10, pady=2, fill="x")
        self._wrap_fit(self.f_rec)

        # ---- 第2列：印刷纸张 + 后道 + 汇总 ----
        col2 = tk.Frame(tab, bg=C_BG)
        col2.grid(row=0, column=1, sticky="nsew", padx=2, pady=6)
        _, c2 = self._card(col2, "② 印刷 / 纸张")
        self._row(c2, "纸张类型", "f_type", "铜版纸", 8, 12)
        self._row(c2, "克重 g/m²", "f_g", 157, 6, 12)
        self._row(c2, "吨价 元/吨", "f_price", 7000, 8, 12)
        self._combo(c2, "正面色数", "f_fc", [0, 1, 2, 4], 4, 5)
        self._combo(c2, "背面色数", "f_bc", [0, 1, 2, 4], 0, 5)
        self._combo(c2, "机型", "f_mach",
                    ["自动(最低价)"] + [m["name"] for m in MACHINES],
                    "自动(最低价)", 11, 12)
        self._combo(c2, "纸张规格", "f_spec",
                    ["自动(推荐)", "大度", "正度"], "自动(推荐)", 10)
        self._combo(c2, "上机开度", "f_opening", OPENING_LIST, "自动", 8, 12,
                    editable=True)
        self._row(c2, "联拼(空=自动)", "f_layouts", "", 6, 14)
        fc = tk.Frame(c2, bg=C_CARD)
        fc.pack(anchor="w", pady=1, fill="x")
        tk.Label(fc, text="", width=14, bg=C_CARD).pack(side="left")
        self._chk(fc, "f_flip", "正背同图(自翻版)")
        self.f_info = tk.Label(c2, text="", bg="#ecfdf5", fg=C_GREEN,
                               font=("微软雅黑", 8), justify="left")
        self.f_info.pack(anchor="w", padx=8, pady=2, fill="x")
        self._wrap_fit(self.f_info)

        _, c3 = self._card(col2, "③ 折页与后道")
        gf = tk.Frame(c3, bg=C_CARD)
        gf.pack(anchor="w", fill="x", padx=6, pady=2)
        self._chk(gf, "f_crease", "压痕(折数-1道)")
        self._chk(gf, "f_oil", "过油")
        self._chk(gf, "f_film", "覆膜")
        gf2 = tk.Frame(c3, bg=C_CARD)
        gf2.pack(anchor="w", fill="x", padx=6, pady=1)
        tk.Label(gf2, text="覆膜开度", bg=C_CARD, fg=C_MUTE,
                 font=("微软雅黑", 8)).pack(side="left", padx=(4, 2))
        v = tk.StringVar(value="对开")
        self.v["f_film_kai"] = v
        cb = ttk.Combobox(gf2, textvariable=v, values=["对开", "四开", "八开"],
                          width=6, state="readonly", font=("微软雅黑", 9))
        cb.pack(side="left")
        cb.bind("<<ComboboxSelected>>", lambda _e: self._recalc())
        tk.Label(gf2, text="膜", bg=C_CARD, fg=C_MUTE,
                 font=("微软雅黑", 8)).pack(side="left", padx=(8, 2))
        v2 = tk.StringVar(value="亮膜")
        self.v["f_film_type"] = v2
        cb2 = ttk.Combobox(gf2, textvariable=v2, values=["亮膜", "哑膜"],
                           width=5, state="readonly", font=("微软雅黑", 9))
        cb2.pack(side="left")
        cb2.bind("<<ComboboxSelected>>", lambda _e: self._recalc())
        tk.Label(gf2, text="面", bg=C_CARD, fg=C_MUTE,
                 font=("微软雅黑", 8)).pack(side="left", padx=(8, 2))
        v3 = tk.StringVar(value="单面")
        self.v["f_film_sides"] = v3
        cb3 = ttk.Combobox(gf2, textvariable=v3, values=["单面", "双面"],
                           width=5, state="readonly", font=("微软雅黑", 9))
        cb3.pack(side="left")
        cb3.bind("<<ComboboxSelected>>", lambda _e: self._recalc())

        _, c4 = self._card(col2, "④ 汇总")
        self._row(c4, "设计排版费", "f_design", 0, 8, 12)
        self._row(c4, "其他费用", "f_other", 0, 8, 12)
        self._row(c4, "利润率 %", "f_rate", self.prices.get("利润率", 10), 6, 12)

        # ---- 第3列：明细 + 报价 ----
        col3 = tk.Frame(tab, bg=C_BG)
        col3.grid(row=0, column=2, sticky="nsew", padx=(2, 6), pady=6)
        _, c5 = self._card(col3, "报价明细（实时计算）", expand=True)
        self.f_detail = tk.Text(c5, font=("Consolas", 9), bg="white",
                                relief="flat", wrap="char", state="disabled")
        self.f_detail.pack(fill="both", expand=True, padx=6, pady=4)
        big = tk.Frame(col3, bg="#eff6ff", highlightthickness=1,
                       highlightbackground="#bfdbfe")
        big.pack(fill="x", pady=(0, 4))
        self.f_cost = tk.Label(big, text="成本合计 -", bg="#eff6ff", fg=C_TEXT,
                               font=("微软雅黑", 10, "bold"), anchor="w")
        self.f_cost.pack(fill="x", padx=12, pady=(8, 0))
        self.f_total = tk.Label(big, text="报价 -", bg="#eff6ff", fg=C_ACCENT,
                                font=("微软雅黑", 16, "bold"), anchor="w")
        self.f_total.pack(fill="x", padx=12)
        self.f_unit = tk.Label(big, text="单价 -", bg="#eff6ff", fg=C_MONEY,
                               font=("微软雅黑", 12, "bold"), anchor="w")
        self.f_unit.pack(fill="x", padx=12, pady=(0, 8))

    # ================= 内页分组 =================
    def _inner_group(self, col, gi, default_name, on):
        _, card = self._card(col, "② 内页%d" % gi)
        head = tk.Frame(card, bg=C_CARD)
        head.pack(fill="x", pady=2)
        self._chk(head, "g%d_on" % gi, "启用", on)
        tk.Label(head, text="备注", bg=C_CARD, fg=C_MUTE,
                 font=("微软雅黑", 9)).pack(side="left", padx=(8, 2))
        var = tk.StringVar(value=default_name)
        self.v["g%d_name" % gi] = var
        e = tk.Entry(head, textvariable=var, width=8, relief="solid", bd=1,
                     font=("微软雅黑", 9))
        e.pack(side="left", ipady=2)
        e.bind("<KeyRelease>", lambda _e: self._recalc())

        note = tk.Label(card, text="", bg="#f0f7ff", fg="#1d4ed8",
                        font=("微软雅黑", 8), anchor="w", justify="left")
        note.pack(fill="x", padx=8, pady=(4, 0))
        self._wrap_fit(note)
        setattr(self, "g%d_note" % gi, note)

        fields = tk.Frame(card, bg="#f0f7ff", highlightthickness=1,
                          highlightbackground="#bfdbfe")
        fields.pack(fill="x", pady=3)
        setattr(self, "g%d_fields" % gi, fields)
        self._row(fields, "内页P数", "g%d_p" % gi, 64 if gi == 1 else 16, 6, 12)
        self._row(fields, "纸张类型", "g%d_type" % gi, "胶版纸", 8, 12)
        self._row(fields, "克重 g/m²", "g%d_g" % gi, 70, 6, 12)
        self._row(fields, "吨价 元/吨", "g%d_price" % gi, 6000, 7, 12)
        self._combo(fields, "纸张规格", "g%d_spec" % gi,
                    ["自动(跟随全书)", "大度", "正度"], "自动(跟随全书)", 12, 10)
        self._combo(fields, "上机开度", "g%d_opening" % gi, OPENING_LIST, "自动",
                    8, 12, editable=True)
        self._row(fields, "联拼(空=自动)", "g%d_layouts" % gi, "", 6, 14)
        self._row(fields, "版套数(空=自动)", "g%d_sets" % gi, "", 8, 16)
        fo = tk.Frame(fields, bg="#f0f7ff")
        fo.pack(anchor="w", pady=1, fill="x")
        tk.Label(fo, text="过油", width=16, anchor="e", bg="#f0f7ff",
                 fg=C_TEXT, font=("微软雅黑", 9)).pack(side="left", padx=(0, 4))
        self._chk(fo, "g%d_oil" % gi, "过油(按同开度四色机印工计价)")
        self._combo(fields, "印刷机型", "g%d_mach" % gi,
                    ["自动(最低价)", "不印刷(只算纸)"] + [m["name"] for m in MACHINES],
                    "自动(最低价)", 11, 12)
        lab = tk.Label(fields, text="", bg="#f0f7ff", fg=C_GREEN,
                       font=("微软雅黑", 8), justify="left")
        lab.pack(anchor="w", padx=8, pady=2, fill="x")
        self._wrap_fit(lab)
        setattr(self, "g%d_lab" % gi, lab)
        note.config(text="各组单独计价：联拼几何自动(可改)；版套数手动输入(空=自动推荐)；"
                         "每套版印次=本数xP数/每套版拼P数/版套数；"
                         "总印次=本数xP数/每面拼P(与版套数无关)；机型幅面自动校验")

    # ================= 参数设置窗口 =================
    def _settings_fields(self):
        F = []
        # 全局纸张放数：全软件统一（书刊/折页/联单/信封），留空=按各机型加放
        F += [("印刷机型", "纸张放数_张", None,
               "纸张放数 千印内(张/套版，全局；空=按机型)"),
              ("印刷机型", "纸张放数_每千张", None,
               "纸张放数 每超千印再加(张/套版，全局；空=按机型)")]
        for m in MACHINES:
            nm = m["name"]
            F += [("印刷机型", "机型_%s_开机费" % nm, None, nm + " 开机费(每套版)"),
                  ("印刷机型", "机型_%s_千印" % nm, None, nm + " 千印单价(元/千印)"),
                  ("印刷机型", "机型_%s_加放千印内" % nm, None, nm + " 加放印张(千印内/套版)"),
                  ("印刷机型", "机型_%s_加放每千印" % nm, None, nm + " 加放印张(每超千印/套版)"),
                  ("印刷机型", "机型_%s_最大过纸" % nm, None, nm + " 最大过纸mm(宽x高)"),
                  ("印刷机型", "机型_%s_印刷面积" % nm, None, nm + " 有效印刷面积mm(宽x高)")]
            if m.get("mode") == "flat":
                F += [("印刷机型", "机型_%s_门槛印次" % nm, None,
                       nm + " 按开机费门槛印次")]
        for nm, (_cw, _ch, dw, dh) in ENVELOPE_TYPES.items():
            F += [("标准信封展开尺寸", "信封_展开_%s" % nm, "w",
                   "%s 展开 宽mm(留空=默认%g)" % (nm, dw)),
                  ("标准信封展开尺寸", "信封_展开_%s" % nm, "h",
                   "%s 展开 高mm(留空=默认%g)" % (nm, dh))]
        for b in BINDINGS:
            F += [("装订工价", "装订_%s_每帖页数" % b["name"], None, b["name"] + " 每帖页数"),
                  ("装订工价", "装订_%s_开机费" % b["name"], None, b["name"] + " 开机费"),
                  ("装订工价", "装订_%s_每帖单价" % b["name"], None, b["name"] + " 每帖单价"),
                  ("装订工价", "装订_%s_单本起步价" % b["name"], None, b["name"] + " 单本起步价")]
        for t in ("UV", "模切"):
            for k in ("对开", "四开", "八开"):
                F += [("工艺工价", "%s_%s" % (t, k), 0, "%s(%s) 开机费" % (t, k)),
                      ("工艺工价", "%s_%s" % (t, k), 1, "%s(%s) 印张单价" % (t, k))]
        for k in ("对开", "四开", "八开"):
            F += [("工艺工价", "覆膜_%s_亮膜" % k, 0, "覆膜(%s·亮膜) 开机费" % k),
                  ("工艺工价", "覆膜_%s_亮膜" % k, 1, "覆膜(%s·亮膜) 印张单价" % k),
                  ("工艺工价", "覆膜_%s_哑膜" % k, 0, "覆膜(%s·哑膜) 开机费" % k),
                  ("工艺工价", "覆膜_%s_哑膜" % k, 1, "覆膜(%s·哑膜) 印张单价" % k)]
        F += [("工艺工价", "烫金_开机费", None, "烫金 开机费"),
              ("工艺工价", "烫金_元每cm2", None, "烫金 单价(元/cm²)")]
        for k in ("对开", "四开", "八开"):
            F += [("工艺工价", "击凸_%s" % k, 0, "击凸(%s) 开机费" % k),
                  ("工艺工价", "击凸_%s" % k, 1, "击凸(%s) 印张单价" % k)]
        F += [("工艺工价", "折页_开机费", None, "折页 开机费(不分折数)"),
              ("工艺工价", "折页_每折每张", None, "折页 每折每张单价(元)"),
              ("工艺工价", "压痕_开机费", None, "压痕 开机费(不分道数)"),
              ("工艺工价", "压痕_每张", None, "压痕 每张单价(元,不乘道数)")]
        F += [("版费", "版费_PS_CTP", None, "PS/CTP印版(元/块)"),
              ("版费", "版费_烫金版", None, "烫金版(元)"),
              ("版费", "版费_击凸版", None, "击凸版(元)"),
              ("版费", "版费_模切版", None, "模切版(元)")]
        F += [("内页拼版参数", "内页_拼版边距_mm", None, "内页拼版边距(mm)")]
        F += [("联单工价", "联单_配联_元每千印张", None, "联单 配联(元/千印张)"),
              ("联单工价", "联单_胶头_元每千印张", None, "联单 胶头(元/千印张)"),
              ("联单工价", "联单_包本_元每本", None, "联单 包本(元/本)"),
              ("联单工价", "联单_封面印字_元每本", None, "联单 封面印字(元/本)"),
              ("联单工价", "联单_垫卡纸_元每本", None, "联单 垫卡纸(元/本)")]
        for k in ("对开", "四开", "八开"):
            F += [("联单工价", "联单_扎点线_%s" % k, 0, "联单 扎点线(%s) 开机费" % k),
                  ("联单工价", "联单_扎点线_%s" % k, 1, "联单 扎点线(%s) 印张单价" % k)]
        F += [("联单工价", "联单_放数_张", None, "联单 放数覆盖(张,0=按机型加放)"),
              ("联单工价", "联单_拼版边距_mm", None, "联单 拼版边距(mm)")]
        # 不干胶印工按机型、放数按机型加放，无独立工价键(v1.9.32)
        F += [("不干胶工价", "不干胶_划线_开机费", None, "不干胶 划线开机费"),
              ("不干胶工价", "不干胶_划线_每张", None, "不干胶 划线(元/张)"),
              ("不干胶工价", "不干胶_扎钢刀_开机费", None, "不干胶 扎钢刀开机费"),
              ("不干胶工价", "不干胶_扎钢刀_每千张", None, "不干胶 扎钢刀每千张")]
        F += [("汇总参数", "利润率", None, "利润率%"),
              ("汇总参数", "税费", None, "税费(元)"),
              ("汇总参数", "运费", None, "运费(元)"),
              ("汇总参数", "修边_mm", None, "开数推荐修边(mm)")]
        return F

    def open_settings(self, focus_tab=None):
        if getattr(self, "_cfg_win", None) and self._cfg_win.winfo_exists():
            self._cfg_win.lift(); return
        win = tk.Toplevel(self.root)
        win.title("工价参数设置（各项开机费/印次单价等）")
        win.geometry("620x680")
        win.configure(bg=C_BG)
        self._cfg_win = win
        nb = ttk.Notebook(win)
        nb.pack(fill="both", expand=True, padx=8, pady=8)
        entries = {}
        tabs = []
        for tab in ("印刷机型", "装订工价", "工艺工价", "版费",
                    "标准信封展开尺寸", "内页拼版参数",
                    "联单工价", "不干胶工价", "汇总参数"):
            outer = tk.Frame(nb, bg=C_CARD)
            nb.add(outer, text=tab)
            canv = tk.Canvas(outer, bg=C_CARD, highlightthickness=0)
            vs = ttk.Scrollbar(outer, orient="vertical", command=canv.yview)
            f = tk.Frame(canv, bg=C_CARD)
            f.bind("<Configure>",
                   lambda _e, c=canv: c.configure(scrollregion=c.bbox("all")))
            canv.create_window((0, 0), window=f, anchor="nw")
            canv.configure(yscrollcommand=vs.set)
            canv.pack(side="left", fill="both", expand=True)
            vs.pack(side="right", fill="y")
            canv.bind("<Enter>", lambda _e, c=canv: c.bind_all(
                "<MouseWheel>",
                lambda ev, cc=canv: cc.yview_scroll(-int(ev.delta / 120), "units")))
            canv.bind("<Leave>", lambda _e, c=canv: c.unbind_all("<MouseWheel>"))
            tabs.append((tab, f))
        tab_frame = dict(tabs)
        # 标签宽度按最长文本自适应，避免中文长标签左侧被截断（如标准信封展开尺寸）
        from tkinter import font as _tkfont
        _f = _tkfont.Font(font=("微软雅黑", 9))
        _lab_w = 34
        for _t, _k, _i, _lab in self._settings_fields():
            _lab_w = max(_lab_w, int(math.ceil(
                _f.measure(_lab) / float(_f.measure("0")))) + 2)
        for tab, key, idx, label in self._settings_fields():
            frame = tab_frame[tab]
            cur = self.prices.get(key)
            if idx in ("w", "h"):
                # 信封展开尺寸：工价键存 宽x高，界面拆成两个独立输入框
                val = ""
                if cur is not None:
                    try:
                        a, b = (str(cur).replace("×", "x").replace("*", "x")
                                .lower().split("x"))
                        val = "%g" % float(a) if idx == "w" else "%g" % float(b)
                    except Exception:
                        val = ""
            else:
                val = "" if cur is None else (cur[idx] if idx is not None else cur)
            f2 = tk.Frame(frame, bg=C_CARD)
            f2.pack(anchor="w", pady=2, fill="x", padx=10)
            tk.Label(f2, text=label, width=_lab_w, anchor="e", bg=C_CARD,
                     fg=C_TEXT, font=("微软雅黑", 9)).pack(side="left", padx=(0, 6))
            var = tk.StringVar(value=str(val))
            e = tk.Entry(f2, textvariable=var, width=10, justify="center",
                         relief="solid", bd=1, font=("微软雅黑", 9))
            e.pack(side="left", ipady=2)
            entries[(key, idx)] = var

        def apply(save):
            try:
                for (key, idx), var in entries.items():
                    val = var.get().strip()
                    if idx in ("w", "h"):
                        # 信封展开尺寸：宽/高两框合成 宽x高；全空=恢复程序默认
                        vw = entries[(key, "w")].get().strip()
                        vh = entries[(key, "h")].get().strip()
                        if vw == "" and vh == "":
                            self.prices.pop(key, None)
                        else:
                            _nm = key[len("信封_展开_"):]
                            if vw == "":
                                vw = "%g" % ENVELOPE_TYPES[_nm][2]
                            if vh == "":
                                vh = "%g" % ENVELOPE_TYPES[_nm][3]
                            self.prices[key] = "%gx%g" % (float(vw), float(vh))
                    elif (key.endswith("_最大过纸") or key.endswith("_印刷面积")):
                        # 幅面/尺寸字段：格式 宽x高；留空=恢复程序默认
                        if val == "":
                            self.prices.pop(key, None)
                        else:
                            a, b = (val.replace("×", "x").replace("*", "x")
                                    .lower().split("x"))
                            self.prices[key] = "%gx%g" % (float(a), float(b))
                    elif val == "" :
                        self.prices.pop(key, None)
                    elif idx is not None:
                        cur = self.prices.get(key)
                        if not isinstance(cur, list):
                            cur = [0.0, 0.0]; self.prices[key] = cur
                        cur[idx] = float(val)
                    else:
                        self.prices[key] = float(val)
            except Exception as ex:
                messagebox.showerror("参数设置",
                                     "数值有误：%s\n（幅面请填 宽x高，如 390x540）" % ex,
                                     parent=win)
                return
            if save:
                try:
                    json.dump(self.prices, open(PRICE_FILE, "w", encoding="utf-8"),
                              ensure_ascii=False, indent=2)
                except Exception as ex:
                    messagebox.showerror("保存", str(ex), parent=win); return
                self.save_tip.config(text="工价已保存到 工价表.json")
            win.destroy()
            self.update()

        btns = tk.Frame(win, bg=C_BG)
        btns.pack(fill="x", padx=8, pady=(0, 8))
        tk.Button(btns, text="应用（本次）", command=lambda: apply(False),
                  bg=C_ACCENT, fg="white", relief="flat",
                  font=("微软雅黑", 10, "bold"), width=12).pack(side="right", padx=4)
        tk.Button(btns, text="保存到工价表.json", command=lambda: apply(True),
                  bg=C_GREEN, fg="white", relief="flat",
                  font=("微软雅黑", 10, "bold"), width=19).pack(side="right", padx=4)
        if focus_tab:
            for i, (tab, _f) in enumerate(tabs):
                if tab == focus_tab:
                    nb.select(i); break

    # ================= 复制报价单 =================
    def copy_quote(self):
        if not self.last or self.last.get("error"):
            messagebox.showwarning("复制报价单", "暂无可复制的报价结果")
            return
        r = self.last
        inp = self._collect()
        bind_name = [b["name"] for b in BINDINGS][int(inp["bind"])]
        lines = ["【书刊本册报价单】",
                 "客户：%s    品名：%s" % (self.v["cust"].get(), self.v["name"].get()),
                 "成品：%sx%smm %s%d开    数量：%g本    装订：%s(每帖%sP,共%d帖)" % (
                     inp["w"], inp["h"], inp["spec"], r["kai"],
                     float(inp["qty"]), bind_name,
                     ("%g" % float(inp["bind_pp"] or 16)), r["ties"]),
                 "内页：%s%s" % (
                     " + ".join(r["group_desc"]),
                     "" if not r.get("has_cover", True) else
                     "    封面：%s %sP %s%s(展开%gx%g=%d开)" % (
                         inp["c_mat"], inp["cp"], inp["orient"], inp["glue"],
                         r["flat_w"], r["flat_h"], r["cover_kai"])),
                 "-" * 56]
        for i, (name, proc, amt) in enumerate(r["rows"], 1):
            lines.append("%2d. %s   %.2f 元" % (i, name, amt))
            lines.append("    %s" % proc)
        lines.append("-" * 56)
        lines.append("成本合计：%.2f 元" % r["cost"])
        lines.append("报价：%.2f 元    单本价：%.2f 元/本" % (r["quote"], r["unit"]))
        lines.append("(利润率%g%%, 税费%g, 运费%g)" % (
            float(self.v["rate"].get() or self.prices.get("利润率", 10)),
            float(self.prices.get("税费", 0)),
            float(self.prices.get("运费", 0))))
        self.root.clipboard_clear()
        self.root.clipboard_append("\n".join(lines))
        self.save_tip.config(text="报价单已复制到剪贴板")
        self.root.after(3000, lambda: self.save_tip.config(text=""))

    # ================= 收集与计算 =================
    def _is_auto(self, key, val, sentinel):
        """下拉/输入当前值是否视为自动：等于哨兵值 或 仍是上次自动填充值"""
        return (val == sentinel or
                str(val) == str(self._auto_sel.get(key, object())))

    def _fill_auto(self, key, des, sentinel):
        """引擎自动选型结果回填：当前为哨兵值/空/仍是上次自动值时刷新，手动改过不覆盖"""
        if des is None:
            return
        cur = self.v[key].get()
        if cur == "" or cur == sentinel or str(cur) == str(self._auto_sel.get(key, object())):
            self.v[key].set(des)
            self._auto_sel[key] = str(des)

    def _mach_idx(self, val):
        """机型下拉值 -> 索引：自动=None；不印刷(只算纸)=-1；其余=机型序号"""
        if val == "不印刷(只算纸)":
            return -1
        return [m["name"] for m in MACHINES].index(val)

    def _collect(self):
        spec_v = self.v["spec"].get()
        kai_v = self.v["kai_disp"].get()
        c_mach_v = self.v["c_mach"].get()
        c_kai_v = self.v["c_kai"].get()
        c_spec_v = self.v["c_spec"].get()
        inp = {
            "qty": self.v["qty"].get(), "w": self.v["w"].get(),
            "h": self.v["h"].get(),
            "spec": "" if self._is_auto("spec", spec_v, "自动(推荐)") else spec_v,
            "kai": 0 if self._is_auto("kai_disp", kai_v, "自动") or kai_v == ""
            else kai_v,
            "bind": [b["name"] for b in BINDINGS].index(self.v["bind"].get()),
            "bind_pp": self.v["bind_pp"].get(),
            "rate": self.v["rate"].get(),
            "design_fee": self.v["design_fee"].get(),
            "other_fee": self.v["other_fee"].get(),
            "cp": self.v["cp"].get(), "c_mat": self.v["c_mat"].get(),
            "cover": self.v["has_cover"].get(),
            "cg": self.v["cg"].get(), "c_price": self.v["c_price"].get(),
            "c_mach": None if self._is_auto("c_mach", c_mach_v, "自动(最低价)")
            else self._mach_idx(c_mach_v),
            "c_fc": self.v["c_fc"].get(), "c_bc": self.v["c_bc"].get(),
            "c_kai": "自动" if self._is_auto("c_kai", c_kai_v, "自动")
            else c_kai_v,
            "c_spec": c_spec_v if c_spec_v in ("大度", "正度") else "",
            # 联拼与上次自动值相同 -> 视为自动(传空由引擎重算)；不同才是手动值
            "c_layouts": ("" if self.v["c_layouts"].get().strip() ==
                          self._auto_lay.get("c", "")
                          else self.v["c_layouts"].get().strip()),
            "orient": self.v["orient"].get(), "glue": self.v["glue"].get(),
            "p_film": self.v["p_film"].get(), "film_kai": self.v["film_kai"].get(),
            "film_type": self.v["film_type"].get(),
            "p_uv": self.v["p_uv"].get(), "uv_kai": self.v["uv_kai"].get(),
            "p_foil": self.v["p_foil"].get(), "foil_l": self.v["foil_l"].get(),
            "foil_w": self.v["foil_w"].get(), "foil_n": self.v["foil_n"].get(),
            "foil_plate": self.v["foil_plate"].get(),
            "p_emb": self.v["p_emb"].get(), "emb_kai": self.v["emb_kai"].get(),
            "emb_plate": self.v["emb_plate"].get(),
            "p_die": self.v["p_die"].get(), "die_kai": self.v["die_kai"].get(),
            "die_plate": self.v["die_plate"].get(),
            "c_oil": self.v["c_oil"].get(),
        }
        groups = []
        for gi in (1, 2):
            g_mach_v = self.v["g%d_mach" % gi].get()
            g_open_v = self.v["g%d_opening" % gi].get()
            groups.append({
                "on": self.v["g%d_on" % gi].get(),
                "name": self.v["g%d_name" % gi].get(),
                "p": self.v["g%d_p" % gi].get(), "g": self.v["g%d_g" % gi].get(),
                "type": self.v["g%d_type" % gi].get(),
                "price": self.v["g%d_price" % gi].get(),
                "opening": "自动" if self._is_auto("g%d_opening" % gi,
                                                   g_open_v, "自动")
                else g_open_v,
                "spec": self.v["g%d_spec" % gi].get()
                if self.v["g%d_spec" % gi].get() in ("大度", "正度") else "",
                "layouts": ("" if self.v["g%d_layouts" % gi].get().strip() ==
                            self._auto_lay.get("g%d_layouts" % gi, "")
                            else self.v["g%d_layouts" % gi].get().strip()),
                "sets": ("" if self.v["g%d_sets" % gi].get().strip() ==
                         self._auto_sets.get("g%d_sets" % gi, "")
                         else self.v["g%d_sets" % gi].get().strip()),
                "mach": None if self._is_auto("g%d_mach" % gi, g_mach_v,
                                              "自动(最低价)")
                else self._mach_idx(g_mach_v),
                "oil": self.v["g%d_oil" % gi].get(),
            })
        inp["inner_groups"] = groups
        return inp

    def update(self):
        if not getattr(self, "ready", False):
            return
        try:
            inp = self._collect()
            r = calc(inp, self.prices)
            self.last = r
            if r.get("error"):
                self._show_err(r["error"])
                return
            try:
                # 纸张规格/成品开数 自动填充（参照开度计算器逻辑）
                if r.get("spec_note"):
                    self.kai_rec.config(text="自动推荐：%s" % r["spec_note"])
                else:
                    k = recommend_product_opening(inp["spec"], float(inp["w"]),
                                                  float(inp["h"]),
                                                  float(self.prices.get("修边_mm", 6.0)))
                    self.kai_rec.config(text="系统推荐：%d开（当前 %d开）" % (k, r["kai"]))
                self._fill_auto("spec", r.get("spec_out"), "自动(推荐)")
                self._fill_auto("kai_disp", r.get("kai_out"), "自动")
                # 封面最优机型/开度 自动填充（印工+纸费最低）
                self._fill_auto("c_mach", r.get("c_mach_out"), "自动(最低价)")
                self._fill_auto("c_kai", r.get("c_kai_out"), "自动")
                if not r.get("has_cover", True):
                    self.cover_lab.config(
                        text="无封面：封面纸费/印刷/版费/工艺均不计入")
                elif self.v["c_mach"].get() == "不印刷(只算纸)":
                    self.cover_lab.config(text=(
                        "%s展开 %gx%gmm = %d开；上机%s联拼%d；上机%d张；"
                        "机型=不印刷：只算纸费") % (
                        self.v["glue"].get(), r["flat_w"], r["flat_h"],
                        r["cover_kai"], self.v["c_kai"].get(), r["u_cv"],
                        r["sheets_cv"]))
                else:
                    self.cover_lab.config(text=(
                        "%s展开 %gx%gmm = %d开；每面可拼%dP；%s联拼%d；"
                        "上机%d张；版套数%d") % (
                        self.v["glue"].get(), r["flat_w"], r["flat_h"], r["cover_kai"],
                        r["cap_cv"],
                        "自翻" if r["self_flip"] else
                        "滚翻" if r.get("roll_flip") else "正背",
                        r["u_cv"], r["sheets_cv"], r["sets_cv"]))
                self.tie_lab.config(text="每本 %d 帖（内页共%gP）" % (r["ties"], r["total_p"]))
                # 联拼自动填充（留空或仍是上次自动值时刷新；手动改过则不覆盖）
                auto = self._auto_lay
                for gi in (1, 2):
                    key = "g%d_layouts" % gi
                    gname = self.v["g%d_name" % gi].get()
                    des = ""
                    for go in r.get("groups_out") or []:
                        if go["name"] == gname:
                            des = str(go["layouts"]); break
                    cur = self.v[key].get().strip()
                    if des and (cur == "" or cur == auto.get(key)):
                        self.v[key].set(des)
                        auto[key] = des
                # 内页最优机型/开度 自动填充（印工+纸费最低）
                for gi in (1, 2):
                    gname = self.v["g%d_name" % gi].get()
                    for go in r.get("groups_out") or []:
                        if go["name"] != gname:
                            continue
                        self._fill_auto("g%d_mach" % gi, go.get("mach"),
                                        "自动(最低价)")
                        self._fill_auto("g%d_opening" % gi, go.get("opening"),
                                        "自动")
                        break
                # 版套数自动填充（留空或仍是上次自动值时刷新；手动改过则不覆盖）
                auto_s = self._auto_sets
                for gi in (1, 2):
                    key = "g%d_sets" % gi
                    gname = self.v["g%d_name" % gi].get()
                    des = ""
                    for go in r.get("groups_out") or []:
                        if go["name"] == gname:
                            des = str(go.get("sets") or ""); break
                    cur = self.v[key].get().strip()
                    if des and (cur == "" or cur == auto_s.get(key)):
                        self.v[key].set(des)
                        auto_s[key] = des
                des_c = str(r.get("u_cv") or "")
                cur_c = self.v["c_layouts"].get().strip()
                if des_c and (cur_c == "" or cur_c == auto.get("c")):
                    self.v["c_layouts"].set(des_c)
                    auto["c"] = des_c
                for gi in (1, 2):
                    lab = getattr(self, "g%d_lab" % gi)
                    gname = self.v["g%d_name" % gi].get()
                    txt = ""
                    for gd in r["group_desc"]:
                        if gd.startswith(gname + "("):
                            txt = "该组：%s" % gd; break
                    lab.config(text=txt)
            except Exception:
                pass
            self.detail.config(state="normal")
            self.detail.delete("1.0", "end")
            for name, proc, amt in r["rows"]:
                self.detail.insert("end", "%s\n" % name, ("n",))
                self.detail.insert("end", "  %s\n" % proc, ("p",))
                self.detail.insert("end", "  {:,.2f} 元\n".format(amt), ("a",))
            self.detail.tag_config("n", font=("微软雅黑", 9, "bold"), foreground=C_TEXT)
            self.detail.tag_config("p", font=("微软雅黑", 8), foreground=C_MUTE)
            self.detail.tag_config("a", font=("Consolas", 9, "bold"), foreground=C_MONEY)
            self.detail.config(state="disabled")
            self.lbl_cost.config(text="成本合计 {:,.2f} 元".format(r["cost"]))
            self.lbl_total.config(text="报价 {:,.2f} 元".format(r["quote"]))
            self.lbl_unit.config(text="单本价 ¥{:,.2f} / 本".format(r["unit"]))
        except Exception:
            self._show_err(traceback.format_exc(limit=2))

    # ================= 单页折页：收集 / 计算 / 复制 / 导出 =================
    def _collect_fold(self):
        s = self.v

        def auto(key, sentinel):
            return self._is_auto(key, s[key].get(), sentinel)

        lay = s["f_layouts"].get().strip()
        return {
            "qty": s["f_qty"].get(), "w": s["f_w"].get(), "h": s["f_h"].get(),
            "folds": s["f_folds"].get(), "fold_dir": s["f_dir"].get(),
            "spec": "" if auto("f_spec", "自动(推荐)") else s["f_spec"].get(),
            "kai": 0 if auto("f_kai", "自动") else s["f_kai"].get(),
            "type": s["f_type"].get(), "g": s["f_g"].get(),
            "price": s["f_price"].get(),
            "fc": s["f_fc"].get(), "bc": s["f_bc"].get(),
            "flip": s["f_flip"].get(),
            "mach": None if auto("f_mach", "自动(最低价)")
            else [m["name"] for m in MACHINES].index(s["f_mach"].get()),
            "opening": "自动" if auto("f_opening", "自动") else s["f_opening"].get(),
            "layouts": "" if lay == self._auto_lay.get("f", "") else lay,
            "oil": s["f_oil"].get(), "p_film": s["f_film"].get(),
            "film_kai": s["f_film_kai"].get(), "film_type": s["f_film_type"].get(),
            "film_sides": s["f_film_sides"].get(),
            "p_crease": s["f_crease"].get(),
            "design_fee": s["f_design"].get(), "other_fee": s["f_other"].get(),
            "rate": s["f_rate"].get(),
        }

    def update_fold(self):
        if not getattr(self, "ready", False):
            return
        try:
            inp = self._collect_fold()
            r = calc_fold(inp, self.prices)
            self.f_last = r
            if r.get("error"):
                self._show_err_fold(r["error"])
                return
            self.f_rec.config(text=("自动推荐：%s" % r["spec_note"]) if r.get("spec_note")
                              else "系统推荐：%d开（当前 %d开）" % (r["kai"], r["kai"]))
            self._fill_auto("f_spec", r.get("spec_out"), "自动(推荐)")
            self._fill_auto("f_kai", r.get("kai_out"), "自动")
            self._fill_auto("f_mach", r.get("mach_out"), "自动(最低价)")
            self._fill_auto("f_opening", r.get("opening_out"), "自动")
            des = str(r.get("u") or "")
            cur = self.v["f_layouts"].get().strip()
            if des and (cur == "" or cur == self._auto_lay.get("f")):
                self.v["f_layouts"].set(des)
                self._auto_lay["f"] = des
            self.f_info.config(text=(
                "展开 %gx%gmm = %s%d开；上机%s 联拼%d；上机%d张；版套数%d；印次%d%s；%d折") % (
                r["flat_w"], r["flat_h"], r["spec"], r["kai"],
                (inp["opening"] if inp["opening"] != "自动" else r.get("opening_out") or ""),
                r["u"], r["sheets"], r["sets"], r.get("passes", r["sheets"]),
                "(自翻双面=张数x2)" if r.get("same_img") else "",
                r["folds"]))
            self.f_detail.config(state="normal")
            self.f_detail.delete("1.0", "end")
            for name, proc, amt in r["rows"]:
                self.f_detail.insert("end", "%s\n" % name, ("n",))
                self.f_detail.insert("end", "  %s\n" % proc, ("p",))
                self.f_detail.insert("end", "  {:,.2f} 元\n".format(amt), ("a",))
            self.f_detail.tag_config("n", font=("微软雅黑", 9, "bold"), foreground=C_TEXT)
            self.f_detail.tag_config("p", font=("微软雅黑", 8), foreground=C_MUTE)
            self.f_detail.tag_config("a", font=("Consolas", 9, "bold"), foreground=C_MONEY)
            self.f_detail.config(state="disabled")
            self.f_cost.config(text="成本合计 {:,.2f} 元".format(r["cost"]))
            self.f_total.config(text="报价 {:,.2f} 元".format(r["quote"]))
            self.f_unit.config(text="单价 ¥{:,.3f} / 份".format(r["unit"]))
        except Exception:
            self._show_err_fold(traceback.format_exc(limit=2))

    def _show_err_fold(self, msg):
        self.f_detail.config(state="normal")
        self.f_detail.delete("1.0", "end")
        self.f_detail.insert("end", "⚠ %s\n" % msg, ("e",))
        self.f_detail.tag_config("e", foreground="#dc2626", font=("微软雅黑", 9))
        self.f_detail.config(state="disabled")

    def copy_fold(self):
        if not self.f_last or self.f_last.get("error"):
            messagebox.showwarning("复制报价单", "暂无可复制的报价结果")
            return
        r = self.f_last
        lines = ["【单页折页报价单】",
                 "客户：%s    品名：%s" % (self.v["f_cust"].get(),
                                         self.v["f_name"].get()),
                 "成品：%sx%smm %d折(%s)    展开：%gx%gmm %s%d开" % (
                     self.v["f_w"].get(), self.v["f_h"].get(), r["folds"],
                     self.v["f_dir"].get(), r["flat_w"], r["flat_h"],
                     r["spec"], r["kai"]),
                 "数量：%g份    纸张：%s %sg    印刷：%s" % (
                     float(self.v["f_qty"].get() or 0), self.v["f_type"].get(),
                     self.v["f_g"].get(),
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

    FOLD_HEADER = ["客户名称", "品名", "成品尺寸", "展开尺寸", "折数", "数量",
                   "纸张", "单价", "金额", "纸费", "印刷费", "版费",
                   "折页", "压痕", "过油", "覆膜", "其它"]

    def export_excel_fold(self):
        if not self.f_last or self.f_last.get("error"):
            messagebox.showwarning("导出Excel报价表", "暂无可导出的报价结果，请先计算报价")
            return
        r = self.f_last
        rows = r["rows"]

        def amt(*prefixes):
            return round(sum(a for n, _, a in rows
                             if any(n.startswith(p) for p in prefixes)), 2)

        vals = {"纸费": amt("纸张费用"), "印刷费": amt("印刷费"),
                "版费": amt("版费"), "折页": amt("折页"),
                "压痕": amt("压痕"), "过油": amt("过油"), "覆膜": amt("覆膜")}
        other = round(r["cost"] - sum(vals.values()), 2)
        qty = float(r.get("qty") or 1)
        price = round(r["quote"] / qty, 3)
        total = round(price * qty, 2)
        qty_out = int(qty) if abs(qty - round(qty)) < 1e-9 else qty
        data = [self.FOLD_HEADER,
                [self.v["f_cust"].get(), self.v["f_name"].get(),
                 "%s*%s" % (self.v["f_w"].get(), self.v["f_h"].get()),
                 "%g*%g" % (r["flat_w"], r["flat_h"]), r["folds"], qty_out,
                 "%s %sg" % (self.v["f_type"].get(), self.v["f_g"].get()),
                 price, total,
                 vals["纸费"] or "", vals["印刷费"] or "", vals["版费"] or "",
                 vals["折页"] or "", vals["压痕"] or "", vals["过油"] or "",
                 vals["覆膜"] or "", other or ""]]
        fn = filedialog.asksaveasfilename(
            title="导出Excel报价表(折页)", defaultextension=".xlsx",
            initialfile="折页报价_%s.xlsx" % (self.v["f_name"].get() or "未命名"),
            filetypes=[("Excel 工作簿", "*.xlsx")])
        if not fn:
            return
        try:
            write_xlsx(fn, "折页报价", data,
                       [12, 20, 12, 14, 6, 8, 16, 8, 10,
                        9, 9, 8, 8, 8, 8, 8, 10])
        except Exception as e:
            messagebox.showerror("导出Excel报价表", str(e))
            return
        self.save_tip.config(text="Excel报价表已导出：%s" % os.path.basename(fn))
        self.root.after(4000, lambda: self.save_tip.config(text=""))

    def _show_err(self, msg):
        self.detail.config(state="normal")
        self.detail.delete("1.0", "end")
        self.detail.insert("end", "⚠ %s\n" % msg, ("e",))
        self.detail.tag_config("e", foreground="#dc2626", font=("微软雅黑", 9))
        self.detail.config(state="disabled")

    def save_prices(self):
        try:
            json.dump(self.prices, open(PRICE_FILE, "w", encoding="utf-8"),
                      ensure_ascii=False, indent=2)
            self.save_tip.config(text="工价已保存到 工价表.json")
            self.root.after(3000, lambda: self.save_tip.config(text=""))
        except Exception as e:
            messagebox.showerror("保存默认工价", str(e))

    # ================= 导出 Excel 报价表 =================
    def export_excel(self):
        if not self.last or self.last.get("error"):
            messagebox.showwarning("导出Excel报价表", "暂无可导出的报价结果，请先计算报价")
            return
        r = self.last
        rows = r["rows"]
        qty = float(self.v["qty"].get() or 0) or 1

        def amt(*prefixes):
            return round(sum(a for n, _, a in rows
                             if any(n.startswith(p) for p in prefixes)), 2)

        g1 = self.v["g1_name"].get() or ""
        g2 = self.v["g2_name"].get() or ""

        def g_amt(gname, kw):
            return round(sum(a for n, _, a in rows
                             if n.startswith("内页[%s]" % gname) and kw in n), 2)

        cov_paper = amt("封面纸费")
        cov_print = amt("封面印刷费")
        bind_amt = amt("装订费")
        cai_y, cai_p = g_amt(g2, "印工"), g_amt(g2, "纸费")   # 内页2 -> 内彩
        hei_y, hei_p = g_amt(g1, "印工"), g_amt(g1, "纸费")   # 内页1 -> 内黑
        film = amt("覆膜")
        emb = amt("击凸")          # 含击凸版费
        # 其它 = 成本 - 已分列费用（含版费/UV/烫金/模切/过油/设计排版费/其他费用等）
        other = round(r["cost"] - (cov_paper + cov_print + bind_amt +
                                   cai_y + cai_p + hei_y + hei_p + film + emb), 2)
        # 要求列：各内页"克重+纸张类型" + 装订方式
        specs = []
        for gi in (1, 2):
            if self.v["g%d_on" % gi].get():
                specs.append("%g%s" % (float(self.v["g%d_g" % gi].get() or 0),
                                       self.v["g%d_type" % gi].get()))
        req = " ".join(specs + [self.v["bind"].get()])
        price = round(r["quote"] / qty, 2)
        total = round(price * qty, 2)
        qty_out = int(qty) if abs(qty - round(qty)) < 1e-9 else qty
        data = [XLSM_HEADER,
                [self.v["cust"].get(), self.v["name"].get(), req,
                 (float(self.v["cp"].get() or 0) if r.get("has_cover", True) else 0), "%g" % r["total_p"],
                 "%g*%g" % (float(self.v["w"].get() or 0),
                            float(self.v["h"].get() or 0)),
                 qty_out, price, total,
                 cov_paper or "", cov_print or "", bind_amt or "",
                 cai_y or "", cai_p or "", hei_y or "", hei_p or "",
                 film or "", "", emb or "", other or ""]]
        fn = filedialog.asksaveasfilename(
            title="导出Excel报价表", defaultextension=".xlsx",
            initialfile="报价表_%s.xlsx" % (self.v["name"].get() or "未命名"),
            filetypes=[("Excel 工作簿", "*.xlsx")])
        if not fn:
            return
        try:
            widths = [12, 18, 18, 8, 8, 10, 8, 8, 10,
                      9, 9, 8, 9, 9, 9, 9, 8, 8, 8, 12]
            write_xlsx(fn, "报价", data, widths)
        except Exception as e:
            messagebox.showerror("导出Excel报价表", str(e))
            return
        self.save_tip.config(text="Excel报价表已导出：%s" % os.path.basename(fn))
        self.root.after(4000, lambda: self.save_tip.config(text=""))

    # ================= 工价导出 / 导入 =================
    def export_prices(self):
        fn = filedialog.asksaveasfilename(
            title="导出工价", defaultextension=".json",
            initialfile="工价导出.json", filetypes=[("JSON 工价表", "*.json")])
        if not fn:
            return
        try:
            json.dump(self.prices, open(fn, "w", encoding="utf-8"),
                      ensure_ascii=False, indent=2)
            self.save_tip.config(text="工价已导出：%s" % os.path.basename(fn))
            self.root.after(4000, lambda: self.save_tip.config(text=""))
        except Exception as e:
            messagebox.showerror("导出工价", str(e))

    def import_prices(self):
        fn = filedialog.askopenfilename(
            title="导入工价", filetypes=[("JSON 工价表", "*.json")])
        if not fn:
            return
        try:
            data = json.load(open(fn, encoding="utf-8"))
            if not isinstance(data, dict):
                raise ValueError("文件内容不是工价表(JSON字典)")
            self.prices.update(data)
        except Exception as e:
            messagebox.showerror("导入工价", "导入失败：%s" % e)
            return
        self.update()
        if messagebox.askyesno(
                "导入工价", "工价已导入并立即生效。\n\n是否同时保存为默认工价(工价表.json)？"):
            self.save_prices()


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
