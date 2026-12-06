import requests

API = "https://dog.ceo/api"


class DogAPIError(Exception):
    pass


def get_message(endpoint):
    try:
        response = requests.get(f"{API}/{endpoint}", timeout=5)
        response.raise_for_status()
        data = response.json()
        if data.get("status") != "success":
            raise ValueError
        return data["message"]
    except requests.Timeout as error:
        raise DogAPIError("Dog API не ответил вовремя.") from error
    except requests.ConnectionError as error:
        raise DogAPIError("Не удалось подключиться к Dog API.") from error
    except requests.HTTPError as error:
        raise DogAPIError(f"Dog API вернул HTTP {error.response.status_code}.") from error
    except (requests.RequestException, ValueError, KeyError, AttributeError) as error:
        raise DogAPIError("Не удалось прочитать ответ Dog API.") from error


def get_breeds():
    """Возвращает нумерованный список пород и разновидностей."""
    catalog = get_message("breeds/list/all")
    names = []
    for breed, subbreeds in sorted(catalog.items()):
        names.append(breed)
        names.extend(f"{breed}/{subbreed}" for subbreed in sorted(subbreeds))
    return list(enumerate(names, start=1))


def get_image(breed):
    # Для разновидности API ожидает путь порода/разновидность.
    return get_message(f"breed/{breed}/images/random")
