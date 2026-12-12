from django import forms

from gaiden.frontmatter_templates import COUNTRIES
from pipeline.models import BookEditionTemplate


class FrontmatterTemplateForm(forms.ModelForm):
    public_domain_country = forms.ChoiceField(
        required=False,
        choices=[("", "Sem confirmação")] + [(code, names[0][3:]) for code, names in COUNTRIES.items()],
    )

    class Meta:
        model = BookEditionTemplate
        fields = [
            "book_code",
            "language",
            "seal_name",
            "title",
            "subtitle",
            "author_name",
            "publication_year",
            "imprint_name",
            "city_name",
            "country_name",
            "editor_name",
            "translator_name",
            "adapter_name",
            "original_title",
            "original_year",
            "source_name",
            "source_url",
            "public_domain_country",
            "edition_copyright_holder",
            "frontispiece_text",
            "copyright_text",
            "about_edition_text",
            "about_contributor_text",
        ]
        widgets = {
            "frontispiece_text": forms.Textarea(attrs={"rows": 8}),
            "copyright_text": forms.Textarea(attrs={"rows": 14}),
            "about_edition_text": forms.Textarea(attrs={"rows": 8}),
            "about_contributor_text": forms.Textarea(attrs={"rows": 8}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["book_code"].disabled = True
        self.fields["language"].disabled = True
        self.fields["language"].choices = [(self.instance.language, self.instance.language)]
        for name in ("city_name", "country_name", "seal_name", "imprint_name"):
            self.fields[name].max_length = 100

    def clean(self):
        data = super().clean()
        for name in ("city_name", "country_name", "seal_name", "imprint_name"):
            if len(data.get(name, "")) > 100:
                self.add_error(name, "Use no máximo 100 caracteres.")
        return data
