from django.shortcuts import render
from django.views.decorators.http import require_http_methods

from .forms import BreedForm
from .services import DogAPIError, get_breeds, get_image


@require_http_methods(["GET", "POST"])
def index(request):
    form = BreedForm(request.POST if request.method == "POST" else None)
    breeds = []
    images = []
    errors = []
    try:
        breeds = get_breeds()
    except DogAPIError as error:
        errors.append(f"Список пород недоступен. {error}")

    if form.is_bound and form.is_valid() and breeds:
        available = {name for _, name in breeds}
        for name in form.cleaned_data["breeds"]:
            if name not in available:
                errors.append(f"Порода «{name}» не найдена.")
                continue
            try:
                images.append({"name": name, "url": get_image(name)})
            except DogAPIError as error:
                errors.append(f"Не удалось получить фото породы «{name}». {error}")

    return render(request, "dogs/index.html", {
        "form": form, "breeds": breeds, "images": images, "errors": errors,
    })
