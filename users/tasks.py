import logging
from datetime import timedelta
from django.utils import timezone
from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings
from .models import User

logger = logging.getLogger(__name__)


@shared_task
def deactivate_inactive_users():
    """
    Деактивирует пользователей, которые не заходили более месяца
    """
    try:
        month_ago = timezone.now() - timedelta(days=30)

        inactive_users = User.objects.filter(
            last_login__lt=month_ago,
            is_active=True,
            is_superuser=False
        )

        count = inactive_users.count()

        if count > 0:
            inactive_users.update(is_active=False)

            for user in inactive_users:
                send_deactivation_notification.delay(user.id)

            logger.info(f'Деактивировано {count} неактивных пользователей')
            return f'Деактивировано {count} пользователей'
        else:
            logger.info('Нет пользователей для деактивации')
            return 'Нет пользователей для деактивации'

    except Exception as e:
        logger.error(f'Ошибка при деактивации пользователей: {str(e)}')
        raise


@shared_task
def send_deactivation_notification(user_id):
    """
    Отправляет уведомление о деактивации аккаунта
    """
    try:
        user = User.objects.get(id=user_id)

        if user.email:
            subject = 'Деактивация аккаунта'
            message = f'''
            Уважаемый {user.get_full_name() or user.email}!

            Ваш аккаунт был деактивирован из-за отсутствия активности более месяца.
            Для восстановления доступа, пожалуйста, войдите в систему.

            Ссылка на вход: http://localhost:8000/api/token/

            С уважением,
            Команда LMS Platform
            '''

            send_mail(
                subject=subject,
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=False,
            )

            logger.info(f'Уведомление о деактивации отправлено пользователю {user.email}')
            return f'Уведомление отправлено пользователю {user.email}'

    except User.DoesNotExist:
        logger.error(f'Пользователь с id {user_id} не найден')
        return f'Пользователь с id {user_id} не найден'
    except Exception as e:
        logger.error(f'Ошибка при отправке уведомления: {str(e)}')
        raise