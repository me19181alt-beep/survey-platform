from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth import (
    login,
    logout,
    authenticate
)
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib import messages
from django.db import transaction
from django.http import JsonResponse

from .models import (
    Survey,
    Question,
    AnswerOption,
    SurveyParticipation,
    Response
)


# 1. Регистрация пользователя
def register_view(request):
    if request.user.is_authenticated:
        return redirect('survey_list')

    if request.method == 'POST':
        form = UserCreationForm(request.POST)

        if form.is_valid():
            user = form.save()
            login(request, user)

            messages.success(
                request,
                'Регистрация прошла успешно!'
            )

            return redirect('survey_list')
    else:
        form = UserCreationForm()

    return render(request, 'surveys/register.html', {
        'form': form
    })


# 2. Вход пользователя
def login_view(request):
    if request.user.is_authenticated:
        return redirect('survey_list')

    if request.method == 'POST':
        form = AuthenticationForm(
            request,
            data=request.POST
        )

        if form.is_valid():
            user = form.get_user()
            login(request, user)

            messages.success(
                request,
                'Вы успешно вошли в систему!'
            )

            return redirect('survey_list')
    else:
        form = AuthenticationForm()

    return render(request, 'surveys/login.html', {
        'form': form
    })


# 3. Выход пользователя
@login_required
def logout_view(request):
    if request.method == 'POST':
        logout(request)
        messages.success(
            request,
            'Вы вышли из аккаунта.'
        )
        return redirect('survey_list')

    return redirect('survey_list')


# 4. Список активных опросов
def survey_list(request):
    surveys = Survey.objects.filter(is_active=True)

    return render(request, 'surveys/survey_list.html', {
        'surveys': surveys
    })


# 5. Просмотр и прохождение опроса
@login_required
def survey_detail(request, survey_id):
    survey = get_object_or_404(
        Survey,
        id=survey_id,
        is_active=True
    )

    questions = survey.questions.prefetch_related('options').all()

    if request.method == 'POST':
        with transaction.atomic():

            participation = SurveyParticipation.objects.create(
                user=request.user,
                survey=survey
            )

            for question in questions:
                option_id = request.POST.get(
                    f'question_{question.id}'
                )

                if option_id:
                    option = question.options.filter(
                        id=option_id
                    ).first()

                    if option:
                        Response.objects.create(
                            participation=participation,
                            question=question,
                            option=option
                        )

        messages.success(
            request,
            'Ваши ответы успешно сохранены!'
        )

        return redirect('survey_list')

    return render(request, 'surveys/survey_detail.html', {
        'survey': survey,
        'questions': questions
    })


# 6. Статистика и анализ результатов
@login_required
def survey_results(request, survey_id):
    survey = get_object_or_404(
        Survey,
        id=survey_id
    )

    if survey.author != request.user and not request.user.is_staff:
        messages.error(
            request,
            'У вас нет доступа к статистике этого опроса.'
        )
        return redirect('survey_list')

    questions = survey.questions.prefetch_related('options').all()

    results = []

    for question in questions:
        options_results = []

        total_answers = Response.objects.filter(
            question=question,
            participation__survey=survey
        ).count()

        for option in question.options.all():
            count = Response.objects.filter(
                question=question,
                option=option,
                participation__survey=survey
            ).count()

            percentage = (
                round(count / total_answers * 100, 1)
                if total_answers > 0 else 0
            )

            options_results.append({
                'option': option,
                'count': count,
                'percentage': percentage
            })

        results.append({
            'question': question,
            'options': options_results
        })

    participants_count = SurveyParticipation.objects.filter(
        survey=survey
    ).count()

    return render(request, 'surveys/survey_results.html', {
        'survey': survey,
        'results': results,
        'participants_count': participants_count
    })


# 7. REST API: список активных опросов
def api_surveys(request):
    if request.method != 'GET':
        return JsonResponse(
            {'error': 'Метод не поддерживается'},
            status=405
        )

    surveys = Survey.objects.filter(is_active=True)

    data = []

    for survey in surveys:
        data.append({
            'id': survey.id,
            'title': survey.title,
            'description': survey.description,
            'created_at': survey.created_at.strftime('%Y-%m-%d')
        })

    return JsonResponse({
        'surveys': data
    }, json_dumps_params={'ensure_ascii': False})


# 8. REST API: вопросы и варианты ответов
def api_survey_questions(request, survey_id):
    if request.method != 'GET':
        return JsonResponse(
            {'error': 'Метод не поддерживается'},
            status=405
        )

    survey = get_object_or_404(
        Survey,
        id=survey_id,
        is_active=True
    )

    questions_data = []

    for question in survey.questions.prefetch_related('options').all():
        options_data = []

        for option in question.options.all():
            options_data.append({
                'id': option.id,
                'text': option.text
            })

        questions_data.append({
            'id': question.id,
            'text': question.text,
            'type': question.question_type,
            'options': options_data
        })

    return JsonResponse({
        'survey_id': survey.id,
        'title': survey.title,
        'questions': questions_data
    }, json_dumps_params={'ensure_ascii': False})


# 9. REST API: отправка ответов
@login_required
def api_submit_answers(request, survey_id):
    if request.method != 'POST':
        return JsonResponse(
            {'error': 'Разрешён только метод POST'},
            status=405
        )

    survey = get_object_or_404(
        Survey,
        id=survey_id,
        is_active=True
    )

    import json

    try:
        data = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse(
            {'error': 'Некорректный JSON'},
            status=400
        )

    answers = data.get('answers')

    if not isinstance(answers, list) or not answers:
        return JsonResponse(
            {'error': 'Необходимо передать список ответов'},
            status=400
        )

    questions = {
        question.id: question
        for question in survey.questions.all()
    }

    validated_answers = []

    for answer in answers:
        if not isinstance(answer, dict):
            return JsonResponse(
                {'error': 'Некорректный формат ответа'},
                status=400
            )

        question_id = answer.get('question_id')
        option_id = answer.get('option_id')

        question = questions.get(question_id)

        if not question:
            return JsonResponse(
                {'error': 'Вопрос не найден в этом опросе'},
                status=400
            )

        option = question.options.filter(id=option_id).first()

        if not option:
            return JsonResponse(
                {'error': 'Вариант ответа не принадлежит вопросу'},
                status=400
            )

        validated_answers.append((question, option))

    with transaction.atomic():
        participation = SurveyParticipation.objects.create(
            user=request.user,
            survey=survey
        )

        for question, option in validated_answers:
            Response.objects.create(
                participation=participation,
                question=question,
                option=option
            )

    return JsonResponse({
        'message': 'Ответы успешно сохранены',
        'participation_id': participation.id
    }, status=201)
