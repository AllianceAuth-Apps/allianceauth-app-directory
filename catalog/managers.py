import logging
from concurrent import futures

from django.db import models
from django.db.models import Avg

logger = logging.getLogger(__name__)

MAX_THREAD_WORKERS = 20


class AppQuerySet(models.QuerySet):
    def annotate_rating_avg(self):
        return self.annotate(rating_avg=Avg("reviews__rating"))

    def bulk_update_from_pypi(self):
        """Update all apps in bulk from PyPI."""
        logger.info("Started bulk updating %d apps from PyPI...", self.count())
        with futures.ThreadPoolExecutor(max_workers=MAX_THREAD_WORKERS) as executor:
            executor.map(self._thread_update_obj, list(self))
        logger.info("Completed bulk updating %d apps from PyPI.", self.count())

    def _thread_update_obj(self, obj):
        logger.info("Updating app %s from PyPI...", obj.pypi_name)
        obj.update_from_pypi()


class AppManagerBase(models.Manager):
    pass


AppManager = AppManagerBase.from_queryset(AppQuerySet)
