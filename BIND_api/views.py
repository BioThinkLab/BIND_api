from django.shortcuts import get_object_or_404
from django.http import HttpResponse

from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response

import csv
import os

from .constant import RESULT_HOME, RESULT_TYPE_ASSOCIATED_FILENAME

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
