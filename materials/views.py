from rest_framework import viewsets, generics, permissions
from .models import Course, Lesson
from .serializers import CourseSerializer, LessonSerializer
from .paginators import CoursePaginator, LessonPaginator
from users.permissions import IsModerator, IsOwner
from drf_spectacular.utils import extend_schema, extend_schema_view
from .tasks import check_course_update_and_notify


@extend_schema_view(
    list=extend_schema(
        summary="Список курсов",
        description="Возвращает список всех курсов с пагинацией",
        tags=["Courses"],
    ),
    retrieve=extend_schema(
        summary="Детали курса",
        description="Возвращает подробную информацию о курсе",
        tags=["Courses"],
    ),
    create=extend_schema(
        summary="Создание курса",
        description="Создает новый курс (только для авторизованных пользователей, не модераторов)",
        tags=["Courses"],
        request=CourseSerializer,
        responses={201: CourseSerializer},
    ),
    update=extend_schema(
        summary="Полное обновление курса",
        description="Обновляет все поля курса (доступно владельцу или модератору)",
        tags=["Courses"],
    ),
    partial_update=extend_schema(
        summary="Частичное обновление курса",
        description="Обновляет отдельные поля курса (доступно владельцу или модератору)",
        tags=["Courses"],
    ),
    destroy=extend_schema(
        summary="Удаление курса",
        description="Удаляет курс (только для владельца)",
        tags=["Courses"],
    ),
)
class CourseViewSet(viewsets.ModelViewSet):
    queryset = Course.objects.all()
    serializer_class = CourseSerializer
    pagination_class = CoursePaginator

    def get_permissions(self):
        """Определяем права доступа для разных действий"""
        if self.action in ['create', 'destroy']:
            permission_classes = [permissions.IsAuthenticated, ~IsModerator]
        elif self.action in ['update', 'partial_update']:
            permission_classes = [permissions.IsAuthenticated, IsModerator | IsOwner]
        else:
            permission_classes = [permissions.IsAuthenticated]

        return [permission() for permission in permission_classes]

    def perform_create(self, serializer):
        """При создании курса автоматически присваиваем владельца"""
        serializer.save(owner=self.request.user)

    def get_queryset(self):
        """Фильтруем queryset в зависимости от прав"""
        user = self.request.user

        if user.groups.filter(name='moderators').exists():
            return Course.objects.all()

        return Course.objects.filter(owner=user)

    def perform_update(self, serializer):
        """При обновлении курса отправляем уведомления подписчикам"""
        course = serializer.save()
        check_course_update_and_notify.delay(course.id)


@extend_schema_view(
    get=extend_schema(
        summary="Список уроков",
        description="Возвращает список всех уроков с пагинацией",
        tags=["Lessons"],
    ),
    post=extend_schema(
        summary="Создание урока",
        description="Создает новый урок (только для авторизованных пользователей, не модераторов)",
        tags=["Lessons"],
        request=LessonSerializer,
        responses={201: LessonSerializer},
    ),
)
class LessonListCreateView(generics.ListCreateAPIView):
    queryset = Lesson.objects.all()
    serializer_class = LessonSerializer
    pagination_class = LessonPaginator

    def get_permissions(self):
        if self.request.method == 'POST':
            self.permission_classes = [permissions.IsAuthenticated, ~IsModerator]
        else:
            self.permission_classes = [permissions.IsAuthenticated]

        return super().get_permissions()

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    def get_queryset(self):
        user = self.request.user

        if user.groups.filter(name='moderators').exists():
            return Lesson.objects.all()

        return Lesson.objects.filter(owner=user)


@extend_schema_view(
    get=extend_schema(
        summary="Детали урока",
        description="Возвращает подробную информацию об уроке",
        tags=["Lessons"],
    ),
    put=extend_schema(
        summary="Полное обновление урока",
        description="Обновляет все поля урока (доступно владельцу или модератору)",
        tags=["Lessons"],
    ),
    patch=extend_schema(
        summary="Частичное обновление урока",
        description="Обновляет отдельные поля урока (доступно владельцу или модератору)",
        tags=["Lessons"],
    ),
    delete=extend_schema(
        summary="Удаление урока",
        description="Удаляет урок (только для владельца)",
        tags=["Lessons"],
    ),
)
class LessonRetrieveUpdateDestroyView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Lesson.objects.all()
    serializer_class = LessonSerializer

    def get_permissions(self):
        if self.request.method in ['PUT', 'PATCH']:
            self.permission_classes = [permissions.IsAuthenticated, IsModerator | IsOwner]
        elif self.request.method == 'DELETE':
            self.permission_classes = [permissions.IsAuthenticated, IsOwner]
        else:
            self.permission_classes = [permissions.IsAuthenticated]

        return super().get_permissions()

    def get_queryset(self):
        user = self.request.user

        if user.groups.filter(name='moderators').exists():
            return Lesson.objects.all()

        return Lesson.objects.filter(owner=user)