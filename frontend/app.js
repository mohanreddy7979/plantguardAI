/**
 * PlantGuard AI - Client Side Application Logic
 */

// Application State
const STATE = {
    user: null,
    token: null,
    selectedFile: null,
    diseases: [], // Local cache of disease library
    currentPrediction: null
};

// DOM Elements
const DOM = {
    // Screens
    authScreen: document.getElementById('auth-screen'),
    appContainer: document.getElementById('app-container'),
    toast: document.getElementById('toast'),
    toastIcon: document.getElementById('toast-icon'),
    toastMessage: document.getElementById('toast-message'),
    globalLoader: document.getElementById('global-loader'),
    loaderText: document.getElementById('loader-text'),
    
    // Auth Forms
    loginForm: document.getElementById('login-form'),
    signupForm: document.getElementById('signup-form'),
    toSignupBtn: document.getElementById('to-signup'),
    toLoginBtn: document.getElementById('to-login'),
    authSubtitle: document.getElementById('auth-subtitle'),
    
    // Navigation & Profiles
    navItems: document.querySelectorAll('.nav-item'),
    tabContents: document.querySelectorAll('.tab-content'),
    userNameDisplay: document.getElementById('user-name-display'),
    userAvatar: document.getElementById('user-avatar'),
    btnLogout: document.getElementById('btn-logout'),

    // Diagnosis Tab
    dropzone: document.getElementById('dropzone'),
    fileInput: document.getElementById('file-input'),
    dropzonePrompt: document.querySelector('.dropzone-prompt'),
    dropzonePreview: document.querySelector('.dropzone-preview'),
    imagePreview: document.getElementById('image-preview'),
    btnRemoveImage: document.getElementById('btn-remove-image'),
    btnAnalyze: document.getElementById('btn-analyze'),
    validationAlert: document.getElementById('validation-alert'),
    validationAlertText: document.getElementById('validation-alert-text'),
    blurVarVal: document.getElementById('blur-var-val'),
    
    resultsEmptyState: document.getElementById('results-empty-state'),
    resultsContent: document.getElementById('results-content'),
    resultDisease: document.getElementById('result-disease'),
    resultPlant: document.getElementById('result-plant-name'),
    resultSeverity: document.getElementById('result-severity'),
    resultOriginalImg: document.getElementById('result-original-img'),
    resultHeatmapImg: document.getElementById('result-heatmap-img'),
    heatmapCaption: document.getElementById('heatmap-caption'),
    toggleViewOriginal: document.getElementById('toggle-view-original'),
    toggleViewHeatmap: document.getElementById('toggle-view-heatmap'),
    resultConfidenceText: document.getElementById('result-confidence-text'),
    resultConfidenceBar: document.getElementById('result-confidence-bar'),
    resultSymptoms: document.getElementById('result-symptoms'),
    resultPrecautions: document.getElementById('result-precautions'),
    resultTreatments: document.getElementById('result-treatments'),
    altPredictionsList: document.getElementById('alt-predictions-list'),

    // Weather Tab
    weatherLocationInput: document.getElementById('weather-location-input'),
    btnFetchWeather: document.getElementById('btn-fetch-weather'),
    weatherAdvisoryCard: document.getElementById('weather-advisory-card'),
    weatherCity: document.getElementById('weather-city'),
    weatherApiSource: document.getElementById('weather-api-source'),
    weatherRiskBadge: document.getElementById('weather-risk-badge'),
    weatherTemp: document.getElementById('weather-temp'),
    weatherHumidity: document.getElementById('weather-humidity'),
    weatherCondition: document.getElementById('weather-condition'),
    weatherAdvisoryText: document.getElementById('weather-advisory-text'),
    weatherWarningsEmpty: document.getElementById('weather-warnings-empty'),
    weatherWarningsContent: document.getElementById('weather-warnings-content'),
    weatherDiseaseList: document.getElementById('weather-disease-list'),

    // Chatbot Tab
    chatMessages: document.getElementById('chat-messages'),
    chatTextInput: document.getElementById('chat-text-input'),
    chatInputForm: document.getElementById('chat-input-form'),
    btnClearChat: document.getElementById('btn-clear-chat'),
    queryChips: document.querySelectorAll('.chip-btn'),

    // Database Tab
    dbSearchInput: document.getElementById('db-search-input'),
    diseaseLibraryGrid: document.getElementById('disease-library-grid'),
    cropFilterChips: document.getElementById('crop-filter-chips'),

    // History Tab
    historyEmpty: document.getElementById('history-empty'),
    historyTableContainer: document.getElementById('history-table-container'),
    historyTableBody: document.getElementById('history-table-body')
};

// API Endpoint Prefixes
const API_BASE = '/api/v1';

// Initialize App
document.addEventListener('DOMContentLoaded', () => {
    checkSession();
    initNavigation();
    initAuthForms();
    initUploader();
    initAccordions();
    initResultToggles();
    initWeather();
    initChatbot();
    initDatabase();
});

// Toast notification helper
function showToast(message, type = 'info') {
    DOM.toastMessage.innerText = message;
    DOM.toast.className = `toast ${type}`;
    
    // Icon selection
    const iconClass = {
        success: 'fa-circle-check',
        error: 'fa-circle-xmark',
        warning: 'fa-triangle-exclamation',
        info: 'fa-circle-info'
    }[type] || 'fa-circle-info';
    
    DOM.toastIcon.className = `fa-solid ${iconClass}`;
    
    DOM.toast.classList.remove('hidden');
    setTimeout(() => {
        DOM.toast.classList.add('hidden');
    }, 4000);
}

// Loader helpers
function showLoader(text = 'Loading...') {
    DOM.loaderText.innerText = text;
    DOM.globalLoader.classList.remove('hidden');
}

function hideLoader() {
    DOM.globalLoader.classList.add('hidden');
}

// Session Check
function checkSession() {
    const token = localStorage.getItem('token');
    const userStr = localStorage.getItem('user');

    if (token && userStr) {
        try {
            STATE.token = token;
            STATE.user = JSON.parse(userStr);
            setupSessionUI();
        } catch (e) {
            clearSession();
        }
    } else {
        clearSession();
    }
}

function setupSessionUI() {
    DOM.authScreen.classList.add('hidden');
    DOM.appContainer.classList.remove('hidden');
    
    // Display Username and Avatar
    DOM.userNameDisplay.innerText = STATE.user.username || 'Farmer';
    DOM.userAvatar.innerText = (STATE.user.username || 'F').charAt(0).toUpperCase();
    
    // Pre-load data in background
    fetchDiseaseDatabase();
    fetchPredictionHistory();
    fetchWeatherRisk(DOM.weatherLocationInput.value || 'Hyderabad');
}

function clearSession() {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    STATE.token = null;
    STATE.user = null;
    
    DOM.authScreen.classList.remove('hidden');
    DOM.appContainer.classList.add('hidden');
    
    // Reset forms
    DOM.loginForm.reset();
    DOM.signupForm.reset();
}

function getAuthHeaders() {
    return {
        'Authorization': `Bearer ${STATE.token}`,
        'Content-Type': 'application/json'
    };
}

// Navigation & Tab Switching
function initNavigation() {
    DOM.navItems.forEach(btn => {
        btn.addEventListener('click', () => {
            const tabId = btn.getAttribute('data-tab');
            
            // Toggle nav item status
            DOM.navItems.forEach(n => n.classList.remove('active'));
            btn.classList.add('active');
            
            // Toggle tab display
            DOM.tabContents.forEach(content => {
                if (content.id === tabId) {
                    content.classList.add('active');
                } else {
                    content.classList.remove('active');
                }
            });

            // Specific Tab Activations
            if (tabId === 'tab-history') {
                fetchPredictionHistory();
            }
        });
    });

    DOM.btnLogout.addEventListener('click', () => {
        clearSession();
        showToast('Logged out successfully.', 'info');
    });
}

// Authentication Forms Logic
function initAuthForms() {
    // Switch to Signup
    DOM.toSignupBtn.addEventListener('click', () => {
        DOM.loginForm.classList.remove('active');
        DOM.loginForm.classList.add('hidden');
        DOM.signupForm.classList.remove('hidden');
        DOM.signupForm.classList.add('active');
        DOM.authSubtitle.innerText = 'Create an account to begin scanning crops for infections.';
    });

    // Switch to Login
    DOM.toLoginBtn.addEventListener('click', () => {
        DOM.signupForm.classList.remove('active');
        DOM.signupForm.classList.add('hidden');
        DOM.loginForm.classList.remove('hidden');
        DOM.loginForm.classList.add('active');
        DOM.authSubtitle.innerText = 'Sign in to diagnose crops and track plant health warnings.';
    });

    // Login Form Submit
    DOM.loginForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const email = document.getElementById('login-email').value;
        const password = document.getElementById('login-password').value;

        showLoader('Authenticating...');
        try {
            const response = await fetch(`${API_BASE}/auth/login`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ email, password })
            });

            const data = await response.json();
            if (!response.ok) {
                throw new Error(data.detail || 'Authentication failed.');
            }

            localStorage.setItem('token', data.access_token);
            localStorage.setItem('user', JSON.stringify(data.user));
            
            STATE.token = data.access_token;
            STATE.user = data.user;
            
            showToast(`Welcome back, ${data.user.username}!`, 'success');
            setupSessionUI();
        } catch (err) {
            showToast(err.message, 'error');
        } finally {
            hideLoader();
        }
    });

    // Signup Form Submit
    DOM.signupForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const username = document.getElementById('signup-username').value;
        const email = document.getElementById('signup-email').value;
        const password = document.getElementById('signup-password').value;

        showLoader('Creating Account...');
        try {
            const response = await fetch(`${API_BASE}/auth/signup`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ username, email, password })
            });

            const data = await response.json();
            if (!response.ok) {
                throw new Error(data.detail || 'Registration failed.');
            }

            localStorage.setItem('token', data.access_token);
            localStorage.setItem('user', JSON.stringify(data.user));
            
            STATE.token = data.access_token;
            STATE.user = data.user;
            
            showToast(`Account created! Welcome, ${data.user.username}!`, 'success');
            setupSessionUI();
        } catch (err) {
            showToast(err.message, 'error');
        } finally {
            hideLoader();
        }
    });
}

// Uploader (Drag-and-Drop) Panel
function initUploader() {
    // Click dropzone to open select file dialog
    DOM.dropzone.addEventListener('click', () => {
        if (!STATE.selectedFile) {
            DOM.fileInput.click();
        }
    });

    // Handle file selection
    DOM.fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            handleUploadedFile(e.target.files[0]);
        }
    });

    // Drag-over styling
    DOM.dropzone.addEventListener('dragover', (e) => {
        e.preventDefault();
        DOM.dropzone.classList.add('active');
    });

    DOM.dropzone.addEventListener('dragleave', () => {
        DOM.dropzone.classList.remove('active');
    });

    DOM.dropzone.addEventListener('drop', (e) => {
        e.preventDefault();
        DOM.dropzone.classList.remove('active');
        if (e.dataTransfer.files.length > 0) {
            handleUploadedFile(e.dataTransfer.files[0]);
        }
    });

    // Remove selected image
    DOM.btnRemoveImage.addEventListener('click', (e) => {
        e.stopPropagation(); // Avoid triggering file selection window
        resetUploader();
    });

    // Analyze leaf sample button click
    DOM.btnAnalyze.addEventListener('click', runDiagnosis);
}

function handleUploadedFile(file) {
    // Validate type
    if (!file.type.match('image.*')) {
        showToast('Please upload a valid image file (JPEG, PNG).', 'error');
        return;
    }
    
    // Validate size (5MB limit)
    if (file.size > 5 * 1024 * 1024) {
        showToast('Image size exceeds 5MB limit.', 'error');
        return;
    }

    STATE.selectedFile = file;
    
    // Render preview
    const reader = new FileReader();
    reader.onload = (e) => {
        DOM.imagePreview.src = e.target.result;
        DOM.dropzonePrompt.classList.add('hidden');
        DOM.dropzonePreview.classList.remove('hidden');
        DOM.btnAnalyze.removeAttribute('disabled');
    };
    reader.readAsDataURL(file);
}

function resetUploader() {
    STATE.selectedFile = null;
    DOM.fileInput.value = '';
    DOM.imagePreview.src = '';
    DOM.dropzonePrompt.classList.remove('hidden');
    DOM.dropzonePreview.classList.add('hidden');
    DOM.btnAnalyze.setAttribute('disabled', 'true');
    DOM.validationAlert.classList.add('hidden');
}

// Results Visualizer Image/Heatmap Toggles
function initResultToggles() {
    DOM.toggleViewOriginal.addEventListener('click', () => {
        DOM.toggleViewOriginal.classList.add('active');
        DOM.toggleViewHeatmap.classList.remove('active');
        DOM.resultOriginalImg.classList.remove('hidden');
        DOM.resultHeatmapImg.classList.add('hidden');
        DOM.heatmapCaption.classList.add('hidden');
    });

    DOM.toggleViewHeatmap.addEventListener('click', () => {
        DOM.toggleViewHeatmap.classList.add('active');
        DOM.toggleViewOriginal.classList.remove('active');
        DOM.resultHeatmapImg.classList.remove('hidden');
        DOM.resultOriginalImg.classList.add('hidden');
        DOM.heatmapCaption.classList.remove('hidden');
    });
}

// AI Diagnosis API Call
async function runDiagnosis() {
    if (!STATE.selectedFile) return;

    const formData = new FormData();
    formData.append('file', STATE.selectedFile);

    showLoader('Pre-processing image and performing inference...');
    try {
        const response = await fetch(`${API_BASE}/predict/image`, {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${STATE.token}`
                // Note: Don't set Content-Type header when uploading files; browser sets boundary parameter
            },
            body: formData
        });

        const data = await response.json();
        if (!response.ok) {
            throw new Error(data.detail || 'Inference engine failed to analyze image.');
        }

        renderPredictionResults(data);
        showToast('Diagnosis completed successfully!', 'success');
        
        // Refresh history log in background
        fetchPredictionHistory();
    } catch (err) {
        showToast(err.message, 'error');
    } finally {
        hideLoader();
    }
}

// Render Prediction Outcome to results container
function renderPredictionResults(data) {
    STATE.currentPrediction = data;

    // Display basic texts
    DOM.resultDisease.innerText = data.disease;
    DOM.resultPlant.innerText = data.plant;
    
    // Format Severity Badge
    DOM.resultSeverity.className = 'badge';
    if (data.severity.toLowerCase() === 'high') {
        DOM.resultSeverity.classList.add('danger');
        DOM.resultSeverity.innerText = 'High Severity';
    } else if (data.severity.toLowerCase() === 'medium') {
        DOM.resultSeverity.classList.add('warning');
        DOM.resultSeverity.innerText = 'Medium Severity';
    } else {
        DOM.resultSeverity.classList.add('success');
        DOM.resultSeverity.innerText = 'Low/Healthy';
    }

    // Load images (Original and Heatmap)
    // Prepend location host/port if path is relative /static/uploads/...
    const baseHost = window.location.origin;
    DOM.resultOriginalImg.src = data.image_url.startsWith('http') ? data.image_url : `${baseHost}${data.image_url}`;
    
    if (data.heatmap_url) {
        DOM.resultHeatmapImg.src = data.heatmap_url.startsWith('http') ? data.heatmap_url : `${baseHost}${data.heatmap_url}`;
        DOM.toggleViewHeatmap.style.display = 'block';
    } else {
        DOM.toggleViewHeatmap.style.display = 'none';
    }

    // Set toggle views to default (Original)
    DOM.toggleViewOriginal.click();

    // Confidence display
    const confidencePct = (data.confidence * 100).toFixed(1);
    DOM.resultConfidenceText.innerText = `${confidencePct}%`;
    DOM.resultConfidenceBar.style.width = `${confidencePct}%`;

    // Blur alert block
    if (data.is_blurry) {
        DOM.blurVarVal.innerText = data.blur_variance;
        DOM.validationAlert.classList.remove('hidden');
    } else {
        DOM.validationAlert.classList.add('hidden');
    }

    // Accordion lists
    populateBulletList(DOM.resultSymptoms, data.symptoms);
    populateBulletList(DOM.resultPrecautions, data.precautions);
    populateBulletList(DOM.resultTreatments, data.treatments);

    // Alternative matching predictions list
    DOM.altPredictionsList.innerHTML = '';
    if (data.top_predictions && data.top_predictions.length > 1) {
        // Show predictions other than the main one (rank > 0)
        data.top_predictions.slice(1, 4).forEach(pred => {
            const row = document.createElement('div');
            row.className = 'alt-pred-row';
            
            // Clean display
            const labelParts = pred.class_name.split('___');
            const cleanDisease = labelParts[1] ? labelParts[1].replace(/_/g, ' ') : pred.class_name;
            const displayName = cleanDisease.toLowerCase() === 'healthy' ? `${labelParts[0]} (Healthy)` : `${labelParts[0]} - ${cleanDisease}`;
            
            row.innerHTML = `
                <span>${displayName}</span>
                <span class="alt-pred-score">${(pred.confidence * 100).toFixed(1)}% Match</span>
            `;
            DOM.altPredictionsList.appendChild(row);
        });
    } else {
        DOM.altPredictionsList.innerHTML = '<div class="text-muted text-sm">No alternative matches calculated.</div>';
    }

    // Swap empty state view with results display
    DOM.resultsEmptyState.classList.add('hidden');
    DOM.resultsContent.classList.remove('hidden');
}

function populateBulletList(containerEl, itemsArray) {
    containerEl.innerHTML = '';
    if (itemsArray && itemsArray.length > 0) {
        itemsArray.forEach(text => {
            const li = document.createElement('li');
            li.innerText = text;
            containerEl.appendChild(li);
        });
    } else {
        containerEl.innerHTML = '<li>No specific items compiled.</li>';
    }
}

// Collapsible accordions inside prediction results
function initAccordions() {
    const items = document.querySelectorAll('.accordion-trigger');
    items.forEach(trigger => {
        trigger.addEventListener('click', () => {
            const item = trigger.parentNode;
            
            // Close other accordions in this layout
            const siblings = item.parentNode.querySelectorAll('.accordion-item');
            siblings.forEach(sib => {
                if (sib !== item) sib.classList.remove('active');
            });
            
            item.classList.toggle('active');
        });
    });
}

// Agro Weather Advisory API call
function initWeather() {
    DOM.btnFetchWeather.addEventListener('click', () => {
        const city = DOM.weatherLocationInput.value.trim();
        if (city) {
            fetchWeatherRisk(city);
        }
    });

    DOM.weatherLocationInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            const city = DOM.weatherLocationInput.value.trim();
            if (city) fetchWeatherRisk(city);
        }
    });
}

async function fetchWeatherRisk(location) {
    try {
        const response = await fetch(`${API_BASE}/weather/advisory?location=${encodeURIComponent(location)}`);
        const data = await response.json();
        
        if (!response.ok) {
            throw new Error(data.detail || 'Could not fetch weather data.');
        }

        // Render weather details
        DOM.weatherCity.innerText = data.location.split(' (')[0];
        DOM.weatherApiSource.innerText = data.location.includes('(') ? data.location.substring(data.location.indexOf('(') + 1, data.location.length - 1) : '';
        DOM.weatherTemp.innerText = `${data.temp_c.toFixed(1)}°C`;
        DOM.weatherHumidity.innerText = `${data.humidity}%`;
        DOM.weatherCondition.innerText = data.condition;
        DOM.weatherAdvisoryText.innerText = data.advisory;

        // Risk badge color formatting
        DOM.weatherRiskBadge.className = 'badge';
        const risk = data.risk_level.toLowerCase();
        if (risk === 'high') {
            DOM.weatherRiskBadge.classList.add('danger');
            DOM.weatherRiskBadge.innerText = 'High Risk';
        } else if (risk === 'medium') {
            DOM.weatherRiskBadge.classList.add('warning');
            DOM.weatherRiskBadge.innerText = 'Medium Risk';
        } else {
            DOM.weatherRiskBadge.classList.add('success');
            DOM.weatherRiskBadge.innerText = 'Low Risk';
        }

        // Render specific pathogen threats cards
        DOM.weatherDiseaseList.innerHTML = '';
        if (data.disease_warnings && data.disease_warnings.length > 0) {
            data.disease_warnings.forEach(diseaseName => {
                const card = document.createElement('div');
                card.className = 'weather-disease-card';
                card.innerHTML = `
                    <h5>${diseaseName}</h5>
                    <span class="badge danger">Watch Condition</span>
                `;
                
                // Add click support to load pathogen into database library lookup!
                card.addEventListener('click', () => {
                    // Switch to database tab and search this pathogen
                    const dbTabBtn = document.querySelector('[data-tab="tab-database"]');
                    if (dbTabBtn) {
                        dbTabBtn.click();
                        DOM.dbSearchInput.value = diseaseName;
                        filterDiseaseDatabase();
                    }
                });
                
                DOM.weatherDiseaseList.appendChild(card);
            });
            DOM.weatherWarningsEmpty.classList.add('hidden');
            DOM.weatherWarningsContent.classList.remove('hidden');
        } else {
            DOM.weatherWarningsEmpty.innerHTML = `
                <i class="fa-solid fa-umbrella-beach"></i>
                <h4>Optimal Farming Weather</h4>
                <p>No agricultural pathogen threats detected for current environmental humidity.</p>
            `;
            DOM.weatherWarningsEmpty.classList.remove('hidden');
            DOM.weatherWarningsContent.classList.add('hidden');
        }

        DOM.weatherAdvisoryCard.classList.remove('hidden');
    } catch (err) {
        showToast(err.message, 'error');
    }
}

// AI Care Chatbot Screen
function initChatbot() {
    DOM.chatInputForm.addEventListener('submit', (e) => {
        e.preventDefault();
        const text = DOM.chatTextInput.value.trim();
        if (!text) return;
        
        submitChatQuestion(text);
        DOM.chatTextInput.value = '';
    });

    // Chips clicks
    DOM.queryChips.forEach(chip => {
        chip.addEventListener('click', () => {
            const query = chip.getAttribute('data-query');
            submitChatQuestion(query);
        });
    });

    // Clear conversations
    DOM.btnClearChat.addEventListener('click', () => {
        DOM.chatMessages.innerHTML = `
            <div class="message system">
                <div class="message-bubble">
                    Hello! I'm your AI Plant Care Advisor. Ask me anything about crop diseases (e.g. <em>blight</em>, <em>rust</em>, <em>rice blast</em>) or agricultural practices.
                </div>
            </div>
        `;
        showToast('Chat history cleared.', 'info');
    });
}

async function submitChatQuestion(questionText) {
    // Append User message bubble
    appendChatMessage(questionText, 'user');

    // Show temporary typing status bubble
    const typingBubble = document.createElement('div');
    typingBubble.className = 'message system typing';
    typingBubble.innerHTML = `
        <div class="message-bubble">
            <span class="spinner" style="width: 15px; height: 15px; border-width: 2px; display: inline-block;"></span> <em>Thinking...</em>
        </div>
    `;
    DOM.chatMessages.appendChild(typingBubble);
    scrollChatBottom();

    try {
        const response = await fetch(`${API_BASE}/chatbot/ask`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ question: questionText })
        });

        const data = await response.json();
        typingBubble.remove(); // Remove typing block

        if (!response.ok) {
            throw new Error(data.detail || 'Failed to communicate with care agent.');
        }

        // Render reply
        appendChatMessage(data.answer, 'system');
    } catch (err) {
        typingBubble.remove();
        appendChatMessage(`Sorry, I met an error: ${err.message}`, 'system');
    }
}

function appendChatMessage(text, sender) {
    const bubble = document.createElement('div');
    bubble.className = `message ${sender}`;
    
    // Replace markdown bold tags *word* with em or strong for styling if present
    const formattedText = text.replace(/\*(.*?)\*/g, '<strong>$1</strong>');
    
    bubble.innerHTML = `<div class="message-bubble">${formattedText}</div>`;
    DOM.chatMessages.appendChild(bubble);
    scrollChatBottom();
}

function scrollChatBottom() {
    DOM.chatMessages.scrollTop = DOM.chatMessages.scrollHeight;
}

// Disease Database Library Search
function initDatabase() {
    DOM.dbSearchInput.addEventListener('input', filterDiseaseDatabase);
    
    // Filter chips click handling
    DOM.cropFilterChips.addEventListener('click', (e) => {
        if (e.target.classList.contains('filter-chip')) {
            const chips = DOM.cropFilterChips.querySelectorAll('.filter-chip');
            chips.forEach(c => c.classList.remove('active'));
            e.target.classList.add('active');
            filterDiseaseDatabase();
        }
    });
}

async function fetchDiseaseDatabase() {
    try {
        const response = await fetch(`${API_BASE}/diseases?limit=100`);
        const data = await response.json();
        
        if (response.ok) {
            STATE.diseases = data;
            renderDiseaseLibrary(data);
        }
    } catch (e) {
        console.error('Error fetching disease library database: ', e);
    }
}

function renderDiseaseLibrary(items) {
    DOM.diseaseLibraryGrid.innerHTML = '';
    
    if (!items || items.length === 0) {
        DOM.diseaseLibraryGrid.innerHTML = `
            <div class="results-empty-state" style="grid-column: 1/-1;">
                <i class="fa-solid fa-folder-open"></i>
                <h4>Library Empty</h4>
                <p>No plant disease definitions matched your query.</p>
            </div>
        `;
        return;
    }

    items.forEach(info => {
        const card = document.createElement('div');
        card.className = 'disease-card glass';
        
        // Render symptoms list
        const symHtml = info.symptoms.slice(0, 2).map(s => `<li>${s}</li>`).join('');
        const treatHtml = info.treatments.slice(0, 1).map(t => `<li>${t}</li>`).join('');

        card.innerHTML = `
            <div class="disease-card-header">
                <h4>${info.disease}</h4>
                <span>${info.plant}</span>
            </div>
            <p>${info.description}</p>
            <div class="disease-card-details">
                <div>
                    <strong>Key Symptoms:</strong>
                    <ul class="bullet-list mt-1" style="font-size: 0.75rem;">${symHtml || '<li>Information missing</li>'}</ul>
                </div>
                <div class="mt-2">
                    <strong>Treatment:</strong>
                    <ul class="bullet-list mt-1" style="font-size: 0.75rem;">${treatHtml || '<li>Consult agronomist</li>'}</ul>
                </div>
            </div>
        `;

        DOM.diseaseLibraryGrid.appendChild(card);
    });
}

function filterDiseaseDatabase() {
    const searchVal = DOM.dbSearchInput.value.toLowerCase().trim();
    const activeChip = DOM.cropFilterChips.querySelector('.filter-chip.active');
    const cropFilter = activeChip ? activeChip.getAttribute('data-crop').toLowerCase() : 'all';

    const filtered = STATE.diseases.filter(item => {
        // Apply Crop Filter Chip
        if (cropFilter !== 'all') {
            if (item.plant.toLowerCase() !== cropFilter) return false;
        }
        
        // Apply Text Search Filter
        if (searchVal) {
            const inPlant = item.plant.toLowerCase().includes(searchVal);
            const inDisease = item.disease.toLowerCase().includes(searchVal);
            const inDesc = item.description.toLowerCase().includes(searchVal);
            return inPlant || inDisease || inDesc;
        }

        return true;
    });

    renderDiseaseLibrary(filtered);
}

// User History Logs
async function fetchPredictionHistory() {
    try {
        const response = await fetch(`${API_BASE}/predict/history?limit=30`, {
            headers: getAuthHeaders()
        });

        const data = await response.json();
        if (!response.ok) {
            throw new Error(data.detail || 'Could not fetch diagnostics log.');
        }

        renderPredictionHistory(data);
    } catch (err) {
        console.error('History fetch error: ', err);
    }
}

function renderPredictionHistory(records) {
    DOM.historyTableBody.innerHTML = '';

    if (!records || records.length === 0) {
        DOM.historyEmpty.classList.remove('hidden');
        DOM.historyTableContainer.classList.add('hidden');
        return;
    }

    records.forEach(rec => {
        const row = document.createElement('tr');
        
        // Date Formatter
        const date = new Date(rec.timestamp);
        const dateStr = date.toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' });
        const timeStr = date.toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' });

        // Score format
        const scoreVal = (rec.confidence * 100).toFixed(0);
        
        // Image thumbnail path formatting
        const baseHost = window.location.origin;
        const fullImgUrl = rec.image_url.startsWith('http') ? rec.image_url : `${baseHost}${rec.image_url}`;

        // Severity Color formatting
        let severityBadge = '';
        if (rec.severity.toLowerCase() === 'high') {
            severityBadge = '<span class="badge danger">High</span>';
        } else if (rec.severity.toLowerCase() === 'medium') {
            severityBadge = '<span class="badge warning">Medium</span>';
        } else {
            severityBadge = '<span class="badge success">Low</span>';
        }

        row.innerHTML = `
            <td>
                <div style="font-weight: 700; color: white;">${dateStr}</div>
                <div style="font-size: 0.75rem; color: var(--text-muted); margin-top: 2px;">${timeStr}</div>
            </td>
            <td>
                <div class="history-img-thumb">
                    <img src="${fullImgUrl}" alt="Thumbnail">
                </div>
            </td>
            <td><strong>${rec.plant}</strong></td>
            <td>${rec.disease}</td>
            <td><strong style="color: var(--primary);">${scoreVal}%</strong></td>
            <td>${severityBadge}</td>
            <td>
                <button class="btn btn-primary btn-small btn-load-report">Load Report</button>
            </td>
        `;

        // Event listener to reload history record back into Dashboard
        row.querySelector('.btn-load-report').addEventListener('click', () => {
            loadHistoricalReport(rec);
        });

        DOM.historyTableBody.appendChild(row);
    });

    DOM.historyEmpty.classList.add('hidden');
    DOM.historyTableContainer.classList.remove('hidden');
}

// Load a historical prediction back to active panel view
async function loadHistoricalReport(rec) {
    showLoader('Loading history log details...');
    
    // Look for disease details inside local library list
    let matchedDisease = STATE.diseases.find(d => {
        return d.plant.toLowerCase() === rec.plant.toLowerCase() && 
               d.disease.toLowerCase() === rec.disease.toLowerCase();
    });

    // Fallback info if cache missing
    let symptoms = ["Spots on leaves", "Discoloration"];
    let precautions = ["Keep plant isolated", "Prune affected leaves"];
    let treatments = ["Consult local agronomist", "Apply general organic fungicide"];

    if (matchedDisease) {
        symptoms = matchedDisease.symptoms;
        precautions = matchedDisease.precautions;
        treatments = matchedDisease.treatments;
    } else {
        // Try fetching specifically from endpoint
        try {
            const res = await fetch(`${API_BASE}/diseases/${encodeURIComponent(rec.plant)}/${encodeURIComponent(rec.disease)}`);
            if (res.ok) {
                const detail = await res.json();
                symptoms = detail.symptoms;
                precautions = detail.precautions;
                treatments = detail.treatments;
            }
        } catch (e) {
            console.warn('Metadata lookup failed for historical row: ', e);
        }
    }

    const mockPredictResponse = {
        success: true,
        plant: rec.plant,
        disease: rec.disease,
        confidence: rec.confidence,
        severity: rec.severity,
        symptoms: symptoms,
        precautions: precautions,
        treatments: treatments,
        image_url: rec.image_url,
        heatmap_url: rec.heatmap_url,
        is_blurry: false,
        blur_variance: 0.0,
        top_predictions: [{ class_name: `${rec.plant}___${rec.disease.replace(/\s+/g, '_')}`, confidence: rec.confidence }]
    };

    renderPredictionResults(mockPredictResponse);
    hideLoader();

    // Switch view back to Diagnosis tab
    const diagTabBtn = document.querySelector('[data-tab="tab-diagnosis"]');
    if (diagTabBtn) diagTabBtn.click();
    showToast('Loaded diagnostic history report!', 'success');
}
