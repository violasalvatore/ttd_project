from django.shortcuts import render, redirect
from django.conf import settings
from django.core.mail import send_mail
from django.contrib import messages
from django.http import JsonResponse, FileResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
import json
import os
from django.contrib.auth.models import User
from .forms import PublicClientForm
from crm.models import Lead  # ← ЕДИНСТВЕННЫЙ ПРАВИЛЬНЫЙ ИМПОРТ В НАЧАЛО

# =================================
# ФУНКЦИЯ РОТАЦИИ МЕНЕДЖЕРОВ
# =================================
def get_next_manager():
    """Возвращает следующего менеджера по ротации"""
    managers = User.objects.filter(is_staff=True, is_active=True).order_by('id')
    if not managers.exists():
        return None
    
    last_assigned = Lead.objects.filter(assigned_to__isnull=False).order_by('-created_at').first()
    if last_assigned and last_assigned.assigned_to:
        last_manager_id = last_assigned.assigned_to.id
        manager_list = list(managers)
        
        last_index = None
        for i, m in enumerate(manager_list):
            if m.id == last_manager_id:
                last_index = i
                break
        
        if last_index is not None:
            next_index = (last_index + 1) % len(manager_list)
            return manager_list[next_index]
        else:
            return managers.first()
    else:
        return managers.first()

# =================================
# ОСНОВНЫЕ ФУНКЦИИ
# =================================
def index(request):
    if request.method == 'POST' and request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        try:
            name = request.POST.get('name', '').strip()
            phone = request.POST.get('phone', '').strip()
            email = request.POST.get('email', '').strip()
            company = request.POST.get('company', '').strip()
            message = request.POST.get('message', '').strip()

            # Валидация
            if not name or not phone or not email or not message:
                return JsonResponse({
                    'success': False,
                    'message': 'Пожалуйста, заполните все обязательные поля.'
                })

            # === СОЗДАЕМ ЗАЯВКУ В БД ===
            lead = Lead.objects.create(
                company_name=company or "Не указана",
                contact_person=name,
                phone=phone,
                email=email,
                product_needed=message,
                source='website',
                status='new',
                assigned_to=get_next_manager()
            )

            # Отправка email менеджеру
            manager_subject = f'Новая заявка от {name}'
            manager_message = f'''
            Новая заявка с главной страницы:
            
            Имя: {name}
            Компания: {company}
            Телефон: {phone}
            Email: {email}
            Сообщение: {message}
            
            Дата заявки: {timezone.now().strftime("%d.%m.%Y %H:%M")}
            '''
            
            send_mail(
                subject=manager_subject,
                message=manager_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[settings.COMPANY_EMAIL],
                fail_silently=False,
            )

            # Отправка подтверждения клиенту
            if email:
                client_subject = 'Ваша заявка принята'
                client_message = f'''
                Уважаемый(ая) {name},
                
                Спасибо за вашу заявку! Мы свяжемся с вами в ближайшее время.
                
                С уважением,
                Команда ТТД «Татнефть»
                '''
                
                send_mail(
                    client_subject,
                    client_message,
                    settings.DEFAULT_FROM_EMAIL,
                    [email],
                    fail_silently=True,
                )

            return JsonResponse({
                'success': True,
                'message': 'Ваша заявка успешно отправлена!'
            })
            
        except Exception as e:
            print(f"Ошибка: {e}")
            return JsonResponse({
                'success': False,
                'message': 'Произошла ошибка при отправке.'
            })
    
    return render(request, 'public/index.html')

def become_client(request):
    if request.method == 'POST':
        form = PublicClientForm(request.POST)
        if form.is_valid():
            client_data = form.cleaned_data
            
            # Создаем заявку в CRM
            lead = Lead.objects.create(
                company_name=client_data['company_name'],
                contact_person=client_data['contact_person'],
                phone=client_data['phone'],
                email=client_data['email'],
                product_needed="Заявка через форму 'Стать клиентом'",
                source='website',
                status='new',
                assigned_to=get_next_manager()
            )
            
            # Отправляем email
            try:
                subject = f'Новая заявка от {client_data["contact_person"]}'
                message = f'''
                Новая заявка на сотрудничество:
                
                Компания: {client_data["company_name"]}
                Контактное лицо: {client_data["contact_person"]}
                Телефон: {client_data["phone"]}
                Email: {client_data["email"]}
                
                Дата заявки: {timezone.now().strftime("%d.%m.%Y %H:%M")}
                '''
                
                send_mail(
                    subject,
                    message,
                    settings.DEFAULT_FROM_EMAIL,
                    [settings.COMPANY_EMAIL],
                    fail_silently=False,
                )
                
                messages.success(request, 'Ваша заявка успешно отправлена!')
                return redirect('thank_you')
                
            except Exception as e:
                messages.warning(request, 'Заявка принята, но произошла техническая ошибка.')
                print(f"Ошибка отправки email: {e}")
    
    else:
        form = PublicClientForm()
    
    context = {'form': form}
    return render(request, 'public/become_client.html', context)

@csrf_exempt
@require_http_methods(["POST"])
def submit_contact_form(request):
    """
    ОБРАБОТКА ЗАЯВКИ С САЙТА - ТОЛЬКО ДЛЯ КЛИЕНТА
    """
    if request.method == 'POST' and request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        try:
            # Основные данные
            name = request.POST.get('name', '').strip()
            position = request.POST.get('position', '').strip()
            company = request.POST.get('company', '').strip()
            industry = request.POST.get('industry', '').strip()
            phone = request.POST.get('phone', '').strip()
            email = request.POST.get('email', '').strip()
            
            # Тип сотрудничества
            cooperation_type = request.POST.get('cooperation_type', 'sales')
            
            # Проверяем обязательные поля
            if not all([name, position, company, industry, phone, email]):
                return JsonResponse({
                    'success': False,
                    'message': 'Заполните все обязательные поля.'
                })
            
            # Создаем заявку в БД
            lead = Lead.objects.create(
                company_name=company,
                contact_person=f"{name} ({position})",
                phone=phone,
                email=email,
                product_needed=request.POST.get('product_name', ''),
                quantity=request.POST.get('quantity', ''),
                timeframe=request.POST.get('timeframe', ''),
                cooperation_type=cooperation_type,
                source='website',
                status='new',
                assigned_to=get_next_manager()
            )
            
            print(f"=== НОВАЯ ЗАЯВКА ===")
            print(f"ID: {lead.id}")
            print(f"Тип: {cooperation_type}")
            print(f"Email: {email}")
            
            # === ОТПРАВКА ПИСЬМА КЛИЕНТУ ===
            try:
                # Если тип "СБЫТ" - добавляем ссылку на форму
                if cooperation_type == 'sales':
                    # Создаем токен
                    import secrets
                    token = secrets.token_urlsafe(32)
                    
                    # Сохраняем токен (С ПРАВИЛЬНОЙ СВЯЗЬЮ)
                    from crm.models import ClientResponseToken
                    ClientResponseToken.objects.create(
                        token=token,
                        lead=lead  # Связываем с заявкой
                    )
                    
                    # Ссылка на форму загрузки КП
                    response_url = request.build_absolute_uri(f'/client-proposal/{token}/')
                    print(f"Ссылка для клиента: {response_url}")
                    
                    # HTML-письмо для СБЫТА (со ссылкой)
                    html_content = f'''
                    <!DOCTYPE html>
                    <html>
                    <head>
                        <meta charset="UTF-8">
                        <style>
                            body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px; }}
                            .header {{ background-color: #0D2B4E; color: white; padding: 20px; text-align: center; }}
                            .content {{ background: white; padding: 30px; border: 1px solid #e0e0e0; }}
                            .btn {{ display: inline-block; background-color: #FF6B35; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px; font-weight: bold; margin: 15px 0; }}
                        </style>
                    </head>
                    <body>
                        <div class="header">
                            <h2>ТОРГОВО-ТЕХНИЧЕСКИЙ ДОМ «ТАТНЕФТЬ»</h2>
                        </div>
                        <div class="content">
                            <p>Уважаемый(ая) {name},</p>
                            <p>Ваша заявка на продажу продукции принята.</p>
                            <p>Для оперативной обработки просим прикрепить коммерческое предложение (КП):</p>
                            
                            <div style="text-align: center;">
                                <a href="{response_url}" class="btn">Загрузить КП</a>
                            </div>
                            
                            <p><strong>Форматы:</strong> PDF, JPG, PNG</p>
                            <p><strong>По всем вопросам:</strong> +7 (843) 355-55-55</p>
                            
                            <p>С уважением,<br>
                            Отдел сбыта ТТД «Татнефть»</p>
                        </div>
                    </body>
                    </html>
                    '''
                    
                    text_content = f'''Уважаемый(ая) {name},

Ваша заявка на продажу продукции принята.

Для оперативной обработки просим прикрепить коммерческое предложение (КП) по ссылке:
{response_url}

Форматы: PDF, JPG, PNG
По всем вопросам: +7 (843) 355-55-55

С уважением,
Отдел сбыта ТТД «Татнефть»
'''
                    
                    subject = 'Ваша заявка на продажу продукции принята'
                    
                else:
                    # Для других типов - простое письмо без ссылки
                    html_content = f'''
                    <!DOCTYPE html>
                    <html>
                    <body>
                        <p>Уважаемый(ая) {name},</p>
                        <p>Ваша заявка в Торгово-технический дом «Татнефть» принята.</p>
                        <p>Наш менеджер свяжется с вами в ближайшее время.</p>
                        <p>С уважением,<br>ТТД «Татнефть»</p>
                    </body>
                    </html>
                    '''
                    
                    text_content = f'''Уважаемый(ая) {name},

Ваша заявка в Торгово-технический дом «Татнефть» принята.

Наш менеджер свяжется с вами в ближайшее время.

С уважением,
ТТД «Татнефть»
'''
                    
                    subject = 'Ваша заявка принята'
                
                # Отправляем письмо клиенту
                from django.core.mail import EmailMultiAlternatives
                email_msg = EmailMultiAlternatives(
                    subject=subject,
                    body=text_content,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    to=[email],
                )
                email_msg.attach_alternative(html_content, "text/html")
                email_msg.send()
                
                print(f"✓ Письмо отправлено клиенту на {email}")
                
                # Возвращаем успешный ответ
                if cooperation_type == 'sales':
                    return JsonResponse({
                        'success': True,
                        'message': 'Заявка отправлена! На ваш email выслана ссылка для загрузки КП.'
                    })
                else:
                    return JsonResponse({
                        'success': True,
                        'message': 'Заявка отправлена! Менеджер свяжется с вами.'
                    })
                    
            except Exception as e:
                print(f"✗ Ошибка отправки письма: {str(e)}")
                # Даже если письмо не отправилось - заявка создана
                return JsonResponse({
                    'success': True,
                    'message': 'Заявка создана. Произошла ошибка отправки письма.'
                })
            
        except Exception as e:
            print(f"Ошибка создания заявки: {e}")
            return JsonResponse({
                'success': False,
                'message': 'Произошла ошибка. Попробуйте позже.'
            })
    
    return JsonResponse({
        'success': False,
        'message': 'Неверный запрос.'
    }, status=400)
    
# =================================
# СТРАНИЦА "ДЛЯ ПОСТАВЩИКОВ"
# =================================
def become_supplier(request):
    """Форма для поставщиков"""
    if request.method == 'POST':
        company_name = request.POST.get('company_name')
        inn = request.POST.get('inn')
        contact_person = request.POST.get('contact_person')
        phone = request.POST.get('phone')
        email = request.POST.get('email')
        categories = request.POST.getlist('categories')
        
        if not all([company_name, inn, contact_person, phone, email]):
            messages.error(request, 'Пожалуйста, заполните все обязательные поля.')
            return render(request, 'public/become_supplier.html')
        
        try:
            # Создаем заявку в CRM
            lead = Lead.objects.create(
                company_name=company_name,
                contact_person=contact_person,
                phone=phone,
                email=email,
                product_needed="Заявка поставщика",
                cooperation_type='sales',  # Поставщик = sales (хочет продать)
                source='website',
                status='new',
                assigned_to=get_next_manager()
            )
            
            # === ОТПРАВКА ССЫЛКИ ПОСТАВЩИКУ ===
            try:
                import secrets
                from crm.models import ClientResponseToken
                
                token = secrets.token_urlsafe(32)
                ClientResponseToken.objects.create(token=token, lead=lead)
                response_url = request.build_absolute_uri(f'/client-proposal/{token}/')
                
                # Отправляем письмо поставщику
                send_mail(
                    subject=f'Заявка поставщика принята — ТТД «Татнефть»',
                    message=f'''Уважаемый(ая) {contact_person}!

Спасибо за интерес к сотрудничеству с Торгово-техническим домом «Татнефть».

Чтобы мы могли рассмотреть ваше предложение, пожалуйста, загрузите ваше коммерческое предложение по ссылке:

{response_url}

После загрузки наш отдел закупок свяжется с вами.

С уважением,
Отдел закупок
ТТД «Татнефть»
''',
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[email],
                    fail_silently=False,
                )
            except Exception as e:
                print(f"Ошибка отправки поставщику: {e}")
            
            # Отправка менеджеру
            send_mail(
                subject=f'Новая заявка поставщика: {company_name}',
                message=f'''
Новая заявка от поставщика:

Компания: {company_name}
ИНН: {inn}
Контактное лицо: {contact_person}
Телефон: {phone}
Email: {email}
Категории: {", ".join(categories)}
''',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[settings.COMPANY_EMAIL],
                fail_silently=True,
            )
            
        except Exception as e:
            print(f"Ошибка: {e}")
            pass
        
        messages.success(request, 'Ваша заявка принята! На ваш email отправлена ссылка для загрузки КП.')
        return redirect('thank_you')
    
    return render(request, 'public/become_supplier.html')

def thank_you(request):
    """Страница благодарности после отправки формы"""
    return render(request, 'public/thank_you.html')

def serve_privacy_policy(request):
    """Отдаёт документ политики конфиденциальности"""
    file_path = os.path.join(settings.MEDIA_ROOT, 'documents', 'privacy_policy.docx')
    if os.path.exists(file_path):
        return FileResponse(
            open(file_path, 'rb'),
            content_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            as_attachment=False,
            filename='Политика_конфиденциальности_ТТД_Татнефть.docx'
        )
    else:
        return redirect('index')