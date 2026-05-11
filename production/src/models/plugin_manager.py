import os
import importlib.util
import threading

class PluginManager:
    def __init__(self, plugins_dir):
        self.plugins_dir = plugins_dir
        self.plugins = []
        os.makedirs(self.plugins_dir, exist_ok=True)
        self.load_plugins()

    def load_plugins(self):
        """Loads all .py files from the plugins directory."""
        self.plugins = []
        for filename in os.listdir(self.plugins_dir):
            if filename.endswith(".py") and not filename.startswith("__"):
                path = os.path.join(self.plugins_dir, filename)
                spec = importlib.util.spec_from_file_location(filename[:-3], path)
                module = importlib.util.module_from_spec(spec)
                try:
                    spec.loader.exec_module(module)
                    if hasattr(module, "setup"):
                        plugin_instance = module.setup()
                        self.plugins.append(plugin_instance)
                        print(f"Loaded Plugin: {filename}")
                except Exception as e:
                    print(f"Failed to load plugin {filename}: {e}")

    def trigger(self, event_name, data=None):
        """Triggers an event across all loaded plugins."""
        def _run_plugins():
            for plugin in self.plugins:
                if hasattr(plugin, event_name):
                    try:
                        func = getattr(plugin, event_name)
                        func(data)
                    except Exception as e:
                        print(f"Plugin Error in {event_name}: {e}")
        
        threading.Thread(target=_run_plugins, daemon=True).start()
