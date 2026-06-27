import json
import requests
from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.conf import settings
from .models import FinancialDNA


def landing(request):
    if request.user.is_authenticated:
        return redirect('index')
    return render(request, 'landing.html')


def login_view(request):
    if request.user.is_authenticated:
        return redirect('index')
    error = None
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect('index')
        error = 'Invalid username or password.'
    return render(request, 'login.html', {'error': error})


def register_view(request):
    if request.user.is_authenticated:
        return redirect('index')
    error = None
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        first_name = request.POST.get('first_name', '').strip()
        password = request.POST.get('password', '')
        password2 = request.POST.get('password2', '')
        if password != password2:
            error = 'Passwords do not match.'
        elif User.objects.filter(username=username).exists():
            error = 'Username already taken.'
        elif len(password) < 6:
            error = 'Password must be at least 6 characters.'
        else:
            user = User.objects.create_user(username=username, password=password, first_name=first_name)
            login(request, user)
            return redirect('onboarding')
    return render(request, 'register.html', {'error': error})


def logout_view(request):
    logout(request)
    return redirect('login')


@login_required
def onboarding_view(request):
    if hasattr(request.user, 'financial_dna'):
        return redirect('index')
    if request.method == 'POST':
        try:
            FinancialDNA.objects.create(
                user=request.user,
                income_type=request.POST.get('income_type') or 'salaried',
                monthly_income_range=request.POST.get('monthly_income_range') or 'Variable / Irregular',
                primary_goal=request.POST.get('primary_goal') or 'emergency',
                secondary_goal=request.POST.get('secondary_goal', ''),
                dependents=request.POST.get('dependents') or '0',
                risk_appetite=request.POST.get('risk_appetite') or 'low',
                financial_literacy=request.POST.get('financial_literacy') or 'beginner',
                savings_habit=request.POST.get('savings_habit') or 'irregular',
                debt_situation=request.POST.get('debt_situation') or 'none',
                biggest_fear=request.POST.get('biggest_fear') or 'scam',
                preferred_language=request.POST.get('preferred_language', 'en'),
            )
            return redirect('index')
        except Exception as e:
            return render(request, 'onboarding.html', {'error': str(e)})
    return render(request, 'onboarding.html')


@login_required
def index(request):
    if not hasattr(request.user, 'financial_dna'):
        return redirect('onboarding')
    dna = request.user.financial_dna
    return render(request, 'index.html', {'dna': dna, 'user': request.user})


@login_required
@csrf_exempt
def chat(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'POST only'}, status=405)
    try:
        data = json.loads(request.body)
        user_message = data.get('message', '').strip()
        history = data.get('history', [])
        if not user_message:
            return JsonResponse({'error': 'Empty message'}, status=400)
        if not hasattr(request.user, 'financial_dna'):
            return JsonResponse({'error': 'No financial DNA found'}, status=400)

        system_prompt = request.user.financial_dna.to_system_prompt()
        messages = [{'role': 'system', 'content': system_prompt}]
        for h in history[-8:]:
            messages.append({'role': h['role'], 'content': h['content']})
        messages.append({'role': 'user', 'content': user_message})

        resp = requests.post(
            'https://api.groq.com/openai/v1/chat/completions',
            headers={'Authorization': f'Bearer {settings.GROQ_API_KEY}', 'Content-Type': 'application/json'},
            json={'model': 'llama-3.3-70b-versatile', 'messages': messages, 'max_tokens': 200, 'temperature': 0.7},
            timeout=15
        )
        if not resp.ok:
            return JsonResponse({'error': f'Groq error: {resp.text}'}, status=502)
        reply = resp.json()['choices'][0]['message']['content']
        return JsonResponse({'reply': reply})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
@csrf_exempt
def speak(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'POST only'}, status=405)
    try:
        data = json.loads(request.body)
        text = data.get('text', '').strip()
        lang = data.get('lang', 'en')
        if not text:
            return JsonResponse({'error': 'No text'}, status=400)
        # Always browser TTS — ElevenLabs free tier blocks library voice API
        return JsonResponse({'use_browser_tts': True, 'text': text, 'lang': lang})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
