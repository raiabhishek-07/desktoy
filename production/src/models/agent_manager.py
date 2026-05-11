"""
DeskToy Hub – Agent Manager
Orchestrates the LangChain ReAct agent with tool use and vector memory.
Falls back to plain Ollama API if LangChain is not installed.
"""
import threading
import requests
import json


class AgentManager:
    """
    Primary AI brain. Uses a LangChain ReAct agent when available,
    and falls back to a simple Ollama API call otherwise.
    """

    def __init__(self, settings_getter, memory_manager, tools: list):
        self.get_settings = settings_getter
        self.memory       = memory_manager
        self.tools        = tools           # list of tool instances
        self._agent       = None
        self._lc_ready    = False
        threading.Thread(target=self._build_agent, daemon=True).start()

    # ── Agent Bootstrap ────────────────────────────────────────────────────────
    def _build_agent(self):
        """Lazy-builds the LangChain agent. Falls back gracefully on failure."""
        try:
            from langchain_ollama import OllamaLLM
            from langchain.agents import AgentExecutor, create_react_agent
            from langchain.prompts import PromptTemplate
            from langchain.tools import Tool

            settings = self.get_settings()
            llm = OllamaLLM(
                model=settings.get("ollama_model", "qwen2.5-coder:3b"),
                base_url=settings.get("ollama_url", "http://localhost:11434"),
                temperature=0.3,
            )

            lc_tools = [
                Tool(name=t.name, description=t.description, func=t.run)
                for t in self.tools
            ]

            prompt = PromptTemplate.from_template(
                "You are a smart personal assistant for a desk toy hub. "
                "The user's name is {user_name}. "
                "Answer helpfully and concisely. "
                "When relevant context is provided, use it.\n\n"
                "Relevant memory:\n{memory_context}\n\n"
                "User preferences:\n{preferences}\n\n"
                "Tools available:\n{tools}\n\n"
                "Tool names: {tool_names}\n\n"
                "Conversation:\n{agent_scratchpad}\n\n"
                "User: {input}\n"
                "Thought:"
            )

            self._agent = AgentExecutor(
                agent=create_react_agent(llm, lc_tools, prompt),
                tools=lc_tools,
                verbose=False,
                max_iterations=5,
                handle_parsing_errors=True,
            )
            self._lc_ready = True
            print("[AgentManager] ✅ LangChain ReAct agent ready.")
        except ImportError:
            print("[AgentManager] ⚠️  LangChain not installed. "
                  "Run: pip install langchain langchain-ollama. "
                  "Using plain Ollama fallback.")
        except Exception as e:
            print(f"[AgentManager] ❌ Agent build error: {e}")

    # ── Public Chat Method ─────────────────────────────────────────────────────
    def chat(self, user_text: str, callback):
        """
        Main entry point. Builds context from vector memory, runs agent or
        fallback, then saves the turn back to memory.
        """
        threading.Thread(
            target=self._chat_worker, args=(user_text, callback), daemon=True
        ).start()

    def _chat_worker(self, user_text: str, callback):
        settings = self.get_settings()

        # 1. Semantic recall from ChromaDB
        memory_context = "\n".join(
            self.memory.recall_relevant(user_text, n=5)
        ) or "No relevant history."

        preferences = "\n".join(
            self.memory.recall_preferences(user_text, n=3)
        ) or "No preferences stored yet."

        # 2. Try the full LangChain agent first
        if self._lc_ready and self._agent:
            try:
                result = self._agent.invoke({
                    "input":          user_text,
                    "user_name":      settings.get("user_name", "User"),
                    "memory_context": memory_context,
                    "preferences":    preferences,
                })
                reply = result.get("output", "").strip()
            except Exception as e:
                reply = self._plain_ollama(user_text, memory_context, preferences, settings)
        else:
            # 3. Fallback: enrich plain Ollama call with memory context
            reply = self._plain_ollama(user_text, memory_context, preferences, settings)

        # 4. Save this turn to ChromaDB memory
        self.memory.add_conversation("User", user_text)
        self.memory.add_conversation("AI",   reply)

        # 5. Background: extract & store any preferences
        threading.Thread(
            target=self._extract_preferences,
            args=(user_text, reply, settings),
            daemon=True,
        ).start()

        callback(reply)

    def _plain_ollama(self, user_text, memory_context, preferences, settings) -> str:
        """Enriched Ollama call used as fallback when LangChain is unavailable."""
        url = f"{settings.get('ollama_url', 'http://localhost:11434')}/api/generate"
        system = (
            f"You are a helpful voice assistant for a desk toy. "
            f"The user is {settings.get('user_name', 'User')}. "
            f"Relevant past context:\n{memory_context}\n"
            f"User preferences:\n{preferences}\n"
            f"Keep answers under 60 words."
        )
        payload = {
            "model":  settings.get("ollama_model", "qwen2.5-coder:3b"),
            "prompt": user_text,
            "system": system,
            "stream": False,
        }
        try:
            r = requests.post(url, json=payload, timeout=20,
                              proxies={"http": None, "https": None})
            return r.json().get("response", "").strip()
        except Exception as e:
            return f"[LLM Error] {e}"

    def _extract_preferences(self, user_text: str, ai_reply: str, settings: dict):
        """
        Sends the conversation turn to the LLM to extract user preference facts,
        then stores them in the ChromaDB preferences collection.
        """
        url = f"{settings.get('ollama_url', 'http://localhost:11434')}/api/generate"
        prompt = (
            f"From this conversation, extract one user preference or personal fact if present, "
            f"or respond with 'none'.\n\n"
            f"User: {user_text}\nAI: {ai_reply}\n\n"
            f"Preference fact:"
        )
        try:
            r = requests.post(url, json={
                "model": settings.get("ollama_model", "qwen2.5-coder:3b"),
                "prompt": prompt, "stream": False
            }, timeout=10, proxies={"http": None, "https": None})
            fact = r.json().get("response", "").strip()
            if fact and "none" not in fact.lower() and len(fact) > 5:
                self.memory.store_preference(fact)
        except Exception:
            pass

    # ── Daily Summary ──────────────────────────────────────────────────────────
    def generate_daily_summary(self, tasks: list, user_name: str, callback):
        def _run():
            settings = self.get_settings()
            pending   = [t for t in tasks if t.get("status") == "pending"]
            task_list = "\n".join(
                [f"- {t['text']} (Priority: {t.get('priority')}, "
                 f"Due: {t.get('deadline', 'none')})" for t in pending]
            ) or "No pending tasks."

            prefs = "\n".join(
                self.memory.recall_preferences("morning routine work habits", n=3)
            ) or "No preferences stored."

            prompt = (
                f"Good morning {user_name}! Here are your pending tasks:\n{task_list}\n\n"
                f"Your known preferences:\n{prefs}\n\n"
                f"Give a motivating daily summary with your top 2 priorities. "
                f"Be brief and friendly. Under 70 words."
            )
            url = f"{settings.get('ollama_url', 'http://localhost:11434')}/api/generate"
            try:
                r = requests.post(url, json={
                    "model":  settings.get("ollama_model", "qwen2.5-coder:3b"),
                    "prompt": prompt,
                    "stream": False,
                }, timeout=25, proxies={"http": None, "https": None})
                reply = r.json().get("response", "").strip()
            except Exception:
                reply = (f"Good morning {user_name}! You have {len(pending)} tasks pending. "
                         "Let's have a productive day!")
            callback(reply)
        threading.Thread(target=_run, daemon=True).start()

    # ── Voice Command Parser ───────────────────────────────────────────────────
    @staticmethod
    def parse_voice_command(text: str):
        """
        Rule-based command router. Returns (command, args) tuple.
        Upgrade to LLM-based NLU when higher accuracy is needed.
        """
        t = text.lower().strip()
        # Strip wake word prefix if present
        for prefix in ("hey toy,", "hey toy", "desk toy,", "desk toy"):
            if t.startswith(prefix):
                t = t[len(prefix):].strip()
                break

        if t.startswith("add task"):
            return "add_task", t.replace("add task", "", 1).strip()
        if "start focus" in t or t.startswith("focus mode"):
            return "start_focus", None
        if "stop focus" in t or "end focus" in t:
            return "stop_focus", None
        if "summary" in t or "what's my day" in t or "what is my day" in t:
            return "get_summary", None
        if t.startswith("complete task"):
            return "complete_task", t.replace("complete task", "", 1).strip()
        if "status" in t or "how many tasks" in t:
            return "get_status", None
        if "search" in t or "look up" in t:
            query = t.replace("search", "").replace("look up", "").strip()
            return "web_search", query
        return None, None

    # ── Ollama Discovery ───────────────────────────────────────────────────────
    def get_available_models(self) -> list[str]:
        settings = self.get_settings()
        url = f"{settings.get('ollama_url', 'http://localhost:11434')}/api/tags"
        try:
            r = requests.get(url, timeout=3, proxies={"http": None, "https": None})
            return [m["name"] for m in r.json().get("models", [])]
        except Exception:
            return ["qwen2.5-coder:3b"]
