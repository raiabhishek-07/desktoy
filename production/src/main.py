import sys
import os

# Ensure the src directory is in the path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from models.app_model import AppModel
from views.main_view import MainView
from controllers.main_controller import MainController
import customtkinter as ctk

def main():
    # Setup global theme
    ctk.set_appearance_mode("Dark")
    ctk.set_default_color_theme("blue")
    
    # Initialize Model, View, and Controller (MVC/MVP Pattern)
    model = AppModel()
    view = MainView()
    controller = MainController(model, view)
    
    # Start the application
    controller.run()

if __name__ == "__main__":
    main()
