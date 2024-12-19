import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'BIND_backend.settings')

django.setup()

from BIND_api.models import Task

if __name__ == '__main__':
    task_CCLE = Task.objects.get(pk="4b0f4f51-ca78-484e-a66f-2dc9cce7f9d6")

    task_CCLE.th = 2

    task_CCLE.save()
