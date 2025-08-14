# text_ui.py
class TextUI:
    def __init__(self, engine):
        self.engine = engine
        self.house_names = ["Zach", "Dad", "Mom"]
        self.tick_count = 0

    def run(self):
        print("Welcome to AC Management Game - Text Mode")
        print("Commands:")
        print("- start: Start the game")
        print("- quit: Quit the game")
        print("- During game: t<house>d (down thermostat, house 0-2), t<house>u (up), h<house> (toggle humidifier)")
        print("  e.g., t0u h1 t2d (multiple per line, processed before tick)")
        print("  Empty input: Proceed to next tick without changes")

        while True:
            cmd_line = input("> ").strip()
            if cmd_line == "quit":
                break
            elif cmd_line == "start":
                self.engine.start_game()
                self.game_loop()
            else:
                print("Unknown command. Try 'start' or 'quit'.")

    def game_loop(self):
        while not self.engine.game_over and self.engine.time_left > 0:
            self.print_state()
            cmd_line = input("Actions: ").strip()
            if cmd_line:
                commands = cmd_line.split()
                for cmd in commands:
                    self.process_command(cmd)

            # Simulate tick
            self.tick_count += 1
            if self.tick_count % 3 == 0:
                self.engine.update_outside_temp()

            prev_bonus = self.engine.bonus_awarded
            self.engine.update()
            if self.engine.bonus_awarded and not prev_bonus:
                print("Bonus awarded: +100!")

            self.engine.time_left -= 1
            if self.engine.time_left <= 0:
                self.engine.game_over = True
                print("Time's up!")

        self.print_state()
        if self.engine.game_over:
            print(f"Game Over! Final Score: {self.engine.total_score}")
            self.engine.save_best_score()
            print(f"Best Score: {self.engine.best_score}")

    def process_command(self, cmd):
        if len(cmd) < 2:
            return
        action = cmd[0]
        house_str = cmd[1]
        if house_str.isdigit():
            house = int(house_str)
            if 0 <= house < 3:
                if action == 't':
                    if len(cmd) > 2:
                        dir = cmd[2]
                        if dir == 'u':
                            self.engine.adjust_thermostat(house, 1)
                        elif dir == 'd':
                            self.engine.adjust_thermostat(house, -1)
                elif action == 'h':
                    self.engine.toggle_humidifier(house)

    def print_state(self):
        overall = self.engine.get_overall_state()
        print("\n--- Game State ---")
        print(f"Outside Temp: {overall['outside_temp']}°F")
        print(f"Time Left: {overall['time_left']} s")
        print(f"Score: {overall['total_score']} (per sec: {overall['score_per_second']:.1f})")
        print(f"Bonus: {'Awarded' if overall['bonus_awarded'] else ''}")
        print(f"Energy: {overall['energy_use']:.1f}/{self.engine.config['max_energy']}")
        print(f"Overall Comfort: {overall['avg_comfort']:.0f}%")
        print(f"Best Score: {overall['best_score']}")

        print("\nHouses:")
        for i in range(3):
            state = self.engine.get_house_state(i)
            house_energy = state['house_energy'] + (5 if state['humidifier_on'] else 0)
            print(f"{self.house_names[i]} (Ideal: {self.engine.ideal_temps[i]}° / {self.engine.ideal_humidity[i]}%):")
            print(f"  Thermostat: {state['thermostat']}°")
            print(f"  House Temp: {state['house_temp']}° | Humidity: {state['humidity']}%")
            print(f"  Comfort: {state['comfort']:.0f}%")
            print(f"  AC: {'On' if state['ac_on'] else 'Off'} | Humidifier: {'On' if state['humidifier_on'] else 'Off'}")
            print(f"  Energy: {house_energy:.1f}")
        print("------------------\n")