from django.shortcuts import get_object_or_404
from django.http import HttpResponse
from django.utils import timezone
from django.core.files.storage import FileSystemStorage

from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser

import csv
import os
from datetime import datetime
import uuid

from .constant import RESULT_HOME, RESULT_TYPE_ASSOCIATED_FILENAME, DATA_HOME
from .serializers import NAStatisticsSerializer, TaskSerializer
from .models import Task
from .slurm_sbatch import sbatch_NA_Statistic
from .slurm_squeue import squeue_by_job_name

separator = os.sep


class CommonOutputCSVFileView(APIView):
    def get(self, request):
        result_id = request.query_params.get('resultId', '')
        result_type = request.query_params.get('type', '')

        if result_id == '' and result_type == '':
            return Response('Illegal Request!', status=status.HTTP_400_BAD_REQUEST)

        filename = RESULT_TYPE_ASSOCIATED_FILENAME[result_type]
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'

        overall_stat_path = RESULT_HOME + separator + result_id + separator + filename
        try:
            with open(overall_stat_path, 'r', newline='') as overall_stat_file:
                reader = csv.reader(overall_stat_file)
                writer = csv.writer(response)
                for row in reader:
                    writer.writerow(row)
        except FileNotFoundError:
            return Response('File not found!', status=status.HTTP_404_NOT_FOUND)

        return response


def is_valid_uuid(value):
    try:
        uuid_obj = uuid.UUID(value, version=4)  # 检查是否为有效的 UUID v4
        return str(uuid_obj) == value  # 确保格式一致
    except (ValueError, TypeError):
        return False


class QueryTaskView(APIView):
    def get(self, request):
        task_uuid = request.query_params.get('taskUUID', '')

        if task_uuid == '':
            return Response('Illegal Request!', status=status.HTTP_400_BAD_REQUEST)

        if not is_valid_uuid(task_uuid):
            return Response('Invalid Task UUID!', status=status.HTTP_400_BAD_REQUEST)

        task = get_object_or_404(Task, pk=task_uuid)

        if task.status == Task.Status.Success or task.status == Task.Status.Failed:
            return Response(TaskSerializer(task).data, status=status.HTTP_200_OK)

        task_status = squeue_by_job_name(str(task.uuid))

        if task_status == 'empty':
            status_file_path = RESULT_HOME + separator + str(task.uuid) + separator + 'status.txt'
            try:
                with open(status_file_path, 'r') as status_file:
                    task.finish_time = timezone.make_aware(
                        datetime.strptime(status_file.readline().strip(), '%Y-%m-%d %H:%M:%S')
                    )
                    raw_status = status_file.readline().strip()
                    task.status = Task.Status.Success if raw_status == 'success' else Task.Status.Failed
                    task.save()

                    return Response(TaskSerializer(task).data, status=status.HTTP_200_OK)
            except FileNotFoundError:
                return Response('Some Error Occur!', status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        elif task_status == 'R':
            task.status = Task.Status.Running
            task.save()

            return Response(TaskSerializer(task).data, status=status.HTTP_200_OK)
        elif task_status.startswith('PD'):
            data = TaskSerializer(task).data
            data['position'] = task_status.split(' ')[1]

            return Response(data, status=status.HTTP_200_OK)

        return Response("Some Error Occur!", status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class NAStatisticsTaskSubmissionView(APIView):
    parser_classes = [MultiPartParser]

    def post(self, request):
        serializer = NAStatisticsSerializer(data=request.data)

        if serializer.is_valid():
            expression_matrix = request.FILES['expressionMatrixFile']
            group_information = request.FILES['groupInformationFile']
            task_name = request.data['taskName']
            task_type = request.data['taskType']
            group_name = request.data.get('groupName', None)

            task = Task.objects.create(
                name=task_name,
                type=task_type,
                create_time=timezone.make_aware(datetime.now().replace(microsecond=0)),
                group_name=group_name,
            )

            uuid = str(task.uuid)

            try:
                os.mkdir(DATA_HOME + separator + uuid)
                os.mkdir(RESULT_HOME + separator + uuid)
            except Exception:
                return Response('Some Error Occur!', status=status.HTTP_500_INTERNAL_SERVER_ERROR)

            try:
                fs = FileSystemStorage(location=DATA_HOME + separator + uuid)
                fs.save('data.csv', expression_matrix)
                fs.save('group_info.csv', group_information)
            except Exception:
                return Response('Some Error Occur!', status=status.HTTP_500_INTERNAL_SERVER_ERROR)

            if task.group_name:
                sbatch_NA_Statistic(uuid=uuid, group_name=group_name)
            else:
                sbatch_NA_Statistic(uuid)

            return Response({'uuid': uuid}, status=status.HTTP_200_OK)

        return Response('Illegal Submission!', status=status.HTTP_400_BAD_REQUEST)
