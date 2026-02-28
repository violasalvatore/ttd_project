// crm/static/crm/js/proposal_actions.js

document.addEventListener('DOMContentLoaded', function() {
    // Подтверждение отправки КП
    const sendButtons = document.querySelectorAll('.send-proposal-btn');
    sendButtons.forEach(btn => {
        btn.addEventListener('click', function(e) {
            if (!confirm('Вы уверены, что хотите отправить это коммерческое предложение клиенту?')) {
                e.preventDefault();
            }
        });
    });
    
    // Просмотр PDF в модальном окне
    const previewLinks = document.querySelectorAll('.preview-pdf-link');
    previewLinks.forEach(link => {
        link.addEventListener('click', function(e) {
            e.preventDefault();
            const url = this.href;
            
            // Создаем модальное окно
            const modal = document.createElement('div');
            modal.className = 'modal fade';
            modal.innerHTML = `
                <div class="modal-dialog modal-xl">
                    <div class="modal-content">
                        <div class="modal-header">
                            <h5 class="modal-title">Предпросмотр КП</h5>
                            <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                        </div>
                        <div class="modal-body">
                            <div class="ratio ratio-16x9">
                                <iframe src="${url}" style="border: none; width: 100%; height: 100%;"></iframe>
                            </div>
                        </div>
                        <div class="modal-footer">
                            <a href="${url}" download class="btn btn-primary">
                                <i class="bi bi-download"></i> Скачать
                            </a>
                            <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Закрыть</button>
                        </div>
                    </div>
                </div>
            `;
            
            document.body.appendChild(modal);
            const modalInstance = new bootstrap.Modal(modal);
            modalInstance.show();
            
            // Удаляем модальное окно после закрытия
            modal.addEventListener('hidden.bs.modal', function() {
                document.body.removeChild(modal);
            });
        });
    });
    
    // Отслеживание статуса КП
    function updateProposalStatus(proposalId) {
        fetch(`/crm/api/proposal/${proposalId}/status/`)
            .then(response => response.json())
            .then(data => {
                const statusBadge = document.querySelector(`#proposal-status-${proposalId}`);
                if (statusBadge && data.status) {
                    statusBadge.textContent = data.status_display;
                    statusBadge.className = `badge bg-${getStatusColor(data.status)}`;
                }
            });
    }
    
    function getStatusColor(status) {
        const colors = {
            'draft': 'secondary',
            'sent': 'info',
            'viewed': 'primary',
            'accepted': 'success',
            'rejected': 'danger'
        };
        return colors[status] || 'secondary';
    }
    
    // Автоматическое обновление статуса каждые 30 секунд
    setInterval(() => {
        document.querySelectorAll('[data-proposal-id]').forEach(el => {
            const proposalId = el.dataset.proposalId;
            updateProposalStatus(proposalId);
        });
    }, 30000);
});

// Функция для отправки КП с прогресс-индикатором
function sendProposalWithProgress(proposalId) {
    const button = document.querySelector(`#send-btn-${proposalId}`);
    const originalText = button.innerHTML;
    
    button.disabled = true;
    button.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Отправка...';
    
    fetch(`/crm/proposals/${proposalId}/send/`, {
        method: 'POST',
        headers: {
            'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]').value,
            'Content-Type': 'application/json'
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            button.innerHTML = '<i class="bi bi-check-circle me-2"></i>Отправлено';
            button.className = 'btn btn-success';
            
            // Показываем уведомление
            showNotification('КП успешно отправлено клиенту', 'success');
            
            // Обновляем статус на странице
            setTimeout(() => {
                window.location.reload();
            }, 2000);
        } else {
            button.disabled = false;
            button.innerHTML = originalText;
            showNotification('Ошибка отправки: ' + data.error, 'error');
        }
    })
    .catch(error => {
        button.disabled = false;
        button.innerHTML = originalText;
        showNotification('Ошибка отправки: ' + error.message, 'error');
    });
}

function showNotification(message, type = 'info') {
    const alert = document.createElement('div');
    alert.className = `alert alert-${type} alert-dismissible fade show position-fixed`;
    alert.style.cssText = 'top: 20px; right: 20px; z-index: 9999; min-width: 300px;';
    alert.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    document.body.appendChild(alert);
    
    setTimeout(() => {
        alert.remove();
    }, 5000);
}