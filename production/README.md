# 🤖 Desk Toy Hub - Control Panel

Welcome to the **Desk Toy Hub**, a production-grade backend server and graphical control interface for your AI-powered physical desk toy! This project uses a modern MVC (Model-View-Controller) architecture for high maintainability and seamlessly blends physical hardware (ESP32) with local AI processes.

## 🌟 Recent Updates & New Features

We've recently overhauled the application to include several massive quality-of-life and productivity improvements:

1. **📊 Productivity & Analytics Engine:** A brand-new `Analytics` tab featuring GitHub-style contribution heatmaps, Day/Week/Month productivity charts, and summary statistics (Streaks, Completion Rates, Average Ratings).
2. **⭐ Task Completion Self-Rating:** When you mark a task as completed, a sleek, slider-based dialog prompts you to rate your performance (1–10) and log custom improvement notes.
3. **💡 Historical Feedback Summary:** Your completed tasks now permanently display a "Feedback Summary" card showing your self-rating and notes, helping you remember what to improve next time.
4. **🔔 Native OS Notifications:** The system now integrates `plyer` to send beautiful, native Windows Toast notifications when a task deadline is approaching or an LLM-scheduled reminder triggers.
5. **🍅 Pomodoro Focus Mode:** A synchronized 25-minute focus timer that directly commands the physical desk toy to enter a "Do Not Disturb" hardware state while actively timing your session in the GUI.
6. **🧠 Smart LLM Scheduling:** When you type a task (e.g., "Remind me in 10 minutes"), a background LLM parses the text and automatically extracts the wait time to schedule a physical and digital alarm.
7. **🛠️ Unified Configuration:** Solved local path conflicts by strictly enforcing configuration files (`tasks.json`, `settings.json`) to save dynamically inside `src/config/`, preventing duplication.

---

## 🖥️ Graphical User Interface (GUI)

The GUI is built using the robust `customtkinter` library to ensure a sleek, dark-themed, and modern visual experience. It features an intuitive, emoji-labeled tab layout:

- **📋 Tasks & Reminders:** A dual-pane (Pending/Completed) tracker. Add, edit, and check off items. Edit dialogs support subtasks, deadlines, priorities, and estimated times.
- **🤖 AI Chat:** A dedicated interface for conversing with your active local AI model via text. Features a dropdown menu that allows you to instantly switch between supported local models seamlessly.
- **📊 Analytics:** Visualize your working streak, average task completion rating, and a heatmap of your monthly productivity.
- **📜 History:** Provides a persistent, continuous log of your previous interactions and system messages across your entire session, acting as an audit log.
- **👤 Profile:** Manage your display name and role.
- **⚡ Sidebar Control:** Monitor the live connection status of your ESP32 hardware, toggle the Pomodoro Focus Mode, and manually toggle the WebSocket Server on or off.

---

## 🗣️ Speech Processing Pipeline

The project implements a full, offline-capable voice processing pipeline, minimizing the need for paid cloud APIs:

### Speech-to-Text (SST / STT)
The application is designed to listen for audio `.wav` files transmitted from the ESP32 hardware over WebSockets. It uses the `SpeechRecognition` Python library to transcribe the user's spoken audio into plain text. It also supports dictation directly from your PC microphone.

### Text-to-Speech (TTS)
After the AI model generates a textual response, the system utilizes `pyttsx3`, a robust cross-platform text-to-speech conversion library. It synthesizes spoken audio locally, saves it as a `.wav` file, and transmits the binary payload back to the ESP32 hardware for immediate playback.

---

## 🧠 Local AI Models & Cloud Proxies

To handle the "brain" of the desk toy, this project sends HTTP requests to an LLM provider (like Ollama or an LM Studio proxy) running locally on port `11434` (`http://localhost:11434/api/generate`).

The architecture is configured to bypass typical Windows system proxies or VPN restrictions and communicates asynchronously using Python's `threading` so the GUI never freezes while the model is "thinking."

**Currently Available Models in GUI:**
- `sematre/orpheus:ft-en-3b-q2_k`
- `qwen2.5-coder:3b`
- `gpt-oss:120b-cloud`

---

## 📂 File Structure Overview

This production directory strictly adheres to the MVC/MVP design pattern:
- **`src/views/`**: Contains the CustomTkinter UI rendering logic (`main_view.py`, `analytics_view.py`, `completion_dialog.py`, `edit_task_dialog.py`).
- **`src/models/`**: Houses the backend logic (`app_model.py`), executing Ollama HTTP requests, WebSockets, scheduling, STT, and TTS algorithms.
- **`src/controllers/`**: The mediator connecting user UI events to the backend data pipeline (`main_controller.py`).
- **`src/config/`**: A unified folder holding `tasks.json` and `settings.json` databases, plus temporary `.wav` audio payloads for the ESP32.
- **`src/main.py`**: The application's main entry point that wires all MVC components together.
