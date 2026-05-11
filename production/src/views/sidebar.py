import customtkinter as ctk
from tkcalendar import Calendar

class Sidebar(ctk.CTkFrame):
    def __init__(self, parent, controller, fonts):
        super().__init__(parent, width=240, corner_radius=0, fg_color="#1E1E2E")
        self.controller = controller
        self.fonts = fonts
        self._build_ui()

    def _build_ui(self):
        self.grid_rowconfigure(8, weight=1)

        self.logo_label = ctk.CTkLabel(self, text="🤖 DeskToy Hub", font=self.fonts["title"], text_color="#CBA6F7")
        self.logo_label.grid(row=0, column=0, padx=20, pady=(30, 20))

        self.esp_status = ctk.CTkLabel(self, text="🔴 ESP32: Offline", font=self.fonts["body"], text_color="#F38BA8")
        self.esp_status.grid(row=1, column=0, padx=20, pady=5, sticky="w")

        self.focus_btn = ctk.CTkButton(self, text="🍅 Start Focus Mode", font=self.fonts["header"], 
                                        corner_radius=20, height=40, fg_color="#F38BA8", text_color="#11111B",
                                        command=self.controller.toggle_focus_mode)
        self.focus_btn.grid(row=2, column=0, padx=20, pady=10, sticky="ew")
        
        self.focus_timer_label = ctk.CTkLabel(self, text="", font=self.fonts["title"], text_color="#F38BA8")
        self.focus_timer_label.grid(row=2, column=0, pady=(45, 0))

        ctk.CTkLabel(self, text="📅 Deadline Calendar", font=self.fonts["header"], text_color="#89B4FA").grid(row=3, column=0, padx=20, pady=(20, 5), sticky="w")
        self.mini_cal = Calendar(self, background="#1E1E2E", foreground="#CDD6F4", borderwidth=0, headersbackground="#313244", normalbackground="#1E1E2E", weekendbackground="#1E1E2E", othermonthbackground="#11111B", othermonthwebackground="#11111B")
        self.mini_cal.grid(row=4, column=0, padx=20, pady=(0, 10), sticky="ew")

        ctk.CTkLabel(self, text="🔌 Connected Devices", font=self.fonts["header"], text_color="#A6E3A1").grid(row=5, column=0, padx=20, pady=(10, 5), sticky="w")
        self.device_list_frame = ctk.CTkFrame(self, fg_color="#181825", corner_radius=10, height=80)
        self.device_list_frame.grid(row=6, column=0, padx=20, pady=(0, 10), sticky="ew")
        
        self.server_btn = ctk.CTkButton(self, text="Start Server", font=self.fonts["header"], 
                                        corner_radius=20, height=45, fg_color="#89B4FA", text_color="#11111B",
                                        command=self.controller.toggle_server)
        self.server_btn.grid(row=7, column=0, padx=20, pady=30, sticky="ew")

    def update_devices(self, devices):
        for w in self.device_list_frame.winfo_children(): w.destroy()
        for device_id, client in devices.items():
            ctk.CTkLabel(self.device_list_frame, text=f"• {client['name']} ({client['status']})", font=self.fonts["body"], text_color="#A6ACCD").pack(anchor="w", padx=10, pady=2)

    def highlight_deadlines(self, tasks):
        self.mini_cal.calevent_remove('all')
        for t in tasks:
            dl = t.get("deadline")
            if dl:
                try:
                    import datetime
                    dt = datetime.datetime.strptime(dl, "%Y-%m-%d").date()
                    self.mini_cal.calevent_create(dt, 'Deadline', 'deadline')
                except: pass
        self.mini_cal.tag_config('deadline', background='#F38BA8', foreground='white')
