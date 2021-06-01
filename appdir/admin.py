from django.contrib import admin

from .models import App, Category, Review


class ReviewInline(admin.TabularInline):
    model = Review


@admin.register(App)
class AppAdmin(admin.ModelAdmin):
    fields = ("name", "pypi_name", "category", "created_by")
    inlines = [ReviewInline]
    ordering = ("name",)
    list_display = ("name", "category")
    list_filter = ("category",)
    list_select_related = True
    search_fields = ("name",)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    readonly_fields = ("name",)
