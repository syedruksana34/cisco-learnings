from django.urls import path

from employee_api import views

urlpatterns = [
    path("", views.home),
    path("api/employees/", views.employee_collection),
    path("api/employees/<int:employee_id>/", views.employee_detail),
    path("openapi.json", views.openapi_schema),
    path("docs/", views.swagger_ui),
]