from rest_framework import serializers
from BIND_api.models import Task


class NAStatisticsSerializer(serializers.Serializer):
    taskName = serializers.CharField(max_length=128)
    taskType = serializers.ChoiceField(choices=Task.Type)
    groupName = serializers.CharField(max_length=256, required=False)
    expressionMatrixFile = serializers.FileField()
    groupInformationFile = serializers.FileField()


class NAStatisticClassificationSerializer(serializers.Serializer):
    taskName = serializers.CharField(max_length=128)
    taskType = serializers.ChoiceField(choices=Task.Type)
    groupName = serializers.CharField(max_length=256, required=False)
    group = serializers.CharField(max_length=256, required=False)
    k = serializers.IntegerField()
    threshold = serializers.IntegerField()
    expressionMatrixFile = serializers.FileField()
    groupInformationFile = serializers.FileField()


class NAPPISerializer(serializers.Serializer):
    taskName = serializers.CharField(max_length=128)
    taskType = serializers.ChoiceField(choices=Task.Type)
    groupName = serializers.CharField(max_length=256, required=False)
    group = serializers.CharField(max_length=256, required=False)
    k = serializers.IntegerField()
    threshold = serializers.IntegerField()
    reward = serializers.FloatField()
    penalty = serializers.FloatField()
    expressionMatrixFile = serializers.FileField()
    groupInformationFile = serializers.FileField()
    queryProteinListFile = serializers.FileField()


class NADemoSerializer(serializers.Serializer):
    demoType = serializers.CharField(max_length=128)
    taskName = serializers.CharField(max_length=128)
    taskType = serializers.ChoiceField(choices=Task.Type)
    groupName = serializers.CharField(max_length=256, required=False)
    group = serializers.CharField(max_length=256, required=False)
    k = serializers.IntegerField()
    threshold = serializers.IntegerField()
    reward = serializers.FloatField()
    penalty = serializers.FloatField()


class TaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = Task
        fields = '__all__'
