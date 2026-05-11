import os
import json
import time
import threading
import datetime
import requests
import re

class TasksManager:
    def __init__(self, config_dir, settings_getter):
        self.config_dir = config_dir
        self.tasks_path = os.path.join(config_dir, "tasks.json")
        self.get_settings = settings_getter # callable to get current settings
        self.tasks = []
        self._scheduler_running = False
        self.alert_callback = None
        self.load_tasks()

    def load_tasks(self):
        if os.path.exists(self.tasks_path):
            try:
                with open(self.tasks_path, "r") as f:
                    self.tasks = json.load(f)
            except Exception as e:
                print(f"Error loading tasks: {e}")

    def save_tasks(self):
        os.makedirs(self.config_dir, exist_ok=True)
        try:
            with open(self.tasks_path, "w") as f:
                json.dump(self.tasks, f, indent=4)
        except Exception as e:
            print(f"Error saving tasks: {e}")

    def add_task(self, task_text, on_time_extracted=None):
        task = {
            "id": str(time.time()), 
            "text": task_text, 
            "status": "pending",
            "priority": "Medium",
            "duration": "",
            "deadline": "",
            "subtasks": [],
            "reminder_time": None,
            "alerted": False
        }
        self.tasks.append(task)
        self.save_tasks()
        
        threading.Thread(target=self._extract_time_with_llm, args=(task, on_time_extracted), daemon=True).start()
        return task

    def _extract_time_with_llm(self, task, on_time_extracted):
        settings = self.get_settings()
        ollama_url = settings.get("ollama_url", "http://localhost:11434")
        prompt = f"The current time is {time.strftime('%Y-%m-%d %H:%M:%S')}. Extract the wait time in seconds from this text: '{task['text']}'. Calculate exactly how many seconds from now the reminder should occur. Respond ONLY with the raw integer number of seconds. If no time or duration is specified, respond with 0."
        payload = {"model": "qwen2.5-coder:3b", "prompt": prompt, "stream": False}
        try:
            proxies = {"http": None, "https": None}
            response = requests.post(f"{ollama_url}/api/generate", json=payload, proxies=proxies, timeout=10)
            if response.status_code == 200:
                reply = response.json().get("response", "").strip()
                match = re.search(r'\d+', reply)
                if match:
                    seconds = int(match.group(0))
                    if seconds > 0:
                        task["reminder_time"] = time.time() + seconds
                        self.save_tasks()
                        if on_time_extracted:
                            on_time_extracted(task["text"], seconds)
        except Exception as e:
            print(f"LLM Time Extraction Error: {e}")

    def update_task(self, task_id, updated_data):
        for task in self.tasks:
            if task["id"] == task_id:
                task.update(updated_data)
                self.save_tasks()
                if task.get("status") == "completed":
                    self.check_task_recurrence(task_id)
                break

    def toggle_subtask_timer(self, task_id, subtask_idx):
        for task in self.tasks:
            if task["id"] == task_id:
                st = task["subtasks"][subtask_idx]
                now = time.time()
                if st.get("timer_running"):
                    elapsed = now - st.get("start_time", now)
                    st["elapsed_seconds"] = st.get("elapsed_seconds", 0) + elapsed
                    st["timer_running"] = False
                else:
                    st["start_time"] = now
                    st["timer_running"] = True
                self.save_tasks()
                break

    def check_task_recurrence(self, task_id):
        target_task = next((t for t in self.tasks if t["id"] == task_id), None)
        if not target_task or target_task.get("status") != "completed": return
        repeat = target_task.get("repeat", "None")
        if repeat == "None": return

        # (Recurrence logic remains same)
        current_deadline_str = target_task.get("deadline", "")
        if not current_deadline_str: current_deadline = datetime.date.today()
        else:
            try: current_deadline = datetime.datetime.strptime(current_deadline_str, "%Y-%m-%d").date()
            except: current_deadline = datetime.date.today()

        if repeat == "Daily": next_deadline = current_deadline + datetime.timedelta(days=1)
        elif repeat == "Weekly": next_deadline = current_deadline + datetime.timedelta(weeks=1)
        elif repeat == "Monthly":
            month = current_deadline.month
            year = current_deadline.year + (month // 12)
            month = (month % 12) + 1
            next_deadline = datetime.date(year, month, min(current_deadline.day, 28))
        else: return

        new_task = target_task.copy()
        new_task.update({"id": str(time.time()), "status": "pending", "deadline": next_deadline.isoformat(), "alerted": False, "deadline_alerted": False})
        new_task["subtasks"] = [{"text": st["text"], "completed": False} for st in target_task.get("subtasks", [])]
        self.tasks.append(new_task)
        self.save_tasks()

    def delete_task(self, task_id):
        self.tasks = [t for t in self.tasks if t["id"] != task_id]
        self.save_tasks()

    def start_scheduler(self, alert_callback):
        self.alert_callback = alert_callback
        self._scheduler_running = True
        threading.Thread(target=self._scheduler_loop, daemon=True).start()
        
    def _scheduler_loop(self):
        while self._scheduler_running:
            now = time.time()
            today_str = datetime.date.today().isoformat()
            for task in self.tasks:
                if task.get("status") == "completed": continue
                if not task.get("alerted") and task.get("reminder_time") and now >= task["reminder_time"]:
                    task["alerted"] = True
                    self.save_tasks()
                    if self.alert_callback: self.alert_callback(task["text"], "Time's Up")
                deadline = task.get("deadline", "")
                if deadline and not task.get("deadline_alerted") and deadline <= today_str:
                    task["deadline_alerted"] = True
                    self.save_tasks()
                    if self.alert_callback: self.alert_callback(task["text"], "Deadline Approaching")
            time.sleep(10)

    def export_tasks(self, format="csv"):
        import csv
        path = os.path.join(os.path.expanduser("~"), "Desktop", f"desktoy_tasks_export.{format}")
        try:
            if format == "csv":
                with open(path, "w", newline="", encoding="utf-8") as f:
                    writer = csv.DictWriter(f, fieldnames=["id", "text", "status", "priority", "deadline", "duration"])
                    writer.writeheader()
                    for t in self.tasks:
                        writer.writerow({k: t.get(k, "") for k in ["id", "text", "status", "priority", "deadline", "duration"]})
            else:
                with open(path, "w", encoding="utf-8") as f:
                    f.write("# DeskToy Tasks Export\n\n")
                    for t in self.tasks:
                        status_char = "x" if t.get("status") == "completed" else " "
                        f.write(f"- [{status_char}] {t['text']} (Priority: {t.get('priority')}, Due: {t.get('deadline')})\n")
            return f"Exported to {path}"
        except Exception as e: return f"Export failed: {e}"

    def import_tasks(self, file_path):
        import csv
        try:
            new_tasks = []
            if file_path.endswith(".csv"):
                with open(file_path, "r", encoding="utf-8") as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        row["id"] = str(time.time() + len(new_tasks))
                        new_tasks.append(row)
            self.tasks.extend(new_tasks)
            self.save_tasks()
            return f"Imported {len(new_tasks)} tasks."
        except Exception as e: return f"Import failed: {e}"
