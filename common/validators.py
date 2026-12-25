from django.core.exceptions import ValidationError
from PIL import Image, UnidentifiedImageError

ALLOWED_IMAGE_FORMATS = frozenset({"PNG", "JPEG", "WEBP"})


def validate_image_size(value):
    max_size_kb = 100
    if value.size > max_size_kb * 1024:
        raise ValidationError(f"حجم تصویر نباید بیشتر از {max_size_kb} کیلوبایت باشد.")


def validate_image_content(value):
    """Verify that an uploaded file is a genuine PNG, JPEG, or WebP image."""
    if not value:
        return
    pos = None
    try:
        pos = value.tell()
    except (AttributeError, OSError):
        pos = None
    try:
        value.seek(0)
        with Image.open(value) as img:
            img_format = (img.format or "").upper()
            img.verify()
        if img_format not in ALLOWED_IMAGE_FORMATS:
            raise ValidationError("فرمت واقعی تصویر مجاز نیست. فقط PNG، JPEG و WebP مجاز هستند.")
    except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise ValidationError("فایل ارسال‌شده یک تصویر معتبر نیست.") from exc
    finally:
        if pos is not None:
            try:
                value.seek(pos)
            except (AttributeError, OSError):
                pass
