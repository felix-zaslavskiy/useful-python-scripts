# tkinter_ui.py
import tkinter as tk
from tkinter import ttk
import math
import pygame
import random
import vlc  # Added for VLC embedding

class TkinterUI:
    def __init__(self, root, engine):
        self.root = root
        self.root.title("AC Management Game")
        self.engine = engine

        pygame.mixer.init()

        self.num_houses = self.engine.num_houses
        self.selected_house = 0
        self.update_game_id = None
        self.fan_sound = pygame.mixer.Sound("fan_hum.mp3")
        self.fan_sound.set_volume(0.5)
        self.happy_sound = pygame.mixer.Sound("happy.mp3")
        self.happy_sound.set_volume(0.7)
        self.unhappy_sound = pygame.mixer.Sound("unhappy.mp3")
        self.unhappy_sound.set_volume(0.7)
        self.channels = [pygame.mixer.Channel(i) for i in range(self.num_houses)]
        self.comfort_channel = pygame.mixer.Channel(self.num_houses)

        self.house_controls = []
        self.vlc_instance = vlc.Instance('--no-video-title-show')  # Removed --loop
        self.vlc_player = None
        self.vlc_list_player = None
        self.style = ttk.Style()
        self.style.configure('BlackFrame.TFrame', background='black')
        self.style.configure('BlackLabel.TLabel', background='black', foreground='white')
        self.create_widgets()

        self.root.update()  # Ensure geometry is calculated
        print(self.weather_frame.winfo_width(), self.weather_frame.winfo_height())

        self.root.bind('<Left>', self.select_previous_house)
        self.root.bind('<Right>', self.select_next_house)
        self.root.bind('<Up>', self.increase_temp)
        self.root.bind('<Down>', self.decrease_temp)
        self.root.bind('<KeyRelease-s>', self.start_game)  # Changed to KeyRelease
        self.root.bind('h', self.toggle_humidifier)  # Toggle humidifier with 'H'
        self.root.bind('i', self.show_info_dialog)  # Show info dialog with 'I'
        self.root.bind('<Configure>', self.resize_video)  # Bind resize event

    def create_widgets(self):
        self.top_frame = ttk.Frame(self.root)
        self.top_frame.pack(padx=10, pady=5)

        self.outside_temp_frame = ttk.LabelFrame(self.top_frame, text="Outside Temperature")
        self.outside_temp_frame.pack(side=tk.LEFT, padx=20)
        self.outside_temp_canvas = tk.Canvas(self.outside_temp_frame, width=80, height=30, highlightthickness=0)
        self.outside_temp_canvas.pack()
        self.outside_temp_rect = self.outside_temp_canvas.create_rectangle(0, 0, 80, 30, fill=self.engine.get_temp_color(self.engine.outside_temp))
        self.outside_temp_text = self.outside_temp_canvas.create_text(40, 15, text=f"{self.engine.outside_temp}°F", font=("Arial", 20), fill="black", anchor="center")

        self.timer_frame = ttk.LabelFrame(self.top_frame, text="Time Left")
        self.timer_frame.pack(side=tk.LEFT, padx=20)
        self.timer_label = ttk.Label(self.timer_frame, text=f"{self.engine.time_left} s", font=("Arial", 20))
        self.timer_label.pack()

        self.score_frame = ttk.LabelFrame(self.top_frame, text="Score")
        self.score_frame.pack(side=tk.LEFT, padx=20)
        self.score_label = ttk.Label(self.score_frame, text=f"{self.engine.total_score}", font=("Arial", 20))
        self.score_label.pack()

        self.bonus_frame = ttk.LabelFrame(self.top_frame, text="Bonus")
        self.bonus_frame.pack(side=tk.LEFT, padx=20)
        self.bonus_label = ttk.Label(self.bonus_frame, text="", font=("Arial", 20))
        self.bonus_label.pack()

        self.meters_frame = ttk.Frame(self.root)
        self.meters_frame.pack(padx=10, pady=5, fill=tk.X)

        self.energy_frame = ttk.LabelFrame(self.meters_frame, text="Energy Meter")
        self.energy_frame.pack(side=tk.LEFT, padx=5)
        self.energy_canvas = tk.Canvas(self.energy_frame, width=202, height=20, bg='white', highlightthickness=1, highlightbackground='black')
        self.energy_canvas.pack()
        self.energy_bar = self.energy_canvas.create_rectangle(1, 1, 1, 19, fill='green')
        self.energy_label = ttk.Label(self.energy_frame, text=f"Energy: {self.engine.energy_use:.1f}/{self.engine.config['max_energy']}")
        self.energy_label.pack()

        self.overall_comfort_frame = ttk.LabelFrame(self.meters_frame, text="Overall Comfort")
        self.overall_comfort_frame.pack(side=tk.LEFT, padx=5)
        self.comfort_canvas = tk.Canvas(self.overall_comfort_frame, width=202, height=20, bg='white', highlightthickness=1, highlightbackground='black')
        self.comfort_canvas.pack()
        self.comfort_bar = self.comfort_canvas.create_rectangle(1, 1, 200, 19, fill='green')
        self.comfort_percent_label = ttk.Label(self.overall_comfort_frame, text="100/100%")
        self.comfort_percent_label.pack()

        self.score_per_second_frame = ttk.LabelFrame(self.meters_frame, text="Score/Sec")
        self.score_per_second_frame.pack(side=tk.LEFT, padx=5)
        self.score_canvas = tk.Canvas(self.score_per_second_frame, width=202, height=20, bg='white', highlightthickness=1, highlightbackground='black')
        self.score_canvas.pack()
        self.score_bar = self.score_canvas.create_rectangle(1, 1, 1, 19, fill='blue')
        self.score_per_second_label = ttk.Label(self.score_per_second_frame, text=f"{self.engine.score_per_second:.1f}")
        self.score_per_second_label.pack()

        # Weather animation space (frame for VLC embedding)
        self.weather_frame = ttk.Frame(self.root, style='BlackFrame.TFrame')
        self.weather_frame.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)
        self.weather_frame.config(width=509, height=203)
        self.weather_placeholder = ttk.Label(self.weather_frame, text="Loading Video...", font=("Arial", 24), style='BlackLabel.TLabel')
        self.weather_placeholder.pack(fill=tk.BOTH, expand=True)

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

            ideal_temp_label = ttk.Label(selection_canvas, text=f"{self.engine.ideal_temps[i]}°", font=("Arial", 10), anchor="ne")
            ideal_temp_label.place(x=110, y=26)

            ideal_humidity_label = ttk.Label(selection_canvas, text=f"{self.engine.ideal_humidity[i]}%",font=("Arial", 10), anchor="ne")
            ideal_humidity_label.place(x=8, y=26)

            comfort_canvas = tk.Canvas(frame, width=102, height=20, bg='white', highlightthickness=1, highlightbackground='black')
            comfort_canvas.pack(pady=2)
            comfort_bar = comfort_canvas.create_rectangle(1, 1, 100, 19, fill='green')

            comfort_label = ttk.Label(frame, text="Comfort: 100%")
            comfort_label.pack(pady=2)

            ssd_canvas = tk.Canvas(frame, width=60, height=35, bg='black')
            ssd_canvas.pack(pady=2)
            ssd_segments = self.create_ssd(ssd_canvas, self.engine.thermostats[i])

            temp_canvas = tk.Canvas(frame, width=102, height=20, bg='white', highlightthickness=1, highlightbackground='black')
            temp_canvas.pack(pady=2)
            temp_bar = temp_canvas.create_rectangle(1, 1, 101, 19, fill=self.engine.get_temp_color(self.engine.ideal_temps[i]))
            temp_text = temp_canvas.create_text(50, 10, text=f"{self.engine.ideal_temps[i]}°F {self.engine.humidity_levels[i]}%", font=("Arial", 10), fill='black')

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

    def show_info_dialog(self, event=None):
        popup = tk.Toplevel()
        popup.title("Information")
        ttk.Label(popup, text=f"All-Time Best: {self.engine.best_score}").pack(padx=20, pady=20)
        # Add other info here if needed
        ok_button = ttk.Button(popup, text="OK", command=popup.destroy)
        ok_button.pack(pady=10)
        popup.bind('<Return>', lambda event: popup.destroy())
        popup.focus_set()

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
        if not self.engine.game_over:
            self.selected_house = (self.selected_house - 1) % self.num_houses
            self.update_house_selection()

    def select_next_house(self, event):
        if not self.engine.game_over:
            self.selected_house = (self.selected_house + 1) % self.num_houses
            self.update_house_selection()

    def increase_temp(self, event):
        self.engine.adjust_thermostat(self.selected_house, 1)
        house = self.house_controls[self.selected_house]
        house['ssd_segments'] = self.update_ssd(house['ssd_canvas'], house['ssd_segments'], self.engine.thermostats[self.selected_house])

    def decrease_temp(self, event):
        self.engine.adjust_thermostat(self.selected_house, -1)
        house = self.house_controls[self.selected_house]
        house['ssd_segments'] = self.update_ssd(house['ssd_canvas'], house['ssd_segments'], self.engine.thermostats[self.selected_house])

    def toggle_humidifier(self, event):
        self.engine.toggle_humidifier(self.selected_house)
        # Immediate update for "H" indicator (like SSD for thermostat)
        house = self.house_controls[self.selected_house]
        house['ac_canvas'].itemconfig(house['humidifier_text'], state='normal' if self.engine.humidifier_on[self.selected_house] else 'hidden')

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

    def animate_fans(self):
        if not self.engine.game_started or self.engine.game_over:
            self.root.after(50, self.animate_fans)
            return
        for i, house in enumerate(self.house_controls):
            ac_canvas = house['ac_canvas']
            state = self.engine.get_house_state(i)
            if state['ac_on']:
                temp = state['thermostat']
                speed = int(30 - (temp - self.engine.config['min_thermostat_temp']) * (25 / (self.engine.config['max_thermostat_temp'] - self.engine.config['min_thermostat_temp'])))
                self.engine.fan_angles[i] = (self.engine.fan_angles[i] + speed) % 360
                center_x, center_y = 30, 30
                for j, blade in enumerate(house['fan_blades']):
                    angle = math.radians(self.engine.fan_angles[i] + j * 90)
                    x = center_x + 15 * math.cos(angle)
                    y = center_y + 15 * math.sin(angle)
                    ac_canvas.coords(blade, center_x, center_y, x, y)

                if random.random() < 0.1:  # Match original randomness
                    self.engine.light_states[i] = not self.engine.light_states[i]
                light1_color = 'red' if self.engine.light_states[i] else 'yellow'
                light2_color = 'yellow' if self.engine.light_states[i] else 'red'
                ac_canvas.itemconfig(house['lights'][0], fill=light1_color)
                ac_canvas.itemconfig(house['lights'][1], fill=light2_color)

                if i == self.selected_house:
                    volume = max(0.1, 1.0 - (temp - self.engine.config['min_thermostat_temp']) / (self.engine.config['max_thermostat_temp'] - self.engine.config['min_thermostat_temp'] + 4))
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
        state = self.engine.get_house_state(house_index)
        thermostat = state['thermostat']
        house_temp = state['house_temp']
        comfort = state['comfort']
        prev_comfort = state['prev_comfort']
        humidity = state['humidity']
        humidifier_on = state['humidifier_on']

        if house_index == self.selected_house and not self.comfort_channel.get_busy():
            if prev_comfort <= 90 and comfort > 90:
                self.comfort_channel.play(self.happy_sound)
            elif prev_comfort >= 70 and comfort < 70:
                self.comfort_channel.play(self.unhappy_sound)

        comfort_width = (comfort / 100) * 100
        comfort_color = 'red' if comfort < 50 else 'yellow' if comfort < 80 else 'green'
        house['comfort_canvas'].coords(house['comfort_bar'], 1, 1, comfort_width, 19)
        house['comfort_canvas'].itemconfig(house['comfort_bar'], fill=comfort_color)
        house['comfort_label'].config(text=f"Comfort: {comfort:.0f}%")

        temp_color = self.engine.get_temp_color(house_temp)
        house['temp_canvas'].coords(house['temp_bar'], 1, 1, 101, 19)
        house['temp_canvas'].itemconfig(house['temp_bar'], fill=temp_color)
        house['temp_canvas'].itemconfig(house['temp_text'], text=f"{house_temp}°F {humidity}%")
        house['ac_canvas'].itemconfig(house['humidifier_text'], state='normal' if humidifier_on else 'hidden')

        house['ssd_segments'] = self.update_ssd(house['ssd_canvas'], house['ssd_segments'], thermostat)

        house_energy = state['house_energy']
        house_energy_width = (house_energy / self.engine.config['house_energy_bar_max']) * 80
        if house_energy_width > 80:
            house_energy_width = 80
        house_energy_color = 'green' if house_energy_width <= 25 else 'yellow' if house_energy_width <= 50 else 'red'
        house['house_energy_canvas'].coords(house['house_energy_bar'], 1, 1, house_energy_width, 19)
        house['house_energy_canvas'].itemconfig(house['house_energy_bar'], fill=house_energy_color)

    def clear_bonus_label(self):
        self.bonus_label.config(text="")

    def update_display(self):
        overall = self.engine.get_overall_state()
        self.outside_temp_canvas.itemconfig(self.outside_temp_text, text=f"{overall['outside_temp']}°F")
        self.outside_temp_canvas.itemconfig(self.outside_temp_rect, fill=self.engine.get_temp_color(overall['outside_temp']))
        self.timer_label.config(text=f"{overall['time_left']} s")
        self.score_label.config(text=f"{overall['total_score']}")

        energy_width = (overall['energy_use'] / self.engine.config['max_energy']) * 200
        if energy_width > 200:
            energy_width = 200
        energy_color = 'green' if overall['energy_use'] <= 50 else 'yellow' if overall['energy_use'] <= 80 else 'red'
        self.energy_canvas.coords(self.energy_bar, 1, 1, energy_width, 19)
        self.energy_canvas.itemconfig(self.energy_bar, fill=energy_color)
        self.energy_label.config(text=f"Energy: {overall['energy_use']:.1f}/{self.engine.config['max_energy']}")

        comfort_width = (overall['avg_comfort'] / 100) * 200
        comfort_color = 'red' if overall['avg_comfort'] < 50 else 'yellow' if overall['avg_comfort'] < 80 else 'green'
        self.comfort_canvas.coords(self.comfort_bar, 1, 1, comfort_width, 19)
        self.comfort_canvas.itemconfig(self.comfort_bar, fill=comfort_color)
        self.comfort_percent_label.config(text=f"{overall['avg_comfort']:.0f}/100%")

        score_width = (overall['score_per_second'] / self.engine.config['max_score_per_second']) * 200
        if score_width > 200:
            score_width = 200
        score_color = 'blue' if overall['score_per_second'] >= 0 else 'red'
        self.score_canvas.coords(self.score_bar, 1, 1, score_width, 19)
        self.score_canvas.itemconfig(self.score_bar, fill=score_color)
        self.score_per_second_label.config(text=f"{overall['score_per_second']:.1f}")

        for i in range(self.num_houses):
            self.update_house_display(i)

    def resize_video(self, event=None):
        if self.vlc_player:
            self.vlc_player.video_set_scale(0)  # Auto-scale on resize
            self.root.after(100, lambda: self.vlc_player.video_set_scale(0))  # Force refresh
            self.weather_frame.config(width=509, height=203)

    def start_game(self, event=None):
        if self.update_game_id is not None:
            self.root.after_cancel(self.update_game_id)
            self.update_game_id = None
        self.engine.start_game()
        self.weather_placeholder.pack_forget()  # Hide placeholder
        self.root.update()  # Full update for geometry

        # Create media
        media = self.vlc_instance.media_new("sunny.mp4")

        # Create media list and add the single media
        media_list = self.vlc_instance.media_list_new()
        media_list.add_media(media)

        # Create media list player and set list
        self.vlc_list_player = self.vlc_instance.media_list_player_new()
        self.vlc_list_player.set_media_list(media_list)

        # Set loop mode
        self.vlc_list_player.set_playback_mode(vlc.PlaybackMode.loop)

        # Get the underlying media player for embedding
        self.vlc_player = self.vlc_list_player.get_media_player()
        self.vlc_player.set_hwnd(self.weather_frame.winfo_id())
        self.vlc_player.video_set_scale(0)  # Auto-scale to fit
        self.vlc_player.video_set_aspect_ratio("16:9")  # Match video aspect

        # Play via the list player
        self.vlc_list_player.play()

        self.root.after(100, self.resize_video)  # Initial sizing
        self.update_display()
        self.animate_fans()
        self.root.after(3000, self.update_outside_temp)
        self.update_game_and_timer()

    def update_outside_temp(self):
        self.engine.update_outside_temp()
        self.update_display()
        if not self.engine.game_over:
            self.root.after(3000, self.update_outside_temp)

    def update_game_and_timer(self):
        prev_bonus = self.engine.bonus_awarded
        self.engine.update()
        if self.engine.bonus_awarded and not prev_bonus:
            self.bonus_label.config(text=f"+{self.engine.config['bonus_points']}")
            self.root.after(3000, self.clear_bonus_label)
        self.update_display()
        self.engine.time_left -= 1
        if self.engine.time_left <= 0 or self.engine.game_over:
            self.engine.game_over = True
            for channel in self.channels:
                channel.stop()
            if self.vlc_list_player:
                self.vlc_list_player.stop()
            self.show_message("Game Over", f"Time's up! Final Score: {self.engine.total_score}" if self.engine.time_left <= 0 else f"Energy exceeded! Final Score: {self.engine.total_score}")
            self.engine.save_best_score()
            self.update_display()
        else:
            self.update_game_id = self.root.after(1000, self.update_game_and_timer)

    def show_message(self, title, message):
        popup = tk.Toplevel()
        popup.title(title)
        ttk.Label(popup, text=message).pack(padx=20, pady=20)
        ok_button = ttk.Button(popup, text="OK", command=popup.destroy)
        ok_button.pack(pady=10)
        popup.bind('<Return>', lambda event: popup.destroy())
        popup.focus_set()

    def run(self):
        self.root.mainloop()