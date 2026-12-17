"""Management command to run batch for catalog."""

import logging

from packaging.utils import canonicalize_name

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from catalog.app_settings import blacklist
from catalog.core import community_creations, pypi
from catalog.models import App, Category, DeletedApp

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    """A Django management command to run the batch."""

    help = "Run appdir batch."

    def add_arguments(self, parser):
        """Define the command line arguments."""
        parser.add_argument(
            "--silent", action="store_true", help="Disable console output"
        )

        parser.add_argument(
            "--pypi-only", action="store_true", help="Only import from PyPI"
        )

    def create_apps_from_community_list(self, **options):
        """Create new apps from the official community creations list."""
        if not options["silent"]:
            self.stdout.write("Checking community creations list for new apps...")

        # Names are compared in normalized form, as PyPI does, e.g. aa_bb = aa-bb
        pypi_names = {canonicalize_name(name) for name in pypi.projects()}
        known_names: set[str] = App.objects.normalized_pypi_names()
        blacklisted_names = {canonicalize_name(name) for name in blacklist()}
        deleted_names = set(DeletedApp.objects.values_list("pypi_name", flat=True))
        skipped_names = blacklisted_names | deleted_names
        default_category = Category.objects.get_default()
        created_count = 0
        unmatched_urls = []
        unchecked_urls = []
        limited_hosts = set()
        for repo in community_creations.repositories():
            name = canonicalize_name(repo.name)
            if name in known_names or name in skipped_names:
                continue

            if repo.hostname in limited_hosts:
                unchecked_urls.append(repo.url)
                continue

            try:
                declared_name = repo.declared_name()
            except community_creations.RateLimitError as ex:
                logger.warning(
                    "Rate limit reached for %s. Skipping its other repositories: %s",
                    repo.hostname,
                    ex,
                )
                limited_hosts.add(repo.hostname)
                unchecked_urls.append(repo.url)
                continue
            except community_creations.DownloadError as ex:
                logger.warning("Could not check %s: %s", repo.url, ex)
                unchecked_urls.append(repo.url)
                continue

            name = canonicalize_name(declared_name or repo.name)
            if name in known_names or name in skipped_names:
                continue

            if name not in pypi_names:
                logger.info("No PyPI project found for %s", repo.url)
                unmatched_urls.append(repo.url)
                continue

            known_names.add(name)
            # A guessed name might belong to an unrelated project
            is_verified = bool(declared_name)
            if self._create_app(name, default_category, is_verified=is_verified):
                created_count += 1

        if not options["silent"]:
            if created_count:
                self.stdout.write(
                    f"Created {created_count} new apps from the community list."
                )
            else:
                self.stdout.write("No new apps found.")

            self._write_urls("No PyPI project found for", unmatched_urls)
            self._write_urls("Could not check", unchecked_urls)

    def _create_app(self, name: str, category: Category, *, is_verified: bool) -> bool:
        """Create a new app and return True, or return False if not possible."""
        if App.objects.filter(name=name).exclude(pypi_name=name).exists():
            logger.warning(
                "Can not add %s: Another app already uses this display name", name
            )
            return False

        if App.objects.filter(pypi_name=name).exists():  # added since the batch started
            return False

        app = App(name=name, pypi_name=name, category=category, is_verified=is_verified)
        try:
            with transaction.atomic():
                is_created = app.update_from_pypi()
        except Exception:  # one bad app must not stop the batch
            logger.exception("Can not add %s", name)
            return False

        if not is_created:
            logger.warning("Can not add %s: Failed to fetch its data from PyPI", name)
            return False

        return True

    def _write_urls(self, message: str, urls: list[str]):
        if urls:
            self.stdout.write(f"{message} {len(urls)} repositories:")
            for url in urls:
                self.stdout.write(f"- {url}")

    def update_apps_from_pypi(self, **options):
        """Update existing apps with new infos from PyPI."""
        apps_qs = App.objects.exclude(pypi_name="").exclude(category__name="demo-apps")

        if not options["silent"]:
            self.stdout.write(f"Updating {apps_qs.count()} apps from PyPI...")

        apps_qs.bulk_update_from_pypi()

        if not options["silent"]:
            self.stdout.write(self.style.SUCCESS("App update completed."))

    def handle(self, *args, **options):
        """Run all update steps, or only the PyPI update when requested."""
        if not Category.objects.exists():
            raise CommandError("You need to create at least one category.")

        if not options["pypi_only"]:
            self.create_apps_from_community_list(**options)

        self.update_apps_from_pypi(**options)
