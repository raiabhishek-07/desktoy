import os
import requests
import threading
import time
import speech_recognition as sr
import pyttsx3

class AIManager:
    def __init__(self, settings_getter, chat_history_getter):
        self.get_settings = settings_getter
        self.get_chat_history = chat_history_getter

    def get_llm_response(self, text, model_name, callback):
        def _fetch():
            settings = self.get_settings()
            url = f"{settings.get('ollama_url')}/api/generate"
            history = "".join([f"{msg['sender']}: {msg['text']}\n" for msg in self.get_chat_history()[-5:]])
            payload = {
                "model": model_name,
                "prompt": f"{history}You: {text}",
                "system": f"You are a helpful voice assistant for a desk toy. The user's name is {settings.get('user_name')}. Keep answers short (<50 words).",
                "stream": False
            }
            try:
                proxies = {"http": None, "https": None}
                response = requests.post(url, json=payload, timeout=15, proxies=proxies)
                reply = response.json().get("response", "").strip()
            except Exception as e: reply = f"[LLM Error]: {e}"
            callback(reply)
        threading.Thread(target=_fetch, daemon=True).start()

    def generate_daily_summary(self, tasks, user_name, callback):
        def _fetch():
            settings = self.get_settings()
            url = f"{settings.get('ollama_url')}/api/generate"
            
            pending = [t for t in tasks if t.get("status") == "pending"]
            task_list = "\n".join([f"- {t['text']} (Priority: {t.get('priority')}, Due: {t.get('deadline')})" for t in pending])
            
            prompt = f"Hi AI, I am {user_name}. Here are my pending tasks:\n{task_list}\n\nPlease provide a very brief, encouraging daily summary and 1-2 top priorities for today. Keep it under 60 words."
            
            payload = {"model": "qwen2.5-coder:3b", "prompt": prompt, "stream": False}
            try:
                proxies = {"http": None, "https": None}
                response = requests.post(url, json=payload, timeout=20, proxies=proxies)
                reply = response.json().get("response", "").strip()
            except Exception as e: reply = f"Good morning {user_name}! I couldn't reach the AI, but you have {len(pending)} tasks pending. Let's go!"
            callback(reply)
        threading.Thread(target=_fetch, daemon=True).start()

    def parse_voice_command(self, text):
        """Simple rule-based parsing for voice commands. Can be upgraded to LLM-based later."""
        t = text.lower()
        if "add task" in t:
            return "add_task", t.replace("add task", "").strip()
        elif "start focus" in t or "focus mode" in t:
            return "start_focus", None
        elif "stop focus" in t:
            return "stop_focus", None
        elif "summary" in t or "what is my day" in t:
            return "get_summary", None
        elif "status" in t:
            return "get_status", None
        return None, None

    def get_available_ollama_models(self):
        settings = self.get_settings()
        url = f"{settings.get('ollama_url')}/api/tags"
        try:
            proxies = {"http": None, "https": None}
            response = requests.get(url, timeout=3, proxies=proxies)
            return [m["name"] for m in response.json().get("models", [])]
        except: return ["qwen2.5-coder:3b"]

    def listen_to_microphone(self, callback):
        def _listen():
            recognizer = sr.Recognizer()
            try:
                with sr.Microphone() as source:
                    callback("status", "Listening...")
                    audio = recognizer.listen(source, timeout=5, phrase_time_limit=10)
                    callback("status", "Processing...")
                    text = self._transcribe_hybrid(audio)
                    callback("success", text)
            except Exception as e: callback("error", str(e))
        threading.Thread(target=_listen, daemon=True).start()

    def _transcribe_hybrid(self, audio_data, file_path=None):
        try:
            import socket
            socket.create_connection(("8.8.8.8", 53), timeout=2)
            return sr.Recognizer().recognize_google(audio_data)
        except:
            try:
                from faster_whisper import WhisperModel
                model = WhisperModel("tiny", device="cpu", compute_type="int8")
                if not file_path:
                    file_path = "temp_transcribe.wav"
                    with open(file_path, "wb") as f: f.write(audio_data.get_wav_data())
                segments, _ = model.transcribe(file_path)
                return " ".join([s.text for s in segments]).strip()
            except: return "[Error] STT Failed"

    def text_to_speech_file(self, text, output_path):
        try:
            engine = pyttsx3.init()
            voices = engine.getProperty('voices')
            v_idx = self.get_settings().get("tts_voice_id", 1)
            if v_idx < len(voices): engine.setProperty('voice', voices[v_idx].id)
            engine.save_to_file(text, output_path)
            engine.runAndWait()
            return True
        except: return False

    def start_wake_word_listener(self, wake_word, on_detected_callback):
        def _loop():
            r, m = sr.Recognizer(), sr.Microphone()
            with m as s: r.adjust_for_ambient_noise(s)
            while True:
                try:
                    with m as s: audio = r.listen(s, phrase_time_limit=3)
                    if wake_word.lower() in r.recognize_google(audio).lower():
                        on_detected_callback()
                except: pass
                time.sleep(0.5)
        threading.Thread(target=_loop, daemon=True).start()
