from django_starfield import Stars

from django import forms

from .models import App, Review


class AppForm(forms.ModelForm):
    class Meta:
        model = App
        fields = ("name", "pypi_name", "category")


class ReviewForm(forms.ModelForm):
    rating = forms.IntegerField(widget=Stars)

    class Meta:
        model = Review
        fields = ("summary", "details", "rating", "app")
        widgets = {"app": forms.HiddenInput()}
