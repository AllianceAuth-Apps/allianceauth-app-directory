from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse

# from django.utils.translation import gettext_lazy as _


class App(models.Model):
    """An app for Alliance Auth."""

    author = models.CharField(max_length=255)
    category = models.ForeignKey(
        "Category", on_delete=models.CASCADE, related_name="apps"
    )
    description = models.TextField(blank=True)
    homepage_url = models.URLField(default="", blank=True)
    icon_url = models.URLField(default="", blank=True)
    name = models.CharField(max_length=255)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        help_text="User who created this app entry",
    )
    pypi_name = models.CharField(max_length=255, default="", blank=True)
    summary = models.CharField(max_length=255, default="", blank=True)
    topics = models.ManyToManyField("Topics", blank=True)

    def __str__(self) -> str:
        return self.name

    def get_absolute_url(self):
        return reverse("app-detail", kwargs={"pk": self.pk})


class Category(models.Model):
    name = models.CharField(max_length=255)
    summary = models.CharField(max_length=255, blank=True, default="")

    def __str__(self) -> str:
        return self.name


class Review(models.Model):
    """Review for an app"""

    app = models.ForeignKey(App, on_delete=models.CASCADE, related_name="reviews")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    details = models.TextField(blank=True)
    rating = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )


class Topics(models.Model):
    name = models.CharField(max_length=255)

    def __str__(self) -> str:
        return self.name
