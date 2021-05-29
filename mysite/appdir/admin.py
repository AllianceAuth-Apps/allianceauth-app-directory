from django.contrib import admin

from .models import App, Category, Review
from .views import APP_UPDATE_FIELDS


@admin.register(App)
class AppAdmin(admin.ModelAdmin):
    fields = APP_UPDATE_FIELDS


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    pass


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    pass
