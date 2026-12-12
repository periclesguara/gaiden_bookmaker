from django import forms

from editorial.models import Edition


class EditionForm(forms.ModelForm):
    class Meta:
        model = Edition
        fields = [
            "title",
            "subtitle",
            "author",
            "adapter",
            "editor",
            "about_edition_text",
            "publication_year",
            "city",
            "country",
            "imprint_name",
            "seal_name",
        ]
