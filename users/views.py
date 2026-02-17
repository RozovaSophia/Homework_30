from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import viewsets, filters
from rest_framework.permissions import IsAuthenticated
from .models import Payment
from .serializers import PaymentSerializer


class PaymentViewSet(viewsets.ModelViewSet):
    """ViewSet для работы с платежами с фильтрацией"""
    queryset = Payment.objects.all()
    serializer_class = PaymentSerializer
    permission_classes = [IsAuthenticated]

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
    ordering = ['-payment_date']  # сортировка по умолчанию

    def get_queryset(self):
        """Дополнительная фильтрация по курсу или уроку"""
        queryset = super().get_queryset()

        course_id = self.request.query_params.get('course')
        if course_id:
            queryset = queryset.filter(paid_course_id=course_id)

        lesson_id = self.request.query_params.get('lesson')
        if lesson_id:
            queryset = queryset.filter(paid_lesson_id=lesson_id)

        return queryset