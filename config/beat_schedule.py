from celery.schedules import crontab

CELERY_BEAT_SCHEDULE = {
    'deactivate-inactive-users-daily': {
        'task': 'users.tasks.deactivate_inactive_users',
        'schedule': crontab(hour=3, minute=0),
        'options': {
            'expires': 3600,
        },
    },
}