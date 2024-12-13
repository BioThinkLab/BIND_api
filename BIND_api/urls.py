from django.urls import path
from BIND_api import views

urlpatterns = [
    path('commonOutputCSV', views.CommonOutputCSVFileView.as_view())
]
