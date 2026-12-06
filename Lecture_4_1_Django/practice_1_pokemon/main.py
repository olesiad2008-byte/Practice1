import re

import requests

API = "https://pokeapi.co/api/v2/pokemon/"


class PokemonAPIError(Exception):
    pass


def get_json(url, *, params=None, pokemon=None):
    try:
        response = requests.get(url, params=params, timeout=10)
        if response.status_code == 404 and pokemon:
            raise PokemonAPIError(f"Покемон «{pokemon}» не найден.")
        response.raise_for_status()
        return response.json()
    except requests.Timeout as error:
        raise PokemonAPIError("PokéAPI не ответил вовремя.") from error
    except requests.ConnectionError as error:
        raise PokemonAPIError("Не удалось подключиться к PokéAPI.") from error
    except requests.HTTPError as error:
        raise PokemonAPIError(f"Ошибка HTTP {error.response.status_code} от PokéAPI.") from error
    except (requests.RequestException, ValueError) as error:
        raise PokemonAPIError("Не удалось прочитать ответ PokéAPI.") from error


def first_pokemon():
    data = get_json(API, params={"limit": 20, "offset": 0})
    return [entry["name"] for entry in data["results"]]


def get_pokemon(name):
    name = name.strip().lower()
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
        raise PokemonAPIError("Введите имя покемона латиницей, например clefairy.")
    return get_json(f"{API}{name}/", pokemon=name)


def describe(pokemon):
    types = ", ".join(item["type"]["name"] for item in pokemon["types"])
    abilities = ", ".join(item["ability"]["name"] for item in pokemon["abilities"])
    # API возвращает вес в гектограммах, а рост в дециметрах.
    return "\n".join((
        f"Имя: {pokemon['name']}",
        f"Типы: {types}",
        f"Вес: {pokemon['weight'] / 10:g} кг",
        f"Рост: {pokemon['height'] / 10:g} м",
        f"Способности: {abilities}",
    ))


def main():
    try:
        print("Первые 20 покемонов:")
        for number, name in enumerate(first_pokemon(), start=1):
            print(f"{number}. {name}")
        print(describe(get_pokemon(input("Введите имя покемона: "))))
    except PokemonAPIError as error:
        print(error)
    except (EOFError, KeyboardInterrupt):
        print("\nВвод завершён.")


if __name__ == "__main__":
    main()
