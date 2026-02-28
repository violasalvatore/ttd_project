from io import BytesIO
from django.http import HttpResponse
from django.template.loader import get_template
from xhtml2pdf import pisa
from django.conf import settings
import os


def generate_proposal_pdf(proposal):
    """Генерация PDF коммерческого предложения"""
    template_path = 'crm/proposals/pdf_template.html'
    context = {
        'proposal': proposal,
        'company_name': settings.COMPANY_NAME,
        'company_inn': settings.COMPANY_INN,
        'company_kpp': settings.COMPANY_KPP,
        'company_address': settings.COMPANY_ADDRESS,
        'company_phone': settings.COMPANY_PHONE,
        'company_email': settings.COMPANY_EMAIL,
    }
    
    template = get_template(template_path)
    html = template.render(context)
    
    result = BytesIO()
    pdf = pisa.pisaDocument(BytesIO(html.encode("UTF-8")), result)
    
    if not pdf.err:
        return result.getvalue()
    return None


def generate_contract_pdf(contract):
    """Генерация PDF договора"""
    template_path = 'crm/contracts/pdf_template.html'
    context = {
        'contract': contract,
        'company_name': settings.COMPANY_NAME,
        'company_inn': settings.COMPANY_INN,
        'company_kpp': settings.COMPANY_KPP,
        'company_address': settings.COMPANY_ADDRESS,
        'company_phone': settings.COMPANY_PHONE,
        'company_email': settings.COMPANY_EMAIL,
    }
    
    template = get_template(template_path)
    html = template.render(context)
    
    result = BytesIO()
    pdf = pisa.pisaDocument(BytesIO(html.encode("UTF-8")), result)
    
    if not pdf.err:
        return result.getvalue()
    return None


def create_pdf_response(pdf_content, filename):
    """Создание HTTP ответа с PDF"""
    response = HttpResponse(pdf_content, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response