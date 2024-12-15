from django.db import models
import uuid


class Task(models.Model):
    class Type(models.TextChoices):
        TypeA = 'A', 'NA Statistics'
        TypeB = 'B', 'NA Statistics + NA Classification'
        TypeC = 'C', 'NA Statistics + NA Classification + NA-assisted PPI analysis'

    class Status(models.TextChoices):
        Success = 'S', 'Success',
        Pending = 'P', 'Pending',
        Failed = 'F', 'Failed',
        Running = 'R', 'Running',

    uuid = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=128, null=False, blank=False)
    type = models.CharField(choices=Type.choices, null=False, blank=False)
    status = models.CharField(choices=Status.choices, default=Status.Pending)
    create_time = models.DateTimeField(auto_now=False, auto_now_add=False)
    finish_time = models.DateTimeField(auto_now=False, auto_now_add=False, null=True, blank=True)
    group_name = models.CharField(max_length=256, blank=True, null=True)
    k = models.IntegerField(blank=True, null=True)
    th = models.IntegerField(blank=True, null=True)
    grp = models.CharField(max_length=256, blank=True, null=True)
    reward = models.FloatField(blank=True, null=True, default=0.01)
    penalty = models.FloatField(blank=True, null=True, default=0.01)


