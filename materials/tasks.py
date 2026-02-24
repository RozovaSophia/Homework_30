import logging
from datetime import timedelta
from django.utils import timezone
from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings
from .models import Course, Lesson
from users.models import Subscription

logger = logging.getLogger(__name__)


@shared_task
def send_course_update_notification(course_id):
    """
    Отправляет уведомления подписчикам об обновлении курса
    """
    try:
        course = Course.objects.get(id=course_id)
        subscriptions = Subscription.objects.filter(course=course).select_related('user')

        if not subscriptions.exists():
            logger.info(f'Нет подписчиков для курса {course.title}')
            return f'Нет подписчиков для курса {course.title}'

        recipient_list = [sub.user.email for sub in subscriptions if sub.user.email]

        if recipient_list:
            subject = f'Обновление курса: {course.title}'
            message = f'''
            Уважаемый пользователь!

            Курс "{course.title}" был обновлен.
            Зайдите на платформу, чтобы посмотреть новые материалы.

            Ссылка на курс: http://localhost:8000/api/courses/{course.id}/

            С уважением,
            Команда LMS Platform
            '''

            send_mail(
                subject=subject,
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=recipient_list,
                fail_silently=False,
            )

            logger.info(f'Уведомления отправлены {len(recipient_list)} подписчикам курса {course.title}')
            return f'Уведомления отправлены {len(recipient_list)} подписчикам'
        else:
            logger.info(f'Нет действительных email адресов для курса {course.title}')
            return 'Нет действительных email адресов'

    except Course.DoesNotExist:
        logger.error(f'Курс с id {course_id} не найден')
        return f'Курс с id {course_id} не найден'
    except Exception as e:
        logger.error(f'Ошибка при отправке уведомлений: {str(e)}')
        raise


@shared_task
def check_course_update_and_notify(course_id):
    """
    Проверяет, обновлялся ли курс более 4 часов назад,
    и отправляет уведомления
    """
    try:
        course = Course.objects.get(id=course_id)

        time_since_update = timezone.now() - course.updated_at

        if time_since_update < timedelta(hours=4):
            logger.info(f'Курс {course.title} обновлен недавно, отправляем уведомления')
            return send_course_update_notification.delay(course_id)
        else:
            logger.info(f'Курс {course.title} обновлялся более 4 часов назад, пропускаем')
            return f'Курс обновлялся более 4 часов назад (последнее обновление: {course.updated_at})'

    except Course.DoesNotExist:
        logger.error(f'Курс с id {course_id} не найден')
        return f'Курс с id {course_id} не найден'