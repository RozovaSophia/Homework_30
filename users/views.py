from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import viewsets, generics, permissions, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema, extend_schema_view, OpenApiParameter, OpenApiExample

from materials.models import Course
from .models import Payment, User, Subscription
from .serializers import (
    PaymentSerializer, UserSerializer,
    UserRegistrationSerializer, UserProfileSerializer
)
from .serializers_payment import PaymentCreateSerializer, PaymentStatusSerializer
from materials.services import (
    create_stripe_product, create_stripe_price,
    create_stripe_session, retrieve_stripe_session
)


@extend_schema_view(
    list=extend_schema(
        summary="Список платежей",
        description="Возвращает список платежей с возможностью фильтрации",
        tags=["Payments"],
        parameters=[
            OpenApiParameter(name='paid_course', description='ID курса', type=int),
            OpenApiParameter(name='paid_lesson', description='ID урока', type=int),
            OpenApiParameter(name='payment_method', description='Способ оплаты (cash/transfer)', type=str),
            OpenApiParameter(name='amount_min', description='Минимальная сумма', type=float),
            OpenApiParameter(name='amount_max', description='Максимальная сумма', type=float),
            OpenApiParameter(name='payment_date_after', description='Дата оплаты после (YYYY-MM-DD)', type=str),
            OpenApiParameter(name='payment_date_before', description='Дата оплаты до (YYYY-MM-DD)', type=str),
        ],
    ),
    retrieve=extend_schema(
        summary="Детали платежа",
        description="Возвращает подробную информацию о платеже",
        tags=["Payments"],
    ),
    create=extend_schema(
        summary="Создание платежа",
        description="Создает новый платеж",
        tags=["Payments"],
    ),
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


@extend_schema(
    summary="Регистрация пользователя",
    description="Создает нового пользователя в системе",
    tags=["Users"],
    request=UserRegistrationSerializer,
    responses={201: UserSerializer},
)
class UserRegistrationView(generics.CreateAPIView):
    """Регистрация нового пользователя"""
    queryset = User.objects.all()
    serializer_class = UserRegistrationSerializer
    permission_classes = [permissions.AllowAny]


@extend_schema_view(
    get=extend_schema(
        summary="Профиль пользователя",
        description="Возвращает профиль текущего пользователя",
        tags=["Users"],
    ),
    put=extend_schema(
        summary="Обновление профиля",
        description="Полное обновление профиля текущего пользователя",
        tags=["Users"],
    ),
    patch=extend_schema(
        summary="Частичное обновление профиля",
        description="Частичное обновление профиля текущего пользователя",
        tags=["Users"],
    ),
)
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


@extend_schema(
    summary="Управление подпиской",
    description="Добавляет или удаляет подписку на курс",
    tags=["Subscriptions"],
    request=OpenApiExample(
        'Пример запроса',
        value={'course_id': 1},
        request_only=True,
    ),
    responses={
        200: OpenApiExample(
            'Успешный ответ',
            value={'message': 'Подписка добавлена/удалена'},
        ),
    },
)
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


class StripePaymentView(APIView):
    """View для создания платежа через Stripe"""
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        summary="Создание платежа через Stripe",
        description="Создает продукт, цену и сессию в Stripe для оплаты курса или урока",
        tags=["Payments"],
        request=PaymentCreateSerializer,
        responses={201: PaymentSerializer},
    )
    def post(self, request):
        serializer = PaymentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        course_id = serializer.validated_data.get('course_id')
        lesson_id = serializer.validated_data.get('lesson_id')

        if course_id:
            item = get_object_or_404(Course, id=course_id)
        else:
            item = get_object_or_404(Lesson, id=lesson_id)

        try:
            product_id = create_stripe_product(item)

            price_id = create_stripe_price(item.amount, product_id)

            session_data = create_stripe_session(price_id)

            payment = Payment.objects.create(
                user=request.user,
                amount=item.amount,
                payment_method=Payment.PaymentMethod.CARD,
                payment_status=Payment.PaymentStatus.PENDING,
                stripe_product_id=product_id,
                stripe_price_id=price_id,
                stripe_session_id=session_data['session_id'],
                payment_link=session_data['url'],
                paid_course=item if course_id else None,
                paid_lesson=item if lesson_id else None,
            )

            return Response(
                {
                    'payment_id': payment.id,
                    'payment_link': payment.payment_link,
                    'message': 'Перейдите по ссылке для оплаты'
                },
                status=status.HTTP_201_CREATED
            )

        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )


class StripePaymentStatusView(APIView):
    """View для проверки статуса платежа"""
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        summary="Проверка статуса платежа",
        description="Проверяет статус платежа в Stripe по ID сессии",
        tags=["Payments"],
        request=PaymentStatusSerializer,
        responses={200: dict},
    )
    def post(self, request):
        serializer = PaymentStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        session_id = serializer.validated_data['session_id']

        try:
            session_info = retrieve_stripe_session(session_id)

            try:
                payment = Payment.objects.get(
                    stripe_session_id=session_id,
                    user=request.user
                )

                if session_info['payment_status'] == 'paid':
                    payment.payment_status = Payment.PaymentStatus.PAID
                    payment.save()
                elif session_info['payment_status'] == 'unpaid':
                    payment.payment_status = Payment.PaymentStatus.FAILED
                    payment.save()

            except Payment.DoesNotExist:
                pass

            return Response(session_info, status=status.HTTP_200_OK)

        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )


class PaymentSuccessView(APIView):
    """View для успешной оплаты (редирект с Stripe)"""
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        return Response(
            {'message': 'Оплата прошла успешно! Спасибо за покупку.'},
            status=status.HTTP_200_OK
        )


class PaymentCancelView(APIView):
    """View для отмены оплаты (редирект с Stripe)"""
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        return Response(
            {'message': 'Оплата отменена. Вы можете попробовать снова.'},
            status=status.HTTP_200_OK
        )