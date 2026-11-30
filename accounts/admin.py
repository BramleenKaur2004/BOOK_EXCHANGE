from django.contrib import admin
from .models import Profile


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'room_number', 'has_avatar', 'created_at')
    search_fields = ('user__username', 'user__email', 'room_number', 'bio')
    list_filter = ('created_at',)

    @admin.display(boolean=True, description='Has Avatar')
    def has_avatar(self, obj):
        return bool(obj.avatar)
