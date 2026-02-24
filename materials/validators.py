import re
from rest_framework import serializers
from django.core.exceptions import ValidationError


def validate_youtube_url(value):
    """
    Валидатор для проверки, что ссылка ведет на youtube.com
    """
    if not value:
        return value

    allowed_domains = ['youtube.com', 'www.youtube.com', 'm.youtube.com', 'youtu.be']

    is_allowed = False
    for domain in allowed_domains:
        if domain in value:
            is_allowed = True
            break

    if not is_allowed:
        raise ValidationError(f'Разрешены только ссылки на YouTube. Ссылка содержит запрещенный домен.')

    if not (value.startswith('http://') or value.startswith('https://')):
        raise ValidationError('Ссылка должна начинаться с http:// или https://')

    return value


class YouTubeUrlValidator:
    """
    Класс-валидатор для проверки YouTube ссылок
    """

    def __init__(self, field):
        self.field = field

    def __call__(self, value):
        if not value:
            return value

        field_value = value.get(self.field) if isinstance(value, dict) else value

        if not field_value:
            return value

        allowed_domains = ['youtube.com', 'www.youtube.com', 'm.youtube.com', 'youtu.be']

        is_allowed = False
        for domain in allowed_domains:
            if domain in field_value:
                is_allowed = True
                break

        if not is_allowed:
            raise serializers.ValidationError(
                {self.field: f'Разрешены только ссылки на YouTube. Ссылка содержит запрещенный домен.'}
            )

        return value