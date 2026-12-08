
from django.urls import path
from . import views

urlpatterns = [
    # Регистрация, вход и выход
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # Страницы опросов
    path('', views.survey_list, name='survey_list'),
    path(
        'survey/<int:survey_id>/',
        views.survey_detail,
        name='survey_detail'
    ),
    path(
        'survey/<int:survey_id>/results/',
        views.survey_results,
        name='survey_results'
    ),

    # REST API
    path('api/surveys/', views.api_surveys, name='api_surveys'),
    path(
        'api/surveys/<int:survey_id>/questions/',
        views.api_survey_questions,
        name='api_survey_questions'
    ),
    path(
        'api/surveys/<int:survey_id>/submit/',
        views.api_submit_answers,
        name='api_submit_answers'
    ),
]
