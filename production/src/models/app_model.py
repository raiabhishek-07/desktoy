"""
DeskToy Hub – AppModel (Refactored with Agent + Memory)
Central facade that wires all managers together for the controller.
"""
import os
from .settings_manager import SettingsManager
from .tasks_manager    import TasksManager
from .ai_manager       import AIManager
from .hardware_manager import HardwareManager
from .plugin_manager   import PluginManager
from .memory_manager   import MemoryManager
from .agent_manager    import AgentManager
from .agent_tools      import TaskTool, FocusTool, CalendarTool, HardwareTool, WebSearchTool

BASE_DIR   = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_DIR = os.path.join(BASE_DIR, "config")
MEMORY_DIR = os.path.join(BASE_DIR, "memory_store")


class AppModel:
    def __init__(self):
        # ── Core Managers ──────────────────────────────────────────────────────
        self.settings_mgr = SettingsManager(CONFIG_DIR)
        self.tasks_mgr    = TasksManager(CONFIG_DIR, lambda: self.settings_mgr.settings)
        self.hw_mgr       = HardwareManager(lambda: self.settings_mgr.settings)
        self.plugin_mgr   = PluginManager(os.path.join(BASE_DIR, "plugins"))

        # ── Intelligence Layer ─────────────────────────────────────────────────
        self.memory_mgr = MemoryManager(MEMORY_DIR)

        # Build agent tools (wired into live model data)
        tools = [
            TaskTool(
                tasks_getter = lambda: self.tasks_mgr.tasks,
                add_fn       = lambda text: self.tasks_mgr.add_task(text),
                complete_fn  = lambda tid, d: self.tasks_mgr.update_task(tid, d),
                search_fn    = lambda q: self.memory_mgr.find_similar_tasks(q),
            ),
            FocusTool(
                start_fn     = lambda: None,   # patched by controller after init
                stop_fn      = lambda: None,
                status_getter= lambda: {"active": False},
            ),
            CalendarTool(tasks_getter=lambda: self.tasks_mgr.tasks),
            HardwareTool(
                alert_fn    = self.trigger_esp32_alert,
                command_fn  = self.hw_mgr.send_command,
                device_getter= lambda: self.hw_mgr.connected_clients,
            ),
            WebSearchTool(),
        ]

        self.agent_mgr = AgentManager(
            settings_getter = lambda: self.settings_mgr.settings,
            memory_manager  = self.memory_mgr,
            tools           = tools,
        )

        # Keep legacy ai_manager for STT / TTS (not replaced by agent)
        self.ai_mgr = AIManager(
            lambda: self.settings_mgr.settings,
            lambda: self.settings_mgr.chat_log,
        )

    # ── Property Proxies (controller-compatible) ───────────────────────────────
    @property
    def user_name(self):        return self.settings_mgr.settings.get("user_name", "")
    @property
    def tasks(self):            return self.tasks_mgr.tasks
    @property
    def chat_log(self):         return self.settings_mgr.chat_log
    @property
    def pomodoro_log(self):     return self.settings_mgr.pomodoro_log
    @property
    def connected_clients(self):return self.hw_mgr.connected_clients
    @property
    def is_server_running(self):return self.hw_mgr.is_server_running

    # ── Settings ───────────────────────────────────────────────────────────────
    def save_settings(self, d): self.settings_mgr.save_settings(d)
    def save_user_name(self, n):self.settings_mgr.save_settings({"user_name": n})

    # ── Chat / Memory ──────────────────────────────────────────────────────────
    def add_chat_msg(self, sender, text):
        self.settings_mgr.add_chat_msg(sender, text)
        # Also persist to vector store for semantic recall
        self.memory_mgr.add_conversation(sender, text)

    def get_llm_response(self, text, model_name, callback):
        """Routes through the agentic layer with memory context."""
        self.agent_mgr.chat(text, callback)

    def get_available_ollama_models(self):
        return self.agent_mgr.get_available_models()

    # ── Tasks ──────────────────────────────────────────────────────────────────
    def add_task(self, text, on_time_extracted=None):
        task = self.tasks_mgr.add_task(text, on_time_extracted)
        self.memory_mgr.index_task(task)   # index new task in vector store
        return task

    def update_task(self, tid, data):
        self.tasks_mgr.update_task(tid, data)
        # Re-index updated task
        for t in self.tasks_mgr.tasks:
            if t["id"] == tid:
                self.memory_mgr.index_task(t)
                break

    def delete_task(self, tid):     self.tasks_mgr.delete_task(tid)
    def save_tasks(self):           self.tasks_mgr.save_tasks()
    def toggle_subtask_timer(self, tid, sidx): self.tasks_mgr.toggle_subtask_timer(tid, sidx)
    def start_scheduler(self, cb): self.tasks_mgr.start_scheduler(cb)
    def export_tasks(self, fmt):   return self.tasks_mgr.export_tasks(fmt)
    def import_tasks(self, path):  return self.tasks_mgr.import_tasks(path)

    # ── Pomodoro ───────────────────────────────────────────────────────────────
    def log_pomodoro_session(self, dur, status):
        self.settings_mgr.log_pomodoro_session(dur, status)

    # ── Voice / TTS ────────────────────────────────────────────────────────────
    def listen_to_microphone(self, cb): self.ai_mgr.listen_to_microphone(cb)
    def start_wake_word_listener(self, word, cb):
        self.ai_mgr.start_wake_word_listener(word, cb)

    # ── Hardware ───────────────────────────────────────────────────────────────
    def start_server(self, cb):   self.hw_mgr.start_server(cb)
    def stop_server(self, cb):    self.hw_mgr.stop_server(cb)
    def send_esp32_command(self, act, pay=None): self.hw_mgr.send_command(act, pay)

    def trigger_esp32_alert(self, text):
        path = os.path.join(CONFIG_DIR, "alert.wav")
        if self.ai_mgr.text_to_speech_file(text, path):
            if os.path.exists(path):
                with open(path, "rb") as f:
                    self.hw_mgr.send_audio(f.read())

    # ── Plugin Events ──────────────────────────────────────────────────────────
    def trigger_event(self, event_name, data=None):
        self.plugin_mgr.trigger(event_name, data)

    # ── Daily Summary ──────────────────────────────────────────────────────────
    def generate_daily_summary(self, tasks, user_name, callback):
        self.agent_mgr.generate_daily_summary(tasks, user_name, callback)

    # ── Memory Stats ──────────────────────────────────────────────────────────
    def get_memory_stats(self):
        return self.memory_mgr.get_stats()
