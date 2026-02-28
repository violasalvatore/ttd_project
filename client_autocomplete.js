// static/crm/js/client_autocomplete.js
function initClientAutocomplete(options) {
    const defaults = {
        clientSearchId: '#client_search',
        clientIdFieldId: '#client_id_field',
        autocompleteResultsId: '#autocompleteResults',
        csrfToken: '',
        onClientSelect: null
    };
    
    const config = { ...defaults, ...options };
    
    const $clientSearch = $(config.clientSearchId);
    const $clientIdField = $(config.clientIdFieldId);
    const $autocompleteResults = $(config.autocompleteResultsId);
    
    let searchTimer;
    
    // Функция поиска клиентов
    function searchClients(query) {
        if (query.length < 2) {
            $autocompleteResults.hide().empty();
            return;
        }
        
        $.ajax({
            url: '/crm/clients/search/',
            data: { q: query },
            success: function(response) {
                if (response.results.length > 0) {
                    let html = '';
                    response.results.forEach(function(client) {
                        html += `
                            <div class="client-autocomplete-item" 
                                 data-client-id="${client.id}"
                                 data-client-name="${client.name}"
                                 data-client-contact="${client.contact_person}"
                                 data-client-phone="${client.phone}"
                                 data-client-email="${client.email}"
                                 data-client-inn="${client.inn}">
                                <strong>${client.name}</strong>
                                ${client.contact_person ? `<span class="client-info-badge">${client.contact_person}</span>` : ''}
                                ${client.phone ? `<span class="client-info-badge"><i class="fas fa-phone"></i> ${client.phone}</span>` : ''}
                                ${client.inn ? `<span class="client-info-badge">ИНН: ${client.inn}</span>` : ''}
                            </div>
                        `;
                    });
                    $autocompleteResults.html(html).show();
                } else {
                    $autocompleteResults.html('<div class="client-autocomplete-item text-muted">Клиенты не найдены</div>').show();
                }
            }
        });
    }
    
    // Обработка ввода в поле поиска
    $clientSearch.on('input', function() {
        clearTimeout(searchTimer);
        const query = $(this).val().trim();
        
        if (query.length >= 2) {
            searchTimer = setTimeout(() => searchClients(query), 300);
        } else {
            $autocompleteResults.hide().empty();
        }
    });
    
    // Обработка выбора клиента из автодополнения
    $autocompleteResults.on('click', '.client-autocomplete-item', function() {
        const clientId = $(this).data('client-id');
        const clientName = $(this).data('client-name');
        
        $clientSearch.val(clientName);
        $clientIdField.val(clientId);
        $autocompleteResults.hide().empty();
        
        // Загрузка деталей клиента
        loadClientDetails(clientId);
        
        // Вызов callback-функции если есть
        if (typeof config.onClientSelect === 'function') {
            config.onClientSelect(clientId, clientName);
        }
    });
    
    // Загрузка деталей клиента
    function loadClientDetails(clientId) {
        $.ajax({
            url: `/crm/clients/${clientId}/get/`,
            success: function(response) {
                if (response.success) {
                    // Можно добавить логику для заполнения полей формы
                    console.log('Client details loaded:', response.client);
                }
            }
        });
    }
    
    // Обработка клавиш
    $clientSearch.on('keydown', function(e) {
        const $items = $autocompleteResults.find('.client-autocomplete-item');
        const $active = $items.filter('.active');
        
        if (e.key === 'ArrowDown') {
            e.preventDefault();
            if (!$active.length || $active.is($items.last())) {
                $items.removeClass('active').first().addClass('active');
            } else {
                $active.removeClass('active').next().addClass('active');
            }
        } else if (e.key === 'ArrowUp') {
            e.preventDefault();
            if (!$active.length || $active.is($items.first())) {
                $items.removeClass('active').last().addClass('active');
            } else {
                $active.removeClass('active').prev().addClass('active');
            }
        } else if (e.key === 'Enter') {
            e.preventDefault();
            if ($active.length) {
                $active.click();
            }
        } else if (e.key === 'Escape') {
            $autocompleteResults.hide();
        }
    });
    
    // Подсветка активного элемента
    $autocompleteResults.on('mouseenter', '.client-autocomplete-item', function() {
        $(this).addClass('active').siblings().removeClass('active');
    });
    
    // Скрытие автодополнения при клике вне его
    $(document).on('click', function(e) {
        if (!$(e.target).closest($clientSearch.parent()).length) {
            $autocompleteResults.hide();
        }
    });
    
    // Публичные методы
    return {
        clearSelection: function() {
            $clientSearch.val('');
            $clientIdField.val('');
            $autocompleteResults.hide().empty();
        },
        
        setClient: function(clientId, clientName) {
            $clientSearch.val(clientName);
            $clientIdField.val(clientId);
            loadClientDetails(clientId);
        }
    };
}