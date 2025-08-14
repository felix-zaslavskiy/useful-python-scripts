# game_engine_test.py
import unittest
from unittest.mock import MagicMock
import os

# Assuming game_engine.py is in the same directory
from game_engine import GameEngine

class TestGameEngine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Sample config for tests
        cls.config = {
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

    def setUp(self):
        # Mock random to make tests deterministic
        self.mock_random = MagicMock()
        self.mock_random.randint.side_effect = lambda a, b: (a + b) // 2  # Midpoint
        self.mock_random.choice.side_effect = lambda options: options[1]  # Middle option
        self.mock_random.random.return_value = 0.0  # No random events
        self.engine = GameEngine(self.config, random_provider=self.mock_random)

    def tearDown(self):
        if os.path.exists("bestscore.txt"):
            os.remove("bestscore.txt")

    def test_start_game(self):
        self.engine.start_game()
        self.assertTrue(self.engine.game_started)
        self.assertFalse(self.engine.game_over)
        self.assertEqual(self.engine.time_left, 60)
        self.assertEqual(self.engine.total_score, 0)
        self.assertEqual(self.engine.outside_temp, 75)  # (73+77)//2
        for i in range(3):
            self.assertEqual(self.engine.thermostats[i], self.config['house_comfort_temps'][i])  # Midpoint of spread
            self.assertEqual(self.engine.house_temps[i], self.config['house_comfort_temps'][i])
            self.assertEqual(self.engine.humidity_levels[i], 50)
            self.assertFalse(self.engine.humidifier_on[i])

    def test_adjust_thermostat(self):
        self.engine.start_game()
        self.engine.adjust_thermostat(0, 2)
        self.assertEqual(self.engine.thermostats[0], 72)  # 70 + 2
        self.engine.adjust_thermostat(0, -25)
        self.assertEqual(self.engine.thermostats[0], 50)  # Clamped to min
        self.engine.adjust_thermostat(0, 50)
        self.assertEqual(self.engine.thermostats[0], 90)  # Clamped to max

    def test_toggle_humidifier(self):
        self.engine.start_game()
        self.assertFalse(self.engine.humidifier_on[1])
        self.engine.toggle_humidifier(1)
        self.assertTrue(self.engine.humidifier_on[1])
        self.engine.toggle_humidifier(1)
        self.assertFalse(self.engine.humidifier_on[1])

    def test_update_basic(self):
        self.engine.start_game()
        initial_comforts = self.engine.comfort_levels[:]
        self.engine.update()
        self.assertEqual(self.engine.time_left, 60)  # Update doesn't decrement time; UI does
        # Temps are ideal, but humidity affects comfort
        self.assertEqual(self.engine.comfort_levels, [100.0, 87.5, 75.0])
        # Energy: (75-70)*2.5=12.5, (75-72)*2.5=7.5, (75-74)*2.5=2.5 -> total 22.5
        self.assertEqual(self.engine.energy_use, 22.5)
        # Score/sec: (87.5*0.6) + ((100-22.5)*0.4) = 52.5 + 31 = 83.5
        self.assertAlmostEqual(self.engine.score_per_second, 83.5, delta=0.1)
        self.assertEqual(self.engine.total_score, 83)
        self.assertFalse(self.engine.game_over)

    def test_update_energy_over(self):
        self.engine.start_game()
        # Set low thermostats to spike energy
        for i in range(3):
            self.engine.thermostats[i] = 50
            self.engine.humidifier_on[i] = True  # +5 each
        self.engine.update()
        # Energy: (75-50)*2.5=62.5 per house +5=67.5 *3=202.5 >100 -> game over
        self.assertGreater(self.engine.energy_use, 100)
        self.assertTrue(self.engine.game_over)

    def test_update_bonus(self):
        self.engine.start_game()
        self.engine.humidity_levels = self.engine.ideal_humidity[:]
        self.engine.change_humidity = False
        for _ in range(5):
            self.engine.change_humidity = False
            self.engine.update()
            self.assertEqual(self.engine.high_comfort_seconds, _ + 1)
        self.assertTrue(self.engine.bonus_awarded)
        self.assertEqual(self.engine.total_score, int(91 * 5) + 100)

    def test_save_best_score(self):
        self.engine.start_game()
        self.engine.total_score = 1000
        self.engine.save_best_score()
        self.assertEqual(self.engine.best_score, 1000)
        with open("bestscore.txt", "r") as f:
            self.assertEqual(int(f.read().strip()), 1000)

    def test_get_temp_color(self):
        self.assertEqual(self.engine.get_temp_color(50), '#0000ff')  # Blue
        self.assertEqual(self.engine.get_temp_color(90), '#ff0000')  # Red
        # Midpoint ~70: around yellow-orange

if __name__ == '__main__':
    unittest.main()