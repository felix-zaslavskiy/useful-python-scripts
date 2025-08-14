# game.py
import sys
import tkinter as tk

config = {
    'min_thermostat_temp': 50,
    'max_thermostat_temp': 90,
    'min_outside_temp': 60,
    'max_outside_temp': 95,
    'house_comfort_temps': [70, 72, 74],
    'comfort_factor': 5,
    'energy_factor': 2.5,
    'max_energy': 100,
    'house_energy_bar_max': 45,
    'initial_time': 60,
    'score_comfort_weight': 0.6,
    'score_energy_weight': 0.4,
    'bonus_comfort_threshold': 95.0,
    'bonus_seconds': 5,
    'bonus_points': 100,
    'max_score_per_second': 100,
    'temp_init_spread': 5,
    'weather_event_chance': 0.05,
    'humidifier_energy_cost': 5,
}

from game_engine import GameEngine
from tkinter_ui import TkinterUI
from text_ui import TextUI

def main():
    ui_type = sys.argv[1] if len(sys.argv) > 1 else 'tk'
    engine = GameEngine(config)
    if ui_type == 'text':
        ui = TextUI(engine)
        ui.run()
    else:
        root = tk.Tk()
        ui = TkinterUI(root, engine)
        ui.run()

if __name__ == "__main__":
    main()