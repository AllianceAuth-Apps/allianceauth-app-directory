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
        names_to_skip: dict[str, set[str]] = {
            "already in the directory": App.objects.normalized_pypi_names(),
            "deleted": set(DeletedApp.objects.values_list("pypi_name", flat=True)),
            "blacklisted": {canonicalize_name(name) for name in blacklist()},
        }
        known_names = (
            names_to_skip["already in the directory"] | names_to_skip["blacklisted"]
        )
        deleted_names = names_to_skip["deleted"]
        found_names = set()
        default_category = Category.objects.get_default()
        created_count = 0
        unmatched_urls = []
        unchecked_urls = []
        limited_hosts = set()
        for repo in community_creations.repositories():
            # Deleted names are not checked yet, because the repo of a deleted app
            # might declare a different name
            name = canonicalize_name(repo.name)
            if name in known_names:
                found_names.add(name)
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
            found_names.add(name)
            if name in known_names or name in deleted_names:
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
            self.stdout.write(
                f"Created {created_count} new apps from the community list."
                if created_count
                else "No new apps found."
            )
            self._write_skipped(found_names, names_to_skip)
            self._write_urls("No PyPI project found for", unmatched_urls)
            self._write_urls("Could not check", unchecked_urls)

    def _create_app(self, name: str, category: Category, *, is_verified: bool) -> bool:
        """Create a new app and return True, or return False if not possible."""
        if App.objects.filter(name=name).exclude(pypi_name=name).exists():
            logger.warning(
                "Can not add %s: Another app already uses this display name", name
            )
            return False

        # The app might have been added or deleted since the batch started
        if (
            App.objects.filter(pypi_name=name).exists()
            or DeletedApp.objects.filter(pypi_name=name).exists()
        ):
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

    def _write_skipped(self, found_names: set[str], names_to_skip: dict[str, set[str]]):
        """Write how many apps were skipped, counting each app only once."""
        counts = []
        for reason, names in names_to_skip.items():
            counts.append(f"{len(found_names & names)} {reason}")
            found_names = found_names - names
        self.stdout.write(f"Skipped apps: {', '.join(counts)}")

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
