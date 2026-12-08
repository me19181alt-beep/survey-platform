from django.db import models
from django.contrib.auth.models import User


class Survey(models.Model):
    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='surveys'
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.title


class Question(models.Model):
    survey = models.ForeignKey(
        Survey,
        on_delete=models.CASCADE,
        related_name='questions'
    )
    text = models.CharField(max_length=255)
    question_type = models.CharField(max_length=20, default='choice')

    def __str__(self):
        return self.text


class AnswerOption(models.Model):
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name='options'
    )
    text = models.CharField(max_length=255)

    def __str__(self):
        return self.text



class SurveyParticipation(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )
    survey = models.ForeignKey(
        Survey,
        on_delete=models.CASCADE
    )
    completed_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'Участие в опросе: {self.survey.title}'



class Response(models.Model):
    participation = models.ForeignKey(
        SurveyParticipation,
        on_delete=models.CASCADE
    )
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE
    )
    option = models.ForeignKey(
        AnswerOption,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    answer_text = models.TextField(blank=True)