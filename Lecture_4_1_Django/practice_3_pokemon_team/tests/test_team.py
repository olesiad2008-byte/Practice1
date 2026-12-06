from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import call, patch

from practice_3_pokemon_team import main


def pokemon(number, name, speed):
    return {
        "id": number, "name": name, "types": [], "abilities": [], "height": 5, "weight": 50,
        "stats": [
            {"stat": {"name": key}, "base_stat": value}
            for key, value in zip(main.STATS, (4, 1, 200, speed))
        ],
    }


class TeamTests(unittest.TestCase):
    def setUp(self):
        self.pikachu = pokemon(25, "pikachu", 90)
        self.charmander = pokemon(4, "charmander", 65)

    def test_unique_id_and_removal(self):
        team = {}
        self.assertTrue(main.add_pokemon(team, self.pikachu))
        self.assertFalse(main.add_pokemon(team, {**self.pikachu, "name": "alias"}))
        self.assertIs(main.find_member(team, " PIKACHU "), self.pikachu)
        self.assertTrue(main.remove_pokemon(team, "pikachu"))
        self.assertFalse(main.remove_pokemon(team, "pikachu"))

    def test_save_reload_and_bad_json(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "team.json"
            self.assertEqual(main.load_team(path), {})
            team = {25: self.pikachu, 4: self.charmander}
            main.save_team(team, path)
            self.assertEqual(main.load_team(path), team)
            for content in ("{", "{}", '[{"id": 25}]'):
                with self.subTest(content=content), patch("builtins.print") as output:
                    path.write_text(content, encoding="utf-8")
                    self.assertEqual(main.load_team(path), {})
                    output.assert_called_once()

    def test_battle_speed_minimum_damage_and_immutable_stats(self):
        before = deepcopy((self.pikachu, self.charmander))
        lines = []
        self.assertEqual(main.battle(self.charmander, self.pikachu, lines.append), 25)
        self.assertIn("pikachu наносит 1", lines[1])
        self.assertIn("charmander — 0", lines[-2])
        self.assertEqual(lines[-1], "Победитель: pikachu")
        self.assertEqual((self.pikachu, self.charmander), before)

    def test_battle_rejects_same_id(self):
        with self.assertRaisesRegex(ValueError, "двух разных"):
            main.battle(self.pikachu, self.pikachu)

    @patch("builtins.print")
    def test_menu_workflow(self, output):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "team.json"
            save = main.save_team
            load = main.load_team
            with (
                patch.object(main, "get_pokemon", side_effect=[
                    self.pikachu, self.charmander, self.pikachu, self.charmander,
                    main.PokemonAPIError("Покемон не найден."),
                ]) as get,
                patch.object(main, "save_team", side_effect=lambda team: save(team, path)),
                patch.object(main, "load_team", side_effect=lambda: load(path)),
                patch("builtins.input", side_effect=[
                    "3", "5", "9", "1", "pikachu", "1", "charmander", "1", "pikachu",
                    "3", "4", "charmander", "4", "unknown", "5", "pikachu", "pikachu",
                    "5", "pikachu", "charmander", "2", "charmander", "2", "charmander", "0",
                    "3", "0",
                ]),
            ):
                main.main()
                main.main()
            self.assertIn(call("charmander"), get.call_args_list)
            self.assertEqual(load(path), {25: self.pikachu})
            for message in (
                "Команда пуста.", "Для боя нужно минимум два покемона в команде.",
                "Введите число от 0 до 5.", "Этот покемон уже есть в команде.",
                "Покемон не найден.", "Для боя выберите двух разных покемонов.",
                "Победитель: pikachu", "Покемон удалён из команды.",
                "Такого покемона в команде нет.", "ID: 25", "ID: 4",
            ):
                self.assertIn(call(message), output.call_args_list)
