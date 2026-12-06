import unittest
from unittest.mock import Mock, patch

import requests

from practice_1_pokemon import main


class PokemonTests(unittest.TestCase):
    @patch.object(main.requests, "get")
    def test_first_twenty(self, get):
        names = [f"pokemon-{number}" for number in range(20)]
        get.return_value.json.return_value = {"results": [{"name": name} for name in names]}
        self.assertEqual(main.first_pokemon(), names)
        get.assert_called_once_with(main.API, params={"limit": 20, "offset": 0}, timeout=10)

    @patch.object(main.requests, "get")
    def test_lookup_normalizes_name(self, get):
        get.return_value.json.return_value = {"name": "clefairy"}
        self.assertEqual(main.get_pokemon(" Clefairy "), {"name": "clefairy"})
        get.assert_called_once_with(f"{main.API}clefairy/", params=None, timeout=10)

    @patch.object(main.requests, "get")
    def test_invalid_name_and_not_found(self, get):
        with self.assertRaisesRegex(main.PokemonAPIError, "латиницей"):
            main.get_pokemon("../abc")
        get.assert_not_called()
        get.return_value.status_code = 404
        with self.assertRaisesRegex(main.PokemonAPIError, "не найден"):
            main.get_pokemon("unknown")

    @patch.object(main.requests, "get")
    def test_network_errors(self, get):
        for error, message in (
            (requests.Timeout(), "вовремя"),
            (requests.ConnectionError(), "подключиться"),
            (requests.HTTPError(response=Mock(status_code=503)), "503"),
        ):
            with self.subTest(error=type(error)):
                get.side_effect = error
                with self.assertRaisesRegex(main.PokemonAPIError, message):
                    main.first_pokemon()

    def test_description_converts_units_and_lists_all_entries(self):
        description = main.describe({
            "name": "example", "weight": 75, "height": 6,
            "types": [{"type": {"name": name}} for name in ("fairy", "flying")],
            "abilities": [{"ability": {"name": name}} for name in ("first", "second")],
        })
        for value in ("example", "7.5 кг", "0.6 м", "fairy, flying", "first, second"):
            self.assertIn(value, description)
