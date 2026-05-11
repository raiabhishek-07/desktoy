import customtkinter as ctk

class ChatTab(ctk.CTkFrame):
    def __init__(self, parent, controller, fonts):
        super().__init__(parent, fg_color="transparent")
        self.controller = controller
        self.fonts = fonts
        self._build_ui()

    def _build_ui(self):
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        model_frame = ctk.CTkFrame(self, fg_color="#11111B", corner_radius=15)
        model_frame.grid(row=0, column=0, sticky="ew", padx=20, pady=(20, 10))
        ctk.CTkLabel(model_frame, text="⚙️ Active Model:", font=self.fonts["header"]).pack(side="left", padx=15, pady=10)
        
        self.model_var = ctk.StringVar()
        self.model_dropdown = ctk.CTkOptionMenu(model_frame, values=["..."], variable=self.model_var, font=self.fonts["body"])
        self.model_dropdown.pack(side="left", padx=(0, 15), pady=10)

        self.chat_display = ctk.CTkTextbox(self, wrap="word", font=self.fonts["body"], fg_color="#11111B", border_width=2, state="disabled")
        self.chat_display.grid(row=1, column=0, sticky="nsew", padx=20, pady=10)

        input_frame = ctk.CTkFrame(self, fg_color="transparent")
        input_frame.grid(row=2, column=0, sticky="ew", padx=20, pady=(0, 20))
        input_frame.grid_columnconfigure(0, weight=1)

        self.chat_entry = ctk.CTkEntry(input_frame, placeholder_text="Ask your Desk Toy AI...", font=self.fonts["body"], height=50, corner_radius=25)
        self.chat_entry.grid(row=0, column=0, sticky="ew", padx=(0, 15))
        self.chat_entry.bind("<Return>", lambda e: self.on_send())

        ctk.CTkButton(input_frame, text="🎤", font=self.fonts["header"], width=50, height=50, corner_radius=25, fg_color="#F5C2E7", command=self.controller.start_voice_input_chat).grid(row=0, column=1, padx=(0, 15))
        ctk.CTkButton(input_frame, text="Send 🚀", font=self.fonts["header"], width=120, height=50, corner_radius=25, fg_color="#CBA6F7", command=self.on_send).grid(row=0, column=2)

    def on_send(self):
        msg = self.chat_entry.get().strip()
        if msg: self.controller.send_chat_message(msg); self.chat_entry.delete(0, "end")

    def append(self, sender, message):
        self.chat_display.configure(state="normal")
        self.chat_display.insert("end", f"[{sender}]: {message}\n\n")
        self.chat_display.see("end")
        self.chat_display.configure(state="disabled")

    def update_models(self, models):
        self.model_dropdown.configure(values=models)
        if not self.model_var.get() in models: self.model_var.set(models[0])
