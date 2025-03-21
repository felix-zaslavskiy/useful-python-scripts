import tkinter as tk
from tkinter import ttk
import math
import pygame
import random
import os

class ACGame:
    def __init__(self, root):
        self.root = root
        self.root.title("AC Management Game")

        pygame.mixer.init()

        # Configuration Section
        self.config = {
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
            'weather_event_chance': 0.05
        }

        self.num_houses = 3
        self.thermostats = [self.config['house_comfort_temps'][i] for i in range(self.num_houses)]
        self.house_temps = [self.config['house_comfort_temps'][i] for i in range(self.num_houses)]
        self.comfort_levels = [100] * self.num_houses
        self.prev_comfort_levels = [100] * self.num_houses
        self.ac_on = [True] * self.num_houses
        self.energy_use = 0
        self.game_over = False
        self.game_started = False
        self.selected_house = 0
        self.fan_angles = [0] * self.num_houses
        self.outside_temp = 75
        self.time_left = self.config['initial_time']
        self.total_score = 0
        self.score_per_second = 0
        self.update_game_id = None
        self.high_comfort_seconds = 0
        self.bonus_awarded = False
        self.light_states = [True] * self.num_houses
        self.humidity_levels = [50] * self.num_houses  # Initial humidity at 50%
        self.humidifier_on = [False] * self.num_houses  # Humidifier off by default
        self.ideal_humidity = [50, 55, 60]  # Ideal humidity per house (Zach, Dad, Mom)

        self.best_score = 0
        self.load_best_score()

        self.fan_sound = pygame.mixer.Sound("fan_hum.mp3")
        self.fan_sound.set_volume(0.5)
        self.happy_sound = pygame.mixer.Sound("happy.mp3")
        self.happy_sound.set_volume(0.7)
        self.unhappy_sound = pygame.mixer.Sound("unhappy.mp3")
        self.unhappy_sound.set_volume(0.7)
        self.channels = [pygame.mixer.Channel(i) for i in range(self.num_houses)]
        self.comfort_channel = pygame.mixer.Channel(self.num_houses)

        self.change_humidity = False

        self.house_controls = []
        self.create_widgets()

        self.root.bind('<Left>', self.select_previous_house)
        self.root.bind('<Right>', self.select_next_house)
        self.root.bind('<Up>', self.increase_temp)
        self.root.bind('<Down>', self.decrease_temp)
        self.root.bind('<KeyRelease-s>', self.start_game)  # Changed to KeyRelease
        self.root.bind('h', self.toggle_humidifier)  # Toggle humidifier with 'H'

    def load_best_score(self):
        try:
            if os.path.exists("bestscore.txt"):
                with open("bestscore.txt", "r") as file:
                    self.best_score = int(file.read().strip())
            else:
                self.best_score = 0
        except (ValueError, IOError):
            self.best_score = 0

    def save_best_score(self):
        if self.total_score > self.best_score:
            self.best_score = self.total_score
            try:
                with open("bestscore.txt", "w") as file:
                    file.write(str(self.best_score))
            except IOError as e:
                print(f"Error saving best score: {e}")
        self.best_score_label.config(text=f"All-Time Best: {self.best_score}")

    def create_widgets(self):
        self.top_frame = ttk.Frame(self.root)
        self.top_frame.pack(padx=10, pady=5)

        self.outside_temp_frame = ttk.LabelFrame(self.top_frame, text="Outside Temperature")
        self.outside_temp_frame.pack(side=tk.LEFT, padx=20)
        self.outside_temp_canvas = tk.Canvas(self.outside_temp_frame, width=80, height=30, highlightthickness=0)
        self.outside_temp_canvas.pack()
        self.outside_temp_rect = self.outside_temp_canvas.create_rectangle(0, 0, 80, 30, fill=self.get_temp_color(self.outside_temp))
        self.outside_temp_text = self.outside_temp_canvas.create_text(40, 15, text=f"{self.outside_temp}°F", font=("Arial", 20), fill="black", anchor="center")

        self.timer_frame = ttk.LabelFrame(self.top_frame, text="Time Left")
        self.timer_frame.pack(side=tk.LEFT, padx=20)
        self.timer_label = ttk.Label(self.timer_frame, text=f"{self.time_left} s", font=("Arial", 20))
        self.timer_label.pack()

        self.score_frame = ttk.LabelFrame(self.top_frame, text="Score")
        self.score_frame.pack(side=tk.LEFT, padx=20)
        self.score_label = ttk.Label(self.score_frame, text=f"{self.total_score}", font=("Arial", 20))
        self.score_label.pack()

        self.bonus_frame = ttk.LabelFrame(self.top_frame, text="Bonus")
        self.bonus_frame.pack(side=tk.LEFT, padx=20)
        self.bonus_label = ttk.Label(self.bonus_frame, text="", font=("Arial", 20))
        self.bonus_label.pack()

        self.meters_frame = ttk.Frame(self.root)
        self.meters_frame.pack(padx=10, pady=5)

        self.left_pane_meters = ttk.Frame(self.meters_frame)
        self.left_pane_meters.pack(side=tk.LEFT, fill=tk.Y)

        self.best_score_subframe = ttk.Frame(self.left_pane_meters)
        self.best_score_subframe.pack(side=tk.TOP)
        self.best_score_label = ttk.Label(self.best_score_subframe, text=f"All-Time Best: {self.best_score}", font=("Arial", 14))
        self.best_score_label.pack(side=tk.LEFT, padx=5)

        self.bars_subframe = ttk.Frame(self.left_pane_meters)
        self.bars_subframe.pack(side=tk.LEFT, fill=tk.X)

        self.energy_frame = ttk.LabelFrame(self.bars_subframe, text="Energy Meter")
        self.energy_frame.pack(side=tk.LEFT, padx=5)
        self.energy_canvas = tk.Canvas(self.energy_frame, width=202, height=20, bg='white', highlightthickness=1, highlightbackground='black')
        self.energy_canvas.pack()
        self.energy_bar = self.energy_canvas.create_rectangle(1, 1, 1, 19, fill='green')
        self.energy_label = ttk.Label(self.energy_frame, text=f"Energy: {self.energy_use:.1f}/{self.config['max_energy']}")
        self.energy_label.pack()

        self.overall_comfort_frame = ttk.LabelFrame(self.bars_subframe, text="Overall Comfort")
        self.overall_comfort_frame.pack(side=tk.LEFT, padx=5)
        self.comfort_canvas = tk.Canvas(self.overall_comfort_frame, width=202, height=20, bg='white', highlightthickness=1, highlightbackground='black')
        self.comfort_canvas.pack()
        self.comfort_bar = self.comfort_canvas.create_rectangle(1, 1, 200, 19, fill='green')
        self.comfort_percent_label = ttk.Label(self.overall_comfort_frame, text="100/100%")
        self.comfort_percent_label.pack()

        self.score_per_second_frame = ttk.LabelFrame(self.meters_frame, text="Score/Sec")
        self.score_per_second_frame.pack(side=tk.RIGHT, padx=5)
        self.score_canvas = tk.Canvas(self.score_per_second_frame, width=20, height=202, bg='white', highlightthickness=1, highlightbackground='black')
        self.score_canvas.pack()
        self.score_bar = self.score_canvas.create_rectangle(1, 202, 19, 202, fill='blue')
        self.score_per_second_label = ttk.Label(self.score_per_second_frame, text=f"{self.score_per_second:.1f}")
        self.score_per_second_label.pack()

        self.houses_frame = ttk.Frame(self.root)
        self.houses_frame.pack(padx=10, pady=10)

        names = ["Zach", "Dad", "Mom"]
        for i in range(self.num_houses):
            house_frame = ttk.Frame(self.houses_frame)
            house_frame.pack(side=tk.LEFT, padx=5)

            selection_canvas = tk.Canvas(house_frame, width=140, height=275, highlightthickness=0)
            selection_canvas.pack()

            frame = ttk.Frame(selection_canvas)
            frame.place(x=10, y=30)

            name_label = ttk.Label(frame, text=names[i], font=("Arial", 14), anchor="center")
            name_label.pack(fill="x")
            if i == 0:
                name_label.config(font=("Arial", 14, "bold"))

            ideal_temp_label = ttk.Label(selection_canvas, text=f"{self.config['house_comfort_temps'][i]}°", font=("Arial", 10), anchor="ne")
            ideal_temp_label.place(x=110, y=26)

            ideal_humidity_label = ttk.Label(selection_canvas, text=f"{self.ideal_humidity[i]}%",font=("Arial", 10), anchor="ne")
            ideal_humidity_label.place(x=8, y=26)

            comfort_canvas = tk.Canvas(frame, width=102, height=20, bg='white', highlightthickness=1, highlightbackground='black')
            comfort_canvas.pack(pady=2)
            comfort_bar = comfort_canvas.create_rectangle(1, 1, 100, 19, fill='green')

            comfort_label = ttk.Label(frame, text="Comfort: 100%")
            comfort_label.pack(pady=2)

            ssd_canvas = tk.Canvas(frame, width=60, height=35, bg='black')
            ssd_canvas.pack(pady=2)
            ssd_segments = self.create_ssd(ssd_canvas, self.config['house_comfort_temps'][i])

            temp_canvas = tk.Canvas(frame, width=102, height=20, bg='white', highlightthickness=1, highlightbackground='black')
            temp_canvas.pack(pady=2)
            temp_bar = temp_canvas.create_rectangle(1, 1, 101, 19, fill=self.get_temp_color(self.config['house_comfort_temps'][i]))
            temp_text = temp_canvas.create_text(50, 10, text=f"{self.config['house_comfort_temps'][i]}°F {self.humidity_levels[i]}%", font=("Arial", 10), fill='black')

            ac_canvas = tk.Canvas(frame, width=70, height=60, bg='white')
            ac_canvas.pack(pady=0)
            center_x, center_y = 30, 30
            ac_box = ac_canvas.create_rectangle(2, 2, 58, 58, outline='black', width=2)
            fan_circle = ac_canvas.create_oval(center_x-20, center_y-20, center_x+20, center_y+20, outline='gray', width=2)
            blades = [
                ac_canvas.create_line(center_x, center_y, center_x+15, center_y, width=2),
                ac_canvas.create_line(center_x, center_y, center_x, center_y+15, width=2),
                ac_canvas.create_line(center_x, center_y, center_x-15, center_y, width=2),
                ac_canvas.create_line(center_x, center_y, center_x, center_y-15, width=2)
            ]
            light1 = ac_canvas.create_rectangle(45, 5, 50, 10, fill='red')
            light2 = ac_canvas.create_rectangle(50, 5, 55, 10, fill='yellow')
            humidifier_text = ac_canvas.create_text(65, 30, text="H", font=("Arial", 10, "bold"), fill="blue", state='hidden')

            energy_frame = ttk.Frame(frame)
            energy_frame.pack(pady=2)
            bolt_canvas = tk.Canvas(energy_frame, width=30, height=30, bg='white', highlightthickness=0)
            bolt_canvas.pack(side=tk.LEFT)
            bolt_points = [15, 0, 7, 12, 13, 15, 5, 30, 20, 14, 10, 12]
            bolt_canvas.create_polygon(bolt_points, fill='yellow', outline='black')

            house_energy_canvas = tk.Canvas(energy_frame, width=82, height=20, bg='white', highlightthickness=1, highlightbackground='black')
            house_energy_canvas.pack(side=tk.LEFT)
            house_energy_bar = house_energy_canvas.create_rectangle(1, 1, 1, 19, fill='green')

            rect = selection_canvas.create_rectangle(5, 25, 135, 275, outline='black', width=2, state='hidden')
            tri = selection_canvas.create_polygon(70, 5, 5, 25, 135, 25, outline='black', width=2, state='hidden')

            self.house_controls.append({
                'frame': frame,
                'name_label': name_label,
                'ideal_temp_label': ideal_temp_label,
                'comfort_canvas': comfort_canvas,
                'comfort_bar': comfort_bar,
                'temp_canvas': temp_canvas,
                'temp_bar': temp_bar,
                'temp_text': temp_text,
                'ac_canvas': ac_canvas,
                'fan_blades': blades,
                'fan_circle': fan_circle,
                'ac_box': ac_box,
                'lights': [light1, light2],
                'humidifier_text': humidifier_text,
                'ssd_canvas': ssd_canvas,
                'ssd_segments': ssd_segments,
                'comfort_label': comfort_label,
                'house_energy_canvas': house_energy_canvas,
                'house_energy_bar': house_energy_bar,
                'selection_canvas': selection_canvas,
                'rect': rect,
                'tri': tri
            })

        self.update_house_selection()
        ttk.Button(self.root, text="Start Game (S)", command=self.start_game).pack(pady=5)

    def update_outside_temp(self):
        if self.game_started and not self.game_over:
            change = random.choice([-1, 0, 1])
            new_temp = self.outside_temp + change
            if random.random() < self.config['weather_event_chance']:
                new_temp += random.choice([-5, 5])
            self.outside_temp = max(self.config['min_outside_temp'], min(self.config['max_outside_temp'], new_temp))
            self.outside_temp_canvas.itemconfig(self.outside_temp_text, text=f"{self.outside_temp}°F")
            self.outside_temp_canvas.itemconfig(self.outside_temp_rect, fill=self.get_temp_color(self.outside_temp))
            self.root.after(3000, self.update_outside_temp)

    def update_game_and_timer(self):
        if self.game_started and not self.game_over:
            self.update_game(from_timer=True)
            self.time_left -= 1
            self.timer_label.config(text=f"{self.time_left} s")
            if self.time_left <= 0:
                self.game_over = True
                for channel in self.channels:
                    channel.stop()
                self.show_message("Game Over", f"Time's up! Final Score: {self.total_score}")
            else:
                self.update_game_id = self.root.after(1000, self.update_game_and_timer)

    def start_game(self, event=None):
        if self.update_game_id is not None:
            self.root.after_cancel(self.update_game_id)
            self.update_game_id = None
        self.game_started = True
        self.game_over = False
        self.time_left = self.config['initial_time']
        self.total_score = 0
        self.score_per_second = 0
        self.high_comfort_seconds = 0
        self.bonus_awarded = False
        self.energy_use = 0
        self.timer_label.config(text=f"{self.time_left} s")
        self.score_label.config(text=f"{self.total_score}")
        self.bonus_label.config(text="")

        self.outside_temp = random.randint(73, 77)
        self.outside_temp_canvas.itemconfig(self.outside_temp_text, text=f"{self.outside_temp}°F")
        self.outside_temp_canvas.itemconfig(self.outside_temp_rect, fill=self.get_temp_color(self.outside_temp))

        spread = self.config['temp_init_spread']
        for i in range(self.num_houses):
            ideal = self.config['house_comfort_temps'][i]
            self.thermostats[i] = random.randint(ideal - spread, ideal + spread)
            self.thermostats[i] = max(self.config['min_thermostat_temp'], min(self.config['max_thermostat_temp'], self.thermostats[i]))
            self.house_temps[i] = self.thermostats[i]
            self.ac_on[i] = self.outside_temp > self.thermostats[i]
            self.humidity_levels[i] = 50  # Reset humidity to 50%
            self.humidifier_on[i] = False  # Humidifiers off at start
            self.update_house_display(i)

        self.energy_canvas.coords(self.energy_bar, 1, 1, 1, 19)
        self.energy_label.config(text=f"Energy: {self.energy_use:.1f}/{self.config['max_energy']}")
        self.score_canvas.coords(self.score_bar, 1, 202, 19, 202)
        self.score_per_second_label.config(text=f"{self.score_per_second:.1f}")
        self.animate_fans()
        self.update_outside_temp()
        self.update_game_and_timer()

    def update_house_selection(self):
        for i, house in enumerate(self.house_controls):
            if i == self.selected_house:
                house['name_label'].config(font=("Arial", 14, "bold"))
                house['selection_canvas'].itemconfig(house['rect'], state='normal')
                house['selection_canvas'].itemconfig(house['tri'], state='normal')
            else:
                house['name_label'].config(font=("Arial", 14))
                house['selection_canvas'].itemconfig(house['rect'], state='hidden')
                house['selection_canvas'].itemconfig(house['tri'], state='hidden')
                self.channels[i].stop()

    def select_previous_house(self, event):
        if not self.game_over:
            self.selected_house = (self.selected_house - 1) % self.num_houses
            self.update_house_selection()

    def select_next_house(self, event):
        if not self.game_over:
            self.selected_house = (self.selected_house + 1) % self.num_houses
            self.update_house_selection()

    def increase_temp(self, event):
        if not self.game_over and self.game_started:
            temp = self.thermostats[self.selected_house]
            if temp < self.config['max_thermostat_temp']:
                self.thermostats[self.selected_house] = min(self.config['max_thermostat_temp'], temp + 1)
                house = self.house_controls[self.selected_house]
                house['ssd_segments'] = self.update_ssd(house['ssd_canvas'], house['ssd_segments'], self.thermostats[self.selected_house])

    def decrease_temp(self, event):
        if not self.game_over and self.game_started:
            temp = self.thermostats[self.selected_house]
            if temp > self.config['min_thermostat_temp']:
                self.thermostats[self.selected_house] = max(self.config['min_thermostat_temp'], temp - 1)
                house = self.house_controls[self.selected_house]
                house['ssd_segments'] = self.update_ssd(house['ssd_canvas'], house['ssd_segments'], self.thermostats[self.selected_house])

    def toggle_humidifier(self, event):
        if not self.game_over and self.game_started:
            self.humidifier_on[self.selected_house] = not self.humidifier_on[self.selected_house]

    def create_ssd(self, canvas, temp):
        segments = [
            [1, 1, 1, 0, 1, 1, 1],  # 0
            [0, 0, 1, 0, 0, 1, 0],  # 1
            [1, 0, 1, 1, 1, 0, 1],  # 2
            [1, 0, 1, 1, 0, 1, 1],  # 3
            [0, 1, 1, 1, 0, 1, 0],  # 4
            [1, 1, 0, 1, 0, 1, 1],  # 5
            [1, 1, 0, 1, 1, 1, 1],  # 6
            [1, 0, 1, 0, 0, 1, 0],  # 7
            [1, 1, 1, 1, 1, 1, 1],  # 8
            [1, 1, 1, 1, 0, 1, 1]   # 9
        ]

        tens = temp // 10
        ones = temp % 10
        segment_list = []

        x_offset = 5
        segment_list.extend(self.draw_digit(canvas, segments[tens], x_offset))

        x_offset = 30
        segment_list.extend(self.draw_digit(canvas, segments[ones], x_offset))

        return segment_list

    def draw_digit(self, canvas, pattern, x_offset):
        segment_coords = [
            (x_offset + 5, 7, x_offset + 15, 7),
            (x_offset + 5, 9, x_offset + 5, 19),
            (x_offset + 15, 9, x_offset + 15, 19),
            (x_offset + 5, 20, x_offset + 15, 20),
            (x_offset + 5, 21, x_offset + 5, 31),
            (x_offset + 15, 21, x_offset + 15, 31),
            (x_offset + 5, 32, x_offset + 15, 32)
        ]

        segments = []
        for i, on in enumerate(pattern):
            if on:
                segments.append(canvas.create_line(
                    segment_coords[i][0], segment_coords[i][1],
                    segment_coords[i][2], segment_coords[i][3],
                    fill='red', width=2
                ))
            else:
                segments.append(None)
        return segments

    def update_ssd(self, canvas, segments, temp):
        for seg in segments:
            if seg:
                canvas.delete(seg)
        return self.create_ssd(canvas, temp)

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

    def animate_fans(self):
        if not self.game_started or self.game_over:
            return
        for i, house in enumerate(self.house_controls):
            ac_canvas = house['ac_canvas']
            if self.ac_on[i]:
                temp = self.thermostats[i]
                speed = int(30 - (temp - self.config['min_thermostat_temp']) * (25 / (self.config['max_thermostat_temp'] - self.config['min_thermostat_temp'])))
                self.fan_angles[i] = (self.fan_angles[i] + speed) % 360
                center_x, center_y = 30, 30
                for j, blade in enumerate(house['fan_blades']):
                    angle = math.radians(self.fan_angles[i] + j * 90)
                    x = center_x + 15 * math.cos(angle)
                    y = center_y + 15 * math.sin(angle)
                    ac_canvas.coords(blade, center_x, center_y, x, y)

                if random.random() < 0.1:
                    self.light_states[i] = not self.light_states[i]
                light1_color = 'red' if self.light_states[i] else 'yellow'
                light2_color = 'yellow' if self.light_states[i] else 'red'
                ac_canvas.itemconfig(house['lights'][0], fill=light1_color)
                ac_canvas.itemconfig(house['lights'][1], fill=light2_color)

                if i == self.selected_house:
                    volume = max(0.1, 1.0 - (temp - self.config['min_thermostat_temp']) / (self.config['max_thermostat_temp'] - self.config['min_thermostat_temp'] + 4))
                    self.channels[i].set_volume(volume)
                    if not self.channels[i].get_busy():
                        self.channels[i].play(self.fan_sound, loops=-1)
                else:
                    self.channels[i].stop()
            else:
                center_x, center_y = 30, 30
                for j, blade in enumerate(house['fan_blades']):
                    angle = math.radians(j * 90)
                    x = center_x + 15 * math.cos(angle)
                    y = center_y + 15 * math.sin(angle)
                    ac_canvas.coords(blade, center_x, center_y, x, y)
                ac_canvas.itemconfig(house['lights'][0], fill='gray')
                ac_canvas.itemconfig(house['lights'][1], fill='gray')
                self.channels[i].stop()

        self.root.after(50, self.animate_fans)

    def update_house_display(self, house_index):
        house = self.house_controls[house_index]
        thermostat = self.thermostats[house_index]

        house_temp = self.house_temps[house_index]
        ideal_temp = self.config['house_comfort_temps'][house_index]
        humidity = self.humidity_levels[house_index]
        ideal_humidity = self.ideal_humidity[house_index]
        temp_comfort = max(0, 100 - abs(house_temp - ideal_temp) * self.config['comfort_factor'])
        humidity_comfort = max(0, 100 - abs(humidity - ideal_humidity) * self.config['comfort_factor'])
        comfort = (temp_comfort + humidity_comfort) / 2

        prev_comfort = self.prev_comfort_levels[house_index]
        self.comfort_levels[house_index] = comfort

        if house_index == self.selected_house and not self.comfort_channel.get_busy():
            if prev_comfort <= 90 and comfort > 90:
                self.comfort_channel.play(self.happy_sound)
            elif prev_comfort >= 70 and comfort < 70:
                self.comfort_channel.play(self.unhappy_sound)

        self.prev_comfort_levels[house_index] = comfort

        comfort_width = (comfort / 100) * 100
        comfort_color = 'red' if comfort < 50 else 'yellow' if comfort < 80 else 'green'
        house['comfort_canvas'].coords(house['comfort_bar'], 1, 1, comfort_width, 19)
        house['comfort_canvas'].itemconfig(house['comfort_bar'], fill=comfort_color)
        house['comfort_label'].config(text=f"Comfort: {comfort:.0f}%")

        temp_color = self.get_temp_color(house_temp)
        house['temp_canvas'].coords(house['temp_bar'], 1, 1, 129, 19)
        house['temp_canvas'].itemconfig(house['temp_bar'], fill=temp_color)
        house['temp_canvas'].itemconfig(house['temp_text'], text=f"{house_temp}°F {self.humidity_levels[house_index]}%")
        house['ac_canvas'].itemconfig(house['humidifier_text'], state='normal' if self.humidifier_on[house_index] else 'hidden')

        house['ssd_segments'] = self.update_ssd(house['ssd_canvas'], house['ssd_segments'], thermostat)

        house_energy = (max(0, self.outside_temp - thermostat) * self.config['energy_factor']) if self.ac_on[house_index] else 0
        house_energy_width = (house_energy / self.config['house_energy_bar_max']) * 80
        if house_energy_width > 80:
            house_energy_width = 80
        house_energy_color = 'green' if house_energy_width <= 25 else 'yellow' if house_energy_width <= 50 else 'red'
        house['house_energy_canvas'].coords(house['house_energy_bar'], 1, 1, house_energy_width, 19)
        house['house_energy_canvas'].itemconfig(house['house_energy_bar'], fill=house_energy_color)

    def clear_bonus_label(self):
        self.bonus_label.config(text="")

    def update_game(self, from_timer=False):
        if not self.game_started or self.game_over:
            return

        total_comfort = 0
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
            ideal_temp = self.config['house_comfort_temps'][i]
            humidity = self.humidity_levels[i]
            ideal_humidity = self.ideal_humidity[i]

            # Update humidity
            if self.change_humidity:
                if self.humidifier_on[i]:
                    self.humidity_levels[i] = min(100, humidity + 2)
                else:
                    self.humidity_levels[i] = max(0, humidity - 1 - (2 if self.ac_on[i] else 0))

            self.change_humidity = not self.change_humidity

            # Comfort from temp and humidity
            temp_comfort = max(0, 100 - abs(house_temp - ideal_temp) * self.config['comfort_factor'])
            humidity_comfort = max(0, 100 - abs(humidity - ideal_humidity) * self.config['comfort_factor'])
            comfort = (temp_comfort + humidity_comfort) / 2
            self.comfort_levels[i] = comfort
            total_comfort += comfort

            house_energy = (max(0, self.outside_temp - thermostat) * self.config['energy_factor']) if self.ac_on[i] else 0
            if self.humidifier_on[i]:
                house_energy += 5  # Humidifier energy cost
            house_energy_values.append(house_energy)

            self.update_house_display(i)

        avg_comfort = total_comfort / self.num_houses
        self.energy_use = sum(house_energy_values)

        if from_timer:
            self.score_per_second = (avg_comfort * self.config['score_comfort_weight']) + ((self.config['max_energy'] - self.energy_use) * self.config['score_energy_weight'])
            self.total_score = int(self.total_score + self.score_per_second)

            if avg_comfort >= self.config['bonus_comfort_threshold']:
                self.high_comfort_seconds += 1
                if self.high_comfort_seconds >= self.config['bonus_seconds'] and not self.bonus_awarded:
                    self.total_score += self.config['bonus_points']
                    self.bonus_awarded = True
                    self.bonus_label.config(text=f"+{self.config['bonus_points']}")
                    self.root.after(3000, self.clear_bonus_label)
            else:
                self.high_comfort_seconds = 0

            self.score_label.config(text=f"{self.total_score}")
            score_height = (self.score_per_second / self.config['max_score_per_second']) * 200
            if score_height > 200:
                score_height = 200
            score_color = 'blue' if self.score_per_second >= 0 else 'red'
            self.score_canvas.coords(self.score_bar, 1, 202, 19, 202 - score_height)
            self.score_canvas.itemconfig(self.score_bar, fill=score_color)
            self.score_per_second_label.config(text=f"{self.score_per_second:.1f}")

        energy_width = (self.energy_use / self.config['max_energy']) * 200
        if energy_width > 200:
            energy_width = 200
        energy_color = 'green' if self.energy_use <= 50 else 'yellow' if self.energy_use <= 80 else 'red'
        self.energy_canvas.coords(self.energy_bar, 1, 1, energy_width, 19)
        self.energy_canvas.itemconfig(self.energy_bar, fill=energy_color)
        self.energy_label.config(text=f"Energy: {self.energy_use:.1f}/{self.config['max_energy']}")

        comfort_width = (avg_comfort / 100) * 200
        comfort_color = 'red' if avg_comfort < 50 else 'yellow' if avg_comfort < 80 else 'green'
        self.comfort_canvas.coords(self.comfort_bar, 1, 1, comfort_width, 19)
        self.comfort_canvas.itemconfig(self.comfort_bar, fill=comfort_color)
        self.comfort_percent_label.config(text=f"{avg_comfort:.0f}/100%")

        if self.energy_use > self.config['max_energy']:
            self.game_over = True
            if self.update_game_id is not None:
                self.root.after_cancel(self.update_game_id)
                self.update_game_id = None
            for channel in self.channels:
                channel.stop()
            self.show_message("Game Over", f"Energy exceeded! Final Score: {self.total_score}")

    def show_message(self, title, message):
        popup = tk.Toplevel()
        popup.title(title)
        ttk.Label(popup, text=message).pack(padx=20, pady=20)
        ok_button = ttk.Button(popup, text="OK", command=lambda: [self.save_best_score(), popup.destroy()])
        ok_button.pack(pady=10)
        popup.bind('<Return>', lambda event: [self.save_best_score(), popup.destroy()])
        popup.focus_set()

def main():
    root = tk.Tk()
    app = ACGame(root)
    root.mainloop()

if __name__ == "__main__":
    main()