import customtkinter as ctk
import datetime
import calendar
from collections import defaultdict


class AnalyticsView(ctk.CTkFrame):
    """
    The Analytics & Productivity tab.
    Shows Day / Week / Month-Year views of task completion stats.
    """

    HEAT_COLORS = ["#1E1E2E", "#313244", "#45475A", "#A6E3A1", "#40A070", "#2D7A55"]

    def __init__(self, parent, get_tasks_fn, get_pomodoro_fn=None):
        super().__init__(parent, fg_color="transparent")
        self.get_tasks = get_tasks_fn
        self.get_pomodoro = get_pomodoro_fn
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self._build_ui()

    def _build_ui(self):
        # ── Summary strip ──────────────────────────────────────────
        self.summary_frame = ctk.CTkFrame(self, fg_color="#181825", corner_radius=12)
        self.summary_frame.grid(row=0, column=0, sticky="ew", padx=15, pady=(15, 8))
        for i in range(4):
            self.summary_frame.grid_columnconfigure(i, weight=1)

        self.stat_widgets = {}
        stats_def = [
            ("🔥", "streak",   "Day Streak",   "#F9E2AF"),
            ("✅", "total",    "Tasks Done",   "#A6E3A1"),
            ("⭐", "avg_rating","Avg Rating",  "#CBA6F7"),
            ("📅", "best_day", "Best Day",     "#89B4FA"),
        ]
        for col, (icon, key, label, color) in enumerate(stats_def):
            card = ctk.CTkFrame(self.summary_frame, fg_color="#1E1E2E", corner_radius=10)
            card.grid(row=0, column=col, padx=8, pady=12, sticky="ew")
            ctk.CTkLabel(card, text=icon, font=ctk.CTkFont(size=28)).pack(pady=(10, 2))
            val_lbl = ctk.CTkLabel(card, text="—", font=ctk.CTkFont(family="Roboto", size=22, weight="bold"), text_color=color)
            val_lbl.pack()
            ctk.CTkLabel(card, text=label, font=ctk.CTkFont(size=11), text_color="#585B70").pack(pady=(2, 10))
            self.stat_widgets[key] = val_lbl

        # ── View switcher ──────────────────────────────────────────
        switcher = ctk.CTkFrame(self, fg_color="transparent")
        switcher.grid(row=1, column=0, sticky="nsew", padx=15, pady=(0, 15))
        switcher.grid_rowconfigure(1, weight=1)
        switcher.grid_columnconfigure(0, weight=1)

        tab_bar = ctk.CTkFrame(switcher, fg_color="#181825", corner_radius=12)
        tab_bar.grid(row=0, column=0, sticky="ew", pady=(0, 10))

        self.view_mode = ctk.StringVar(value="Week")
        for mode in ("Day", "Week", "Month"):
            ctk.CTkRadioButton(
                tab_bar,
                text=mode,
                variable=self.view_mode,
                value=mode,
                font=ctk.CTkFont(family="Roboto", size=14, weight="bold"),
                fg_color="#89B4FA",
                command=self.refresh
            ).pack(side="left", padx=20, pady=12)

        self.chart_area = ctk.CTkScrollableFrame(switcher, fg_color="#181825", corner_radius=12)
        self.chart_area.grid(row=1, column=0, sticky="nsew")
        self.chart_area.grid_columnconfigure(0, weight=1)

    # ── Public refresh ─────────────────────────────────────────────

    def refresh(self):
        tasks = self.get_tasks()
        pomodoro = self.get_pomodoro() if self.get_pomodoro else []
        self._update_summary(tasks, pomodoro)
        mode = self.view_mode.get()
        for w in self.chart_area.winfo_children():
            w.destroy()
        
        if pomodoro:
            self._render_focus_logs(pomodoro)
            
        if mode == "Day":
            self._render_day_view(tasks)
        elif mode == "Week":
            self._render_week_view(tasks)
        else:
            self._render_month_view(tasks)

    # ── Summary ────────────────────────────────────────────────────

    def _update_summary(self, tasks, pomodoro=[]):
        completed = [t for t in tasks if t.get("status") == "completed" or t.get("completed")]
        total = len(completed)
        self.stat_widgets["total"].configure(text=str(total))
        
        # Add pomodoro total to streak or best day? Let's just update streak logic if needed.
        # For now, let's just show total focus mins in the streak card if no streak.
        total_focus = sum(p["duration"] for p in pomodoro)
        if total_focus > 0:
            self.stat_widgets["streak"].configure(text=f"{total_focus}m")

        ratings = [t["completion_rating"] for t in completed if t.get("completion_rating") is not None]
        avg = round(sum(ratings) / len(ratings), 1) if ratings else None
        self.stat_widgets["avg_rating"].configure(text=f"{avg}/10" if avg else "—")

        by_day = self._group_by_day(completed)
        streak = self._calc_streak(by_day)
        self.stat_widgets["streak"].configure(text=f"{streak}d")

        best = max(by_day, key=lambda d: len(by_day[d]), default=None)
        self.stat_widgets["best_day"].configure(text=best or "—")

    def _group_by_day(self, tasks):
        by_day = defaultdict(list)
        for t in tasks:
            ts = t.get("completed_at") or t.get("deadline") or ""
            day = ts[:10] if ts else None
            if day:
                by_day[day].append(t)
        return by_day

    def _calc_streak(self, by_day):
        today = datetime.date.today()
        streak = 0
        d = today
        while True:
            if d.isoformat() in by_day:
                streak += 1
                d -= datetime.timedelta(days=1)
            else:
                break
        return streak

    # ── Day View ───────────────────────────────────────────────────

    def _render_day_view(self, tasks):
        today = datetime.date.today().isoformat()
        today_tasks = [t for t in tasks if (t.get("completed_at") or "")[:10] == today or (t.get("deadline") == today and (t.get("status") == "completed"))]
        done = [t for t in today_tasks if t.get("status") == "completed" or t.get("completed")]
        pending = [t for t in tasks if t.get("status") == "pending"]

        self._section_label("📅  Today's Overview")
        self._stat_row_inline([
            ("✅ Completed", str(len(done)), "#A6E3A1"),
            ("⏳ Still Pending", str(len(pending)), "#F9E2AF"),
            ("📊 Completion Rate", f"{int(len(done)/(len(done)+len(pending))*100) if (done or pending) else 0}%", "#89B4FA"),
        ])

        if done:
            self._section_label("✅  Completed Today")
            for t in done:
                r = t.get("completion_rating")
                self._task_row(t["text"], r, t.get("priority", "Medium"))

        self._section_label("⏳  Still Pending")
        if pending:
            for t in pending:
                self._task_row(t["text"], None, t.get("priority", "Medium"), dim=True)
        else:
            self._empty_label("🎉 All tasks done for today!")

    # ── Week View ──────────────────────────────────────────────────

    def _render_week_view(self, tasks):
        today = datetime.date.today()
        days = [(today - datetime.timedelta(days=i)) for i in range(6, -1, -1)]
        by_day = self._group_by_day([t for t in tasks if t.get("status") == "completed" or t.get("completed")])

        self._section_label("📆  Last 7 Days — Tasks Completed")

        max_count = max((len(by_day.get(d.isoformat(), [])) for d in days), default=1) or 1
        chart_frame = ctk.CTkFrame(self.chart_area, fg_color="transparent")
        chart_frame.pack(fill="x", padx=20, pady=10)

        for col, d in enumerate(days):
            day_str = d.isoformat()
            count = len(by_day.get(day_str, []))
            bar_h = max(int((count / max_count) * 120), 4)
            col_frame = ctk.CTkFrame(chart_frame, fg_color="transparent")
            col_frame.grid(row=0, column=col, padx=6, sticky="s")
            chart_frame.grid_columnconfigure(col, weight=1)

            # count label
            ctk.CTkLabel(col_frame, text=str(count) if count > 0 else "", font=ctk.CTkFont(size=12, weight="bold"), text_color="#A6E3A1").pack()
            # bar
            bar_color = "#A6E3A1" if count > 0 else "#313244"
            ctk.CTkFrame(col_frame, fg_color=bar_color, corner_radius=6, width=44, height=bar_h).pack()
            # day label
            ctk.CTkLabel(col_frame, text=d.strftime("%a"), font=ctk.CTkFont(size=11), text_color="#A6ACCD").pack(pady=(4, 0))
            ctk.CTkLabel(col_frame, text=str(d.day), font=ctk.CTkFont(size=10), text_color="#585B70").pack()

        # Weekly stats
        total_week = sum(len(by_day.get(d.isoformat(), [])) for d in days)
        ratings_week = [t.get("completion_rating") for d in days for t in by_day.get(d.isoformat(), []) if t.get("completion_rating") is not None]
        avg_r = round(sum(ratings_week)/len(ratings_week), 1) if ratings_week else None
        self._stat_row_inline([
            ("📦 Week Total", str(total_week), "#A6E3A1"),
            ("⭐ Avg Rating", f"{avg_r}/10" if avg_r else "—", "#CBA6F7"),
            ("🔥 Best Day", max(days, key=lambda d: len(by_day.get(d.isoformat(), []))).strftime("%a %d") if total_week else "—", "#F9E2AF"),
        ])

    # ── Month / Year View ──────────────────────────────────────────

    def _render_month_view(self, tasks):
        today = datetime.date.today()
        by_day = self._group_by_day([t for t in tasks if t.get("status") == "completed" or t.get("completed")])

        self._section_label(f"🗓️  {calendar.month_name[today.month]} {today.year} — Heatmap")
        self._render_heatmap(today.year, today.month, by_day)

        # Last 3 months bars
        for delta in range(1, 4):
            mo = today.month - delta
            yr = today.year
            if mo <= 0:
                mo += 12
                yr -= 1
            self._section_label(f"  {calendar.month_name[mo]} {yr}")
            self._render_heatmap(yr, mo, by_day)

    def _render_heatmap(self, year, month, by_day):
        cal = calendar.monthcalendar(year, month)
        outer = ctk.CTkFrame(self.chart_area, fg_color="#1E1E2E", corner_radius=10)
        outer.pack(fill="x", padx=20, pady=6)

        days_header = ["M", "T", "W", "T", "F", "S", "S"]
        for c, lbl in enumerate(days_header):
            ctk.CTkLabel(outer, text=lbl, font=ctk.CTkFont(size=11, weight="bold"), text_color="#585B70", width=36).grid(row=0, column=c, padx=2, pady=(8, 2))

        today = datetime.date.today()
        for r, week in enumerate(cal):
            for c, day in enumerate(week):
                if day == 0:
                    ctk.CTkFrame(outer, fg_color="transparent", width=36, height=36).grid(row=r+1, column=c, padx=2, pady=2)
                    continue
                d_str = f"{year}-{month:02d}-{day:02d}"
                count = len(by_day.get(d_str, []))
                heat_idx = min(count, len(self.HEAT_COLORS)-1)
                is_today = (year == today.year and month == today.month and day == today.day)
                fg = "#89B4FA" if is_today else self.HEAT_COLORS[heat_idx]
                tc = "#11111B" if (is_today or heat_idx >= 3) else "#A6ACCD"
                ctk.CTkButton(outer, text=str(day), width=36, height=36, corner_radius=6, fg_color=fg, hover_color="#45475A", text_color=tc, font=ctk.CTkFont(size=12), command=lambda ds=d_str: self._show_day_popup(ds, by_day)).grid(row=r+1, column=c, padx=2, pady=2)

        # legend
        legend = ctk.CTkFrame(outer, fg_color="transparent")
        legend.grid(row=len(cal)+1, column=0, columnspan=7, pady=(6, 10), padx=6, sticky="w")
        ctk.CTkLabel(legend, text="Less", font=ctk.CTkFont(size=10), text_color="#585B70").pack(side="left", padx=(0, 4))
        for color in self.HEAT_COLORS[1:]:
            ctk.CTkFrame(legend, fg_color=color, width=16, height=16, corner_radius=3).pack(side="left", padx=2)
        ctk.CTkLabel(legend, text="More", font=ctk.CTkFont(size=10), text_color="#585B70").pack(side="left", padx=(4, 0))

    def _show_day_popup(self, day_str, by_day):
        tasks = by_day.get(day_str, [])
        if not tasks:
            return
        popup = ctk.CTkToplevel(self)
        popup.title(f"Tasks on {day_str}")
        popup.geometry("400x320")
        popup.attributes("-topmost", True)
        popup.configure(fg_color="#1E1E2E")
        ctk.CTkLabel(popup, text=f"📅 {day_str}", font=ctk.CTkFont(family="Roboto", size=16, weight="bold"), text_color="#89B4FA").pack(pady=(20, 10))
        scroll = ctk.CTkScrollableFrame(popup, fg_color="#181825", corner_radius=10)
        scroll.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        for t in tasks:
            r = t.get("completion_rating")
            row = ctk.CTkFrame(scroll, fg_color="#313244", corner_radius=8)
            row.pack(fill="x", pady=4, padx=4)
            ctk.CTkLabel(row, text=f"✅ {t['text']}", font=ctk.CTkFont(size=13), text_color="#CDD6F4", anchor="w").pack(side="left", padx=10, pady=8)
            if r is not None:
                ctk.CTkLabel(row, text=f"⭐{r}", font=ctk.CTkFont(size=12, weight="bold"), text_color="#A6E3A1").pack(side="right", padx=10)

    # ── UI helpers ─────────────────────────────────────────────────

    def _section_label(self, text):
        ctk.CTkLabel(self.chart_area, text=text, font=ctk.CTkFont(family="Roboto", size=14, weight="bold"), text_color="#CBA6F7", anchor="w").pack(fill="x", padx=20, pady=(14, 4))

    def _empty_label(self, text):
        ctk.CTkLabel(self.chart_area, text=text, font=ctk.CTkFont(size=13), text_color="#585B70").pack(pady=10)

    def _stat_row_inline(self, stats):
        row = ctk.CTkFrame(self.chart_area, fg_color="transparent")
        row.pack(fill="x", padx=20, pady=6)
        for i, (label, value, color) in enumerate(stats):
            card = ctk.CTkFrame(row, fg_color="#1E1E2E", corner_radius=10)
            card.pack(side="left", expand=True, fill="x", padx=5)
            ctk.CTkLabel(card, text=value, font=ctk.CTkFont(family="Roboto", size=20, weight="bold"), text_color=color).pack(pady=(10, 2))
            ctk.CTkLabel(card, text=label, font=ctk.CTkFont(size=11), text_color="#585B70").pack(pady=(0, 10))

    def _task_row(self, text, rating, priority, dim=False):
        pri_colors = {"High": "#F38BA8", "Medium": "#F9E2AF", "Low": "#A6E3A1"}
        card = ctk.CTkFrame(self.chart_area, fg_color="#313244" if not dim else "#1E1E2E", corner_radius=8)
        card.pack(fill="x", padx=20, pady=3)
        card.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(card, text=f"  {text}", font=ctk.CTkFont(size=13), text_color="#A6ACCD" if dim else "#CDD6F4", anchor="w").grid(row=0, column=0, sticky="w", padx=8, pady=8)
        if rating is not None:
            r_color = "#A6E3A1" if rating >= 7 else "#F9E2AF" if rating >= 4 else "#F38BA8"
            ctk.CTkLabel(card, text=f"⭐ {rating}/10", font=ctk.CTkFont(size=12, weight="bold"), text_color=r_color).grid(row=0, column=1, padx=8)
        p_color = pri_colors.get(priority, "#A6ACCD")
        ctk.CTkLabel(card, text=f" {priority} ", font=ctk.CTkFont(size=10, weight="bold"), fg_color=p_color, text_color="#11111B", corner_radius=5).grid(row=0, column=2, padx=8)

    def _render_focus_logs(self, pomodoro):
        self._section_label("🍅  Recent Focus Sessions")
        recent = pomodoro[-5:][::-1] # Last 5
        for p in recent:
            row = ctk.CTkFrame(self.chart_area, fg_color="#1E1E2E", corner_radius=8)
            row.pack(fill="x", padx=20, pady=2)
            time_str = p["timestamp"][11:16] # HH:MM
            status_color = "#A6E3A1" if p["status"] == "completed" else "#F38BA8"
            ctk.CTkLabel(row, text=f"  {time_str} - {p['duration']} min session", font=ctk.CTkFont(size=12), text_color="#CDD6F4").pack(side="left", padx=10, pady=5)
            ctk.CTkLabel(row, text=f" {p['status'].upper()} ", font=ctk.CTkFont(size=10, weight="bold"), fg_color=status_color, text_color="#11111B", corner_radius=5).pack(side="right", padx=10)
