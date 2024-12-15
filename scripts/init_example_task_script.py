import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'BIND_backend.settings')

django.setup()

from BIND_api.models import Task
from datetime import datetime
from django.utils import timezone

if __name__ == '__main__':
    task = Task(
        uuid='8b445f18-55da-4184-988a-9746c69deecc',
        name='Example Task 1',
        type=Task.Type.TypeC,
        status=Task.Status.Success,
        create_time=timezone.make_aware(datetime(2024, 12, 1, 0, 0, 0)),
        finish_time=timezone.make_aware(datetime(2024, 12, 1, 0, 5, 0)),
        group_name='Tissue',
        k=5,
        th=5,
        grp='Breast',
        reward=0.05,
        penalty=0.05
    )
    task.save()
