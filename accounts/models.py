from django.db import models
from django.contrib.auth.models import User
from django.templatetags.static import static
from .validators import validate_avatar


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    avatar = models.ImageField(
        upload_to='avatars/',
        blank=True,
        null=True,
        validators=[validate_avatar],
        help_text="Upload a JPG, PNG, or WEBP image up to 2 MB."
    )
    bio = models.TextField(
        blank=True,
        max_length=500,
        help_text="Brief academic bio or research area."
    )
    room_number = models.CharField(
        max_length=50,
        blank=True,
        verbose_name="Room / Block Number",
        help_text="e.g., Block B - Flat 304"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username}'s Profile"

    @property
    def avatar_url(self):
        if self.avatar and hasattr(self.avatar, 'url'):
            try:
                return self.avatar.url
            except Exception:
                pass
        return static('img/default-avatar.png')
