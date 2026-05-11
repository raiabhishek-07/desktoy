"""
DeskToy Hub – Agent Tools
Each tool is a self-contained class the LangChain agent can call.
"""
import json


class TaskTool:
    name = "task_manager"
    description = (
        "Manage tasks: add, complete, list, or search. "
        "Input JSON: {\"action\": \"add|complete|list|search\", \"text\": \"...\", \"id\": \"...\"}. "
        "Use 'list' to get all pending tasks. Use 'search' with 'text' to find similar tasks."
    )

    def __init__(self, tasks_getter, add_fn, complete_fn, search_fn):
        self.get_tasks  = tasks_getter
        self.add        = add_fn
        self.complete   = complete_fn
        self.search     = search_fn

    def run(self, input_str: str) -> str:
        try:
            params = json.loads(input_str)
        except Exception:
            params = {"action": "list"}

        action = params.get("action", "list")

        if action == "list":
            pending = [t for t in self.get_tasks() if t.get("status") == "pending"]
            if not pending:
                return "No pending tasks."
            return "\n".join([f"- [{t.get('priority')}] {t['text']} (Due: {t.get('deadline', 'none')})"
                              for t in pending])

        elif action == "add":
            text = params.get("text", "").strip()
            if not text:
                return "Error: 'text' is required to add a task."
            self.add(text)
            return f"Task added: '{text}'"

        elif action == "complete":
            task_id = params.get("id")
            if not task_id:
                return "Error: 'id' is required to complete a task."
            self.complete(task_id, {"status": "completed"})
            return f"Task {task_id} marked as completed."

        elif action == "search":
            query = params.get("text", "")
            results = self.search(query)
            if not results:
                return "No similar tasks found."
            return "\n".join([f"- {r['text']} ({r.get('status')})" for r in results])

        return f"Unknown action: {action}"


class FocusTool:
    name = "focus_mode"
    description = (
        "Control Pomodoro focus sessions. "
        "Input: 'start' or 'stop'. "
        "Example: start"
    )

    def __init__(self, start_fn, stop_fn, status_getter):
        self.start  = start_fn
        self.stop   = stop_fn
        self.status = status_getter

    def run(self, input_str: str) -> str:
        cmd = input_str.strip().lower()
        if cmd == "start":
            self.start()
            return "Focus mode started. 25-minute Pomodoro session is active."
        elif cmd == "stop":
            self.stop()
            return "Focus mode stopped."
        return f"Unknown focus command: '{input_str}'. Use 'start' or 'stop'."


class CalendarTool:
    name = "calendar_lookup"
    description = (
        "Look up upcoming task deadlines. "
        "Input: 'today', 'week', or a date like '2025-05-15'. "
    )

    def __init__(self, tasks_getter):
        self.get_tasks = tasks_getter

    def run(self, input_str: str) -> str:
        import datetime
        query = input_str.strip().lower()
        today = datetime.date.today()

        tasks = [t for t in self.get_tasks()
                 if t.get("deadline") and t.get("status") != "completed"]

        if query == "today":
            results = [t for t in tasks if t["deadline"] == today.isoformat()]
        elif query == "week":
            week_end = today + datetime.timedelta(days=7)
            results  = [t for t in tasks
                        if today.isoformat() <= t["deadline"] <= week_end.isoformat()]
        else:
            results = [t for t in tasks if t["deadline"] == query]

        if not results:
            return f"No tasks with deadlines for '{query}'."
        return "\n".join([f"- {t['text']} due {t['deadline']} [{t.get('priority')}]"
                          for t in results])


class HardwareTool:
    name = "esp32_control"
    description = (
        "Send voice alerts or commands to connected ESP32 hardware devices. "
        "Input JSON: {\"action\": \"alert|led|focus_start|focus_stop\", \"message\": \"...\"}. "
    )

    def __init__(self, alert_fn, command_fn, device_getter):
        self.alert   = alert_fn
        self.command = command_fn
        self.devices = device_getter

    def run(self, input_str: str) -> str:
        try:
            params = json.loads(input_str)
        except Exception:
            return "Error: Input must be valid JSON."

        action  = params.get("action", "alert")
        message = params.get("message", "")
        devices = self.devices()

        if not devices:
            return "No ESP32 devices are currently connected."

        if action == "alert":
            if not message:
                return "Error: 'message' is required for alerts."
            self.alert(message)
            return f"Alert sent to {len(devices)} device(s): '{message}'"

        elif action in ("focus_start", "focus_stop", "led"):
            self.command(action, {"message": message} if message else None)
            return f"Command '{action}' sent to {len(devices)} device(s)."

        return f"Unknown hardware action: {action}"


class WebSearchTool:
    name = "web_search"
    description = (
        "Search the web for current information. "
        "Input: a plain-text search query string. "
        "Returns a brief summary of top results."
    )

    def run(self, input_str: str) -> str:
        try:
            from duckduckgo_search import DDGS
            results = []
            with DDGS() as ddgs:
                for r in ddgs.text(input_str, max_results=3):
                    results.append(f"• {r['title']}: {r['body'][:200]}")
            return "\n".join(results) if results else "No results found."
        except ImportError:
            return "Web search unavailable. Run: pip install duckduckgo-search"
        except Exception as e:
            return f"Search error: {e}"
