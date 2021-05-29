from django.core.management.base import BaseCommand

from ...models import App


class Command(BaseCommand):
    help = "Updates all apps with data from PyPI"

    def handle(self, *args, **options):
        apps_qs = App.objects.exclude(pypi_name="")
        self.stdout.write(f"Updating {apps_qs.count()} apps from PyPI...")
        for app in apps_qs:
            app.update_from_pypi()
        self.stdout.write(self.style.SUCCESS("Update completed."))
