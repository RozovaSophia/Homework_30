from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import viewsets, generics, permissions, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from materials.models import Course
from .models import Payment, User, Subscription
from .serializers import (
    PaymentSerializer, UserSerializer,
    UserRegistrationSerializer, UserProfileSerializer
)


class PaymentViewSet(viewsets.ModelViewSet):
    """ViewSet для работы с платежами с фильтрацией"""
    queryset = Payment.objects.all()
    serializer_class = PaymentSerializer
    permission_classes = [permissions.IsAuthenticated]

    filter_backends = [
        DjangoFilterBackend,
        filters.OrderingFilter
    ]

    filterset_fields = {
        'paid_course': ['exact', 'isnull'],
        'paid_lesson': ['exact', 'isnull'],
        'payment_method': ['exact'],
        'user': ['exact'],
        'amount': ['exact', 'gte', 'lte'],
        'payment_date': ['exact', 'gte', 'lte', 'year', 'month', 'day'],
    }

    ordering_fields = ['payment_date', 'amount', 'user']
    ordering = ['-payment_date']

    def get_queryset(self):
        """Пользователи видят только свои платежи"""
        user = self.request.user

        if user.is_staff:
            return super().get_queryset()

        return Payment.objects.filter(user=user)

    def perform_create(self, serializer):
        """При создании платежа автоматически присваиваем пользователя"""
        serializer.save(user=self.request.user)


class UserRegistrationView(generics.CreateAPIView):
    """Регистрация нового пользователя"""
    queryset = User.objects.all()
    serializer_class = UserRegistrationSerializer
    permission_classes = [permissions.AllowAny]


class UserProfileView(generics.RetrieveUpdateAPIView):
    """Просмотр и редактирование профиля пользователя"""
    serializer_class = UserProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user


class UserListView(generics.ListAPIView):
    """Список пользователей (только для админов)"""
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAdminUser]


class UserDetailView(generics.RetrieveAPIView):
    """Детальная информация о пользователе (только для админов)"""
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAdminUser]


class UserUpdateView(generics.UpdateAPIView):
    """Обновление пользователя (только для админов)"""
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAdminUser]


class UserDeleteView(generics.DestroyAPIView):
    """Удаление пользователя (только для админов)"""
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAdminUser]


class SubscriptionView(APIView):
    """APIView для управления подпиской на курс"""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        user = request.user
        course_id = request.data.get('course_id')

        if not course_id:
            return Response(
                {"error": "Не указан ID курса"},
                status=status.HTTP_400_BAD_REQUEST
            )

        course = get_object_or_404(Course, id=course_id)

        subscription = Subscription.objects.filter(
            user=user,
            course=course
        )

        if subscription.exists():
            subscription.delete()
            message = 'Подписка удалена'
        else:
            Subscription.objects.create(user=user, course=course)
            message = 'Подписка добавлена'

        return Response({"message": message}, status=status.HTTP_200_OK)