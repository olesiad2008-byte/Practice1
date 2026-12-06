from unittest.mock import patch

import requests
from django.test import Client, SimpleTestCase
from django.urls import reverse

from . import services


CATALOG = [(1, "african"), (2, "chow"), (3, "dingo"), (4, "hound/afghan")]


class GalleryTests(SimpleTestCase):
    @patch("dogs.views.get_breeds", return_value=CATALOG)
    def test_index_and_csrf(self, get_breeds):
        client = Client(enforce_csrf_checks=True)
        url = reverse("dogs:index")
        response = client.get(url)
        self.assertTemplateUsed(response, "dogs/index.html")
        self.assertContains(response, "<h1>Галерея пород собак</h1>")
        self.assertContains(response, '<li value="4">hound/afghan</li>')
        self.assertContains(response, "/static/css/style.css")
        self.assertEqual(client.post(url, {"breeds": "chow"}).status_code, 403)

    @patch("dogs.views.get_breeds", return_value=CATALOG)
    @patch("dogs.views.get_image", side_effect=lambda name: f"https://example.test/{name}.jpg")
    def test_multiple_images_and_duplicates(self, get_image, get_breeds):
        response = self.client.post("/", {"breeds": " African, chow, dingo, chow ,hound/afghan "})
        for _, name in CATALOG:
            self.assertContains(response, f'src="https://example.test/{name}.jpg"', count=1)
        self.assertEqual(get_image.call_count, 4)

    @patch("dogs.views.get_breeds", return_value=CATALOG)
    @patch("dogs.views.get_image")
    def test_empty_and_unknown_breed(self, get_image, get_breeds):
        for value in ("", " , , "):
            self.assertContains(self.client.post("/", {"breeds": value}), "Введите хотя бы одну породу.")
        self.assertContains(self.client.post("/", {"breeds": "unknown"}), "Порода «unknown» не найдена.")
        get_image.assert_not_called()

    @patch("dogs.views.get_breeds", side_effect=services.DogAPIError("Нет подключения."))
    def test_catalog_unavailable(self, get_breeds):
        self.assertContains(self.client.get("/"), "Список пород недоступен. Нет подключения.")

    @patch("dogs.views.get_breeds", return_value=CATALOG)
    @patch("dogs.views.get_image")
    def test_partial_image_failure(self, get_image, get_breeds):
        get_image.side_effect = [services.DogAPIError("Сбой."), "https://example.test/dingo.jpg"]
        response = self.client.post("/", {"breeds": "african,dingo"})
        self.assertContains(response, "Не удалось получить фото породы «african».")
        self.assertContains(response, 'src="https://example.test/dingo.jpg"')


class DogAPITests(SimpleTestCase):
    @patch.object(services.requests, "get")
    def test_catalog_and_subbreed_endpoint(self, get):
        get.return_value.json.return_value = {
            "status": "success", "message": {"hound": ["afghan"], "african": []},
        }
        self.assertEqual(services.get_breeds(), [(1, "african"), (2, "hound"), (3, "hound/afghan")])
        get.assert_called_once_with("https://dog.ceo/api/breeds/list/all", timeout=5)
        get.return_value.json.return_value["message"] = "https://example.test/afghan.jpg"
        self.assertEqual(services.get_image("hound/afghan"), "https://example.test/afghan.jpg")
        get.assert_called_with("https://dog.ceo/api/breed/hound/afghan/images/random", timeout=5)

    @patch.object(services.requests, "get")
    def test_network_errors(self, get):
        for error, message in ((requests.Timeout(), "вовремя"), (requests.ConnectionError(), "подключиться")):
            with self.subTest(error=type(error)):
                get.side_effect = error
                with self.assertRaisesRegex(services.DogAPIError, message):
                    services.get_breeds()
