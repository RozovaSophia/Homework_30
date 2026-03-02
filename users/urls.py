from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    PaymentViewSet, UserRegistrationView, UserProfileView,
    UserListView, UserDetailView, UserUpdateView, UserDeleteView,
    SubscriptionView, StripePaymentView, StripePaymentStatusView,
    PaymentSuccessView, PaymentCancelView
)

router = DefaultRouter()
router.register(r'payments', PaymentViewSet, basename='payment')

urlpatterns = [
    path('', include(router.urls)),

    path('register/', UserRegistrationView.as_view(), name='user-register'),
    path('profile/', UserProfileView.as_view(), name='user-profile'),

    path('users/', UserListView.as_view(), name='user-list'),
    path('users/<int:pk>/', UserDetailView.as_view(), name='user-detail'),
    path('users/<int:pk>/update/', UserUpdateView.as_view(), name='user-update'),
    path('users/<int:pk>/delete/', UserDeleteView.as_view(), name='user-delete'),

    path('subscriptions/', SubscriptionView.as_view(), name='subscription'),

    path('create-payment/', StripePaymentView.as_view(), name='create-payment'),
    path('payment-status/', StripePaymentStatusView.as_view(), name='payment-status'),
]