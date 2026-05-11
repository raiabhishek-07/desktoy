class MainController:
    def __init__(self, model, view):
        self.model = model
        self.view = view
        self.view.set_controller(self)
        
        # Start the flow
        self.view.show_splash_screen()
        # Show splash for 2 seconds then check onboarding
        self.view.after(2000, self.check_onboarding)
        
        self.focus_active = False
        self.focus_seconds = 0
        self.focus_timer_id = None

    def run(self):
        self.view.mainloop()

    def check_onboarding(self):
        """Checks if a user name is saved. If not, go to onboarding."""
        if not self.model.user_name:
            self.view.show_onboarding_screen()
        else:
            self.start_main_dashboard()

    def save_name_and_start(self, name):
        """Saves the name from onboarding and starts the dashboard."""
        self.model.save_user_name(name)
        self.start_main_dashboard()

    def start_main_dashboard(self):
        """Initializes and displays the main dashboard."""
        self.view.show_main_dashboard()
        
        # Update SideBar status
        self.view.sidebar.esp_status.configure(text=f"Welcome, {self.model.user_name}")
        
        # Init logs
        self.view.history_display.configure(state="normal")
        self.view.history_display.insert("end", "--- Conversation History Loaded ---\n\n")
        self.view.history_display.configure(state="disabled")

        for msg in self.model.chat_log:
            self.view.append_chat(msg["sender"], msg["text"])

        self._append_chat("System", f"Desk Toy MVP Initialized. Welcome back, {self.model.user_name}!")
        
        # Load tasks from JSON database
        self.refresh_tasks()
            
        # Start the background time scheduler
        self.model.start_scheduler(self.on_reminder_alert)
        
        # Ollama Auto-Discovery
        models = self.model.get_available_ollama_models()
        self.view.update_model_list(models)
        
        # Start Wake Word Listener
        self.model.start_wake_word_listener("hey toy", self.start_voice_input_chat)

        # Device List Polling
        self.update_device_list()
        
        # Check for Daily Summary
        self.check_daily_summary()

    def _append_chat(self, sender, message):
        self.view.append_chat(sender, message)
        self.model.add_chat_msg(sender, message)

    def on_reminder_alert(self, task_text, alert_type="Reminder"):
        """Triggered by the model when a scheduled time or deadline is hit."""
        alert_msg = f"🔔 {alert_type}: '{task_text}'"
        self._append_chat("System", alert_msg)
        self.model.trigger_event("on_reminder", {"text": task_text, "type": alert_type})
        
        # Trigger the physical Desk Toy hardware!
        if self.model.is_server_running:
            self.model.trigger_esp32_alert(f"Sir, {alert_type}: {task_text}")
            self._append_chat("System", "Audio payload sent to ESP32: Play Alert.")
        else:
            self._append_chat("System", "ESP32 Server is offline. Audio not sent.")
            
        # Trigger native OS-level notification
        try:
            from plyer import notification
            notification.notify(
                title=f"DeskToy: {alert_type}",
                message=task_text,
                app_name="DeskToy Hub",
                timeout=10
            )
        except Exception as e:
            print(f"Failed to show OS notification: {e}")

    def toggle_focus_mode(self):
        if not self.focus_active:
            self.start_focus_mode()
        else:
            self.stop_focus_mode()

    def start_focus_mode(self):
        self.focus_active = True
        self.focus_seconds = 25 * 60 # 25 minutes
        if self.model.is_server_running:
            self.model.send_esp32_command("focus_start", {"duration": self.focus_seconds})
            self.model.trigger_esp32_alert("Focus mode activated. Do not disturb.")
        self._append_chat("System", "🍅 Focus Mode Started (25 minutes).")
        self.model.trigger_event("on_focus_start", {"duration": 25})
        self.update_focus_timer()

    def stop_focus_mode(self):
        self.focus_active = False
        if self.focus_timer_id:
            self.view.after_cancel(self.focus_timer_id)
            self.focus_timer_id = None
        if self.model.is_server_running:
            self.model.send_esp32_command("focus_stop")
        self.view.update_focus_ui(is_active=False)
        self._append_chat("System", "🍅 Focus Mode Stopped.")
        
        # Log partial session
        duration_mins = (25 * 60 - self.focus_seconds) // 60
        if duration_mins > 0:
            self.model.log_pomodoro_session(duration_mins, status="interrupted")

    def update_focus_timer(self):
        if not self.focus_active:
            return
            
        if self.focus_seconds <= 0:
            self.focus_active = False
            self.view.update_focus_ui(is_active=False)
            if self.model.is_server_running:
                self.model.send_esp32_command("focus_stop")
                self.model.trigger_esp32_alert("Focus session completed. Great job.")
            self._append_chat("System", "🍅 Focus Session Completed!")
            self.model.log_pomodoro_session(25, status="completed")
            return

        mins, secs = divmod(self.focus_seconds, 60)
        time_str = f"{mins:02d}:{secs:02d}"
        self.view.update_focus_ui(is_active=True, time_str=time_str)
        
        self.focus_seconds -= 1
        self.focus_timer_id = self.view.after(1000, self.update_focus_timer)

    def toggle_server(self):
        if not self.model.is_server_running:
            self.model.start_server(lambda msg: self._append_chat("System", msg))
            self.view.update_server_button(is_running=True)
        else:
            self.model.stop_server(lambda msg: self._append_chat("System", msg))
            self.view.update_server_button(is_running=False)

    def refresh_tasks(self):
        self.view.refresh_task_list(self.model.tasks)
        self.view.highlight_deadlines(self.model.tasks)

    def add_task(self, task_text):
        def _on_extracted(text, secs):
            mins = secs // 60
            display_time = f"{secs} seconds" if mins == 0 else f"{mins} minutes"
            self._append_chat("System", f"🧠 Smart Scheduler: Scheduled '{text}' for {display_time} from now.")
            
        self.model.add_task(task_text, on_time_extracted=_on_extracted)
        self.model.trigger_event("on_task_added", {"text": task_text})
        self.refresh_tasks()
        
    def update_task(self, task_id, updated_data):
        self.model.update_task(task_id, updated_data)
        if updated_data.get("status") == "completed":
            self.model.trigger_event("on_task_completed", {"id": task_id})
        self.refresh_tasks()
        
    def toggle_subtask(self, task_id, subtask_idx, completed):
        for task in self.model.tasks:
            if task["id"] == task_id:
                task["subtasks"][subtask_idx]["completed"] = completed
                self.model.save_tasks()
                break
        self.refresh_tasks()
        
    def delete_task(self, task_id):
        self.model.delete_task(task_id)
        self.refresh_tasks()

    def toggle_subtask_timer(self, task_id, subtask_idx):
        self.model.toggle_subtask_timer(task_id, subtask_idx)
        self.refresh_tasks()

    def start_voice_input_task(self):
        def _on_result(status_type, msg):
            entry = self.view.tasks_tab.task_entry
            if status_type == "status":
                entry.configure(placeholder_text=msg)
            elif status_type == "success":
                entry.delete(0, "end")
                entry.insert(0, msg)
                entry.configure(placeholder_text="Add a new task or reminder...")
            elif status_type == "error":
                entry.configure(placeholder_text=msg)
                self.view.after(3000, lambda: entry.configure(placeholder_text="Add a new task or reminder..."))
                
        self.model.listen_to_microphone(_on_result)

    def start_voice_input_chat(self):
        def _on_result(status_type, msg):
            entry = self.view.chat_tab.chat_entry
            if status_type == "status":
                entry.configure(placeholder_text=msg)
            elif status_type == "success":
                entry.delete(0, "end")
                entry.insert(0, msg)
                entry.configure(placeholder_text="Ask your Desk Toy AI...")
            elif status_type == "error":
                entry.configure(placeholder_text=msg)
                self.view.after(3000, lambda: entry.configure(placeholder_text="Ask your Desk Toy AI..."))
                
        self.model.listen_to_microphone(_on_result)

    def send_chat_message(self, message):
        self._append_chat("You", message)
        
        def _on_response(reply):
            self._append_chat("AI", reply)
            
        selected_model = self.view.get_selected_model()
        self.model.get_llm_response(message, selected_model, _on_response)

    def filter_tasks(self, query="", priority="All"):
        filtered = [t for t in self.model.tasks if query.lower() in t["text"].lower()]
        if priority != "All":
            filtered = [t for t in filtered if t.get("priority") == priority]
        self.view.refresh_task_list(filtered)

    def handle_export(self, format):
        msg = self.model.export_tasks(format)
        self._append_chat("System", msg)

    def handle_import(self):
        from tkinter import filedialog
        file_path = filedialog.askopenfilename(filetypes=[("CSV Files", "*.csv")])
        if file_path:
            msg = self.model.import_tasks(file_path)
            self._append_chat("System", msg)
            self.refresh_tasks()

    def handle_save_settings(self, settings):
        self.model.save_settings(settings)
        self._append_chat("System", "Settings saved successfully.")
        # Re-start server if port changed
        if "ws_port" in settings:
             self.model.stop_server(lambda msg: self._append_chat("System", msg))
             self.view.after(1000, self.toggle_server)
        self.view.update_model_list(self.model.get_available_ollama_models())

    def update_device_list(self):
        self.view.update_device_list(self.model.connected_clients)
        self.view.after(5000, self.update_device_list) # Refresh every 5s

    def check_daily_summary(self):
        import datetime
        last_date = self.model.settings_mgr.settings.get("last_summary_date")
        today = datetime.date.today().isoformat()
        if last_date != today:
            def _on_summary(text):
                self.view.after(0, lambda: self._append_chat("☀️ Daily Briefing", text))
                self.model.save_settings({"last_summary_date": today})
            self.model.generate_daily_summary(self.model.tasks, self.model.user_name, _on_summary)

    def start_voice_input_chat(self):
        """Listens to mic, parses commands, and routes to the agent."""
        def _on_result(status_type, msg):
            entry = self.view.chat_tab.chat_entry
            if status_type == "status":
                self.view.after(0, lambda: entry.configure(placeholder_text=msg))
            elif status_type == "success":
                cmd, args = self.model.agent_mgr.parse_voice_command(msg)
                if cmd:
                    self.view.after(0, lambda: entry.configure(placeholder_text="Ask your Desk Toy AI..."))
                    self.handle_voice_command(cmd, args)
                else:
                    self.view.after(0, lambda: (entry.delete(0, "end"), entry.insert(0, msg),
                                               entry.configure(placeholder_text="Ask your Desk Toy AI...")))
            elif status_type == "error":
                self.view.after(0, lambda: entry.configure(placeholder_text=msg))
                self.view.after(3000, lambda: entry.configure(placeholder_text="Ask your Desk Toy AI..."))
        self.model.listen_to_microphone(_on_result)

    def handle_voice_command(self, command, args):
        self._append_chat("🎙️ Voice", f"Command: {command} {args or ''}")
        if command == "add_task" and args:
            self.add_task(args)
        elif command == "start_focus":
            self.start_focus_mode()
        elif command == "stop_focus":
            self.stop_focus_mode()
        elif command == "get_summary":
            self.model.generate_daily_summary(
                self.model.tasks, self.model.user_name,
                lambda t: self.view.after(0, lambda: self._append_chat("☀️ Summary", t))
            )
        elif command == "web_search" and args:
            # Route to agent for web search with full tool access
            self.model.get_llm_response(
                f"Search the web for: {args}",
                "",  # ignored — agent chooses model
                lambda t: self.view.after(0, lambda: self._append_chat("AI", t))
            )
        elif command == "get_status":
            count   = len([t for t in self.model.tasks if t.get("status") == "pending"])
            devices = len(self.model.connected_clients)
            stats   = self.model.get_memory_stats()
            self._append_chat("AI",
                f"You have {count} pending tasks, {devices} device(s) online. "
                f"Memory: {stats.get('conversations', 0)} conversation turns stored.")
