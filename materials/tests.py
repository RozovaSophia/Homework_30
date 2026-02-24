
from django.contrib.auth import get_user_model


User = get_user_model()

from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status
from django.contrib.auth.models import Group
from .models import Course, Lesson
from users.models import Subscription

User = get_user_model()


class LessonTestCase(TestCase):
    """Тесты для CRUD уроков"""

    def setUp(self):
        """Подготовка данных перед каждым тестом"""
        self.moderator_group, _ = Group.objects.get_or_create(name='moderators')

        self.user1 = User.objects.create_user(
            email='user1@test.com',
            password='testpass123',
            first_name='User',
            last_name='One'
        )
        self.user2 = User.objects.create_user(
            email='user2@test.com',
            password='testpass123',
            first_name='User',
            last_name='Two'
        )
        self.moderator = User.objects.create_user(
            email='moderator@test.com',
            password='testpass123',
            first_name='Moderator',
            last_name='User'
        )
        self.moderator.groups.add(self.moderator_group)

        self.course = Course.objects.create(
            title='Test Course',
            description='Test Description',
            owner=self.user1
        )

        self.lesson = Lesson.objects.create(
            title='Test Lesson',
            description='Test Lesson Description',
            video_url='https://www.youtube.com/watch?v=12345678901',
            course=self.course,
            owner=self.user1
        )

        self.client = APIClient()

    def test_create_lesson_authenticated(self):
        """Тест создания урока авторизованным пользователем"""
        self.client.force_authenticate(user=self.user2)

        data = {
            'title': 'New Lesson',
            'description': 'New Description',
            'video_url': 'https://www.youtube.com/watch?v=12345678901',
            'course': self.course.id
        }

        response = self.client.post('/api/lessons/', data, format='json')

        if response.status_code != 201:
            print(f"\nОшибка создания урока: {response.status_code}")
            print(f"Данные запроса: {data}")
            print(f"Ответ сервера: {response.data}")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Lesson.objects.count(), 2)
        self.assertEqual(Lesson.objects.last().owner, self.user2)

    def test_update_lesson_owner(self):
        """Тест обновления урока владельцем"""
        self.client.force_authenticate(user=self.user1)

        data = {
            'title': 'Updated Title',
            'description': self.lesson.description,
            'video_url': self.lesson.video_url,
            'course': self.course.id
        }
        response = self.client.put(f'/api/lessons/{self.lesson.id}/', data, format='json')

        if response.status_code != 200:
            print(f"\nОшибка обновления урока: {response.status_code}")
            print(f"Данные запроса: {data}")
            print(f"Ответ сервера: {response.data}")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.lesson.refresh_from_db()
        self.assertEqual(self.lesson.title, 'Updated Title')

    def test_patch_lesson_owner(self):
        """Тест частичного обновления урока владельцем"""
        self.client.force_authenticate(user=self.user1)

        data = {'title': 'Patched Title'}
        response = self.client.patch(f'/api/lessons/{self.lesson.id}/', data, format='json')

        if response.status_code != 200:
            print(f"\nОшибка частичного обновления: {response.status_code}")
            print(f"Данные запроса: {data}")
            print(f"Ответ сервера: {response.data}")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.lesson.refresh_from_db()
        self.assertEqual(self.lesson.title, 'Patched Title')

    def test_update_lesson_moderator(self):
        """Тест обновления урока модератором"""
        self.client.force_authenticate(user=self.moderator)

        data = {
            'title': 'Updated by Moderator',
            'description': self.lesson.description,
            'video_url': self.lesson.video_url,
            'course': self.course.id
        }
        response = self.client.put(f'/api/lessons/{self.lesson.id}/', data, format='json')

        if response.status_code != 200:
            print(f"\nОшибка обновления модератором: {response.status_code}")
            print(f"Данные запроса: {data}")
            print(f"Ответ сервера: {response.data}")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.lesson.refresh_from_db()
        self.assertEqual(self.lesson.title, 'Updated by Moderator')

    def test_youtube_url_validation_valid(self):
        """Тест валидации правильных YouTube ссылок"""
        self.client.force_authenticate(user=self.user1)

        valid_urls = [
            'https://www.youtube.com/watch?v=12345678901',
            'https://youtu.be/12345678901',
            'https://youtube.com/watch?v=12345678901',
            'https://m.youtube.com/watch?v=12345678901',
            'https://www.youtube.com/embed/12345678901',
            'https://youtube.com/shorts/12345678901',
        ]

        for i, url in enumerate(valid_urls):
            with self.subTest(url=url):
                data = {
                    'title': f'Valid Lesson {i}',
                    'description': 'Description',
                    'video_url': url,
                    'course': self.course.id
                }

                response = self.client.post('/api/lessons/', data, format='json')

                if response.status_code != 201:
                    print(f"\nОшибка валидации для URL: {url}")
                    print(f"Ответ сервера: {response.data}")

                self.assertEqual(
                    response.status_code,
                    status.HTTP_201_CREATED,
                    f"URL не прошел валидацию: {url}"
                )


class SubscriptionTestCase(TestCase):
    """Тесты для подписки на курсы"""

    def setUp(self):
        self.client = APIClient()

        self.user = User.objects.create_user(
            email='user@test.com',
            password='testpass123',
            first_name='Test',
            last_name='User'
        )

        self.course = Course.objects.create(
            title='Test Course',
            description='Test Description',
            owner=self.user
        )

    def test_subscribe_to_course(self):
        """Тест подписки на курс"""
        self.client.force_authenticate(user=self.user)

        data = {'course_id': self.course.id}
        response = self.client.post('/api/users/subscriptions/', data, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['message'], 'Подписка добавлена')
        self.assertTrue(Subscription.objects.filter(
            user=self.user,
            course=self.course
        ).exists())

    def test_unsubscribe_from_course(self):
        """Тест отписки от курса"""
        Subscription.objects.create(user=self.user, course=self.course)

        self.client.force_authenticate(user=self.user)
        data = {'course_id': self.course.id}
        response = self.client.post('/api/users/subscriptions/', data, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['message'], 'Подписка удалена')
        self.assertFalse(Subscription.objects.filter(
            user=self.user,
            course=self.course
        ).exists())

    def test_subscription_without_auth(self):
        """Тест подписки без авторизации"""
        data = {'course_id': self.course.id}
        response = self.client.post('/api/users/subscriptions/', data, format='json')

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_subscription_without_course_id(self):
        """Тест подписки без указания курса"""
        self.client.force_authenticate(user=self.user)

        response = self.client.post('/api/users/subscriptions/', {}, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_course_serializer_has_subscription_flag(self):
        """Тест, что сериализатор курса показывает статус подписки"""
        self.client.force_authenticate(user=self.user)

        Subscription.objects.create(user=self.user, course=self.course)

        response = self.client.get(f'/api/courses/{self.course.id}/')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['is_subscribed'])