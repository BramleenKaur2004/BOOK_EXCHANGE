import os
from django.db.models.signals import post_save, pre_save, post_delete
from django.dispatch import receiver
from django.contrib.auth.models import User
from .models import Profile


@receiver(post_save, sender=User)
def create_or_save_user_profile(sender, instance, created, **kwargs):
    """
    Ensure every User has an associated Profile upon creation.
    """
    if created:
        Profile.objects.create(user=instance)
    else:
        if hasattr(instance, 'profile'):
            instance.profile.save()


@receiver(pre_save, sender=Profile)
def delete_old_avatar_on_change(sender, instance, **kwargs):
    """
    Delete the existing avatar file from disk if a new avatar is uploaded or replaced.
    """
    if not instance.pk:
        return

    try:
        old_profile = Profile.objects.get(pk=instance.pk)
    except Profile.DoesNotExist:
        return

    old_avatar = old_profile.avatar
    new_avatar = instance.avatar

    if old_avatar and old_avatar != new_avatar:
        try:
            if os.path.isfile(old_avatar.path):
                os.remove(old_avatar.path)
        except Exception:
            pass


@receiver(post_delete, sender=Profile)
def delete_avatar_on_profile_delete(sender, instance, **kwargs):
    """
    Delete avatar file when a Profile is deleted.
    """
    if instance.avatar:
        try:
            if os.path.isfile(instance.avatar.path):
                os.remove(instance.avatar.path)
        except Exception:
            pass
