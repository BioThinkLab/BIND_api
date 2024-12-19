from django.urls import path
from BIND_api import views

urlpatterns = [
    path('commonOutputCSV', views.CommonOutputCSVFileView.as_view()),
    path('NAStatisticsTaskSubmission', views.NAStatisticsTaskSubmissionView.as_view()),
    path('NAStatisticClassificationTaskSubmission', views.NAStatisticsClassificationTaskSubmissionView.as_view()),
    path('NAPPITaskSubmission', views.NAPPITaskSubmissionView.as_view()),
    path('queryTask', views.QueryTaskView.as_view()),
    path('demoDataDownload', views.DemoDataDownloadView.as_view()),
    path('outputFileDownload', views.OutputFileDownloadView.as_view()),
    path('runDemo', views.NADemoRunView.as_view()),
    path('groupMarker', views.GroupMarkerInfoView.as_view()),
    path('picturePreview', views.PicturePreviewView.as_view()),
    path('commonDataCSV', views.CommonDataCSVFileView.as_view())
]
