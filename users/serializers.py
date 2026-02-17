from rest_framework import serializers
from .models import Payment, User
from materials.serializers import CourseSerializer, LessonSerializer


class PaymentSerializer(serializers.ModelSerializer):
    """Сериализатор для платежей"""
    user_email = serializers.CharField(source='user.email', read_only=True)
    paid_course_details = CourseSerializer(source='paid_course', read_only=True)
    paid_lesson_details = LessonSerializer(source='paid_lesson', read_only=True)

    class Meta:
        model = Payment
        fields = '__all__'
        read_only_fields = ['payment_date']


class UserPaymentSerializer(serializers.ModelSerializer):
    """Сериализатор для пользователя с его платежами"""
    payments = PaymentSerializer(many=True, read_only=True)

    class Meta:
        model = User
        fields = ['id', 'email', 'phone', 'city', 'payments']