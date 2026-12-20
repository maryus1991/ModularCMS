from django.core.exceptions import ValidationError


def validate_image_size(value):
    max_size_kb = 100
    if value.size > max_size_kb * 1024:
        raise ValidationError(f"حجم تصویر نباید بیشتر از {max_size_kb} کیلوبایت باشد.")