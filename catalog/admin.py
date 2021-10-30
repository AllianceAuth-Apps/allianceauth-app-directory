from django.contrib import admin
from django.db.models import Count

from .models import App, Category, Review


class ReviewInline(admin.TabularInline):
    model = Review


@admin.register(App)
class AppAdmin(admin.ModelAdmin):
    fields = ("name", "pypi_name", "category", "maintainers")
    inlines = [ReviewInline]
    ordering = ("name",)
    list_display = ("name", "category", "_maintainers")
    list_filter = (
        ("category", admin.RelatedOnlyFieldListFilter),
        ("maintainers", admin.RelatedOnlyFieldListFilter),
    )
    list_select_related = True
    search_fields = ("name",)
    filter_horizontal = ("maintainers",)

    def _maintainers(self, obj):
        return sorted(list(obj.maintainers.values_list("username", flat=True)))


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("verbose_name", "_app_count", "is_default")
    readonly_fields = ("name",)
    ordering = ("verbose_name",)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.annotate(app_count=Count("apps__id"))

    @admin.display(ordering="app_count")
    def _app_count(self, obj):
        return obj.app_count
