import os
from django.core.exceptions import ValidationError
from PIL import Image

ALLOWED_IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp'}
MAX_AVATAR_SIZE_BYTES = 2 * 1024 * 1024  # 2 MB


def validate_avatar(file):
    """
    Validate that an uploaded avatar file:
    1. Has an allowed extension (.jpg, .jpeg, .png, .webp).
    2. Does not exceed 2 MB.
    3. Is a valid, readable image verified by Pillow.
    """
    ext = os.path.splitext(file.name)[1].lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValidationError(
            f"Unsupported file format '{ext}'. Allowed formats: {', '.join(sorted(ALLOWED_IMAGE_EXTENSIONS))}."
        )

    if file.size > MAX_AVATAR_SIZE_BYTES:
        size_mb = file.size / (1024 * 1024)
        raise ValidationError(
            f"Image file size ({size_mb:.1f} MB) exceeds maximum allowed size of 2 MB."
        )

    # Verify that the file content is genuinely an image
    try:
        # Seek to start if file was previously read
        if hasattr(file, 'seek'):
            file.seek(0)
        img = Image.open(file)
        img.verify()
        if hasattr(file, 'seek'):
            file.seek(0)
    except Exception:
        raise ValidationError("Uploaded file is not a valid image or is corrupted.")
