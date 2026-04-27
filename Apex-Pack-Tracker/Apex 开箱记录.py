import json
import os
import stat
import tkinter as tk
from datetime import date, datetime
from pathlib import Path
from tkinter import messagebox, simpledialog, ttk

# --- 样式常量 ---
APP_TITLE = "Apex 开箱记录器"
DATA_FILE = "apex_history.json"

# 颜色方案
COLOR_BG = "#121212"  # 背景：深灰黑
COLOR_CARD = "#1C1C1C"  # 卡片：浅黑
COLOR_ACCENT = "#FF4B50"  # 强调：Apex红
COLOR_TEXT = "#E0E0E0"  # 文字：亮灰
COLOR_SUB = "#888888"  # 次要文字
COLOR_WHITE = "#FFFFFF"


class ApexLoggerApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("700x640")
        self.minsize(660, 600)
        self.configure(bg=COLOR_BG)

        self.base_dir = Path(__file__).resolve().parent
        self.data_path = self.base_dir / DATA_FILE

        self.records: dict[str, int] = {}
        self.sorted_dates: list[str] = []

        # 数据绑定变量
        self.today_count_var = tk.StringVar(value="0")
        self.total_count_var = tk.StringVar(value="0")
        self.pity_left_var = tk.StringVar(value="500")
        self.add_count_var = tk.StringVar(value="1")

        self.setup_styles()
        self.load_data()
        self.build_ui()
        self.refresh_ui()

    def setup_styles(self):
        """定义全局组件样式"""
        style = ttk.Style()
        style.theme_use("clam")

        # 框架背景
        style.configure("TFrame", background=COLOR_BG)
        style.configure("Card.TFrame", background=COLOR_CARD, relief="flat")

        # 标签样式
        style.configure("TLabel", background=COLOR_BG, foreground=COLOR_TEXT, font=("Microsoft YaHei UI", 10))
        style.configure("Header.TLabel", font=("Microsoft YaHei UI", 15, "bold"), foreground=COLOR_ACCENT)
        style.configure("StatTitle.TLabel", background=COLOR_CARD, foreground=COLOR_SUB, font=("Microsoft YaHei UI", 9))
        style.configure("StatNum.TLabel", background=COLOR_CARD, foreground=COLOR_WHITE, font=("Consolas", 22, "bold"))
        style.configure("PityNum.TLabel", background=COLOR_CARD, foreground=COLOR_ACCENT, font=("Consolas", 22, "bold"))

        # 按钮样式
        style.configure("TButton", font=("Microsoft YaHei UI", 10), borderwidth=0, padding=6)
        style.configure("Action.TButton", background=COLOR_ACCENT, foreground="white")
        style.map("Action.TButton", background=[("active", "#D43F43")])

        style.configure("Secondary.TButton", background="#333333", foreground=COLOR_TEXT)
        style.map("Secondary.TButton", background=[("active", "#444444")])

        # 输入框
        style.configure("TEntry", fieldbackground="#2A2A2A", foreground="white", borderwidth=0)

    def load_data(self) -> None:
        if not self.data_path.exists():
            self.records = {}
            return
        try:
            raw = json.loads(self.data_path.read_text(encoding="utf-8"))
            # 兼容旧版和新版数据结构
            source = raw.get("records", raw) if isinstance(raw, dict) else {}
            self.records = {str(k): int(v) for k, v in source.items()}
        except:
            self.records = {}

    def save_data(self) -> bool:
        try:
            self.data_path.parent.mkdir(parents=True, exist_ok=True)
            if self.data_path.exists():
                os.chmod(self.data_path, stat.S_IWRITE | stat.S_IREAD)
            self.data_path.write_text(json.dumps(self.records, indent=2, ensure_ascii=False), encoding="utf-8")
            return True
        except Exception as e:
            messagebox.showerror("保存错误", f"无法写入数据：{e}")
            return False

    def build_ui(self) -> None:
        main_root = ttk.Frame(self, padding=25)
        main_root.pack(fill="both", expand=True)

        # --- 顶部栏 ---
        top_bar = ttk.Frame(main_root)
        top_bar.pack(fill="x", pady=(0, 20))
        ttk.Label(top_bar, text="APEX 开箱追踪器", style="Header.TLabel").pack(side="left")
        ttk.Label(top_bar, text=f"今天：{date.today()}", foreground=COLOR_SUB).pack(side="right")

        # --- 数据看板 (Dashboard) ---
        dash_panel = ttk.Frame(main_root, style="Card.TFrame", padding=20)
        dash_panel.pack(fill="x", pady=(0, 25))

        def add_stat_box(master, label, var, is_pity=False):
            box = ttk.Frame(master, style="Card.TFrame")
            box.pack(side="left", expand=True)
            ttk.Label(box, text=label, style="StatTitle.TLabel").pack()
            style_name = "PityNum.TLabel" if is_pity else "StatNum.TLabel"
            ttk.Label(box, textvariable=var, style=style_name).pack(pady=(5, 0))

        add_stat_box(dash_panel, "今日新增", self.today_count_var)
        add_stat_box(dash_panel, "累计总数", self.total_count_var)
        add_stat_box(dash_panel, "距离保底(500)", self.pity_left_var, True)

        # --- 快速输入区 ---
        input_panel = ttk.Frame(main_root)
        input_panel.pack(fill="x", pady=(0, 20))

        ttk.Label(input_panel, text="新增记录：").pack(side="left")
        ent = ttk.Entry(input_panel, width=10, textvariable=self.add_count_var)
        ent.pack(side="left", padx=10)
        ent.bind("<Return>", lambda e: self.add_from_input())  # 绑定回车

        ttk.Button(input_panel, text="确认添加", style="Action.TButton", command=self.add_from_input).pack(side="left",
                                                                                                           padx=5)
        ttk.Button(input_panel, text="+1 快记", style="Secondary.TButton", command=lambda: self.add_count(1)).pack(
            side="left")
        ttk.Button(input_panel, text="清空今日", style="Secondary.TButton", command=self.reset_today).pack(side="right")

        # --- 历史日志区 ---
        ttk.Label(main_root, text="历史记录日志", font=("Microsoft YaHei UI", 9, "bold")).pack(anchor="w", pady=(10, 5))

        list_frame = ttk.Frame(main_root)
        list_frame.pack(fill="both", expand=True)

        self.listbox = tk.Listbox(
            list_frame,
            font=("Consolas", 12),
            bg="#252525",
            fg=COLOR_TEXT,
            borderwidth=0,
            highlightthickness=0,
            selectbackground=COLOR_ACCENT,
            selectforeground=COLOR_WHITE,
            activestyle="none"
        )
        self.listbox.pack(side="left", fill="both", expand=True)

        scroller = ttk.Scrollbar(list_frame, orient="vertical", command=self.listbox.yview)
        scroller.pack(side="right", fill="y")
        self.listbox.config(yscrollcommand=scroller.set)

        # --- 底部工具栏 ---
        tool_bar = ttk.Frame(main_root, padding=(0, 15, 0, 0))
        tool_bar.pack(fill="x")

        ttk.Button(tool_bar, text="修改选中行", style="Secondary.TButton", command=self.edit_selected).pack(side="left",
                                                                                                            padx=5)
        ttk.Button(tool_bar, text="删除条目", style="Secondary.TButton", command=self.delete_selected).pack(side="left")
        ttk.Button(tool_bar, text="清空全部", style="Secondary.TButton", command=self.wipe_data).pack(side="right")

        # 交互：右键菜单汉化
        self.menu = tk.Menu(self, tearoff=0, bg=COLOR_CARD, fg=COLOR_TEXT, activebackground=COLOR_ACCENT, borderwidth=0)
        self.menu.add_command(label=" 修改数量", command=self.edit_selected)
        self.menu.add_command(label=" 删除此日", command=self.delete_selected)
        self.listbox.bind("<Button-3>", self.popup_menu)

    def refresh_ui(self) -> None:
        # 计算保底
        today_key = date.today().isoformat()
        today_val = self.records.get(today_key, 0)
        total_val = sum(self.records.values())

        pity_progress = total_val % 500
        pity_left = 500 - pity_progress
        if pity_left == 0 and total_val > 0: pity_left = 500

        self.today_count_var.set(str(today_val))
        self.total_count_var.set(str(total_val))
        self.pity_left_var.set(str(pity_left))

        # 刷新列表
        self.sorted_dates = sorted(self.records.keys(), reverse=True)
        self.listbox.delete(0, tk.END)
        for d in self.sorted_dates:
            self.listbox.insert(tk.END, f" {d}    >>>    {self.records[d]:>5} 箱")

    def add_from_input(self):
        try:
            val = int(self.add_count_var.get())
            if val <= 0: raise ValueError
            self.add_count(val)
        except:
            messagebox.showwarning("格式错误", "请输入有效的正整数数量")

    def add_count(self, num: int):
        day = date.today().isoformat()
        self.records[day] = self.records.get(day, 0) + num
        if self.save_data(): self.refresh_ui()

    def reset_today(self):
        day = date.today().isoformat()
        if day in self.records and messagebox.askyesno("重置确认", "要清除今天的开箱记录吗？"):
            del self.records[day]
            self.save_data()
            self.refresh_ui()

    def edit_selected(self):
        idx = self.listbox.curselection()
        if not idx: return
        day = self.sorted_dates[idx[0]]
        new = simpledialog.askinteger("修改记录", f"修改 {day} 的数量为:", initialvalue=self.records[day])
        if new is not None and new >= 0:
            self.records[day] = new
            self.save_data()
            self.refresh_ui()

    def delete_selected(self):
        idx = self.listbox.curselection()
        if not idx: return
        day = self.sorted_dates[idx[0]]
        if messagebox.askyesno("删除确认", f"确定删除 {day} 的记录吗？"):
            del self.records[day]
            self.save_data()
            self.refresh_ui()

    def wipe_data(self):
        if simpledialog.askstring("敏感操作", "输入大写 'CLEAR' 清空所有历史数据：") == "CLEAR":
            self.records = {}
            self.save_data()
            self.refresh_ui()

    def popup_menu(self, event):
        idx = self.listbox.nearest(event.y)
        if idx >= 0:
            self.listbox.selection_clear(0, tk.END)
            self.listbox.selection_set(idx)
            self.menu.tk_popup(event.x_root, event.y_root)


if __name__ == "__main__":
    app = ApexLoggerApp()
    app.mainloop()