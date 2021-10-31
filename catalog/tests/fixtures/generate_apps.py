# flake8: noqa

import os
import sys
from pathlib import Path

myauth_dir = Path(__file__).parent.parent.parent.parent.parent / "appdir"
sys.path.insert(0, str(myauth_dir))

import django
from django.apps import apps

# init and setup django project
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "appdir.settings.local")
django.setup()

# Main script
from random import randint, shuffle

from django.contrib.auth.models import User
from django.utils.text import slugify
from eve_auth.tools.test_tools import create_fake_user

from catalog.models import App, Category, Review

user_1 = User.objects.filter(eve_character__character_id=93135668).first()
if not user_1:
    user_1 = create_fake_user(93135668, "CCP Rise")
user_2 = User.objects.filter(eve_character__character_id=91224790).first()
if not user_2:
    user_2 = create_fake_user(91224790, "CCP Seagull")
user_3 = User.objects.filter(eve_character__character_id=92532650).first()
if not user_3:
    user_3 = create_fake_user(92532650, "CCP Falcon")

verbose_name = "Demo Apps"
category, _ = Category.objects.get_or_create(
    verbose_name=verbose_name, name=slugify(verbose_name)
)

for _ in range(1, 100):
    users = list(User.objects.all())
    shuffle(users)
    id = randint(1000000000, 2000000000)
    name = f"Demo App #{id}"
    pypi_name = slugify(name)
    app, _ = App.objects.get_or_create(
        pypi_name=pypi_name,
        defaults={
            "name": name,
            "category": category,
            "summary": "Generated app entry",
            "is_verified": True,
        },
    )
    user = users.pop()
    app.maintainers.add(user)
    for user in users:
        Review.objects.create(
            app=app, summary="Generated review", author=user, rating=randint(1, 5)
        )
