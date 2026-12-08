import json

from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse

from .models import (
    Survey,
    Question,
    AnswerOption,
    SurveyParticipation,
    Response
)


class SurveyPlatformTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            password='testpassword123'
        )

        self.other_user = User.objects.create_user(
            username='otheruser',
            password='testpassword123'
        )

        self.survey = Survey.objects.create(
            author=self.user,
            title='Тестовый опрос',
            description='Описание тестового опроса',
            is_active=True
        )

        self.question = Question.objects.create(
            survey=self.survey,
            text='Вам нравится обучение?',
            question_type='choice'
        )

        self.option = AnswerOption.objects.create(
            question=self.question,
            text='Да'
        )

    # Тест 1. Проверка списка опросов
    def test_survey_list(self):
        response = self.client.get(reverse('survey_list'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Тестовый опрос')

    # Тест 2. Проверка страницы опроса
    def test_survey_detail(self):
        self.client.login(
            username='testuser',
            password='testpassword123'
        )

        response = self.client.get(
            reverse('survey_detail', args=[self.survey.id])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Вам нравится обучение?')

    # Тест 3. Проверка сохранения ответа через сайт
    def test_submit_survey_answer(self):
        self.client.login(
            username='testuser',
            password='testpassword123'
        )

        response = self.client.post(
            reverse('survey_detail', args=[self.survey.id]),
            {f'question_{self.question.id}': self.option.id}
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(SurveyParticipation.objects.count(), 1)
        self.assertEqual(Response.objects.count(), 1)

    # Тест 4. Проверка API списка опросов
    def test_api_surveys(self):
        response = self.client.get(
            reverse('api_surveys')
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Тестовый опрос')

    # Тест 5. Проверка API вопросов
    def test_api_survey_questions(self):
        response = self.client.get(
            reverse(
                'api_survey_questions',
                args=[self.survey.id]
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Вам нравится обучение?')
        self.assertContains(response, 'Да')

    # Тест 6. Проверка ограничения доступа к статистике
    def test_statistics_access_for_other_user(self):
        self.client.login(
            username='otheruser',
            password='testpassword123'
        )

        response = self.client.get(
            reverse(
                'survey_results',
                args=[self.survey.id]
            )
        )

        self.assertRedirects(
            response,
            reverse('survey_list')
        )

    # Тест 7. Проверка отправки ответов через POST API
    def test_api_submit_answers(self):
        self.client.login(
            username='testuser',
            password='testpassword123'
        )

        data = {
            'answers': [
                {
                    'question_id': self.question.id,
                    'option_id': self.option.id
                }
            ]
        }

        response = self.client.post(
            reverse(
                'api_submit_answers',
                args=[self.survey.id]
            ),
            data=json.dumps(data),
            content_type='application/json'
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(SurveyParticipation.objects.count(), 1)
        self.assertEqual(Response.objects.count(), 1)
