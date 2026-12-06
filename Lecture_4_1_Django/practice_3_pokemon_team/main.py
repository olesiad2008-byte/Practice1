import json
from pathlib import Path
import tempfile

from practice_1_pokemon.main import PokemonAPIError, describe, get_pokemon

TEAM_FILE = Path(__file__).with_name("team.json")
STATS = {"hp": "HP", "attack": "Атака", "defense": "Защита", "speed": "Скорость"}


def stats(pokemon):
    return {entry["stat"]["name"]: entry["base_stat"] for entry in pokemon["stats"]}


def load_team(path=TEAM_FILE):
    try:
        entries = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(entries, list):
            raise ValueError
        team = {}
        for pokemon in entries:
            pokemon_id = pokemon["id"]
            if type(pokemon_id) is not int or pokemon_id <= 0 or pokemon_id in team:
                raise ValueError
            if not isinstance(pokemon["name"], str) or not pokemon["name"]:
                raise ValueError
            values = stats(pokemon)
            if any(type(values[key]) is not int or values[key] <= 0 for key in STATS):
                raise ValueError
            describe(pokemon)  # Проверяем поля, необходимые для вывода.
            team[pokemon_id] = pokemon
        return team
    except FileNotFoundError:
        return {}
    except (OSError, ValueError, TypeError, KeyError) as error:
        print(f"Не удалось прочитать {path.name}. Начинаем с пустой команды.")
        return {}


def save_team(team, path=TEAM_FILE):
    # Заменяем файл только после успешной записи всей команды.
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent, delete=False
        ) as stream:
            temporary = Path(stream.name)
            json.dump(list(team.values()), stream, ensure_ascii=False, indent=2)
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def add_pokemon(team, pokemon):
    pokemon_id = pokemon["id"]
    if pokemon_id in team:
        return False
    team[pokemon_id] = pokemon
    return True


def find_member(team, name):
    name = name.strip().lower()
    return next((pokemon for pokemon in team.values() if pokemon["name"] == name), None)


def remove_pokemon(team, name):
    pokemon = find_member(team, name)
    if pokemon is None:
        return False
    del team[pokemon["id"]]
    return True


def print_pokemon(pokemon):
    print(f"ID: {pokemon['id']}")
    print(describe(pokemon))
    values = stats(pokemon)
    for key, label in STATS.items():
        print(f"{label}: {values[key]}")


def battle(first, second, show=None):
    if show is None:
        show = print
    if first["id"] == second["id"]:
        raise ValueError("Для боя выберите двух разных покемонов.")
    fighters = sorted(
        (first, second), key=lambda pokemon: (-stats(pokemon)["speed"], pokemon["id"])
    )
    left, right = (pokemon["id"] for pokemon in fighters)
    values = {pokemon["id"]: stats(pokemon) for pokemon in fighters}
    names = {pokemon["id"]: pokemon["name"] for pokemon in fighters}
    # Храним текущее здоровье отдельно от данных команды.
    hp = {key: values[key]["hp"] for key in values}
    round_number = 0
    while True:
        round_number += 1
        show(f"Раунд {round_number}")
        for attacker, defender in ((left, right), (right, left)):
            damage = max(1, values[attacker]["attack"] - values[defender]["defense"] // 2)
            hp[defender] = max(0, hp[defender] - damage)
            show(f"{names[attacker]} наносит {damage} урона. "
                 f"HP: {names[left]} — {hp[left]}, {names[right]} — {hp[right]}.")
            if hp[defender] == 0:
                show(f"Победитель: {names[attacker]}")
                return attacker


def choose_battle(team):
    if len(team) < 2:
        print("Для боя нужно минимум два покемона в команде.")
        return
    print("Участники команды:", ", ".join(p["name"] for p in team.values()))
    first = find_member(team, input("Первый покемон: "))
    second = find_member(team, input("Второй покемон: "))
    if first is None or second is None:
        print("Оба покемона должны быть в команде.")
    else:
        battle(first, second)


def main():
    team = load_team()
    while True:
        print("\n1 — Добавить покемона\n2 — Удалить покемона\n3 — Показать команду"
              "\n4 — Найти покемона по имени\n5 — Провести тренировочный бой\n0 — Выйти")
        try:
            choice = input("Действие: ").strip()
            if choice == "0":
                return
            if choice == "1":
                pokemon = get_pokemon(input("Имя покемона: "))
                updated = team.copy()
                if add_pokemon(updated, pokemon):
                    save_team(updated)
                    team = updated
                    print(f"{pokemon['name']} добавлен в команду.")
                else:
                    print("Этот покемон уже есть в команде.")
            elif choice == "2":
                updated = team.copy()
                if remove_pokemon(updated, input("Имя покемона: ")):
                    save_team(updated)
                    team = updated
                    print("Покемон удалён из команды.")
                else:
                    print("Такого покемона в команде нет.")
            elif choice == "3":
                if not team:
                    print("Команда пуста.")
                for pokemon in team.values():
                    print()
                    print_pokemon(pokemon)
            elif choice == "4":
                print_pokemon(get_pokemon(input("Имя покемона: ")))
            elif choice == "5":
                choose_battle(team)
            else:
                print("Введите число от 0 до 5.")
        except (PokemonAPIError, ValueError) as error:
            print(str(error))
        except OSError as error:
            print(f"Не удалось сохранить команду: {error}")
        except (EOFError, KeyboardInterrupt):
            print("\nВвод завершён.")
            return


if __name__ == "__main__":
    main()
