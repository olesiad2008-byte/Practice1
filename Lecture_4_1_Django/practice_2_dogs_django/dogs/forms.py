from django import forms


class BreedForm(forms.Form):
    breeds = forms.CharField(
        label="Породы через запятую",
        max_length=1000,
        widget=forms.TextInput(attrs={"placeholder": "african, chow, dingo"}),
        error_messages={"required": "Введите хотя бы одну породу."},
    )

    def clean_breeds(self):
        names = ["/".join(part.strip() for part in name.lower().split("/")) for name in self.cleaned_data["breeds"].split(",")]
        names = list(dict.fromkeys(name for name in names if name))
        if not names:
            raise forms.ValidationError("Введите хотя бы одну породу.")
        return names
