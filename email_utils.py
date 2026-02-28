# crm/email_utils.py
import logging
from datetime import datetime
from django.core.mail import EmailMultiAlternatives
from django.conf import settings
from django.urls import reverse

logger = logging.getLogger(__name__)

def send_proposal_email_simple(proposal, client_url, request=None):
    """
    Отправка КП клиенту с РАБОЧЕЙ ссылкой на загрузку
    """
    try:
        subject = f'Коммерческое предложение №{proposal.number} от {settings.COMPANY_NAME}'
        
        # Форматируем сумму
        total_amount = f"{proposal.total_amount:,.2f}".replace(',', ' ') if proposal.total_amount else "0.00"
        
        # === ГЛАВНАЯ ССЫЛКА - ЗАГРУЗКА ПОДПИСАННОГО КП ===
        upload_url = request.build_absolute_uri(
            reverse('client_proposal_upload', kwargs={'token': proposal.client_token})
        ) if request else f"{settings.SITE_URL}/client-proposal/{proposal.client_token}/"
        
        # === ТЕКСТОВАЯ ВЕРСИЯ (для Gmail) ===
        text_content = f"""
КОММЕРЧЕСКОЕ ПРЕДЛОЖЕНИЕ №{proposal.number}

Уважаемый(ая) {proposal.client.contact_person}!

Направляем Вам коммерческое предложение от {settings.COMPANY_NAME}.

Детали:
- Номер: {proposal.number}
- Клиент: {proposal.client.name}
- Тема: {proposal.subject}
- Сумма: {total_amount} ₽
- Срок действия: {proposal.validity_days} дней

=== ВАЖНО: ПОДПИШИТЕ И ЗАГРУЗИТЕ КП ===
1. Скачайте PDF во вложении
2. Подпишите и поставьте печать
3. ЗАГРУЗИТЕ подписанный скан по ссылке:
{upload_url}

ИЛИ скопируйте ссылку в браузер:
{upload_url}

Срок действия ссылки: 7 дней

---
{settings.COMPANY_NAME}
Телефон: {settings.COMPANY_PHONE}
Email: {settings.COMPANY_EMAIL}
"""
        
        # === HTML ВЕРСИЯ (максимально простая, гарантированно работает) ===
        html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>КП №{proposal.number}</title>
</head>
<body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
    <div style="background: #0D2B4E; color: white; padding: 30px; text-align: center; border-radius: 8px 8px 0 0;">
        <h1 style="margin: 0; font-size: 24px;">ТТД «Татнефть»</h1>
        <p style="margin: 8px 0 0; opacity: 0.9;">Официальный оператор снабжения и сбыта</p>
    </div>
    
    <div style="background: white; padding: 30px; border: 1px solid #ddd; border-top: none; border-radius: 0 0 8px 8px;">
        <h2 style="color: #0D2B4E; margin-top: 0;">Уважаемый(ая) {proposal.client.contact_person}!</h2>
        
        <p>Направляем Вам коммерческое предложение №<strong>{proposal.number}</strong>.</p>
        
        <table style="width: 100%; border-collapse: collapse; margin: 20px 0;">
            <tr>
                <td style="padding: 8px; background: #f5f5f5; width: 30%;"><strong>Клиент:</strong></td>
                <td style="padding: 8px;">{proposal.client.name}</td>
            </tr>
            <tr>
                <td style="padding: 8px; background: #f5f5f5;"><strong>Тема:</strong></td>
                <td style="padding: 8px;">{proposal.subject}</td>
            </tr>
            <tr>
                <td style="padding: 8px; background: #f5f5f5;"><strong>Сумма:</strong></td>
                <td style="padding: 8px; font-size: 18px; font-weight: bold; color: #0D2B4E;">{total_amount} ₽</td>
            </tr>
        </table>
        
        <!-- КНОПКА ЗАГРУЗКИ ПОДПИСАННОГО КП (ЯРКАЯ, ЗЕЛЕНАЯ) -->
        <div style="text-align: center; margin: 30px 0;">
            <a href="{upload_url}" 
               style="display: inline-block; background: #28a745; color: white; padding: 16px 40px; 
                      text-decoration: none; border-radius: 6px; font-size: 18px; font-weight: bold;
                      border-bottom: 3px solid #1e7e34;">
                📎 ЗАГРУЗИТЬ ПОДПИСАННОЕ КП
            </a>
            <p style="margin-top: 10px; color: #666; font-size: 14px;">
                PDF, JPG, PNG (до 10 МБ) • Ссылка действительна 7 дней
            </p>
        </div>
        
        <hr style="border: none; border-top: 2px dashed #FF6B35; margin: 30px 0;">
        
        <h3 style="color: #0D2B4E;">Условия:</h3>
        <p><strong>Поставка:</strong> {proposal.delivery_terms or "По согласованию"}</p>
        <p><strong>Оплата:</strong> {proposal.payment_terms or "100% предоплата"}</p>
        <p><strong>Срок:</strong> {proposal.delivery_time or "В течение 5 рабочих дней"}</p>
        
        <div style="background: #f8f9fa; padding: 20px; border-radius: 8px; margin-top: 30px;">
            <h4 style="margin-top: 0; color: #0D2B4E;">Ваш менеджер:</h4>
            <p style="margin: 0;">
                <strong>{proposal.manager.get_full_name or proposal.manager.username}</strong><br>
                Тел.: {settings.COMPANY_PHONE}<br>
                Email: {proposal.manager.email}
            </p>
        </div>
        
        <p style="margin-top: 30px; padding-top: 20px; border-top: 1px solid #ddd; font-size: 12px; color: #666; text-align: center;">
            © {datetime.now().year} {settings.COMPANY_NAME}<br>
            Республика Татарстан, г. Альметьевск, ул. Ленина, д. 145
        </p>
    </div>
</body>
</html>
"""
        
        email = EmailMultiAlternatives(
            subject=subject,
            body=text_content,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[proposal.client.email],
        )
        
        email.attach_alternative(html_content, "text/html")
        
        # PDF во вложении
        if proposal.pdf_file:
            try:
                email.attach_file(proposal.pdf_file.path)
            except:
                pass
        
        email.send()
        logger.info(f"✅ Email отправлен на {proposal.client.email} для КП {proposal.number}")
        return True
        
    except Exception as e:
        logger.error(f"❌ Ошибка отправки email: {e}")
        raise
    
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.urls import reverse

def send_supplier_request_email(supplier_request, request):
    subject = f'Запрос коммерческого предложения по заявке №{supplier_request.deal.lead.number}'
    upload_url = request.build_absolute_uri(
        reverse('supplier_request_upload', kwargs={'token': supplier_request.token})
    )
    context = {
        'supplier_request': supplier_request,
        'upload_url': upload_url,
        'company_name': settings.COMPANY_NAME,
        'company_phone': settings.COMPANY_PHONE,
    }
    # Текстовая версия
    text_content = render_to_string('crm/emails/supplier_request.txt', context)
    # HTML-версия
    html_content = render_to_string('crm/emails/supplier_request.html', context)

    email = EmailMultiAlternatives(
        subject=subject,
        body=text_content,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[supplier_request.supplier.email],
    )
    email.attach_alternative(html_content, "text/html")
    email.send() 