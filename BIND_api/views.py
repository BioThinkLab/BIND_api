from django.shortcuts import get_object_or_404
from django.http import HttpResponse, FileResponse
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
import shutil
import pandas as pd

from .constant import RESULT_HOME, RESULT_TYPE_ASSOCIATED_FILENAME, DATA_HOME, DEMO_DATA_HOME, \
    DEMO_DATA_FILE_TYPE_ASSOCIATED_FILENAME, ORIGIN_TYPE_ASSOCIATED_FILENAME
from .serializers import NAStatisticsSerializer, NAStatisticClassificationSerializer, NAPPISerializer, TaskSerializer, \
    NADemoSerializer
from .models import Task
from .slurm_sbatch import sbatch_NA_Statistic, sbatch_NA_Statistic_Classification, sbatch_NA_PPI
from .slurm_squeue import squeue_by_job_name

separator = os.sep


class CommonOutputCSVFileView(APIView):
    def get(self, request):
        result_id = request.query_params.get('resultId', '')
        result_type = request.query_params.get('type', '')

        if result_id == '' or result_type == '':
            return Response('Illegal Request!', status=status.HTTP_400_BAD_REQUEST)

        filename = RESULT_TYPE_ASSOCIATED_FILENAME[result_type]
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'

        file_path = RESULT_HOME + separator + result_id + separator + filename
        try:
            with open(file_path, 'r', newline='') as file:
                reader = csv.reader(file)
                writer = csv.writer(response)
                for row in reader:
                    writer.writerow(row)
        except FileNotFoundError:
            return Response('File not found!', status=status.HTTP_404_NOT_FOUND)

        return response


class CommonDataCSVFileView(APIView):
    def get(self, request):
        UUID = request.query_params.get('uuid', '')
        data_type = request.query_params.get('dataType', '')

        if UUID == '' or data_type == '':
            return Response('Illegal Request!', status=status.HTTP_400_BAD_REQUEST)

        filename = ORIGIN_TYPE_ASSOCIATED_FILENAME[data_type]
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'

        file_path = DATA_HOME + separator + UUID + separator + filename
        try:
            with open(file_path, 'r', newline='') as file:
                reader = csv.reader(file)
                writer = csv.writer(response)
                for row in reader:
                    writer.writerow(row)
        except FileNotFoundError:
            return Response('File not found!', status=status.HTTP_404_NOT_FOUND)

        return response


class DemoDataDownloadView(APIView):
    def get(self, request):
        demo_type = request.query_params.get('demoType', '')
        file = request.query_params.get('file', '')

        if demo_type not in ['CCLE', 'EV']:
            return Response('Illegal Request!', status=status.HTTP_400_BAD_REQUEST)

        file_path = DEMO_DATA_HOME + separator + demo_type + separator + DEMO_DATA_FILE_TYPE_ASSOCIATED_FILENAME[file]

        if not os.path.exists(file_path):
            return Response("File not found", status=status.HTTP_404_NOT_FOUND)

        response = FileResponse(open(file_path, 'rb'))
        response['Content-Disposition'] = f'attachment; filename="{DEMO_DATA_FILE_TYPE_ASSOCIATED_FILENAME[file]}"'

        return response


class OutputFileDownloadView(APIView):
    def get(self, request):
        UUID = request.query_params.get('uuid', '')
        file = request.query_params.get('file', '')

        get_object_or_404(Task, pk=UUID)

        file_path = RESULT_HOME + separator + UUID + separator + RESULT_TYPE_ASSOCIATED_FILENAME[file]

        if not os.path.exists(file_path):
            return Response("File not found", status=status.HTTP_404_NOT_FOUND)

        response = FileResponse(open(file_path, 'rb'))
        response['Content-Disposition'] = f'attachment; filename="{RESULT_TYPE_ASSOCIATED_FILENAME[file]}"'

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
                sbatch_NA_Statistic(uuid=uuid, group_name=task.group_name)
            else:
                sbatch_NA_Statistic(uuid)

            return Response({'uuid': uuid}, status=status.HTTP_200_OK)

        return Response('Illegal Submission!', status=status.HTTP_400_BAD_REQUEST)


class NAStatisticsClassificationTaskSubmissionView(APIView):
    parser_classes = [MultiPartParser]

    def post(self, request):
        serializer = NAStatisticClassificationSerializer(data=request.data)

        if serializer.is_valid():
            expression_matrix = request.FILES['expressionMatrixFile']
            group_information = request.FILES['groupInformationFile']
            task_name = request.data['taskName']
            task_type = request.data['taskType']
            group_name = request.data.get('groupName', None)
            grp = request.data.get('group', None)
            k = request.data['k']
            th = request.data['threshold']

            task = Task.objects.create(
                name=task_name,
                type=task_type,
                create_time=timezone.make_aware(datetime.now().replace(microsecond=0)),
                group_name=group_name,
                grp=grp,
                k=k,
                th=th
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

            if task.group_name and task.grp:
                sbatch_NA_Statistic_Classification(uuid=uuid, k=task.k, th=task.th, group_name=task.group_name,
                                                   grp=task.grp)
            elif not task.group_name and not task.grp:
                sbatch_NA_Statistic_Classification(uuid=uuid, k=task.k, th=task.th)
            else:
                return Response('Some Error Occur!', status=status.HTTP_500_INTERNAL_SERVER_ERROR)

            return Response({'uuid': uuid}, status=status.HTTP_200_OK)

        return Response('Illegal Submission!', status=status.HTTP_400_BAD_REQUEST)


class NAPPITaskSubmissionView(APIView):
    parser_classes = [MultiPartParser]

    def post(self, request):
        serializer = NAPPISerializer(data=request.data)

        if serializer.is_valid():
            expression_matrix = request.FILES['expressionMatrixFile']
            group_information = request.FILES['groupInformationFile']
            query_protein_list = request.FILES['queryProteinListFile']
            task_name = request.data['taskName']
            task_type = request.data['taskType']
            group_name = request.data.get('groupName', None)
            grp = request.data.get('group', None)
            k = request.data['k']
            th = request.data['threshold']
            reward = request.data['reward']
            penalty = request.data['penalty']

            task = Task.objects.create(
                name=task_name,
                type=task_type,
                create_time=timezone.make_aware(datetime.now().replace(microsecond=0)),
                group_name=group_name,
                grp=grp,
                k=k,
                th=th,
                reward=reward,
                penalty=penalty,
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
                fs.save('query_protein_list.csv', query_protein_list)
            except Exception:
                return Response('Some Error Occur!', status=status.HTTP_500_INTERNAL_SERVER_ERROR)

            if task.group_name and task.grp:
                sbatch_NA_PPI(uuid=uuid, k=task.k, th=task.th, reward=task.reward, penalty=task.penalty,
                              group_name=task.group_name, grp=task.grp)
            elif not task.group_name and not task.grp:
                sbatch_NA_PPI(uuid=uuid, k=task.k, th=task.th, reward=task.reward, penalty=task.penalty)
            else:
                return Response('Some Error Occur!', status=status.HTTP_500_INTERNAL_SERVER_ERROR)

            return Response({'uuid': uuid}, status=status.HTTP_200_OK)

        return Response('Illegal Submission!', status=status.HTTP_400_BAD_REQUEST)


class NADemoRunView(APIView):
    parser_classes = [MultiPartParser]

    def post(self, request):
        serializer = NADemoSerializer(data=request.data)

        if serializer.is_valid():
            demo_type = request.data['demoType']
            task_name = request.data['taskName']
            task_type = request.data['taskType']
            group_name = request.data.get('groupName', None)
            grp = request.data.get('group', None)
            k = request.data['k']
            th = request.data['threshold']
            reward = request.data['reward']
            penalty = request.data['penalty']

            task = Task.objects.create(
                name=task_name,
                type=task_type,
                create_time=timezone.make_aware(datetime.now().replace(microsecond=0)),
                group_name=group_name,
                grp=grp,
                k=k,
                th=th,
                reward=reward,
                penalty=penalty,
            )

            uuid = str(task.uuid)

            try:
                os.mkdir(DATA_HOME + separator + uuid)
                os.mkdir(RESULT_HOME + separator + uuid)
            except Exception:
                return Response('Some Error Occur!', status=status.HTTP_500_INTERNAL_SERVER_ERROR)

            try:
                expression_matrix_origin_path = DEMO_DATA_HOME + separator + demo_type + separator + 'data.csv'
                expression_matrix_target_path = DATA_HOME + separator + uuid + separator + 'data.csv'
                shutil.copy2(expression_matrix_origin_path, expression_matrix_target_path)

                group_information_origin_path = DEMO_DATA_HOME + separator + demo_type + separator + 'group_info.csv'
                group_information_path = DATA_HOME + separator + uuid + separator + 'group_info.csv'
                shutil.copy2(group_information_origin_path, group_information_path)

                query_protein_list_origin_path = (DEMO_DATA_HOME + separator + demo_type + separator
                                                  + 'query_protein_list.csv')
                query_protein_list_target_path = (DATA_HOME + separator + uuid + separator
                                                  + 'query_protein_list.csv')
                shutil.copy2(query_protein_list_origin_path, query_protein_list_target_path)
            except Exception:
                return Response('Some Error Occur!', status=status.HTTP_500_INTERNAL_SERVER_ERROR)

            if task.group_name and task.grp:
                sbatch_NA_PPI(uuid=uuid, k=task.k, th=task.th, reward=task.reward, penalty=task.penalty,
                              group_name=task.group_name, grp=task.grp)
            elif not task.group_name and not task.grp:
                sbatch_NA_PPI(uuid=uuid, k=task.k, th=task.th, reward=task.reward, penalty=task.penalty)
            else:
                return Response('Some Error Occur!', status=status.HTTP_500_INTERNAL_SERVER_ERROR)

            return Response({'uuid': uuid}, status=status.HTTP_200_OK)

        return Response('Illegal Submission!', status=status.HTTP_400_BAD_REQUEST)


class GroupMarkerInfoView(APIView):
    def get(self, request):
        UUID = request.query_params.get('uuid', '')

        if UUID == '':
            return Response('Illegal Request!', status=status.HTTP_400_BAD_REQUEST)

        task = get_object_or_404(Task, pk=UUID)
        grp = task.grp
        group_name = task.group_name

        try:
            group_info = pd.read_csv(DATA_HOME + separator + str(task.uuid) + separator + 'group_info.csv', index_col=0)
            target_grp_cell = list(group_info[group_info[group_name] == grp].index)

            marker_info = pd.read_csv(RESULT_HOME + separator + str(task.uuid) + separator + 'aftercalssification_groupmarkers.csv', index_col=0)
            marker_info = marker_info.columns.isin(target_grp_cell).astype(int)

            return Response(marker_info, status=status.HTTP_200_OK)
        except FileNotFoundError:
            return Response('Some Error Occur!', status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        except Exception:
            return Response('Some Error Occur!', status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class PicturePreviewView(APIView):
    def get(self, request):
        UUID = request.query_params.get('uuid', '')
        image_type = request.query_params.get('type', '')

        if UUID == '' or image_type not in ['NAClassificationHeatMap', 'NAHeatMap']:
            return Response('Illegal Request!', status=status.HTTP_400_BAD_REQUEST)

        task = get_object_or_404(Task, pk=UUID)

        image_path = RESULT_HOME + separator + str(task.uuid) + separator + RESULT_TYPE_ASSOCIATED_FILENAME[image_type]
        image_name = 'NAHeatMap.png' if image_type == 'NAHeatMap' else 'NAClassificationHeatMap.png'

        if os.path.exists(image_path):
            response = FileResponse(open(image_path, 'rb'), content_type='image/png')
            response['Content-Disposition'] = f'attachment; filename="{image_name}"'

            return response
        else:
            return Response('File Not Found!', status=status.HTTP_404_NOT_FOUND)
