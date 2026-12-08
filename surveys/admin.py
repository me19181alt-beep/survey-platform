from django.contrib import admin
from .models import (
    Survey,
    Question,
    AnswerOption,
    SurveyParticipation,
    Response
)

admin.site.register(Survey)
admin.site.register(Question)
admin.site.register(AnswerOption)
admin.site.register(SurveyParticipation)
admin.site.register(Response)