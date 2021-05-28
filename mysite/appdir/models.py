from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse

# from django.utils.translation import gettext_lazy as _


class App(models.Model):
    """An app for Alliance Auth."""

    category = models.ForeignKey(
        "Category", on_delete=models.CASCADE, related_name="apps"
    )
    name = models.CharField(max_length=255, help_text="Verbose name of this app")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        help_text="User who created this app entry",
    )
    pypi_name = models.CharField(
        max_length=255, help_text="Name of the related distribution package on PyPI"
    )
    created_on = models.DateTimeField(auto_now_add=True, blank=True)
    updated_on = models.DateTimeField(auto_now=True, blank=True)

    def __str__(self) -> str:
        return self.name

    def get_absolute_url(self):
        return reverse("app-detail", kwargs={"pk": self.pk})


class Category(models.Model):
    name = models.CharField(max_length=255)
    created_on = models.DateTimeField(auto_now_add=True, blank=True)
    summary = models.CharField(max_length=255, blank=True, default="")
    updated_on = models.DateTimeField(auto_now_add=True, blank=True)

    def __str__(self) -> str:
        return self.name


class Review(models.Model):
    """Review for an app"""

    app = models.ForeignKey(App, on_delete=models.CASCADE, related_name="reviews")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    created_on = models.DateTimeField(auto_now_add=True, blank=True)
    details = models.TextField(blank=True)
    rating = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
