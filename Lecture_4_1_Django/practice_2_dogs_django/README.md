# Практика 2. Галерея пород собак

Из общей папки выполните команды после установки зависимостей.

```powershell
.\.venv\Scripts\python.exe practice_2_dogs_django/manage.py check
.\.venv\Scripts\python.exe practice_2_dogs_django/manage.py migrate
.\.venv\Scripts\python.exe practice_2_dogs_django/manage.py runserver 127.0.0.1:8000
```

Откройте [галерею](http://127.0.0.1:8000/). Введите `african, chow, dingo`. Разновидности можно указать как `hound/afghan` по записи в каталоге.

Слой данных получает каталог и URL фотографий в `dogs/services.py`. Представление проверяет форму и передаёт контекст через `render()`. Шаблон наследует общую страницу, показывает каталог и карточки и добавляет CSRF-токен к форме. SQLite используется для стандартной миграции Django.

Тесты запускаются командой `.\.venv\Scripts\python.exe practice_2_dogs_django/manage.py test dogs`.
