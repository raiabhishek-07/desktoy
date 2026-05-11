import customtkinter as ctk

class SettingsTab(ctk.CTkFrame):
    def __init__(self, parent, controller, fonts):
        super().__init__(parent, fg_color="transparent")
        self.controller = controller
        self.fonts = fonts
        self._build_ui()

    def _build_ui(self):
        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=20, pady=20)
        
        ctk.CTkLabel(scroll, text="⚙️ App Settings", font=self.fonts["title"], text_color="#CBA6F7").pack(pady=(0, 20))
        
        self.entries = {}
        self._add_row(scroll, "user_name", "User Name", "")
        self._add_row(scroll, "ollama_url", "Ollama API URL", "http://localhost:11434")
        self._add_row(scroll, "ws_port", "WebSocket Port", "8765")
        self._add_row(scroll, "wake_word", "Wake Word", "hey toy")
        
        ctk.CTkLabel(scroll, text="Voice & Audio", font=self.fonts["header"], text_color="#89B4FA").pack(pady=(20, 10), anchor="w")
        self._add_row(scroll, "tts_voice_id", "TTS Voice ID (0-2)", "1")
        
        save_btn = ctk.CTkButton(scroll, text="Save Settings ✅", font=self.fonts["header"], height=45, fg_color="#A6E3A1", text_color="#11111B", command=self.on_save)
        save_btn.pack(pady=30, fill="x")

        # Data Management Section
        ctk.CTkLabel(scroll, text="📦 Data Management", font=self.fonts["header"], text_color="#89B4FA").pack(pady=(20, 10), anchor="w")
        data_frame = ctk.CTkFrame(scroll, fg_color="transparent")
        data_frame.pack(fill="x")
        
        ctk.CTkButton(data_frame, text="📥 Import CSV", font=ctk.CTkFont(size=12), width=120, height=35, fg_color="#89B4FA", text_color="#11111B", command=self.controller.handle_import).pack(side="left", padx=5)
        ctk.CTkButton(data_frame, text="📤 Export CSV", font=ctk.CTkFont(size=12), width=120, height=35, fg_color="#A6E3A1", text_color="#11111B", command=lambda: self.controller.handle_export("csv")).pack(side="left", padx=5)
        ctk.CTkButton(data_frame, text="📝 Export MD", font=ctk.CTkFont(size=12), width=120, height=35, fg_color="#CBA6F7", text_color="#11111B", command=lambda: self.controller.handle_export("md")).pack(side="left", padx=5)

    def _add_row(self, parent, key, label, default):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=10)
        ctk.CTkLabel(row, text=label, font=self.fonts["body"], width=150, anchor="w").pack(side="left")
        entry = ctk.CTkEntry(row, font=self.fonts["body"], width=250)
        entry.insert(0, str(default))
        entry.pack(side="right")
        self.entries[key] = entry

    def on_save(self):
        data = {k: e.get() for k, e in self.entries.items()}
        try: data["ws_port"] = int(data["ws_port"])
        except: pass
        try: data["tts_voice_id"] = int(data["tts_voice_id"])
        except: pass
        self.controller.handle_save_settings(data)
