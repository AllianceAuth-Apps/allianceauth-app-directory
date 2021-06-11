import logging

from django.core.management.base import BaseCommand

from ...models import App

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Run appdir batch."

    def add_arguments(self, parser):
        parser.add_argument(
            "--silent",
            action="store_true",
            help="Disable console output",
        )

    def handle(self, *args, **options):
        apps_qs = App.objects.exclude(pypi_name="").exclude(category__name="demo-apps")
        if not options["silent"]:
            self.stdout.write(f"Updating {apps_qs.count()} apps from PyPI...")
        apps_qs.bulk_update_from_pypi()
        if not options["silent"]:
            self.stdout.write(self.style.SUCCESS("App update completed."))
