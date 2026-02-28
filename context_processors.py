# crm/context_processors.py

import datetime
from django.utils import timezone
from .models import Task, Proposal, Lead

def crm_nav_context(request):
    """
    Добавляет в контекст шаблонов данные для навигации CRM:
    - Количество новых заявок
    - Количество срочных задач
    - Количество ожидающих ответа КП
    """
    if request.user.is_authenticated:
        context = {}
        
        # Количество новых заявок для менеджера
        if request.user.is_staff:
            new_leads_count = Lead.objects.filter(
                assigned_to=request.user,
                status='new'
            ).count()
            context['new_leads_count'] = new_leads_count
        
        try:
            # Количество срочных задач (на сегодня)
            pending_tasks = Task.objects.filter(
                assigned_to=request.user,
                completed=False,
                due_date__lt=timezone.now() + datetime.timedelta(days=1)
            ).count()
            context['pending_tasks_count'] = pending_tasks
            
            # Количество КП, ожидающих ответа клиента
            pending_proposals = Proposal.objects.filter(
                manager=request.user,
                status__in=['sent', 'viewed']
            ).count()
            context['pending_proposals_count'] = pending_proposals
            
        except Exception as e:
            # Если возникают ошибки (например, таблицы еще не созданы),
            # просто возвращаем нулевые значения
            context['pending_tasks_count'] = 0
            context['pending_proposals_count'] = 0
        
        return context
    
    return {'new_leads_count': 0, 'pending_tasks_count': 0, 'pending_proposals_count': 0}


def lead_stats_context(request):
    """
    Контекстный процессор для статистики по заявкам
    """
    if request.user.is_authenticated and request.user.is_staff:
        try:
            # Статистика по заявкам менеджера
            my_leads_count = Lead.objects.filter(assigned_to=request.user).count()
            my_new_leads_count = Lead.objects.filter(assigned_to=request.user, status='new').count()
            my_active_leads_count = Lead.objects.filter(
                assigned_to=request.user,
                status__in=['contacted', 'qualified', 'proposal']
            ).count()
            
            return {
                'my_leads_count': my_leads_count,
                'my_new_leads_count': my_new_leads_count,
                'my_active_leads_count': my_active_leads_count,
            }
        except Exception as e:
            pass
    
    return {
        'my_leads_count': 0,
        'my_new_leads_count': 0,
        'my_active_leads_count': 0,
    }


def proposal_stats_context(request):
    """
    Контекстный процессор для статистики по КП
    """
    if request.user.is_authenticated:
        try:
            # Статистика по КП менеджера
            my_proposals_count = Proposal.objects.filter(manager=request.user).count()
            my_draft_proposals_count = Proposal.objects.filter(
                manager=request.user,
                status='draft'
            ).count()
            my_sent_proposals_count = Proposal.objects.filter(
                manager=request.user,
                status='sent'
            ).count()
            my_accepted_proposals_count = Proposal.objects.filter(
                manager=request.user,
                status='accepted'
            ).count()
            
            return {
                'my_proposals_count': my_proposals_count,
                'my_draft_proposals_count': my_draft_proposals_count,
                'my_sent_proposals_count': my_sent_proposals_count,
                'my_accepted_proposals_count': my_accepted_proposals_count,
            }
        except Exception as e:
            pass
    
    return {
        'my_proposals_count': 0,
        'my_draft_proposals_count': 0,
        'my_sent_proposals_count': 0,
        'my_accepted_proposals_count': 0,
    }