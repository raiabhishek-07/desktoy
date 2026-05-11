import os
import json
import time

class SettingsManager:
    def __init__(self, config_dir):
        self.config_dir = config_dir
        self.config_path = os.path.join(config_dir, "settings.json")
        self.chat_path = os.path.join(config_dir, "chat_log.json")
        self.pomodoro_path = os.path.join(config_dir, "pomodoro_log.json")
        
        self.settings = {}
        self.chat_log = []
        self.pomodoro_log = []
        
        self.load_all()

    def load_all(self):
        self.load_config()
        self.load_chat()
        self.load_pomodoro_log()

    def load_config(self):
        self.settings = {
            "user_name": "",
            "ollama_url": "http://localhost:11434",
            "ws_port": 8765,
            "stt_mode": "auto",
            "tts_voice_id": 1,
            "wake_word": "hey toy"
        }
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, "r") as f:
                    data = json.load(f)
                    self.settings.update(data)
            except Exception as e:
                print(f"Error loading config: {e}")

    def save_settings(self, new_settings):
        self.settings.update(new_settings)
        os.makedirs(self.config_dir, exist_ok=True)
        try:
            with open(self.config_path, "w") as f:
                json.dump(self.settings, f, indent=4)
        except Exception as e:
            print(f"Error saving config: {e}")

    def load_chat(self):
        if os.path.exists(self.chat_path):
            try:
                with open(self.chat_path, "r") as f:
                    self.chat_log = json.load(f)
            except Exception as e:
                print(f"Error loading chat: {e}")

    def save_chat(self):
        os.makedirs(self.config_dir, exist_ok=True)
        try:
            with open(self.chat_path, "w") as f:
                json.dump(self.chat_log, f, indent=4)
        except Exception as e:
            print(f"Error saving chat: {e}")

    def add_chat_msg(self, sender, text):
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        self.chat_log.append({"sender": sender, "text": text, "timestamp": timestamp})
        self.save_chat()

    def load_pomodoro_log(self):
        if os.path.exists(self.pomodoro_path):
            try:
                with open(self.pomodoro_path, "r") as f:
                    self.pomodoro_log = json.load(f)
            except Exception as e:
                print(f"Error loading pomodoro log: {e}")

    def save_pomodoro_log(self):
        os.makedirs(self.config_dir, exist_ok=True)
        try:
            with open(self.pomodoro_path, "w") as f:
                json.dump(self.pomodoro_log, f, indent=4)
        except Exception as e:
            print(f"Error saving pomodoro log: {e}")

    def log_pomodoro_session(self, duration_mins, status="completed"):
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        self.pomodoro_log.append({
            "timestamp": timestamp,
            "duration": duration_mins,
            "status": status
        })
        self.save_pomodoro_log()
