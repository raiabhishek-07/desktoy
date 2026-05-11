import os
import threading
import asyncio
import websockets
import json

class HardwareManager:
    def __init__(self, settings_getter):
        self.get_settings = settings_getter
        self.connected_clients = {}
        self.is_server_running = False
        self.server_loop = None
        self.on_server_message = None

    def start_server(self, on_message_callback):
        self.is_server_running = True
        self.on_server_message = on_message_callback
        threading.Thread(target=self._run_server, daemon=True).start()

    def _run_server(self):
        self.server_loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.server_loop)
        
        async def handler(websocket):
            device_id = str(websocket.remote_address)
            self.connected_clients[device_id] = {"ws": websocket, "name": f"ESP32-{device_id[-4:]}", "status": "online"}
            if self.on_server_message: self.on_server_message(f"Device Connected: {self.connected_clients[device_id]['name']}")
            try:
                async for message in websocket:
                    try:
                        data = json.loads(message)
                        if data.get("action") == "register":
                            self.connected_clients[device_id]["name"] = data.get("name")
                            if self.on_server_message: self.on_server_message(f"Registered: {data.get('name')}")
                            continue
                    except: pass
                    if self.on_server_message: self.on_server_message(f"Audio from {self.connected_clients[device_id]['name']}")
            finally:
                if device_id in self.connected_clients:
                    name = self.connected_clients[device_id]["name"]
                    del self.connected_clients[device_id]
                    if self.on_server_message: self.on_server_message(f"Disconnected: {name}")

        port = self.get_settings().get("ws_port", 8765)
        start_ws = websockets.serve(handler, "0.0.0.0", port)
        self.server_loop.run_until_complete(start_ws)
        if self.on_server_message: self.on_server_message(f"Server on port {port}")
        self.server_loop.run_forever()

    def stop_server(self, on_message_callback):
        self.is_server_running = False
        if self.server_loop: self.server_loop.call_soon_threadsafe(self.server_loop.stop)
        on_message_callback("Server stopped.")

    def send_command(self, action, payload=None):
        if not self.connected_clients: return
        async def _send():
            msg = json.dumps({"action": action, **(payload or {})})
            for c in list(self.connected_clients.values()):
                try: await c["ws"].send(msg)
                except: pass
        asyncio.run_coroutine_threadsafe(_send(), self.server_loop)

    def send_audio(self, audio_data):
        if not self.connected_clients: return
        async def _send():
            for c in list(self.connected_clients.values()):
                try: await c["ws"].send(audio_data)
                except: pass
        asyncio.run_coroutine_threadsafe(_send(), self.server_loop)
