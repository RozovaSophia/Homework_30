from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from .models import Payment, User
from materials.serializers import CourseSerializer, LessonSerializer


class PaymentSerializer(serializers.ModelSerializer):
    """Сериализатор для платежей"""
    user_email = serializers.CharField(source='user.email', read_only=True)
    paid_course_details = serializers.SerializerMethodField()
    paid_lesson_details = serializers.SerializerMethodField()

    class Meta:
        model = Payment
        fields = '__all__'
        read_only_fields = ['payment_date']

    def get_paid_course_details(self, obj):
        if obj.paid_course:
            return CourseSerializer(obj.paid_course).data
        return None

    def get_paid_lesson_details(self, obj):
        if obj.paid_lesson:
            return LessonSerializer(obj.paid_lesson).data
        return None


class UserSerializer(serializers.ModelSerializer):
    """Сериализатор для пользователей"""
    class Meta:
        model = User
        fields = ['id', 'email', 'phone', 'city', 'avatar', 'first_name', 'last_name']
        read_only_fields = ['id']


class UserRegistrationSerializer(serializers.ModelSerializer):
    """Сериализатор для регистрации пользователя"""
    password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    password2 = serializers.CharField(write_only=True, required=True)

    class Meta:
        model = User
        fields = ['email', 'password', 'password2', 'phone', 'city', 'avatar', 'first_name', 'last_name']

    def validate(self, attrs):
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError({"password": "Пароли не совпадают"})
        return attrs

    def create(self, validated_data):
        validated_data.pop('password2')
        user = User.objects.create_user(**validated_data)
        return user


class UserProfileSerializer(serializers.ModelSerializer):
    """Сериализатор для профиля пользователя с платежами"""
    payments = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['id', 'email', 'phone', 'city', 'avatar', 'first_name', 'last_name', 'payments']

    def get_payments(self, obj):
        payments = obj.payments.all()[:5]
        return PaymentSerializer(payments, many=True).data


class UserPaymentSerializer(serializers.ModelSerializer):
    """Сериализатор для пользователя с его платежами (для обратной совместимости)"""
    payments = PaymentSerializer(many=True, read_only=True)

    class Meta:
        model = User
        fields = ['id', 'email', 'phone', 'city', 'payments']