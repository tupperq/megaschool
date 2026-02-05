// API base URL
const API_BASE = '/api/v1';

// Текущий выбранный файл
let currentFile = null;
let currentImageData = null;

// Инициализация при загрузке страницы
document.addEventListener('DOMContentLoaded', function() {
    setupDropZone();
    setupFileInput();
});

// Переключение вкладок
function showTab(tabName) {
    // Скрываем все вкладки
    document.querySelectorAll('.tab-content').forEach(tab => {
        tab.classList.remove('active');
    });
    
    // Убираем активный класс с кнопок
    document.querySelectorAll('.tab-button').forEach(btn => {
        btn.classList.remove('active');
    });
    
    // Показываем нужную вкладку
    document.getElementById(tabName + '-tab').classList.add('active');
    
    // Активируем кнопку
    event.target.classList.add('active');
}

// Настройка drag & drop зоны
function setupDropZone() {
    const dropZone = document.getElementById('dropZone');
    
    dropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropZone.classList.add('drag-over');
    });
    
    dropZone.addEventListener('dragleave', () => {
        dropZone.classList.remove('drag-over');
    });
    
    dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropZone.classList.remove('drag-over');
        
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            handleFile(files[0]);
        }
    });
}

// Настройка выбора файла
function setupFileInput() {
    const fileInput = document.getElementById('fileInput');
    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            handleFile(e.target.files[0]);
        }
    });
}

// Обработка выбранного файла
function handleFile(file) {
    if (!file.type.startsWith('image/')) {
        alert('Пожалуйста, выберите изображение');
        return;
    }
    
    currentFile = file;
    
    // Показываем предпросмотр
    const reader = new FileReader();
    reader.onload = (e) => {
        currentImageData = e.target.result;
        document.getElementById('imagePreview').src = currentImageData;
        document.getElementById('previewSection').style.display = 'block';
    };
    reader.readAsDataURL(file);
}

// Анализ изображения
async function analyzeImage() {
    if (!currentImageData) {
        alert('Пожалуйста, выберите изображение');
        return;
    }
    
    const button = document.getElementById('analyzeButton');
    const loadingIndicator = document.getElementById('loadingIndicator');
    const results = document.getElementById('results');
    const errorMessage = document.getElementById('errorMessage');
    const resultsSection = document.getElementById('resultsSection');
    
    // Показываем раздел результатов и индикатор загрузки
    resultsSection.style.display = 'block';
    loadingIndicator.style.display = 'block';
    results.style.display = 'none';
    errorMessage.style.display = 'none';
    button.disabled = true;
    
    try {
        // Получаем опции
        const diagramType = document.getElementById('diagramType').value;
        
        // Отправляем запрос
        const response = await fetch(`${API_BASE}/diagram/analyze`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                image: currentImageData,
                options: {
                    diagram_type: diagramType,
                    include_graph: true,
                    detail_level: 'detailed'
                }
            })
        });
        
        const data = await response.json();
        
        if (data.status === 'success') {
            displayResults(data.data);
        } else {
            displayError(data.error?.message || 'Произошла ошибка при обработке');
        }
        
    } catch (error) {
        console.error('Error:', error);
        displayError('Ошибка соединения с сервером: ' + error.message);
    } finally {
        loadingIndicator.style.display = 'none';
        button.disabled = false;
    }
}

// Отображение результатов - нумерованный список шагов
function displayResults(data) {
    const results = document.getElementById('results');
    const description = document.getElementById('description');
    const metadata = document.getElementById('metadata');
    const steps = document.getElementById('steps');
    
    // Метаданные
    const metaData = data.metadata || {};
    metadata.innerHTML = `
        <div class="metadata-item">
            <div class="metadata-label">Время обработки</div>
            <div class="metadata-value">${metaData.processing_time?.toFixed(2) || 'N/A'} сек</div>
        </div>
        <div class="metadata-item">
            <div class="metadata-label">Шагов найдено</div>
            <div class="metadata-value">${data.steps_count || data.steps?.length || 0}</div>
        </div>
    `;
    
    // Нумерованный список шагов
    const stepsList = data.steps || [];
    if (stepsList.length > 0) {
        steps.innerHTML = stepsList.map((step, index) => `
            <div class="step-item">
                <span class="step-number">${index + 1}.</span>
                <span>${step}</span>
            </div>
        `).join('');
        
        // Показываем текстовую версию для копирования
        description.textContent = data.steps_text || stepsList.map((s, i) => `${i+1}. ${s}`).join('\n');
    } else {
        steps.innerHTML = '<p style="color: #666;">Шаги не распознаны. Попробуйте другое изображение.</p>';
        description.textContent = 'Текст с диаграммы не извлечён';
    }
    
    results.style.display = 'block';
}

// Отображение ошибки
function displayError(message) {
    const errorMessage = document.getElementById('errorMessage');
    errorMessage.textContent = message;
    errorMessage.style.display = 'block';
}

// Генерация диаграммы (обратная задача)
async function generateDiagram() {
    const description = document.getElementById('processDescription').value.trim();
    
    if (!description) {
        alert('Пожалуйста, введите описание процесса');
        return;
    }
    
    const format = document.getElementById('outputFormat').value;
    const diagramType = document.getElementById('genDiagramType').value;
    const resultsDiv = document.getElementById('generateResults');
    const generateBtn = event.target;
    
    // Показываем индикатор загрузки
    generateBtn.disabled = true;
    generateBtn.textContent = 'Генерация...';
    resultsDiv.style.display = 'none';
    
    try {
        const response = await fetch(`${API_BASE}/diagram/generate`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                description: description,
                format: format,
                diagram_type: diagramType
            })
        });
        
        const data = await response.json();
        
        if (data.status === 'success') {
            const code = data.data.diagram_code;
            document.getElementById('diagramCode').textContent = code;
            resultsDiv.style.display = 'block';
            
            // Показываем информацию о формате
            const formatInfo = document.getElementById('formatInfo');
            if (formatInfo) {
                formatInfo.textContent = `Формат: ${data.data.format}, Тип: ${data.data.diagram_type}`;
            }
        } else {
            alert('Ошибка: ' + (data.error?.message || 'Неизвестная ошибка'));
        }
        
    } catch (error) {
        console.error('Error:', error);
        alert('Ошибка соединения с сервером: ' + error.message);
    } finally {
        generateBtn.disabled = false;
        generateBtn.textContent = 'Генерировать диаграмму';
    }
}

// Копирование кода в буфер обмена
function copyToClipboard() {
    const code = document.getElementById('diagramCode').textContent;
    
    navigator.clipboard.writeText(code).then(() => {
        alert('Код скопирован в буфер обмена');
    }).catch(err => {
        console.error('Ошибка копирования:', err);
    });
}

// Копирование шагов в буфер обмена
function copySteps() {
    const text = document.getElementById('description').textContent;
    
    navigator.clipboard.writeText(text).then(() => {
        alert('Текст скопирован в буфер обмена');
    }).catch(err => {
        console.error('Ошибка копирования:', err);
    });
}

// Открыть код в Mermaid Live Editor
function openMermaidLive() {
    const code = document.getElementById('diagramCode').textContent;
    
    // Кодируем в base64 для URL
    const encoded = btoa(unescape(encodeURIComponent(code)));
    const url = `https://mermaid.live/edit#base64:${encoded}`;
    
    window.open(url, '_blank');
}
