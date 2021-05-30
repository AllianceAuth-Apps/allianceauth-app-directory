from django.contrib import admin

from .models import UserEveProfile


@admin.register(UserEveProfile)
class UserEveProfileAdmin(admin.ModelAdmin):
    pass
