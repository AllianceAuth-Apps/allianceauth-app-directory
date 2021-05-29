from django import forms

from .models import App, Review


class AppForm(forms.ModelForm):
    class Meta:
        model = App
        fields = ("name", "pypi_name", "category")


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ("details", "rating", "app")
        widgets = {"app": forms.HiddenInput()}
