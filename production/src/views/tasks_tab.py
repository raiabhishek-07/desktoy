import customtkinter as ctk
from .completion_dialog import CompletionRatingDialog
from .edit_task_dialog import EditTaskDialog

class TasksTab(ctk.CTkFrame):
    def __init__(self, parent, controller, fonts):
        super().__init__(parent, fg_color="transparent")
        self.controller = controller
        self.fonts = fonts
        self._build_ui()

    def _build_ui(self):
        self.grid_rowconfigure(2, weight=1)
        self.grid_columnconfigure(0, weight=1)

        input_frame = ctk.CTkFrame(self, fg_color="transparent")
        input_frame.grid(row=0, column=0, sticky="ew", padx=20, pady=20)
        input_frame.grid_columnconfigure(0, weight=1)

        self.task_entry = ctk.CTkEntry(input_frame, placeholder_text="Add a new task...", font=self.fonts["body"], height=45, corner_radius=20)
        self.task_entry.grid(row=0, column=0, sticky="ew", padx=(0, 15))
        self.task_entry.bind("<Return>", lambda e: self.on_add())

        ctk.CTkButton(input_frame, text="🎤", font=self.fonts["header"], width=45, height=45, corner_radius=20, fg_color="#F5C2E7", command=self.controller.start_voice_input_task).grid(row=0, column=1, padx=(0, 15))
        ctk.CTkButton(input_frame, text="Add Task ➕", font=self.fonts["header"], width=120, height=45, corner_radius=20, fg_color="#A6E3A1", text_color="#11111B", command=self.on_add).grid(row=0, column=2)

        filter_frame = ctk.CTkFrame(self, fg_color="transparent")
        filter_frame.grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 10))
        self.search_entry = ctk.CTkEntry(filter_frame, placeholder_text="🔍 Search tasks...", font=self.fonts["body"], height=35, corner_radius=15)
        self.search_entry.pack(side="left", fill="x", expand=True, padx=(0, 15))
        self.search_entry.bind("<KeyRelease>", lambda e: self.on_filter())

        self.filter_var = ctk.StringVar(value="All")
        for p in ["All", "High", "Medium", "Low"]:
            ctk.CTkRadioButton(filter_frame, text=p, variable=self.filter_var, value=p, font=ctk.CTkFont(size=12), command=self.on_filter, width=70).pack(side="left")

        self.sub_tabs = ctk.CTkTabview(self, fg_color="#11111B", segmented_button_selected_color="#CBA6F7")
        self.sub_tabs.grid(row=2, column=0, sticky="nsew", padx=20, pady=(0, 20))
        self.sub_tabs.add("⏳ Pending")
        self.sub_tabs.add("✅ Completed")
        
        self.pending_scroll = ctk.CTkScrollableFrame(self.sub_tabs.tab("⏳ Pending"), fg_color="transparent")
        self.pending_scroll.pack(fill="both", expand=True)
        self.completed_scroll = ctk.CTkScrollableFrame(self.sub_tabs.tab("✅ Completed"), fg_color="transparent")
        self.completed_scroll.pack(fill="both", expand=True)

    def on_add(self):
        txt = self.task_entry.get().strip()
        if txt: self.controller.add_task(txt); self.task_entry.delete(0, "end")

    def on_filter(self):
        self.controller.filter_tasks(self.search_entry.get(), self.filter_var.get())

    def refresh(self, tasks):
        for w in self.pending_scroll.winfo_children(): w.destroy()
        for w in self.completed_scroll.winfo_children(): w.destroy()
        
        priority_map = {"High": 1, "Medium": 2, "Low": 3}
        sorted_tasks = sorted(tasks, key=lambda t: (t.get("status") == "completed", priority_map.get(t.get("priority", "Medium"), 2), t.get("id")))

        for task in sorted_tasks:
            is_done = task.get("status") == "completed"
            scroll = self.completed_scroll if is_done else self.pending_scroll
            self._render_card(scroll, task)

    def _render_card(self, parent, task):
        card = ctk.CTkFrame(parent, fg_color="#181825" if task.get("status")=="completed" else "#313244", corner_radius=10)
        card.pack(fill="x", pady=5, padx=5)
        
        top = ctk.CTkFrame(card, fg_color="transparent")
        top.pack(fill="x", padx=10, pady=5)
        
        var = ctk.BooleanVar(value=task.get("status")=="completed")
        def toggle():
            new_status = "completed" if var.get() else "pending"
            if new_status == "completed":
                CompletionRatingDialog(self.master, task, lambda tid, data: self.controller.update_task(tid, {"status": "completed", **data}))
            else: self.controller.update_task(task["id"], {"status": "pending"})
        
        ctk.CTkCheckBox(top, text="", width=20, variable=var, command=toggle).pack(side="left", padx=5)
        
        p = task.get("priority", "Medium")
        p_colors = {"High": "#F38BA8", "Medium": "#F9E2AF", "Low": "#A6E3A1"}
        ctk.CTkLabel(top, text=f" {p.upper()} ", font=ctk.CTkFont(size=10, weight="bold"), fg_color=p_colors.get(p), text_color="#11111B", corner_radius=5).pack(side="left", padx=5)
        
        ctk.CTkLabel(top, text=task["text"], font=ctk.CTkFont(size=15, overstrike=var.get()), text_color="#CBA6F7" if not var.get() else "#A6ACCD").pack(side="left", padx=5)
        
        ctk.CTkButton(top, text="🗑️", width=30, height=30, fg_color="#F38BA8", command=lambda: self.controller.delete_task(task["id"])).pack(side="right", padx=2)
        ctk.CTkButton(top, text="✏️", width=30, height=30, fg_color="#89B4FA", command=lambda: EditTaskDialog(self.master, task, self.controller.update_task)).pack(side="right", padx=2)

        if task.get("subtasks"):
            sub_frame = ctk.CTkFrame(card, fg_color="transparent")
            sub_frame.pack(fill="x", padx=40, pady=5)
            for i, st in enumerate(task["subtasks"]):
                row = ctk.CTkFrame(sub_frame, fg_color="transparent")
                row.pack(fill="x")
                st_var = ctk.BooleanVar(value=st.get("completed"))
                ctk.CTkCheckBox(row, text=st["text"], font=ctk.CTkFont(size=13), variable=st_var, command=lambda idx=i: self.controller.toggle_subtask(task["id"], idx, st_var.get())).pack(side="left")
                
                elap = st.get("elapsed_seconds", 0)
                m, s = divmod(int(elap), 60)
                clr = "#A6E3A1" if st.get("timer_running") else "#585B70"
                ctk.CTkButton(row, text=f"⏱️ {m:02d}:{s:02d}", font=ctk.CTkFont(size=11), width=60, height=24, fg_color=clr, text_color="#11111B", command=lambda idx=i: self.controller.toggle_subtask_timer(task["id"], idx)).pack(side="right", padx=5)
