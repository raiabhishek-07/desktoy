import customtkinter as ctk
import datetime


class CompletionRatingDialog(ctk.CTkToplevel):
    """Dialog shown when a task is marked complete — collects self-rating and improvement notes."""

    def __init__(self, parent, task: dict, on_save):
        super().__init__(parent)
        self.task = task
        self.on_save = on_save
        self.rating = 7
        self.rating_btns = []
        self.notes = []

        self.title("Task Completed!")
        self.geometry("520x620")
        self.attributes("-topmost", True)
        self.configure(fg_color="#1E1E2E")
        self.resizable(False, False)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(7, weight=1)
        self._build_ui()

    def _build_ui(self):
        # Header
        header = ctk.CTkFrame(self, fg_color="#181825", corner_radius=0)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(header, text="🎉 Task Completed!", font=ctk.CTkFont(family="Roboto", size=22, weight="bold"), text_color="#A6E3A1").grid(row=0, column=0, pady=(20, 5))
        task_title = self.task.get("text", "")
        if len(task_title) > 55: task_title = task_title[:52] + "..."
        ctk.CTkLabel(header, text=f'"{task_title}"', font=ctk.CTkFont(family="Roboto", size=13), text_color="#A6ACCD", wraplength=400).grid(row=1, column=0, pady=(0, 20))

        # Rating Section
        rating_header = ctk.CTkFrame(self, fg_color="transparent")
        rating_header.grid(row=1, column=0, sticky="ew", padx=30, pady=(20, 5))
        rating_header.grid_columnconfigure(0, weight=1)
        
        ctk.CTkLabel(rating_header, text="⭐  Rate your performance", font=ctk.CTkFont(family="Roboto", size=16, weight="bold"), text_color="#CBA6F7").grid(row=0, column=0, sticky="w")
        
        # Big dynamic rating number display
        self.rating_val_label = ctk.CTkLabel(rating_header, text=f"{self.rating} / 10", font=ctk.CTkFont(family="Roboto", size=20, weight="bold"), text_color="#A6E3A1")
        self.rating_val_label.grid(row=0, column=1, sticky="e")

        # The Slider
        self.slider = ctk.CTkSlider(self, from_=1, to=10, number_of_steps=9, command=self._slider_event, button_color="#CBA6F7", button_hover_color="#B4BEFE", progress_color="#A6E3A1")
        self.slider.set(self.rating)
        self.slider.grid(row=2, column=0, padx=30, pady=(10, 5), sticky="ew")
        
        self.rating_label = ctk.CTkLabel(self, text=self._rating_text(self.rating), font=ctk.CTkFont(family="Roboto", size=14, slant="italic"), text_color="#A6ACCD")
        self.rating_label.grid(row=3, column=0, pady=(5, 10))

        # Quick improvement tags
        ctk.CTkLabel(self, text="📝  What do you want to improve?", font=ctk.CTkFont(family="Roboto", size=15, weight="bold"), text_color="#89B4FA").grid(row=4, column=0, padx=30, pady=(15, 10), sticky="w")
        
        chip_frame = ctk.CTkFrame(self, fg_color="#181825", corner_radius=12)
        chip_frame.grid(row=5, column=0, sticky="ew", padx=30)
        chip_frame.grid_columnconfigure((0, 1, 2), weight=1)
        
        quick_tags = ["🎯 Focus", "⚡ Speed", "🗂️ Planning", "🔍 Research", "😴 Rest more", "⏰ Time mgmt"]
        self.chip_vars = {}
        for j, tag in enumerate(quick_tags):
            v = ctk.BooleanVar(value=False)
            self.chip_vars[tag] = v
            cb = ctk.CTkCheckBox(
                chip_frame, 
                text=tag, 
                variable=v, 
                font=ctk.CTkFont(size=13), 
                text_color="#CDD6F4", 
                fg_color="#89B4FA", 
                hover_color="#B4BEFE",
                border_color="#45475A",
                border_width=2,
                corner_radius=6
            )
            cb.grid(row=j//3, column=j%3, padx=15, pady=12, sticky="w")

        # Custom note input
        add_frame = ctk.CTkFrame(self, fg_color="transparent")
        add_frame.grid(row=6, column=0, sticky="ew", padx=30, pady=(10, 5))
        add_frame.grid_columnconfigure(0, weight=1)
        self.note_entry = ctk.CTkEntry(add_frame, placeholder_text="Add a custom improvement point...", font=ctk.CTkFont(size=13), height=38, corner_radius=12, border_color="#45475A")
        self.note_entry.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.note_entry.bind("<Return>", lambda e: self._add_note())
        ctk.CTkButton(add_frame, text="Add", width=55, height=38, corner_radius=12, fg_color="#89B4FA", text_color="#11111B", hover_color="#B4BEFE", command=self._add_note).grid(row=0, column=1)

        self.notes_scroll = ctk.CTkScrollableFrame(self, fg_color="#11111B", corner_radius=10, height=80)
        self.notes_scroll.grid(row=7, column=0, sticky="nsew", padx=30, pady=(0, 10))
        self.notes_scroll.grid_columnconfigure(0, weight=1)

        # Footer
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.grid(row=8, column=0, sticky="ew", padx=30, pady=(5, 20))
        footer.grid_columnconfigure(0, weight=1)
        ctk.CTkButton(footer, text="Skip", fg_color="#313244", hover_color="#45475A", text_color="#A6ACCD", width=80, height=42, corner_radius=12, command=self._skip).grid(row=0, column=0, sticky="e", padx=(0, 10))
        ctk.CTkButton(footer, text="Save & Close  ✅", fg_color="#A6E3A1", hover_color="#94E2D5", text_color="#11111B", height=42, corner_radius=12, font=ctk.CTkFont(weight="bold"), command=self._save).grid(row=0, column=1)

    def _slider_event(self, value):
        self.rating = int(value)
        self.rating_val_label.configure(text=f"{self.rating} / 10")
        
        # dynamic color mapping
        if self.rating <= 3:
            c = "#F38BA8"
        elif self.rating <= 6:
            c = "#F9E2AF"
        else:
            c = "#A6E3A1"
            
        self.rating_val_label.configure(text_color=c)
        self.slider.configure(progress_color=c)
        self.rating_label.configure(text=self._rating_text(self.rating))

    def _rating_text(self, r):
        texts = {1:"😞 Really struggled",2:"😟 Very difficult",3:"😕 Tough session",4:"😐 Could be better",5:"🙂 It was okay",6:"😊 Decent work",7:"😄 Good job!",8:"🌟 Great session!",9:"🚀 Outstanding!",10:"🏆 Perfect performance!"}
        return texts.get(r, "")

    def _add_note(self):
        text = self.note_entry.get().strip()
        if not text: return
        self.notes.append(text)
        self.note_entry.delete(0, "end")
        self._refresh_notes()

    def _refresh_notes(self):
        for w in self.notes_scroll.winfo_children(): w.destroy()
        for i, note in enumerate(self.notes):
            row = ctk.CTkFrame(self.notes_scroll, fg_color="transparent")
            row.pack(fill="x", pady=1)
            row.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(row, text=f"• {note}", font=ctk.CTkFont(size=12), text_color="#A6ACCD", anchor="w").grid(row=0, column=0, sticky="w")
            ctk.CTkButton(row, text="✕", width=22, height=22, corner_radius=11, fg_color="#F38BA8", hover_color="#eba0ac", text_color="#11111B", command=lambda idx=i: self._remove_note(idx)).grid(row=0, column=1, padx=4)

    def _remove_note(self, idx):
        if 0 <= idx < len(self.notes): self.notes.pop(idx)
        self._refresh_notes()

    def _collect_data(self):
        all_notes = list(self.notes)
        for tag, var in self.chip_vars.items():
            if var.get(): all_notes.append(tag)
        return {"completion_rating": self.rating, "improvement_notes": all_notes, "completed_at": datetime.datetime.now().isoformat()}

    def _save(self):
        if self.on_save: self.on_save(self.task["id"], self._collect_data())
        self.destroy()

    def _skip(self):
        if self.on_save: self.on_save(self.task["id"], {"completion_rating": None, "improvement_notes": [], "completed_at": datetime.datetime.now().isoformat()})
        self.destroy()
