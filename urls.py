# ttd/urls.py
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from crm.views import client_proposal_upload

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # ТОЧНЫЙ путь для client-proposal (используй path вместо re_path)
    path('client-proposal/<str:token>/', client_proposal_upload, name='client_proposal_upload'),
    
    path('crm/', include('crm.urls')),
    path('', include('public_site.urls')),
]

# ВАЖНО: ДОБАВЬ ЭТУ СТРОКУ ДЛЯ ОБСЛУЖИВАНИЯ МЕДИАФАЙЛОВ
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)