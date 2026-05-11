import customtkinter as ctk
from typing import Callable, Dict, Any
from tkcalendar import DateEntry

class EditTaskDialog(ctk.CTkToplevel):
    def __init__(self, parent, task: Dict[str, Any], on_save: Callable):
        super().__init__(parent)
        self.task = task
        self.on_save = on_save
        self.subtasks = list(task.get("subtasks", []))
        
        self.title("Edit Task Details")
        self.geometry("550x700")
        self.attributes("-topmost", True)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(5, weight=1) # Allow subtask area to expand
        
        self.st_entries = []
        
        self.configure(fg_color="#1E1E2E")
        
        self.fonts = {
            "title": ctk.CTkFont(family="Roboto", size=18, weight="bold"),
            "body": ctk.CTkFont(family="Roboto", size=14)
        }
        
        self._build_ui()
        self.load_data()
        
    def _build_ui(self):
        # Title
        ctk.CTkLabel(self, text="📝 Task Title", font=self.fonts["title"], text_color="#CBA6F7").grid(row=0, column=0, sticky="w", padx=20, pady=(20, 5))
        self.title_entry = ctk.CTkEntry(self, font=self.fonts["body"], height=40, border_color="#45475A", corner_radius=10)
        self.title_entry.grid(row=1, column=0, sticky="ew", padx=20)
        
        # Flex Row for Status, Priority, Duration, Deadline
        meta_frame = ctk.CTkFrame(self, fg_color="transparent")
        meta_frame.grid(row=2, column=0, sticky="ew", padx=20, pady=15)
        meta_frame.grid_columnconfigure((0, 1, 2, 3, 4), weight=1)
        
        # Status
        ctk.CTkLabel(meta_frame, text="Status", font=self.fonts["body"]).grid(row=0, column=0, sticky="w")
        self.status_var = ctk.StringVar(value="pending")
        self.status_menu = ctk.CTkOptionMenu(meta_frame, values=["pending", "completed", "postponed"], variable=self.status_var, fg_color="#313244", button_color="#45475A", corner_radius=8, width=100)
        self.status_menu.grid(row=1, column=0, sticky="ew", padx=(0, 10))
        
        # Priority
        ctk.CTkLabel(meta_frame, text="Priority", font=self.fonts["body"]).grid(row=0, column=1, sticky="w")
        self.priority_var = ctk.StringVar(value="Medium")
        self.priority_menu = ctk.CTkOptionMenu(meta_frame, values=["High", "Medium", "Low"], variable=self.priority_var, fg_color="#313244", button_color="#45475A", corner_radius=8, width=100)
        self.priority_menu.grid(row=1, column=1, sticky="ew", padx=(0, 10))
        
        # Duration
        ctk.CTkLabel(meta_frame, text="Est. Time", font=self.fonts["body"]).grid(row=0, column=2, sticky="w")
        self.duration_entry = ctk.CTkEntry(meta_frame, placeholder_text="e.g. 5h", fg_color="#313244", border_color="#45475A", corner_radius=8, width=80)
        self.duration_entry.grid(row=1, column=2, sticky="ew", padx=(0, 10))
        
        # Deadline
        ctk.CTkLabel(meta_frame, text="Deadline", font=self.fonts["body"]).grid(row=0, column=3, sticky="w")
        self.date_entry = DateEntry(meta_frame, width=10, background="#313244", foreground="#CBA6F7", borderwidth=2, date_pattern='y-mm-dd')
        self.date_entry.grid(row=1, column=3, sticky="ew", padx=(0, 10))

        # Repeat
        ctk.CTkLabel(meta_frame, text="Repeat", font=self.fonts["body"]).grid(row=0, column=4, sticky="w")
        self.repeat_var = ctk.StringVar(value="None")
        self.repeat_menu = ctk.CTkOptionMenu(meta_frame, values=["None", "Daily", "Weekly", "Monthly"], variable=self.repeat_var, fg_color="#313244", button_color="#45475A", corner_radius=8, width=100)
        self.repeat_menu.grid(row=1, column=4, sticky="ew")

        # Subtasks Section
        ctk.CTkLabel(self, text="✅ Subtasks", font=self.fonts["title"], text_color="#A6E3A1").grid(row=3, column=0, sticky="w", padx=20, pady=(15, 5))
        
        # Add Subtask Input
        add_st_frame = ctk.CTkFrame(self, fg_color="transparent")
        add_st_frame.grid(row=4, column=0, sticky="ew", padx=20)
        add_st_frame.grid_columnconfigure(0, weight=1)
        
        self.new_st_entry = ctk.CTkEntry(add_st_frame, placeholder_text="Add a subtask...", font=self.fonts["body"], height=35, corner_radius=8)
        self.new_st_entry.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        self.new_st_entry.bind("<Return>", lambda e: self.add_subtask())
        
        add_btn = ctk.CTkButton(add_st_frame, text="Add", width=60, height=35, corner_radius=8, fg_color="#89B4FA", hover_color="#B4BEFE", text_color="#11111B", command=self.add_subtask)
        add_btn.grid(row=0, column=1)
        
        # Subtasks List
        self.st_scroll = ctk.CTkScrollableFrame(self, fg_color="#11111B", corner_radius=10)
        self.st_scroll.grid(row=5, column=0, sticky="nsew", padx=20, pady=10)
        
        # Footer
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.grid(row=6, column=0, sticky="ew", padx=20, pady=20)
        footer.grid_columnconfigure(0, weight=1)
        
        cancel_btn = ctk.CTkButton(footer, text="Cancel", fg_color="#45475A", hover_color="#585B70", command=self.destroy)
        cancel_btn.grid(row=0, column=0, sticky="e", padx=(0, 10))
        
        save_btn = ctk.CTkButton(footer, text="Save Task", fg_color="#A6E3A1", hover_color="#94E2D5", text_color="#11111B", command=self.save)
        save_btn.grid(row=0, column=1, sticky="e")
        
    def load_data(self):
        self.title_entry.insert(0, self.task.get("text", ""))
        self.status_var.set(self.task.get("status", "pending"))
        self.priority_var.set(self.task.get("priority", "Medium"))
        self.duration_entry.insert(0, self.task.get("duration", ""))
        self.repeat_var.set(self.task.get("repeat", "None"))
        
        deadline = self.task.get("deadline", "")
        if deadline:
            try:
                import datetime
                dt = datetime.datetime.strptime(deadline, "%Y-%m-%d")
                self.date_entry.set_date(dt)
            except:
                pass
                
        self.refresh_subtasks()
        
    def sync_subtasks(self):
        for i, entry in enumerate(self.st_entries):
            if i < len(self.subtasks):
                self.subtasks[i]["text"] = entry.get()
                
    def add_subtask(self):
        self.sync_subtasks()
        text = self.new_st_entry.get().strip()
        if text:
            self.subtasks.append({"text": text, "completed": False})
            self.new_st_entry.delete(0, "end")
            self.refresh_subtasks()
            
    def remove_subtask(self, idx):
        self.sync_subtasks()
        if 0 <= idx < len(self.subtasks):
            self.subtasks.pop(idx)
            self.refresh_subtasks()
            
    def refresh_subtasks(self):
        for widget in self.st_scroll.winfo_children():
            widget.destroy()
            
        self.st_entries = []
        for i, st in enumerate(self.subtasks):
            row = ctk.CTkFrame(self.st_scroll, fg_color="transparent")
            row.pack(fill="x", pady=2)
            
            entry = ctk.CTkEntry(row, font=self.fonts["body"], text_color="#A6ACCD", border_width=1, border_color="#313244", fg_color="#181825", corner_radius=5)
            entry.insert(0, st['text'])
            entry.pack(side="left", fill="x", expand=True)
            self.st_entries.append(entry)
            
            del_btn = ctk.CTkButton(row, text="✕", width=24, height=24, corner_radius=12, fg_color="#F38BA8", hover_color="#eba0ac", text_color="#11111B", command=lambda idx=i: self.remove_subtask(idx))
            del_btn.pack(side="right", padx=(5, 0))
            
    def save(self):
        self.sync_subtasks()
        updated_data = {
            "text": self.title_entry.get().strip(),
            "status": self.status_var.get(),
            "priority": self.priority_var.get(),
            "duration": self.duration_entry.get().strip(),
            "deadline": self.date_entry.get(),
            "repeat": self.repeat_var.get(),
            "subtasks": self.subtasks
        }
        self.on_save(self.task["id"], updated_data)
        self.destroy()
