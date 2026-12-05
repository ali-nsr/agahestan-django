from django.shortcuts import render,redirect
from django.contrib import messages
from django.contrib.auth import login as ln, logout as lo, authenticate

from .models import User

def login(request):
    if request.method == 'POST':
        phone = request.POST.get('phone')
        password = request.POST.get('password')

        if User.objects.filter(phone__iexact=phone).exists():
            if not authenticate(username=phone, password=password):
                messages.warning(request, f'موبایل یا رمز عبور اشتباه است')
                return redirect(request.META['HTTP_REFERER'])
            else:
                user = authenticate(request, username=phone, password=password)
                ln(request, user)
                messages.success(request, f'خوش آمدید')
                return redirect('/')
        else:
            messages.warning(request, f'موبایل یا رمز عبور اشتباه است')
            return redirect(request.META['HTTP_REFERER'])

    return render(request, 'accounts/auth/login.html')


from django.contrib import messages
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.shortcuts import redirect, render

from .models import PHONE_VALIDATOR, User


def register(request):
    if request.method == 'POST':
        phone = request.POST.get('phone', '').strip()
        password1 = request.POST.get('password1', '')
        password2 = request.POST.get('password2', '')

        try:
            PHONE_VALIDATOR(phone)
        except ValidationError as e:
            messages.warning(request, e.messages[0])
            return redirect('accounts:register')

        if not password1:
            messages.warning(request, 'رمز عبور را وارد کنید.')
            return redirect('accounts:register')

        if password1 != password2:
            messages.warning(request, 'رمز عبور و تکرار آن یکسان نیستند.')
            return redirect('accounts:register')

        # try:
        #     validate_password(password1)
        # except ValidationError as e:
        #     messages.warning(request, ' '.join(e.messages))
        #     return redirect('accounts:register')

        if User.objects.filter(phone=phone).exists():
            messages.warning(request, 'این شماره قبلاً ثبت شده است.')
            return redirect('accounts:register')

        try:
            with transaction.atomic():
                user = User.objects.create_user(phone=phone, password=password1)
                user.is_verified = True
                user.save()
        except IntegrityError:
            # برای حالت ثبت همزمان دو درخواست با یک شماره
            messages.warning(request, 'این شماره قبلاً ثبت شده است.')
            return redirect('accounts:register')

        messages.success(request, 'ثبت نام با موفقیت انجام شد. اکنون وارد شوید.')
        return redirect('accounts:login')

    return render(request, 'accounts/auth/register.html', {})


def logout(request):
    lo(request)
    messages.success(request, 'با موفقیت از حساب خود خارج شدید')
    return redirect('accounts:login')