# game_engine.py
import random
import math
import os

class GameEngine:
    def __init__(self, config, random_provider=random):
        self.config = config
        self.random = random_provider  # For determinism in tests
        self.num_houses = 3
        self.ideal_temps = self.config['house_comfort_temps']
        self.ideal_humidity = [50, 55, 60]  # Hardcoded as in original
        self.best_score = self.load_best_score()
        self.reset()

    def reset(self):
        self.thermostats = [self.ideal_temps[i] for i in range(self.num_houses)]
        self.house_temps = [self.ideal_temps[i] for i in range(self.num_houses)]
        self.comfort_levels = [100.0] * self.num_houses
        self.prev_comfort_levels = [100.0] * self.num_houses
        self.ac_on = [True] * self.num_houses
        self.energy_use = 0.0
        self.game_over = False
        self.game_started = False
        self.outside_temp = 75
        self.time_left = self.config['initial_time']
        self.total_score = 0
        self.score_per_second = 0.0
        self.high_comfort_seconds = 0
        self.bonus_awarded = False
        self.humidity_levels = [50] * self.num_houses
        self.humidifier_on = [False] * self.num_houses
        self.change_humidity = False
        self.light_states = [True] * self.num_houses  # Used in UI, but keep here for state consistency
        self.fan_angles = [0] * self.num_houses  # UI can use, but state here

    def load_best_score(self):
        try:
            if os.path.exists("bestscore.txt"):
                with open("bestscore.txt", "r") as file:
                    return int(file.read().strip())
            else:
                return 0
        except (ValueError, IOError):
            return 0

    def save_best_score(self):
        if self.total_score > self.best_score:
            self.best_score = self.total_score
            try:
                with open("bestscore.txt", "w") as file:
                    file.write(str(self.best_score))
            except IOError as e:
                print(f"Error saving best score: {e}")
        return self.best_score

    def start_game(self):
        self.reset()
        self.game_started = True
        self.game_over = False
        self.time_left = self.config['initial_time']
        self.total_score = 0
        self.score_per_second = 0.0
        self.high_comfort_seconds = 0
        self.bonus_awarded = False
        self.energy_use = 0.0
        self.outside_temp = self.random.randint(73, 77)
        spread = self.config['temp_init_spread']
        for i in range(self.num_houses):
            ideal = self.ideal_temps[i]
            self.thermostats[i] = self.random.randint(ideal - spread, ideal + spread)
            self.thermostats[i] = max(self.config['min_thermostat_temp'], min(self.config['max_thermostat_temp'], self.thermostats[i]))
            self.house_temps[i] = self.thermostats[i]
            self.ac_on[i] = self.outside_temp > self.thermostats[i]
            self.humidity_levels[i] = 50  # Reset humidity to 50%
            self.humidifier_on[i] = False  # Humidifiers off at start

    def update_outside_temp(self):
        if self.game_started and not self.game_over:
            change = self.random.choice([-1, 0, 1])
            new_temp = self.outside_temp + change
            if self.random.random() < self.config['weather_event_chance']:
                new_temp += self.random.choice([-5, 5])
            self.outside_temp = max(self.config['min_outside_temp'], min(self.config['max_outside_temp'], new_temp))

    def adjust_thermostat(self, house_index, delta):
        if not self.game_over and self.game_started and 0 <= house_index < self.num_houses:
            new_temp = self.thermostats[house_index] + delta
            self.thermostats[house_index] = max(self.config['min_thermostat_temp'], min(self.config['max_thermostat_temp'], new_temp))

    def toggle_humidifier(self, house_index):
        if not self.game_over and self.game_started and 0 <= house_index < self.num_houses:
            self.humidifier_on[house_index] = not self.humidifier_on[house_index]

    def update(self):
        if not self.game_started or self.game_over:
            return

        total_comfort = 0.0
        house_energy_values = []
        for i in range(self.num_houses):
            thermostat = self.thermostats[i]
            self.ac_on[i] = self.outside_temp > thermostat

            if self.ac_on[i]:
                if self.house_temps[i] > thermostat:
                    self.house_temps[i] = max(thermostat, self.house_temps[i] - 1)
                elif self.house_temps[i] < thermostat:
                    self.house_temps[i] = min(thermostat, self.house_temps[i] + 1)
            else:
                if self.house_temps[i] < self.outside_temp:
                    self.house_temps[i] = min(self.outside_temp, self.house_temps[i] + 1)
                elif self.house_temps[i] > self.outside_temp:
                    self.house_temps[i] = max(self.outside_temp, self.house_temps[i] - 1)

            house_temp = self.house_temps[i]
            ideal_temp = self.ideal_temps[i]
            humidity = self.humidity_levels[i]
            ideal_humidity = self.ideal_humidity[i]

            # Update humidity
            if self.change_humidity:
                if self.humidifier_on[i]:
                    self.humidity_levels[i] = min(100, humidity + 2)
                else:
                    self.humidity_levels[i] = max(0, humidity - 1 - (2 if self.ac_on[i] else 0))

        self.change_humidity = not self.change_humidity

        for i in range(self.num_houses):
            house_temp = self.house_temps[i]
            ideal_temp = self.ideal_temps[i]
            humidity = self.humidity_levels[i]
            ideal_humidity = self.ideal_humidity[i]

            # Comfort from temp and humidity
            temp_comfort = max(0, 100 - abs(house_temp - ideal_temp) * self.config['comfort_factor'])
            humidity_comfort = max(0, 100 - abs(humidity - ideal_humidity) * self.config['comfort_factor'])
            comfort = (temp_comfort + humidity_comfort) / 2
            self.prev_comfort_levels[i] = self.comfort_levels[i]
            self.comfort_levels[i] = comfort
            total_comfort += comfort

            thermostat = self.thermostats[i]
            house_energy = (max(0, self.outside_temp - thermostat) * self.config['energy_factor']) if self.ac_on[i] else 0
            if self.humidifier_on[i]:
                house_energy += self.config['humidifier_energy_cost']  # Humidifier energy cost
            house_energy_values.append(house_energy)

        avg_comfort = total_comfort / self.num_houses
        self.energy_use = sum(house_energy_values)

        self.score_per_second = (avg_comfort * self.config['score_comfort_weight']) + ((self.config['max_energy'] - self.energy_use) * self.config['score_energy_weight'])
        self.total_score = int(self.total_score + self.score_per_second)

        if avg_comfort >= self.config['bonus_comfort_threshold']:
            self.high_comfort_seconds += 1
            if self.high_comfort_seconds >= self.config['bonus_seconds'] and not self.bonus_awarded:
                self.total_score += self.config['bonus_points']
                self.bonus_awarded = True
        else:
            self.high_comfort_seconds = 0

        if self.energy_use > self.config['max_energy']:
            self.game_over = True

    def get_temp_color(self, temp):
        min_temp, max_temp = self.config['min_thermostat_temp'], self.config['max_thermostat_temp']
        ratio = (temp - min_temp) / (max_temp - min_temp)
        ratio = max(0, min(1, ratio))

        colors = [
            (0, 0, 255),    # Blue at min_temp
            (255, 255, 0),  # Yellow
            (255, 165, 0),  # Orange
            (255, 0, 0)     # Red at max_temp
        ]

        if ratio <= 0.33:
            r = int(colors[0][0] + (colors[1][0] - colors[0][0]) * (ratio / 0.33))
            g = int(colors[0][1] + (colors[1][1] - colors[0][1]) * (ratio / 0.33))
            b = int(colors[0][2] + (colors[1][2] - colors[0][2]) * (ratio / 0.33))
        elif ratio <= 0.66:
            r = int(colors[1][0] + (colors[2][0] - colors[1][0]) * ((ratio - 0.33) / 0.33))
            g = int(colors[1][1] + (colors[2][1] - colors[1][1]) * ((ratio - 0.33) / 0.33))
            b = int(colors[1][2] + (colors[2][2] - colors[1][2]) * ((ratio - 0.33) / 0.33))
        else:
            r = int(colors[2][0] + (colors[3][0] - colors[2][0]) * ((ratio - 0.66) / 0.34))
            g = int(colors[2][1] + (colors[3][1] - colors[2][1]) * ((ratio - 0.66) / 0.34))
            b = int(colors[2][2] + (colors[3][2] - colors[2][2]) * ((ratio - 0.66) / 0.34))

        return f'#{r:02x}{g:02x}{b:02x}'

    def get_house_state(self, house_index):
        if 0 <= house_index < self.num_houses:
            house_energy = (max(0, self.outside_temp - self.thermostats[house_index]) * self.config['energy_factor']) if self.ac_on[house_index] else 0
            if self.humidifier_on[house_index]:
                house_energy += self.config['humidifier_energy_cost']  # Include humidifier cost in per-house energy
            return {
                'thermostat': self.thermostats[house_index],
                'house_temp': self.house_temps[house_index],
                'comfort': self.comfort_levels[house_index],
                'prev_comfort': self.prev_comfort_levels[house_index],
                'ac_on': self.ac_on[house_index],
                'humidity': self.humidity_levels[house_index],
                'humidifier_on': self.humidifier_on[house_index],
                'light_state': self.light_states[house_index],
                'fan_angle': self.fan_angles[house_index],
                'house_energy': house_energy,
            }
        return None

    def get_overall_state(self):
        avg_comfort = sum(self.comfort_levels) / self.num_houses
        return {
            'outside_temp': self.outside_temp,
            'time_left': self.time_left,
            'total_score': self.total_score,
            'score_per_second': self.score_per_second,
            'energy_use': self.energy_use,
            'avg_comfort': avg_comfort,
            'game_started': self.game_started,
            'game_over': self.game_over,
            'best_score': self.best_score,
            'bonus_awarded': self.bonus_awarded,
        }