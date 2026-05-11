class LoggerPlugin:
    def on_task_added(self, data):
        print(f"[Plugin Log] New Task Added: {data.get('text')}")

    def on_task_completed(self, data):
        print(f"[Plugin Log] Task Completed! ID: {data.get('id')}")

    def on_reminder(self, data):
        print(f"[Plugin Log] Reminder Triggered: {data.get('text')}")

    def on_focus_start(self, data):
        print(f"[Plugin Log] Focus session started for {data.get('duration')} mins.")

def setup():
    return LoggerPlugin()
