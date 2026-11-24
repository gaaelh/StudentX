from django.shortcuts import render, redirect
from django.contrib.auth import login
from .forms import StudentRegistrationForm
from django.contrib.auth.decorators import login_required

def home(request):
    return render(request, 'core/home.html')


def register(request):
    if request.method == 'POST':
        form = StudentRegistrationForm(request.POST)

        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('student_home')
    else:
        form = StudentRegistrationForm()

    return render(request, 'core/register.html', {'form': form})

@login_required(login_url='login')
def dashboard(request):
    return render(request, 'core/dashboard.html')

@login_required(login_url='login')
def student_home(request):
    return render(request, 'core/student_home.html')
