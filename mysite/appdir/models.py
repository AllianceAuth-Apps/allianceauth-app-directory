import re

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Avg
from django.urls import reverse
from django.utils.functional import cached_property
from django.utils.translation import gettext_lazy as _

from .helpers import pypi


class App(models.Model):
    """An app for Alliance Auth."""

    class ContentType(models.TextChoices):
        UNKNOWN = "UN", "unknown"
        MARKDOWN = "MD", "text/markdown"
        PLAIN = "PL", "text/plain"

        @classmethod
        def from_pypi_type(cls, name):
            try:
                idx = cls.labels.index(name)
            except ValueError:
                return cls.UNKNOWN
            return cls(cls.values[idx])

    category = models.ForeignKey(
        "Category", on_delete=models.CASCADE, related_name="apps"
    )
    created_on = models.DateTimeField(auto_now_add=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        help_text="User who created this app entry",
    )
    name = models.CharField(
        max_length=255, unique=True, help_text="Verbose name of this app"
    )
    pypi_name = models.CharField(
        max_length=255,
        unique=True,
        help_text="Name of the related distribution package on PyPI",
    )
    updated_on = models.DateTimeField(auto_now=True, blank=True)

    # fields updated from PyPI
    author = models.CharField(max_length=255, default="")
    description = models.TextField()
    description_content_type = models.CharField(
        max_length=2, choices=ContentType.choices, default=ContentType.UNKNOWN
    )
    homepage_url = models.URLField(max_length=1024, default="")
    last_published = models.DateTimeField(default=None, null=True)
    license = models.CharField(max_length=255, default="")
    summary = models.TextField()
    version = models.CharField(max_length=255, default=None, null=True)

    def __str__(self) -> str:
        return self.name

    def get_absolute_url(self):
        return reverse("app-detail", kwargs={"pk": self.pk})

    def clean(self):
        if self.pypi_name:
            if not self.update_from_pypi(save_model=False):
                raise ValidationError(
                    {
                        "pypi_name": [
                            _(
                                "Failed to fetch data from PyPI. "
                                "Are you sure the name is correct?"
                            ),
                        ]
                    }
                )

    @property
    def description_html(self):
        if self.description_content_type == self.ContentType.MARKDOWN:
            return pypi.markdown_to_html(self.description)
        return pypi.unknown_to_html(self.description)

    @property
    def pypi_url(self):
        if self.pypi_name:
            return f"https://pypi.org/project/{self.pypi_name}/"
        else:
            return "https://pypi.org/"

    @cached_property
    def rating_score(self):
        result = self.reviews.aggregate(score=Avg("rating"))
        return result["score"]

    def update_from_pypi(self, save_model=True) -> bool:
        info = pypi.project_info(self.pypi_name)
        if info:
            self.author = info["author"]
            self.description = info["description"]
            self.description_content_type = self.ContentType.from_pypi_type(
                info["description_content_type"]
            )
            self.homepage_url = info["home_page"]
            self.last_published = info["last_published"]
            self.license = info["license"]
            self.summary = info["summary"]
            self.version = info["version"]
            if save_model:
                self.save()
        return True if info else False


class Category(models.Model):
    name = models.CharField(max_length=255, unique=True)
    verbose_name = models.CharField(max_length=255)
    created_on = models.DateTimeField(auto_now_add=True, blank=True)
    is_default = models.BooleanField(
        default=False,
        help_text="The default category will be preselected when adding apps",
    )
    summary = models.CharField(max_length=255, blank=True, default="")
    updated_on = models.DateTimeField(auto_now_add=True, blank=True)

    def __str__(self) -> str:
        return self.verbose_name

    def save(self, *args, **kwargs) -> None:
        self.name = self.sanitize_name(self.verbose_name)
        return super().save(*args, **kwargs)

    def sanitize_name(name: str) -> str:
        return re.sub(r"[^\w\d@\.\+-]", "_", name.lower())


class Review(models.Model):
    """Review for an app"""

    app = models.ForeignKey(App, on_delete=models.CASCADE, related_name="reviews")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    created_on = models.DateTimeField(auto_now_add=True, blank=True)
    details = models.TextField(blank=True)
    rating = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    summary = models.CharField(max_length=255)

    def __str__(self) -> str:
        return f"{self.app}-{self.pk}"

    def get_absolute_url(self):
        return reverse("app-detail", kwargs={"pk": self.app.pk})
