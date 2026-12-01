from django.urls import path

from . import views

urlpatterns = [
    path('', views.CircleCreateView.as_view(), name='circle-create'),
    path('<int:pk>/', views.CircleDetailView.as_view(), name='detail'),
    path('<int:pk>/add_member/', views.add_member, name='circle-add-member'),
]