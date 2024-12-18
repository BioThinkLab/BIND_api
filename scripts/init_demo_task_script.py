import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'BIND_backend.settings')

django.setup()

from BIND_api.models import Task
from datetime import datetime
from django.utils import timezone

if __name__ == '__main__':
    CELL_task = Task(
        uuid="4b0f4f51-ca78-484e-a66f-2dc9cce7f9d6",
        name="HumanCellLine Demo",
        type=Task.Type.TypeC,
        status=Task.Status.Success,
        create_time=timezone.make_aware(datetime(2024, 12, 1, 0, 10, 0)),
        finish_time=timezone.make_aware(datetime(2024, 12, 1, 0, 15, 0)),
        group_name="Tissue_type",
        k=5,
        th=3,
        grp="Haematopoietic and Lymphoid",
        reward=0.02,
        penalty=0.005
    )
    CELL_task.save()

    EV_task = Task(
        uuid='f809a621-1666-4e91-8e0b-c69f59fe1756',
        name='HumanEV Demo',
        type=Task.Type.TypeC,
        status=Task.Status.Success,
        create_time=timezone.make_aware(datetime(2024, 12, 1, 0, 5, 0)),
        finish_time=timezone.make_aware(datetime(2024, 12, 1, 0, 10, 0)),
        group_name='Label',
        k=5,
        th=5,
        grp="cancer",
        reward=0.01,
        penalty=0.01
    )
    EV_task.save()
