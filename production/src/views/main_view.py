import customtkinter as ctk
import pystray
import threading
from .sidebar import Sidebar
from .tasks_tab import TasksTab
from .chat_tab import ChatTab
from .analytics_view import AnalyticsView
from .settings_tab import SettingsTab

class MainView(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Desk Toy Control Panel")
        self.geometry("1150x750")
        self.minsize(1000, 700)
        
        self.fonts = {
            "title": ctk.CTkFont(family="Roboto", size=26, weight="bold"),
            "header": ctk.CTkFont(family="Roboto", size=16, weight="bold"),
            "body": ctk.CTkFont(family="Roboto", size=15),
            "mono": ctk.CTkFont(family="Consolas", size=14)
        }
        
        self.container = ctk.CTkFrame(self, fg_color="transparent")
        self.container.pack(fill="both", expand=True)
        self.container.grid_rowconfigure(0, weight=1)
        self.container.grid_columnconfigure(1, weight=1)

        self.controller = None
        self.tray_icon = None
        self.protocol("WM_DELETE_WINDOW", self.hide_to_tray)
        
        self.bind_all("<Control-n>", lambda e: self.tasks_tab.task_entry.focus())
        self.bind_all("<Control-t>", lambda e: self.chat_tab.chat_entry.focus())

    def set_controller(self, controller):
        self.controller = controller
        self._build_dashboard()

    def _build_dashboard(self):
        self.sidebar = Sidebar(self.container, self.controller, self.fonts)
        self.sidebar.grid(row=0, column=0, sticky="nsew")

        self.tabview = ctk.CTkTabview(self.container, corner_radius=15, fg_color="#181825")
        self.tabview.grid(row=0, column=1, padx=20, pady=20, sticky="nsew")

        self.tasks_tab = TasksTab(self.tabview.add("📋 Tasks"), self.controller, self.fonts)
        self.tasks_tab.pack(fill="both", expand=True)

        self.chat_tab = ChatTab(self.tabview.add("🤖 AI Chat"), self.controller, self.fonts)
        self.chat_tab.pack(fill="both", expand=True)

        self.analytics_tab = AnalyticsView(self.tabview.add("📊 Analytics"), 
                                           get_tasks_fn=lambda: self.controller.model.tasks,
                                           get_pomodoro_fn=lambda: self.controller.model.pomodoro_log)
        self.analytics_tab.pack(fill="both", expand=True)

        self.history_display = ctk.CTkTextbox(self.tabview.add("📜 History"), wrap="word", font=self.fonts["mono"], fg_color="#11111B", state="disabled")
        self.history_display.pack(fill="both", expand=True, padx=20, pady=20)

        self.settings_tab = SettingsTab(self.tabview.add("⚙️ Settings"), self.controller, self.fonts)
        self.settings_tab.pack(fill="both", expand=True)

        self.tabview.configure(command=self._on_tab_change)

    def _on_tab_change(self):
        if self.tabview.get() == "📊 Analytics": self.analytics_tab.refresh()

    def refresh_task_list(self, tasks): self.tasks_tab.refresh(tasks)
    def highlight_deadlines(self, tasks): self.sidebar.highlight_deadlines(tasks)
    def update_device_list(self, devices): self.sidebar.update_devices(devices)
    def update_model_list(self, models): self.chat_tab.update_models(models)
    def get_selected_model(self): return self.chat_tab.model_var.get()
    def update_focus_ui(self, is_active, time_str=""):
        self.sidebar.focus_btn.configure(text="Stop Focus" if is_active else "🍅 Start Focus")
        self.sidebar.focus_timer_label.configure(text=time_str)
    
    def update_server_button(self, is_running):
        self.sidebar.server_btn.configure(text="Stop Server" if is_running else "Start Server")
        self.sidebar.esp_status.configure(text="🟢 ESP32: Running" if is_running else "🔴 ESP32: Offline")

    def append_chat(self, sender, message):
        self.chat_tab.append(sender, message)
        self.history_display.configure(state="normal")
        self.history_display.insert("end", f"[{sender}]: {message}\n\n")
        self.history_display.see("end")
        self.history_display.configure(state="disabled")

    def show_splash_screen(self): pass # For now
    def show_onboarding_screen(self): pass # For now
    def show_main_dashboard(self): pass

    def hide_to_tray(self):
        self.withdraw()
        if not self.tray_icon: self.create_tray_icon()

    def create_tray_icon(self):
        from PIL import Image
        image = Image.new('RGB', (64, 64), color=(30, 30, 46))
        menu = pystray.Menu(pystray.MenuItem("Show Hub", lambda: self.deiconify()), pystray.MenuItem("Quit", lambda: self.quit()))
        self.tray_icon = pystray.Icon("DeskToy", image, "DeskToy Hub", menu)
        threading.Thread(target=self.tray_icon.run, daemon=True).start()
