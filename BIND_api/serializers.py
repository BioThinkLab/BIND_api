from rest_framework import serializers
from BIND_api.models import Task


class NAStatisticsSerializer(serializers.Serializer):
    taskName = serializers.CharField(max_length=128)
    taskType = serializers.ChoiceField(choices=Task.Type)
    groupName = serializers.CharField(max_length=256, required=False)
    expressionMatrixFile = serializers.FileField()
    groupInformationFile = serializers.FileField()


class TaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = Task
        fields = '__all__'
