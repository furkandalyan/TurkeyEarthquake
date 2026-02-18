from django.urls import path
from . import views

urlpatterns = [
	path('', views.index, name='index'),
	path('analysis/', views.analysis_view, name='analysis'),
	path('analysis/afad/', views.fetch_afad, name='fetch_afad'),
	path('statistics/', views.statistics_view, name='statistics'),
	path('forecast/', views.forecast_view, name='forecast'),
] 