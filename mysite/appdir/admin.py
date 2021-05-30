from django.contrib import admin

from .models import App, Category, Review


class ReviewInline(admin.TabularInline):
    model = Review


@admin.register(App)
class AppAdmin(admin.ModelAdmin):
    fields = ("name", "pypi_name", "category", "created_by")
    inlines = [ReviewInline]


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    readonly_fields = ("name",)
