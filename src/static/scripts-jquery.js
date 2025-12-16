// script-jquery.js - Основной файл JavaScript для BugTracker с использованием jQuery

$(document).ready(function() {
    // Инициализация всех динамических функций
    initInteractiveMenu();
    initFormValidation();
    initGallery();
    initDynamicTables();
    initAudioVideoPlayers();
    initTooltips();
    initBulkActions();
    initSystemFunctions();
    $(document).on('click', '.logout-btn, #logoutBtn', function(e) {
            e.preventDefault();
            logoutUser();
        });
    
    // Глобальные переменные для состояния приложения
    window.bugTrackerState = {
        darkMode: false,
        notifications: true,
        currentUser: 'Иванов А.'
    };
    
    // Загрузка сохраненных настроек
    loadSavedSettings();
});

// 1. ИНТЕРАКТИВНОЕ МЕНЮ С JQUERY
function initInteractiveMenu() {
    // Анимированное меню при скролле
    $(window).scroll(function() {
        const $navbar = $('.navbar');
        const scrollTop = $(this).scrollTop();
        
        if (scrollTop > 100) {
            $navbar.addClass('navbar-scrolled shadow');
        } else {
            $navbar.removeClass('navbar-scrolled shadow');
        }
    });
    
    // Подсветка активного пункта меню
    const currentPage = window.location.pathname.split('/').pop();
    $('.nav-link').each(function() {
        const $link = $(this);
        const linkPage = $link.attr('href');
        
        if (linkPage === currentPage || 
            (currentPage === '' && linkPage === 'index.html') ||
            (currentPage === 'index.html' && linkPage === 'index.html')) {
            $link.addClass('active');
        } else {
            $link.removeClass('active');
        }
        
        // Анимация при наведении
        $link.hover(
            function() {
                if (!$(this).hasClass('active')) {
                    $(this).css('transform', 'translateY(-2px)');
                }
            },
            function() {
                $(this).css('transform', 'translateY(0)');
            }
        );
    });
    
    // Создание мобильного меню с анимацией
    $('.navbar-toggler').click(function() {
        $('#navbarNav').toggleClass('show');
    });
}

// 2. ВАЛИДАЦИЯ ФОРМ С JQUERY
function initFormValidation() {
    // Валидация формы создания нового бага
    $('#new-bug-form').on('submit', function(event) {
        event.preventDefault();
        
        const $form = $(this);
        let isValid = true;
        
        // Валидация заголовка
        const $bugTitle = $('#bugTitle');
        if (!$bugTitle.val() || $bugTitle.val().length < 10) {
            showFormError($bugTitle, 'Заголовок должен содержать не менее 10 символов');
            isValid = false;
        } else {
            clearFormError($bugTitle);
        }
        
        // Валидация описания
        const $bugDescription = $('#bugDescription');
        if (!$bugDescription.val() || $bugDescription.val().length < 30) {
            showFormError($bugDescription, 'Описание должно содержать не менее 30 символов');
            isValid = false;
        } else {
            clearFormError($bugDescription);
        }
        
        // Валидация проекта
        const $bugProject = $('#bugProject');
        if (!$bugProject.val()) {
            showFormError($bugProject, 'Выберите проект');
            isValid = false;
        } else {
            clearFormError($bugProject);
        }
        
        // Валидация приоритета
        const $bugPriority = $('#bugPriority');
        if (!$bugPriority.val()) {
            showFormError($bugPriority, 'Выберите приоритет');
            isValid = false;
        } else {
            clearFormError($bugPriority);
        }
        
        if (isValid) {
            simulateFormSubmission($form);
        }
    });
    
    // Валидация формы поиска
    $('#search-form').on('submit', function(event) {
        event.preventDefault();
        
        const $dateFrom = $('#search-date-from');
        const $dateTo = $('#search-date-to');
        
        // Валидация дат
        if ($dateFrom.val() && $dateTo.val() && new Date($dateFrom.val()) > new Date($dateTo.val())) {
            showFormError($dateFrom, 'Дата "с" не может быть позже даты "по"');
            showFormError($dateTo, 'Дата "по" не может быть раньше даты "с"');
            return false;
        } else {
            clearFormError($dateFrom);
            clearFormError($dateTo);
        }
        
        // Если есть поисковый запрос, выполняем поиск
        const searchQuery = $('#search-query').val();
        if (searchQuery) {
            performSearch(searchQuery);
        }
        
        return true;
    });
    
    // Реальная валидация при изменении полей
    $('.form-control, .form-select').on('blur', function() {
        validateField($(this));
    });
}

function validateField($field) {
    const fieldId = $field.attr('id');
    const value = $field.val();
    
    switch(fieldId) {
        case 'bugTitle':
            if (!value || value.length < 10) {
                showFormError($field, 'Заголовок должен содержать не менее 10 символов');
                return false;
            }
            break;
            
        case 'bugDescription':
            if (!value || value.length < 30) {
                showFormError($field, 'Описание должно содержать не менее 30 символов');
                return false;
            }
            break;
            
        case 'user-email':
            const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
            if (!emailRegex.test(value)) {
                showFormError($field, 'Введите корректный email адрес');
                return false;
            }
            break;
    }
    
    clearFormError($field);
    return true;
}

// Вспомогательные функции для валидации с jQuery
function showFormError($field, message) {
    const $formGroup = $field.closest('.form-group, .col-md-6, .col-md-8, .mb-3');
    
    // Удаляем старую ошибку
    $formGroup.find('.invalid-feedback').remove();
    
    // Добавляем новую ошибку
    const $errorDiv = $('<div>', {
        class: 'invalid-feedback d-block',
        text: message
    });
    
    $field.addClass('is-invalid');
    $formGroup.append($errorDiv);
}

function clearFormError($field) {
    $field.removeClass('is-invalid');
    $field.closest('.form-group, .col-md-6, .col-md-8, .mb-3').find('.invalid-feedback').remove();
}

// 3. ИНТЕРАКТИВНАЯ ТАБЛИЦА БАГОВ С JQUERY
function initDynamicTables() {
    // Сортировка таблицы по столбцам
    $('.bugs-table th, .activity-table th').each(function() {
        const $header = $(this);
        if (!$header.text().includes('Действия')) {
            $header.css('cursor', 'pointer').attr('title', 'Нажмите для сортировки');
            
            $header.click(function() {
                sortTable($(this));
            });
        }
    });
    
    // Фильтрация таблицы
    $('.filters input, .filters select').change(function() {
        filterTable();
    });
    
    // Массовые действия с багами
    initBulkActions();
    
    // Поиск по таблице
    $('#table-search').on('input', function() {
        const searchText = $(this).val().toLowerCase();
        $('.bugs-table tbody tr').each(function() {
            const $row = $(this);
            const rowText = $row.text().toLowerCase();
            $row.toggle(rowText.includes(searchText));
        });
    });
}

function sortTable($header) {
    const $table = $header.closest('table');
    const $tbody = $table.find('tbody');
    const columnIndex = $header.parent().children().index($header);
    const isAscending = $header.hasClass('asc');
    
    // Сбрасываем сортировку у всех заголовков
    $table.find('th').removeClass('asc desc');
    
    // Устанавливаем направление сортировки
    $header.toggleClass('asc', !isAscending).toggleClass('desc', isAscending);
    
    // Сортируем строки
    const $rows = $tbody.find('tr').toArray();
    
    $rows.sort((rowA, rowB) => {
        const cellA = $(rowA).children().eq(columnIndex).text().trim();
        const cellB = $(rowB).children().eq(columnIndex).text().trim();
        
        let comparison = 0;
        
        // Проверяем, являются ли значения датами
        const dateA = parseDate(cellA);
        const dateB = parseDate(cellB);
        
        if (dateA && dateB) {
            comparison = dateA - dateB;
        } else {
            // Сравниваем как строки или числа
            if (!isNaN(cellA) && !isNaN(cellB)) {
                comparison = parseFloat(cellA) - parseFloat(cellB);
            } else {
                comparison = cellA.localeCompare(cellB, 'ru');
            }
        }
        
        return isAscending ? -comparison : comparison;
    });
    
    // Переставляем строки в таблице
    $.each($rows, function(index, row) {
        $tbody.append(row);
    });
}

function filterTable() {
    const status = $('#status').val();
    const priority = $('#priority').val();
    const assignee = $('#assignee').val();
    
    $('.bugs-table tbody tr').each(function() {
        const $row = $(this);
        let showRow = true;
        
        // Проверяем статус
        if (status) {
            const statusText = $row.find('td:nth-child(3) .badge').text().toLowerCase();
            if (!statusText.includes(status)) {
                showRow = false;
            }
        }
        
        // Проверяем приоритет
        if (priority) {
            const priorityText = $row.find('td:nth-child(4) .badge').text().toLowerCase();
            if (!priorityText.includes(priority)) {
                showRow = false;
            }
        }
        
        // Проверяем исполнителя
        if (assignee) {
            const assigneeText = $row.find('td:nth-child(5)').text().toLowerCase();
            if (!assigneeText.includes(assignee)) {
                showRow = false;
            }
        }
        
        // Показываем/скрываем строку
        $row.toggle(showRow);
    });
}

// 4. МАССОВЫЕ ДЕЙСТВИЯ С БАГАМИ С JQUERY
function initBulkActions() {
    // Добавляем чекбоксы для выбора строк
    const $table = $('.bugs-table');
    if ($table.length) {
        // Добавляем заголовок с чекбоксом
        $table.find('thead tr').prepend('<th><input type="checkbox" id="select-all" title="Выбрать все"></th>');
        
        // Добавляем чекбоксы в каждую строку
        $table.find('tbody tr').each(function() {
            $(this).prepend('<td><input type="checkbox" class="bug-select"></td>');
        });
        
        // Обработчик для выбора всех
        $('#select-all').change(function() {
            const isChecked = $(this).is(':checked');
            $('.bug-select').prop('checked', isChecked);
            updateBulkActions();
        });
        
        // Обработчики для отдельных чекбоксов
        $('.bug-select').change(updateBulkActions);
        
        // Добавляем панель массовых действий
        addBulkActionsPanel();
    }
}

function addBulkActionsPanel() {
    const bulkActionsHTML = `
        <div id="bulk-actions-panel" class="card mb-3 shadow-sm" style="display: none;">
            <div class="card-body py-2">
                <div class="d-flex justify-content-between align-items-center">
                    <div>
                        <span id="selected-count">0</span> багов выбрано
                    </div>
                    <div class="btn-group">
                        <button class="btn btn-sm btn-outline-primary bulk-action-btn" data-action="in-progress">
                            <i class="bi bi-play-circle"></i> В работу
                        </button>
                        <button class="btn btn-sm btn-outline-success bulk-action-btn" data-action="resolved">
                            <i class="bi bi-check-circle"></i> Исправить
                        </button>
                        <button class="btn btn-sm btn-outline-secondary bulk-action-btn" data-action="closed">
                            <i class="bi bi-x-circle"></i> Закрыть
                        </button>
                        <button class="btn btn-sm btn-outline-danger bulk-action-btn" data-action="delete">
                            <i class="bi bi-trash"></i> Удалить
                        </button>
                    </div>
                </div>
            </div>
        </div>
    `;
    
    $('.bugs-table').closest('.table-responsive').parent().before(bulkActionsHTML);
    
    // Обработчики для кнопок массовых действий
    $('.bulk-action-btn').click(function() {
        const action = $(this).data('action');
        switch(action) {
            case 'in-progress':
            case 'resolved':
            case 'closed':
                changeSelectedStatus(action);
                break;
            case 'delete':
                deleteSelectedBugs();
                break;
        }
    });
}

function updateBulkActions() {
    const selectedCount = $('.bug-select:checked').length;
    const $panel = $('#bulk-actions-panel');
    const $countElement = $('#selected-count');
    
    if ($countElement.length) {
        $countElement.text(selectedCount);
    }
    
    if ($panel.length) {
        $panel.toggle(selectedCount > 0);
    }
    
    // Обновляем чекбокс "Выбрать все"
    const $selectAll = $('#select-all');
    if ($selectAll.length) {
        const allCheckboxes = $('.bug-select').length;
        const allChecked = allCheckboxes === selectedCount;
        $selectAll.prop('checked', allChecked);
        $selectAll.prop('indeterminate', selectedCount > 0 && selectedCount < allCheckboxes);
    }
}

function changeSelectedStatus(newStatus) {
    const $selectedCheckboxes = $('.bug-select:checked');
    
    if ($selectedCheckboxes.length === 0) {
        showNotification('Выберите хотя бы один баг', 'warning');
        return;
    }
    
    const statusMap = {
        'in-progress': { class: 'bg-warning text-dark', text: 'В работе' },
        'resolved': { class: 'bg-success', text: 'Исправлен' },
        'closed': { class: 'bg-secondary', text: 'Закрыт' }
    };
    
    $selectedCheckboxes.each(function() {
        const $row = $(this).closest('tr');
        const $statusCell = $row.find('td:nth-child(4)'); // 4-я ячейка (после добавления чекбокса)
        
        if ($statusCell.length) {
            const $badge = $statusCell.find('.badge');
            if ($badge.length) {
                $badge.removeClass().addClass('badge ' + statusMap[newStatus].class);
                $badge.text(statusMap[newStatus].text);
            }
        }
    });
    
    showNotification(`Статус ${$selectedCheckboxes.length} багов изменен`, 'success');
    
    // Сбрасываем выбор
    $('.bug-select').prop('checked', false);
    updateBulkActions();
}

function deleteSelectedBugs() {
    const $selectedCheckboxes = $('.bug-select:checked');
    
    if ($selectedCheckboxes.length === 0) {
        showNotification('Выберите хотя бы один баг для удаления', 'warning');
        return;
    }
    
    if (confirm(`Вы уверены, что хотите удалить ${$selectedCheckboxes.length} баг(ов)?`)) {
        $selectedCheckboxes.each(function() {
            const $row = $(this).closest('tr');
            $row.css('opacity', '0.5');
            setTimeout(() => {
                $row.fadeOut(300, function() {
                    $(this).remove();
                });
            }, 300);
        });
        
        showNotification(`${$selectedCheckboxes.length} баг(ов) удалено`, 'success');
        updateBulkActions();
    }
}

// 5. ГАЛЕРЕЯ СКРИНШОТОВ БАГОВ С JQUERY
function initGallery() {
    // Создаем галерею на странице просмотра бага
    const $bugDetails = $('.bug-details');
    if ($bugDetails.length) {
        const galleryHTML = `
            <section class="mt-4">
                <h4 class="h5 mb-3">Скриншоты</h4>
                <div class="row g-2" id="bug-gallery">
                    <div class="col-3">
                        <a href="javascript:void(0)" class="gallery-link" data-image="https://via.placeholder.com/800x600/FF5733/FFFFFF?text=Ошибка+UI">
                            <img src="https://via.placeholder.com/200x150/FF5733/FFFFFF?text=Ошибка+UI" 
                                 class="img-thumbnail" 
                                 alt="Скриншот ошибки">
                        </a>
                    </div>
                    <div class="col-3">
                        <a href="javascript:void(0)" class="gallery-link" data-image="https://via.placeholder.com/800x600/33A1FF/FFFFFF?text=Лог+ошибки">
                            <img src="https://via.placeholder.com/200x150/33A1FF/FFFFFF?text=Лог+ошибки" 
                                 class="img-thumbnail" 
                                 alt="Скриншот лога">
                        </a>
                    </div>
                    <div class="col-3">
                        <a href="javascript:void(0)" class="gallery-link" data-image="https://via.placeholder.com/800x600/33FF57/000000?text=Данные">
                            <img src="https://via.placeholder.com/200x150/33FF57/000000?text=Данные" 
                                 class="img-thumbnail" 
                                 alt="Скриншот данных">
                        </a>
                    </div>
                    <div class="col-3">
                        <a href="javascript:void(0)" class="d-flex align-items-center justify-content-center border rounded h-100" id="add-image-btn">
                            <i class="bi bi-plus-lg text-muted" style="font-size: 2rem;"></i>
                        </a>
                    </div>
                </div>
            </section>
        `;
        
        $bugDetails.append(galleryHTML);
        
        // Обработчики для галереи
        initGalleryHandlers();
    }
}

function initGalleryHandlers() {
    // Открытие модального окна с изображением
    $('.gallery-link').click(function() {
        const imageUrl = $(this).data('image');
        openImageModal(imageUrl);
    });
    
    // Добавление нового изображения
    $('#add-image-btn').click(openImageUpload);
}

function openImageModal(imageUrl) {
    // Создаем или получаем модальное окно
    let $modal = $('#imageModal');
    
    if (!$modal.length) {
        const modalHTML = `
            <div class="modal fade" id="imageModal" tabindex="-1">
                <div class="modal-dialog modal-dialog-centered modal-lg">
                    <div class="modal-content">
                        <div class="modal-header">
                            <h5 class="modal-title">Просмотр изображения</h5>
                            <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                        </div>
                        <div class="modal-body text-center">
                            <img id="modalImage" src="${imageUrl}" class="img-fluid" alt="Увеличенное изображение">
                        </div>
                        <div class="modal-footer">
                            <a href="${imageUrl}" download class="btn btn-outline-primary">
                                <i class="bi bi-download"></i> Скачать
                            </a>
                            <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Закрыть</button>
                        </div>
                    </div>
                </div>
            </div>
        `;
        
        $('body').append(modalHTML);
        $modal = $('#imageModal');
    } else {
        $('#modalImage').attr('src', imageUrl);
        $('.modal-footer a').attr('href', imageUrl);
    }
    
    // Показываем модальное окно
    $modal.modal('show');
}

function openImageUpload() {
    // Создаем скрытое поле ввода файла
    const $input = $('<input>', {
        type: 'file',
        accept: 'image/*',
        css: { display: 'none' }
    });
    
    $('body').append($input);
    
    $input.on('change', function(event) {
        const file = event.target.files[0];
        if (file) {
            // Проверяем тип файла
            if (!file.type.match('image.*')) {
                showNotification('Пожалуйста, выберите изображение', 'error');
                return;
            }
            
            // Проверяем размер файла (максимум 5MB)
            if (file.size > 5 * 1024 * 1024) {
                showNotification('Размер файла не должен превышать 5MB', 'error');
                return;
            }
            
            // Показываем превью
            const reader = new FileReader();
            reader.onload = function(e) {
                addImageToGallery(e.target.result, file.name);
            };
            reader.readAsDataURL(file);
        }
    });
    
    $input.click();
    setTimeout(() => {
        $input.remove();
    }, 1000);
}

function addImageToGallery(imageData, fileName) {
    const $gallery = $('#bug-gallery');
    if (!$gallery.length) return;
    
    // Создаем уникальный ID для изображения
    const imageId = 'img-' + Date.now();
    
    // Добавляем новое изображение в галерею
    const newImageHTML = `
        <div class="col-3">
            <div class="position-relative">
                <a href="javascript:void(0)" class="gallery-link" data-image="${imageData}">
                    <img src="${imageData}" 
                         class="img-thumbnail" 
                         alt="${fileName}"
                         id="${imageId}">
                </a>
                <button class="btn btn-sm btn-danger position-absolute top-0 end-0 m-1 remove-image-btn" 
                        data-image="${imageId}"
                        style="padding: 0.1rem 0.3rem;">
                    <i class="bi bi-x"></i>
                </button>
            </div>
        </div>
    `;
    
    // Добавляем перед кнопкой добавления
    $gallery.find('.col-3:last').before(newImageHTML);
    
    // Обновляем обработчики для новых элементов
    $gallery.find('.gallery-link').off('click').click(function() {
        const imageUrl = $(this).data('image');
        openImageModal(imageUrl);
    });
    
    $('.remove-image-btn').click(function() {
        const imageId = $(this).data('image');
        removeImage(imageId);
    });
    
    showNotification('Изображение добавлено в галерею', 'success');
}

function removeImage(imageId) {
    if (confirm('Удалить это изображение?')) {
        $('#' + imageId).closest('.col-3').fadeOut(300, function() {
            $(this).remove();
            showNotification('Изображение удалено', 'success');
        });
    }
}

// 6. ПРОИГРЫВАТЕЛИ АУДИО И ВИДЕО С JQUERY
function initAudioVideoPlayers() {
    // Добавляем кастомные контролы для аудио/видео
    $('audio, video').each(function() {
        enhanceMediaPlayer($(this), this.tagName.toLowerCase());
    });
}

function enhanceMediaPlayer($mediaElement, type) {
    const $container = $mediaElement.parent();
    
    // Добавляем кнопки управления
    const controlsHTML = `
        <div class="custom-media-controls mt-2 d-flex align-items-center gap-2">
            <button class="btn btn-sm btn-outline-primary play-pause-btn">
                <i class="bi bi-play"></i>
            </button>
            <div class="progress flex-grow-1" style="height: 5px;">
                <div class="progress-bar" role="progressbar" style="width: 0%"></div>
            </div>
            <span class="time-display">0:00 / 0:00</span>
            <button class="btn btn-sm btn-outline-secondary volume-btn">
                <i class="bi bi-volume-up"></i>
            </button>
            ${type === 'video' ? `
                <button class="btn btn-sm btn-outline-secondary fullscreen-btn">
                    <i class="bi bi-arrows-fullscreen"></i>
                </button>
            ` : ''}
        </div>
    `;
    
    $container.append(controlsHTML);
    
    const mediaElement = $mediaElement[0];
    const $controls = $container.find('.custom-media-controls');
    const $playPauseBtn = $controls.find('.play-pause-btn');
    const $progressBar = $controls.find('.progress-bar');
    const $progressContainer = $controls.find('.progress');
    const $timeDisplay = $controls.find('.time-display');
    const $volumeBtn = $controls.find('.volume-btn');
    const $fullscreenBtn = $controls.find('.fullscreen-btn');
    
    // Функция форматирования времени
    function formatTime(seconds) {
        const mins = Math.floor(seconds / 60);
        const secs = Math.floor(seconds % 60);
        return `${mins}:${secs < 10 ? '0' : ''}${secs}`;
    }
    
    // Обновление прогресса
    function updateProgress() {
        const percent = (mediaElement.currentTime / mediaElement.duration) * 100;
        $progressBar.css('width', percent + '%');
        $timeDisplay.text(`${formatTime(mediaElement.currentTime)} / ${formatTime(mediaElement.duration)}`);
    }
    
    // Переключение воспроизведения
    $playPauseBtn.click(function() {
        if (mediaElement.paused) {
            mediaElement.play();
            $playPauseBtn.html('<i class="bi bi-pause"></i>');
        } else {
            mediaElement.pause();
            $playPauseBtn.html('<i class="bi bi-play"></i>');
        }
    });
    
    // Клик по прогресс-бару
    $progressContainer.click(function(e) {
        const rect = this.getBoundingClientRect();
        const percent = (e.clientX - rect.left) / rect.width;
        mediaElement.currentTime = percent * mediaElement.duration;
    });
    
    // Обновление прогресса
    $mediaElement.on('timeupdate', updateProgress);
    $mediaElement.on('loadedmetadata', updateProgress);
    
    // Управление громкостью
    let isMuted = false;
    $volumeBtn.click(function() {
        isMuted = !isMuted;
        mediaElement.muted = isMuted;
        $volumeBtn.html(isMuted ? 
            '<i class="bi bi-volume-mute"></i>' : 
            '<i class="bi bi-volume-up"></i>');
    });
    
    // Полноэкранный режим для видео
    if ($fullscreenBtn.length) {
        $fullscreenBtn.click(function() {
            if (!document.fullscreenElement) {
                $container[0].requestFullscreen().catch(err => {
                    console.log(`Ошибка при переходе в полноэкранный режим: ${err.message}`);
                });
                $fullscreenBtn.html('<i class="bi bi-arrows-angle-contract"></i>');
            } else {
                document.exitFullscreen();
                $fullscreenBtn.html('<i class="bi bi-arrows-fullscreen"></i>');
            }
        });
    }
    
    // Обновление иконки при завершении воспроизведения
    $mediaElement.on('ended', function() {
        $playPauseBtn.html('<i class="bi bi-play"></i>');
    });
}

// 7. ИНТЕРАКТИВНЫЕ ПОДСКАЗКИ И УВЕДОМЛЕНИЯ С JQUERY
function initTooltips() {
    // Инициализация тултипов Bootstrap
    $('[data-bs-toggle="tooltip"]').tooltip();
    
    // Добавляем кастомные подсказки для сложных элементов
    $('.badge.bg-danger, .badge.bg-warning, .badge.bg-info, .badge.bg-secondary').each(function() {
        const $badge = $(this);
        
        $badge.hover(
            function() {
                const priority = $badge.text();
                let description = '';
                
                switch(priority) {
                    case 'Критический':
                        description = 'Блокирующая ошибка, требует немедленного исправления';
                        break;
                    case 'Высокий':
                        description = 'Важная ошибка, влияющая на основные функции';
                        break;
                    case 'Средний':
                        description = 'Ошибка, требующая исправления в ближайшее время';
                        break;
                    case 'Низкий':
                        description = 'Незначительная ошибка, исправление может быть отложено';
                        break;
                }
                
                if (description) {
                    showTooltip($badge, description);
                }
            },
            function() {
                hideTooltip();
            }
        );
    });
}

function showTooltip($element, text) {
    // Создаем тултип
    const $tooltip = $('<div>', {
        class: 'custom-tooltip',
        text: text,
        css: {
            position: 'absolute',
            background: 'rgba(0,0,0,0.8)',
            color: 'white',
            padding: '5px 10px',
            borderRadius: '4px',
            fontSize: '12px',
            zIndex: '1000',
            maxWidth: '200px'
        }
    });
    
    $('body').append($tooltip);
    
    // Позиционируем тултип
    const rect = $element[0].getBoundingClientRect();
    $tooltip.css({
        left: rect.left + 'px',
        top: (rect.top - $tooltip.outerHeight() - 5) + 'px'
    });
    
    // Сохраняем ссылку на тултип
    $element.data('tooltip', $tooltip);
}

function hideTooltip() {
    $('.custom-tooltip').remove();
}

// Уведомления с jQuery
function showNotification(message, type = 'info') {
    // Создаем уведомление
    const $notification = $('<div>', {
        class: `alert alert-${type} alert-dismissible fade show position-fixed`,
        css: {
            top: '20px',
            right: '20px',
            zIndex: '1050',
            minWidth: '300px',
            boxShadow: '0 4px 6px rgba(0,0,0,0.1)'
        },
        html: `${message}<button type="button" class="btn-close"></button>`
    });
    
    $('body').append($notification);
    
    // Закрытие по клику на кнопку
    $notification.find('.btn-close').click(function() {
        $notification.alert('close');
    });
    
    // Автоматически удаляем через 5 секунд
    setTimeout(() => {
        $notification.alert('close');
    }, 5000);
}

// 8. СИМУЛЯЦИЯ ОТПРАВКИ ФОРМЫ И ГЕНЕРАЦИЯ НОВОЙ СТРАНИЦЫ С JQUERY
function simulateFormSubmission($form) {
    // Показываем индикатор загрузки
    const $submitBtn = $form.find('button[type="submit"]');
    const originalText = $submitBtn.html();
    $submitBtn.html('<span class="spinner-border spinner-border-sm" role="status"></span> Отправка...');
    $submitBtn.prop('disabled', true);
    
    // Имитация задержки сети
    setTimeout(() => {
        // Показываем уведомление об успехе
        showNotification('Баг успешно создан! Перенаправление на страницу бага...', 'success');
        
        // Сбрасываем кнопку
        $submitBtn.html(originalText);
        $submitBtn.prop('disabled', false);
        
        // Генерируем новую страницу с деталями бага
        setTimeout(() => {
            generateBugPage();
        }, 1500);
    }, 2000);
}

function generateBugPage() {
    // Получаем данные из формы
    const bugTitle = $('#bugTitle').val();
    const bugDescription = $('#bugDescription').val();
    const bugProject = $('#bugProject').val();
    const bugPriority = $('#bugPriority').val();
    
    // Генерируем случайный ID бага
    const bugId = 'BUG-' + Math.floor(100 + Math.random() * 900);
    
    // Создаем новую страницу
    const newPageHTML = `
        <!DOCTYPE html>
        <html lang="ru">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>${bugId} - ${bugTitle}</title>
            <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0-alpha1/dist/css/bootstrap.min.css" rel="stylesheet">
            <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.10.0/font/bootstrap-icons.css">
            <link rel="stylesheet" href="style.css">
            <script src="https://code.jquery.com/jquery-3.6.0.min.js"></script>
            <script src="script-jquery.js"></script>
        </head>
        <body>
            <header class="bg-primary text-white py-3 shadow">
                <div class="container">
                    <div class="d-flex justify-content-between align-items-center">
                        <div>
                            <h1 class="h3 mb-0">BugTracker</h1>
                            <p class="mb-0 opacity-75">Система учета и отслеживания ошибок</p>
                        </div>
                        <div class="d-none d-md-block">
                            <span class="badge bg-light text-dark">${bugId}</span>
                        </div>
                    </div>
                </div>
            </header>
            
            <nav class="navbar navbar-expand-lg navbar-dark bg-dark">
                <div class="container">
                    <a class="navbar-brand" href="../index.html">BugTracker</a>
                </div>
            </nav>
            
            <main class="container my-4">
                <div class="row">
                    <div class="col-12">
                        <div class="card shadow-sm">
                            <div class="card-header bg-primary text-white d-flex justify-content-between align-items-center">
                                <h2 class="h4 mb-0">${bugId}: ${bugTitle}</h2>
                                <span class="badge bg-light text-dark">Создан только что</span>
                            </div>
                            <div class="card-body">
                                <div class="row mb-4">
                                    <div class="col-md-6">
                                        <h5 class="h6">Детали бага:</h5>
                                        <table class="table table-sm">
                                            <tr>
                                                <th>Проект:</th>
                                                <td>${$('#bugProject option:selected').text()}</td>
                                            </tr>
                                            <tr>
                                                <th>Приоритет:</th>
                                                <td><span class="badge bg-${bugPriority === 'critical' ? 'danger' : bugPriority === 'high' ? 'warning' : bugPriority === 'medium' ? 'info' : 'success'}">${$('#bugPriority option:selected').text()}</span></td>
                                            </tr>
                                            <tr>
                                                <th>Статус:</th>
                                                <td><span class="badge bg-danger">Открыт</span></td>
                                            </tr>
                                            <tr>
                                                <th>Создатель:</th>
                                                <td>Иванов А.</td>
                                            </tr>
                                            <tr>
                                                <th>Дата создания:</th>
                                                <td>${new Date().toLocaleDateString('ru-RU')}</td>
                                            </tr>
                                        </table>
                                    </div>
                                    <div class="col-md-6">
                                        <h5 class="h6">Действия:</h5>
                                        <div class="btn-group d-flex flex-wrap gap-2">
                                            <button class="btn btn-primary" onclick="changeBugStatus('${bugId}', 'in-progress')">
                                                <i class="bi bi-play-circle"></i> Взять в работу
                                            </button>
                                            <button class="btn btn-success" onclick="changeBugStatus('${bugId}', 'resolved')">
                                                <i class="bi bi-check-circle"></i> Исправить
                                            </button>
                                            <button class="btn btn-secondary" onclick="changeBugStatus('${bugId}', 'closed')">
                                                <i class="bi bi-x-circle"></i> Закрыть
                                            </button>
                                        </div>
                                    </div>
                                </div>
                                
                                <h5 class="h6">Описание:</h5>
                                <div class="card bg-light">
                                    <div class="card-body">
                                        ${bugDescription.replace(/\n/g, '<br>')}
                                    </div>
                                </div>
                                
                                <div class="mt-4">
                                    <a href="../bugs.html" class="btn btn-outline-primary">
                                        <i class="bi bi-arrow-left"></i> Вернуться к списку багов
                                    </a>
                                    <button class="btn btn-primary" onclick="window.print()">
                                        <i class="bi bi-printer"></i> Распечатать
                                    </button>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </main>
            
            <footer class="bg-dark text-white py-4 mt-5">
                <div class="container">
                    <p class="mb-0 text-center">&copy; 2023 BugTracker</p>
                </div>
            </footer>
            
            <script>
                function changeBugStatus(bugId, status) {
                    const statusMap = {
                        'in-progress': { class: 'bg-warning text-dark', text: 'В работе' },
                        'resolved': { class: 'bg-success', text: 'Исправлен' },
                        'closed': { class: 'bg-secondary', text: 'Закрыт' }
                    };
                    
                    const $statusBadge = $('table tr:nth-child(3) td .badge');
                    if ($statusBadge.length) {
                        $statusBadge.removeClass().addClass('badge ' + statusMap[status].class);
                        $statusBadge.text(statusMap[status].text);
                        
                        alert('Статус бага ' + bugId + ' изменен на "' + statusMap[status].text + '"');
                    }
                }
            </script>
        </body>
        </html>
    `;
    
    // Открываем новую страницу в новом окне
    const newWindow = window.open();
    newWindow.document.write(newPageHTML);
    newWindow.document.close();
}

// 9. СИСТЕМНЫЕ ФУНКЦИИ С JQUERY
function initSystemFunctions() {
    // Переключение темы
    $('#theme-toggle').click(function() {
        toggleDarkMode();
    });
    
    // Сохранение настроек формы
    $('input, select, textarea').on('change', function() {
        saveFormState();
    });
    
    // Инициализация аккордеонов
    $('.accordion-button').click(function() {
        const $accordion = $(this).closest('.accordion-item');
        $accordion.find('.accordion-collapse').collapse('toggle');
    });
    
    // Анимация карточек
    $('.card').hover(
        function() {
            $(this).addClass('shadow-lg').css('transform', 'translateY(-5px)');
        },
        function() {
            $(this).removeClass('shadow-lg').css('transform', 'translateY(0)');
        }
    );
}

function toggleDarkMode() {
    $('body').toggleClass('dark-mode');
    
    // Сохраняем настройку
    const isDarkMode = $('body').hasClass('dark-mode');
    window.bugTrackerState.darkMode = isDarkMode;
    localStorage.setItem('bugTrackerDarkMode', isDarkMode);
    
    // Показываем уведомление
    showNotification(`Темный режим ${isDarkMode ? 'включен' : 'выключен'}`, 'info');
}

function saveFormState() {
    const formData = {};
    $('input, select, textarea').each(function() {
        const $field = $(this);
        const fieldId = $field.attr('id');
        if (fieldId) {
            formData[fieldId] = $field.val();
        }
    });
    
    localStorage.setItem('bugTrackerFormState', JSON.stringify(formData));
}

function loadSavedSettings() {
    // Загружаем тему
    if (localStorage.getItem('bugTrackerDarkMode') === 'true') {
        $('body').addClass('dark-mode');
    }
    
    // Загружаем состояние формы
    const savedFormState = localStorage.getItem('bugTrackerFormState');
    if (savedFormState) {
        try {
            const formData = JSON.parse(savedFormState);
            $.each(formData, function(fieldId, value) {
                $('#' + fieldId).val(value);
            });
        } catch (e) {
            console.log('Ошибка загрузки состояния формы:', e);
        }
    }
}

// 10. ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
function performSearch(query) {
    // Показываем индикатор поиска
    const $searchBtn = $('#search-form button[type="submit"]');
    const originalText = $searchBtn.html();
    $searchBtn.html('<span class="spinner-border spinner-border-sm"></span> Поиск...');
    
    // Имитация поиска
    setTimeout(() => {
        $searchBtn.html(originalText);
        
        // Показываем результаты
        const $results = $('.search-results');
        if ($results.length) {
            $results.show();
            
            // Показываем уведомление
            showNotification(`Найдено 12 результатов по запросу: "${query}"`, 'info');
        }
    }, 1000);
}

// 11. АНИМАЦИИ И ЭФФЕКТЫ С JQUERY
function initAnimations() {
    // Плавная прокрутка к якорям
    $('a[href^="#"]').click(function(e) {
        e.preventDefault();
        const target = $(this).attr('href');
        if (target !== '#') {
            $('html, body').animate({
                scrollTop: $(target).offset().top - 70
            }, 500);
        }
    });
    
    // Анимация появления элементов при скролле
    $(window).scroll(function() {
        $('.fade-in-scroll').each(function() {
            const $element = $(this);
            const elementTop = $element.offset().top;
            const elementBottom = elementTop + $element.outerHeight();
            const viewportTop = $(window).scrollTop();
            const viewportBottom = viewportTop + $(window).height();
            
            if (elementBottom > viewportTop && elementTop < viewportBottom) {
                $element.addClass('visible');
            }
        });
    });
    
    // Инициализируем первый раз
    $(window).scroll();
}

// 12. ГЕНЕРАЦИЯ ОТЧЕТОВ С JQUERY
function generateReport(reportType) {
    showNotification(`Генерация отчета "${reportType}" начата...`, 'info');
    
    // Имитация генерации отчета
    setTimeout(() => {
        const reportData = {
            title: `Отчет: ${reportType}`,
            date: new Date().toLocaleDateString('ru-RU'),
            data: generateRandomReportData()
        };
        
        // Открываем отчет в новом окне
        openReportWindow(reportData);
    }, 2000);
}

function generateRandomReportData() {
    const statuses = ['Открыт', 'В работе', 'Исправлен', 'Закрыт'];
    const priorities = ['Критический', 'Высокий', 'Средний', 'Низкий'];
    const projects = ['Веб-сайт', 'Мобильное приложение', 'API', 'База данных'];
    
    return Array.from({length: 10}, (_, i) => ({
        id: `BUG-${700 + i}`,
        title: `Ошибка #${i + 1} в системе`,
        status: statuses[Math.floor(Math.random() * statuses.length)],
        priority: priorities[Math.floor(Math.random() * priorities.length)],
        project: projects[Math.floor(Math.random() * projects.length)],
        created: new Date(Date.now() - Math.random() * 30 * 24 * 60 * 60 * 1000).toLocaleDateString('ru-RU')
    }));
}

function openReportWindow(reportData) {
    const reportWindow = window.open('', '_blank');
    reportWindow.document.write(`
        <html>
        <head>
            <title>${reportData.title}</title>
            <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0-alpha1/dist/css/bootstrap.min.css" rel="stylesheet">
            <script src="https://code.jquery.com/jquery-3.6.0.min.js"></script>
            <style>
                @media print {
                    .no-print { display: none !important; }
                }
            </style>
        </head>
        <body>
            <div class="container mt-4">
                <div class="d-flex justify-content-between align-items-center mb-4 no-print">
                    <h1>${reportData.title}</h1>
                    <button onclick="window.print()" class="btn btn-primary">Печать</button>
                </div>
                
                <div class="card">
                    <div class="card-header">
                        <h2 class="h5 mb-0">Статистика багов</h2>
                        <small class="text-muted">Сгенерировано: ${reportData.date}</small>
                    </div>
                    <div class="card-body">
                        <table class="table">
                            <thead>
                                <tr>
                                    <th>ID</th>
                                    <th>Заголовок</th>
                                    <th>Статус</th>
                                    <th>Приоритет</th>
                                    <th>Проект</th>
                                    <th>Дата создания</th>
                                </tr>
                            </thead>
                            <tbody>
                                ${reportData.data.map(item => `
                                    <tr>
                                        <td>${item.id}</td>
                                        <td>${item.title}</td>
                                        <td><span class="badge bg-${getStatusColor(item.status)}">${item.status}</span></td>
                                        <td><span class="badge bg-${getPriorityColor(item.priority)}">${item.priority}</span></td>
                                        <td>${item.project}</td>
                                        <td>${item.created}</td>
                                    </tr>
                                `).join('')}
                            </tbody>
                        </table>
                    </div>
                </div>
                
                <div class="mt-4 text-center no-print">
                    <button onclick="window.close()" class="btn btn-secondary">Закрыть</button>
                </div>
            </div>
            
            <script>
                function getStatusColor(status) {
                    const colors = {
                        'Открыт': 'danger',
                        'В работе': 'warning',
                        'Исправлен': 'success',
                        'Закрыт': 'secondary'
                    };
                    return colors[status] || 'secondary';
                }
                
                function getPriorityColor(priority) {
                    const colors = {
                        'Критический': 'danger',
                        'Высокий': 'warning',
                        'Средний': 'info',
                        'Низкий': 'success'
                    };
                    return colors[priority] || 'secondary';
                }
            </script>
        </body>
        </html>
    `);
    reportWindow.document.close();
}

// Вспомогательная функция для парсинга дат
function parseDate(dateString) {
    const parts = dateString.split('.');
    if (parts.length === 3) {
        return new Date(parts[2], parts[1] - 1, parts[0]);
    }
    return null;
}

// Инициализация анимаций при загрузке
$(document).ready(function() {
    initAnimations();
});

async function logoutUser() {
        try {
            // Показываем подтверждение
            if (!confirm('Вы действительно хотите выйти из системы?')) {
                return;
            }

            // Отправляем запрос на выход
            const response = await fetch('/api/auth/logout', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                }
            });

            const data = await response.json();

            if (data.success) {
                // Показываем уведомление об успешном выходе
                showNotification(data.message || 'Выход выполнен успешно', 'success');

                // Редирект на страницу входа через 1 секунду
                setTimeout(() => {
                    window.location.href = '/login';
                }, 1000);
            } else {
                showNotification(data.error || 'Ошибка выхода', 'danger');
            }
        } catch (error) {
            console.error('Ошибка выхода:', error);
            showNotification('Ошибка соединения с сервером', 'danger');

            // Если произошла ошибка, все равно перенаправляем на страницу входа
            setTimeout(() => {
                window.location.href = '/login';
            }, 1500);
        }
    }