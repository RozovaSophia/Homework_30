from rest_framework import serializers


class PaymentCreateSerializer(serializers.Serializer):
    """Сериализатор для создания платежа через Stripe"""
    course_id = serializers.IntegerField(required=False, allow_null=True)
    lesson_id = serializers.IntegerField(required=False, allow_null=True)

    def validate(self, data):
        course_id = data.get('course_id')
        lesson_id = data.get('lesson_id')

        if not course_id and not lesson_id:
            raise serializers.ValidationError(
                "Необходимо указать либо course_id, либо lesson_id"
            )
        if course_id and lesson_id:
            raise serializers.ValidationError(
                "Нельзя указать одновременно course_id и lesson_id"
            )
        return data


class PaymentStatusSerializer(serializers.Serializer):
    """Сериализатор для проверки статуса платежа"""
    session_id = serializers.CharField(max_length=255)