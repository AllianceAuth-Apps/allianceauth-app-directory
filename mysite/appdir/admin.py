from django.contrib import admin

from .models import App, Category, Review


@admin.register(App)
class AppAdmin(admin.ModelAdmin):
    fields = ("name", "pypi_name", "category")


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    pass


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    pass
