from django.db import models
from django.db.models import Avg


class AppQuerySet(models.QuerySet):
    def annotate_rating_avg(self):
        return self.annotate(rating_avg=Avg("reviews__rating"))


class AppManagerBase(models.Manager):
    ...


AppManager = AppManagerBase.from_queryset(AppQuerySet)
