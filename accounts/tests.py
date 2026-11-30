import io
import os
import tempfile
from PIL import Image

from django.test import TestCase, override_settings
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from accounts.models import Profile
from accounts.validators import validate_avatar

# Temporary media root for testing file uploads
TEMP_MEDIA_ROOT = tempfile.mkdtemp()


def create_dummy_image(format='PNG', size=(100, 100), color=(255, 0, 0)):
    """Generate in-memory image bytes for tests."""
    file_obj = io.BytesIO()
    img = Image.new('RGB', size, color=color)
    img.save(file_obj, format=format)
    file_obj.seek(0)
    return file_obj.getvalue()


@override_settings(MEDIA_ROOT=TEMP_MEDIA_ROOT)
class AccountsValidatorTests(TestCase):
    def test_valid_image(self):
        content = create_dummy_image('PNG')
        uploaded = SimpleUploadedFile("avatar.png", content, content_type="image/png")
        # Should not raise
        try:
            validate_avatar(uploaded)
        except ValidationError:
            self.fail("validate_avatar raised ValidationError on valid PNG image.")

    def test_valid_jpeg_image(self):
        content = create_dummy_image('JPEG')
        uploaded = SimpleUploadedFile("avatar.jpg", content, content_type="image/jpeg")
        try:
            validate_avatar(uploaded)
        except ValidationError:
            self.fail("validate_avatar raised ValidationError on valid JPEG image.")

    def test_disallowed_extension(self):
        content = b"Some random text content"
        uploaded = SimpleUploadedFile("avatar.txt", content, content_type="text/plain")
        with self.assertRaises(ValidationError) as ctx:
            validate_avatar(uploaded)
        self.assertIn("Unsupported file format", str(ctx.exception))

    def test_oversized_file(self):
        # 2 MB + 1 byte
        oversized_bytes = b"0" * (2 * 1024 * 1024 + 10)
        uploaded = SimpleUploadedFile("avatar.png", oversized_bytes, content_type="image/png")
        with self.assertRaises(ValidationError) as ctx:
            validate_avatar(uploaded)
        self.assertIn("exceeds maximum allowed size", str(ctx.exception))

    def test_fake_image_content(self):
        # Has png extension but invalid binary data
        fake_bytes = b"Not really an image header or content at all."
        uploaded = SimpleUploadedFile("avatar.png", fake_bytes, content_type="image/png")
        with self.assertRaises(ValidationError) as ctx:
            validate_avatar(uploaded)
        self.assertIn("not a valid image", str(ctx.exception))


@override_settings(MEDIA_ROOT=TEMP_MEDIA_ROOT)
class AccountsModelAndSignalsTests(TestCase):
    def test_user_creation_auto_creates_profile(self):
        user = User.objects.create_user(username="alice", email="alice@test.edu", password="AlicePassword123!")
        self.assertTrue(hasattr(user, 'profile'))
        self.assertIsInstance(user.profile, Profile)
        self.assertEqual(user.profile.user, user)

    def test_old_avatar_deleted_on_replacement(self):
        user = User.objects.create_user(username="bob", email="bob@test.edu", password="BobPassword123!")
        img1 = SimpleUploadedFile("first.png", create_dummy_image('PNG'), content_type="image/png")
        user.profile.avatar = img1
        user.profile.save()

        first_path = user.profile.avatar.path
        self.assertTrue(os.path.exists(first_path))

        # Replace avatar
        img2 = SimpleUploadedFile("second.png", create_dummy_image('PNG'), content_type="image/png")
        user.profile.avatar = img2
        user.profile.save()

        second_path = user.profile.avatar.path
        self.assertTrue(os.path.exists(second_path))
        # Old avatar should be deleted from disk
        self.assertFalse(os.path.exists(first_path))


@override_settings(MEDIA_ROOT=TEMP_MEDIA_ROOT)
class AccountsViewTests(TestCase):
    def test_signup_successful(self):
        avatar = SimpleUploadedFile("avatar.png", create_dummy_image('PNG'), content_type="image/png")
        response = self.client.post(reverse('accounts:signup'), {
            'username': 'carol',
            'email': 'carol@university.ac.uk',
            'password': 'CarolPassword123!',
            'password_confirm': 'CarolPassword123!',
            'room_number': 'Block A 101',
            'bio': 'PhD student in Computer Science',
            'avatar': avatar,
        })
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(username='carol')
        self.assertEqual(user.email, 'carol@university.ac.uk')
        self.assertEqual(user.profile.room_number, 'Block A 101')
        self.assertTrue(bool(user.profile.avatar))

    def test_signup_password_mismatch(self):
        response = self.client.post(reverse('accounts:signup'), {
            'username': 'dave',
            'email': 'dave@university.ac.uk',
            'password': 'DavePassword123!',
            'password_confirm': 'DifferentPassword!',
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username='dave').exists())

    def test_login_and_logout(self):
        user = User.objects.create_user(username='eve', email='eve@test.edu', password='EvePassword123!')
        login_res = self.client.post(reverse('accounts:login'), {
            'username': 'eve',
            'password': 'EvePassword123!',
        })
        self.assertEqual(login_res.status_code, 302)
        
        # Test logout (POST only)
        logout_res = self.client.post(reverse('accounts:logout'))
        self.assertEqual(logout_res.status_code, 302)

    def test_profile_edit_requires_login(self):
        res = self.client.get(reverse('accounts:profile_edit'))
        self.assertEqual(res.status_code, 302)
        self.assertIn(reverse('accounts:login'), res.url)
