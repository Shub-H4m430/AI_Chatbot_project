// Global Variables
let currentTheme = 'light';
let isVoiceRecognition = false;
let recognition = null;
let messageHistory = [];

// DOM Elements
const loadingScreen = document.getElementById('loadingScreen');
const mainContainer = document.getElementById('mainContainer');
const welcomeSection = document.getElementById('welcomeSection');
const messagesContainer = document.getElementById('messagesContainer');
const questionInput = document.getElementById('questionInput');
const sendBtn = document.getElementById('sendBtn');
const voiceBtn = document.getElementById('voiceBtn');
const clearChatBtn = document.getElementById('clearChat');
const toggleThemeBtn = document.getElementById('toggleTheme');
const helpBtn = document.getElementById('helpBtn');
const typingIndicator = document.getElementById('typingIndicator');
const charCount = document.getElementById('charCount');
const notification = document.getElementById('notification');

// Modals
const helpModal = document.getElementById('helpModal');
const examplesModal = document.getElementById('examplesModal');

// Initialize Application
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
    setupEventListeners();
    setupVoiceRecognition();
    loadUserPreferences();
});

// Initialize the application
function initializeApp() {
    // Simulate loading
    setTimeout(() => {
        loadingScreen.classList.add('hidden');
        setTimeout(() => {
            loadingScreen.style.display = 'none';
        }, 500);
    }, 2000);

    // Focus input
    setTimeout(() => {
        questionInput.focus();
    }, 2500);
}

// Setup Event Listeners
function setupEventListeners() {
    // Send message
    sendBtn.addEventListener('click', sendMessage);
    questionInput.addEventListener('keypress', handleKeyPress);
    
    // Voice recognition
    voiceBtn.addEventListener('click', toggleVoiceRecognition);
    
    // Header actions
    clearChatBtn.addEventListener('click', clearChat);
    toggleThemeBtn.addEventListener('click', toggleTheme);
    helpBtn.addEventListener('click', () => openModal(helpModal));
    
    // Character counter
    questionInput.addEventListener('input', updateCharacterCount);
    
    // Quick actions
    document.querySelectorAll('.quick-action').forEach(btn => {
        btn.addEventListener('click', handleQuickAction);
    });
    
    // Suggestion buttons
    document.querySelectorAll('.suggestion-btn').forEach(btn => {
        btn.addEventListener('click', handleSuggestionClick);
    });
    
    // Example cards
    document.querySelectorAll('.example-card').forEach(card => {
        card.addEventListener('click', handleExampleClick);
    });
    
    // Modal functionality
    setupModals();
    
    // Notification close
    const notificationClose = notification.querySelector('.notification-close');
    if (notificationClose) {
        notificationClose.addEventListener('click', hideNotification);
    }
    
    // Auto-hide notification
    setTimeout(() => {
        if (notification.classList.contains('show')) {
            hideNotification();
        }
    }, 5000);
}

// Handle key press events
function handleKeyPress(event) {
    if (event.key === 'Enter' && !event.shiftKey) {
        event.preventDefault();
        sendMessage();
    }
}

// Send message function
async function sendMessage() {
    const question = questionInput.value.trim();
    
    if (!question) {
        showNotification('Please enter a question', 'error');
        return;
    }
    
    if (question.length < 3) {
        showNotification('Question too short. Please be more specific.', 'error');
        return;
    }
    
    // Disable input
    setInputState(false);
    
    // Hide welcome section and show messages
    if (welcomeSection.style.display !== 'none') {
        welcomeSection.style.display = 'none';
        messagesContainer.classList.add('active');
    }
    
    // Add user message
    addMessage(question, 'user');
    
    // Clear input
    questionInput.value = '';
    updateCharacterCount();
    
    // Show typing indicator
    showTypingIndicator();
    
    try {
        // Send request to backend
        const response = await fetch('http://localhost:5000/ask', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ question: question })
        });
        
        const data = await response.json();
        
        // Hide typing indicator
        hideTypingIndicator();
        
        if (response.ok) {
            // Add bot response
            addMessage(formatResponse(data), 'bot', data);
            
            // Save to message history
            messageHistory.push({
                question: question,
                response: data,
                timestamp: new Date().toISOString()
            });
            
            // Save to localStorage
            saveMessageHistory();
            
        } else {
            // Handle error
            const errorMessage = data.error || 'Sorry, I encountered an error processing your request.';
            addMessage(errorMessage, 'bot', null, true);
        }
        
    } catch (error) {
        console.error('Error:', error);
        hideTypingIndicator();
        addMessage('Sorry, I\'m having trouble connecting to the server. Please check your connection and try again.', 'bot', null, true);
    }
    
    // Re-enable input
    setInputState(true);
    questionInput.focus();
}

// Add message to chat
function addMessage(content, sender, rawData = null, isError = false) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message message-${sender}`;
    
    const timestamp = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    
    if (sender === 'user') {
        messageDiv.innerHTML = `
            <div class="message-bubble user-bubble">
                <div class="message-content">${escapeHtml(content)}</div>
                <div class="message-time">${timestamp}</div>
            </div>
        `;
    } else {
        const avatarClass = isError ? 'error' : 'bot-avatar';
        const bubbleClass = isError ? 'bot-bubble error-message' : 'bot-bubble';
        
        messageDiv.innerHTML = `
            <div class="message-avatar ${avatarClass}">
                <i class="fas ${isError ? 'fa-exclamation-triangle' : 'fa-robot'}"></i>
            </div>
            <div class="message-bubble ${bubbleClass}">
                <div class="message-content">${content}</div>
                <div class="message-time">${timestamp}</div>
            </div>
        `;
    }
    
    messagesContainer.appendChild(messageDiv);
    
    // Smooth scroll to bottom
    setTimeout(() => {
        messagesContainer.scrollTo({
            top: messagesContainer.scrollHeight,
            behavior: 'smooth'
        });
    }, 100);
    
    // Add entrance animation
    messageDiv.classList.add('slide-in-up');
}

// Format response data
function formatResponse(data) {
    if (Array.isArray(data) && data.length > 0) {
        if (data.length === 1 && typeof data[0] === 'object') {
            // Single object response
            const item = data[0];
            const entries = Object.entries(item);
            if (entries.length === 1) {
                return `<strong>${entries[0][1]}</strong>`;
            } else {
                return entries.map(([key, value]) => `<strong>${key}:</strong> ${value}`).join('<br>');
            }
        } else {
            // Multiple items response
            const listItems = data.map(item => {
                if (typeof item === 'object') {
                    const entries = Object.entries(item);
                    if (entries.length === 1) {
                        return `<li class="response-item">
                            <i class="fas fa-check-circle"></i>
                            ${entries[0][1]}
                        </li>`;
                    } else {
                        const content = entries.map(([key, value]) => `<strong>${key}:</strong> ${value}`).join(', ');
                        return `<li class="response-item">
                            <i class="fas fa-info-circle"></i>
                            ${content}
                        </li>`;
                    }
                } else {
                    return `<li class="response-item">
                        <i class="fas fa-check-circle"></i>
                        ${item}
                    </li>`;
                }
            }).join('');
            
            return `<ul class="response-list">${listItems}</ul>`;
        }
    } else if (data && typeof data === 'object') {
        // Single object
        const entries = Object.entries(data);
        return entries.map(([key, value]) => `<strong>${key}:</strong> ${value}`).join('<br>');
    } else {
        // Fallback
        return JSON.stringify(data);
    }
}

// Typing indicator functions
function showTypingIndicator() {
    typingIndicator.classList.add('active');
    messagesContainer.scrollTo({
        top: messagesContainer.scrollHeight,
        behavior: 'smooth'
    });
}

function hideTypingIndicator() {
    typingIndicator.classList.remove('active');
}

// Input state management
function setInputState(enabled) {
    questionInput.disabled = !enabled;
    sendBtn.disabled = !enabled;
    voiceBtn.disabled = !enabled;
    
    if (enabled) {
        sendBtn.innerHTML = '<i class="fas fa-paper-plane"></i>';
        sendBtn.classList.remove('loading');
    } else {
        sendBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i>';
        sendBtn.classList.add('loading');
    }
}

// Character count update
function updateCharacterCount() {
    const count = questionInput.value.length;
    charCount.textContent = count;
    
    if (count > 400) {
        charCount.style.color = 'var(--error-color)';
    } else if (count > 300) {
        charCount.style.color = 'var(--warning-color)';
    } else {
        charCount.style.color = 'var(--text-muted)';
    }
}

// Handle suggestion clicks
function handleSuggestionClick(event) {
    const question = event.currentTarget.dataset.question;
    questionInput.value = question;
    sendMessage();
}

// Handle example clicks
function handleExampleClick(event) {
    const question = event.currentTarget.dataset.question;
    questionInput.value = question;
    closeModals();
    setTimeout(() => {
        sendMessage();
    }, 300);
}

// Handle quick actions
function handleQuickAction(event) {
    const action = event.currentTarget.dataset.action;
    
    switch (action) {
        case 'examples':
            openModal(examplesModal);
            break;
        case 'help':
            openModal(helpModal);
            break;
    }
}

// Clear chat function
function clearChat() {
    if (messageHistory.length === 0) {
        showNotification('Chat is already empty', 'info');
        return;
    }
    
    // Show confirmation
    if (confirm('Are you sure you want to clear the chat history?')) {
        messagesContainer.innerHTML = '';
        messagesContainer.classList.remove('active');
        welcomeSection.style.display = 'flex';
        messageHistory = [];
        localStorage.removeItem('chatbot_message_history');
        showNotification('Chat history cleared', 'success');
    }
}

// Theme toggle
function toggleTheme() {
    currentTheme = currentTheme === 'light' ? 'dark' : 'light';
    document.documentElement.setAttribute('data-theme', currentTheme);
    
    const icon = toggleThemeBtn.querySelector('i');
    if (currentTheme === 'dark') {
        icon.className = 'fas fa-sun';
        showNotification('Dark theme enabled', 'info');
    } else {
        icon.className = 'fas fa-moon';
        showNotification('Light theme enabled', 'info');
    }
    
    localStorage.setItem('chatbot_theme', currentTheme);
}

// Voice Recognition Setup
function setupVoiceRecognition() {
    if ('webkitSpeechRecognition' in window || 'SpeechRecognition' in window) {
        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        recognition = new SpeechRecognition();
        
        recognition.continuous = false;
        recognition.interimResults = false;
        recognition.lang = 'en-US';
        
        recognition.onstart = function() {
            isVoiceRecognition = true;
            voiceBtn.classList.add('active');
            voiceBtn.innerHTML = '<i class="fas fa-stop"></i>';
            showNotification('Listening... Speak now', 'info');
        };
        
        recognition.onresult = function(event) {
            const transcript = event.results[0][0].transcript;
            questionInput.value = transcript;
            updateCharacterCount();
            showNotification('Voice input captured', 'success');
        };
        
        recognition.onerror = function(event) {
            console.error('Speech recognition error:', event.error);
            showNotification('Voice recognition failed. Please try again.', 'error');
        };
        
        recognition.onend = function() {
            isVoiceRecognition = false;
            voiceBtn.classList.remove('active');
            voiceBtn.innerHTML = '<i class="fas fa-microphone"></i>';
        };
    } else {
        // Hide voice button if not supported
        voiceBtn.style.display = 'none';
    }
}

// Toggle voice recognition
function toggleVoiceRecognition() {
    if (!recognition) {
        showNotification('Voice recognition not supported in this browser', 'error');
        return;
    }
    
    if (isVoiceRecognition) {
        recognition.stop();
    } else {
        recognition.start();
    }
}

// Modal functions
function setupModals() {
    // Close modal when clicking outside
    document.addEventListener('click', function(event) {
        if (event.target.classList.contains('modal')) {
            closeModals();
        }
    });
    
    // Close modal buttons
    document.querySelectorAll('.modal-close').forEach(btn => {
        btn.addEventListener('click', closeModals);
    });
    
    // Escape key to close modals
    document.addEventListener('keydown', function(event) {
        if (event.key === 'Escape') {
            closeModals();
        }
    });
}

function openModal(modal) {
    closeModals(); // Close any open modals first
    modal.classList.add('active');
    document.body.style.overflow = 'hidden';
}

function closeModals() {
    document.querySelectorAll('.modal').forEach(modal => {
        modal.classList.remove('active');
    });
    document.body.style.overflow = '';
}

// Notification functions
function showNotification(message, type = 'info') {
    const iconMap = {
        success: 'fa-check-circle',
        error: 'fa-exclamation-circle',
        info: 'fa-info-circle',
        warning: 'fa-exclamation-triangle'
    };
    
    notification.className = `notification ${type} show`;
    notification.querySelector('.notification-icon').className = `notification-icon fas ${iconMap[type]}`;
    notification.querySelector('.notification-message').textContent = message;
    
    // Auto hide after 5 seconds
    setTimeout(() => {
        hideNotification();
    }, 5000);
}

function hideNotification() {
    notification.classList.remove('show');
}

// Message history management
function saveMessageHistory() {
    try {
        // Keep only last 50 messages to prevent localStorage bloat
        const historyToSave = messageHistory.slice(-50);
        localStorage.setItem('chatbot_message_history', JSON.stringify(historyToSave));
    } catch (error) {
        console.error('Failed to save message history:', error);
    }
}

function loadMessageHistory() {
    try {
        const saved = localStorage.getItem('chatbot_message_history');
        if (saved) {
            messageHistory = JSON.parse(saved);
            
            // Optionally restore chat messages on page load
            if (messageHistory.length > 0) {
                welcomeSection.style.display = 'none';
                messagesContainer.classList.add('active');
                
                messageHistory.forEach(msg => {
                    addMessage(msg.question, 'user');
                    addMessage(formatResponse(msg.response), 'bot', msg.response);
                });
            }
        }
    } catch (error) {
        console.error('Failed to load message history:', error);
        messageHistory = [];
    }
}

// Load user preferences
function loadUserPreferences() {
    // Load theme
    const savedTheme = localStorage.getItem('chatbot_theme');
    if (savedTheme) {
        currentTheme = savedTheme;
        document.documentElement.setAttribute('data-theme', currentTheme);
        
        const icon = toggleThemeBtn.querySelector('i');
        icon.className = currentTheme === 'dark' ? 'fas fa-sun' : 'fas fa-moon';
    }
    
    // Uncomment to restore chat history on page load
    // loadMessageHistory();
}

// Utility function to escape HTML
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Enhanced error handling
function handleApiError(error, response) {
    let errorMessage = 'An unexpected error occurred. Please try again.';
    
    if (response && response.status) {
        switch (response.status) {
            case 400:
                errorMessage = 'Invalid request. Please check your question and try again.';
                break;
            case 404:
                errorMessage = 'Service not found. Please check if the server is running.';
                break;
            case 500:
                errorMessage = 'Server error. Please try again later.';
                break;
            case 503:
                errorMessage = 'Service temporarily unavailable. Please try again later.';
                break;
            default:
                errorMessage = `Error ${response.status}: ${response.statusText || 'Unknown error'}`;
        }
    } else if (error.message) {
        if (error.message.includes('fetch')) {
            errorMessage = 'Unable to connect to the server. Please check your internet connection.';
        } else {
            errorMessage = error.message;
        }
    }
    
    return errorMessage;
}

// Auto-complete suggestions
const commonQuestions = [
    'list all faculty members',
    'who teaches software engineering',
    'who teaches data structures',
    'who teaches machine learning',
    'what is the email of Dr. Smith',
    'show all lab subjects',
    'what are the subjects taught on monday',
    'what are the subjects taught on tuesday',
    'what are the subjects taught on wednesday',
    'what are the subjects taught on thursday',
    'what are the subjects taught on friday',
    'how many credits is computer networks',
    'which faculty teaches lab sessions',
    'in which classroom database is taught'
];

// Setup auto-complete
function setupAutoComplete() {
    let currentSuggestionIndex = -1;
    let filteredSuggestions = [];
    
    // Create suggestions dropdown
    const suggestionsDiv = document.createElement('div');
    suggestionsDiv.className = 'auto-suggestions';
    suggestionsDiv.style.cssText = `
        position: absolute;
        top: 100%;
        left: 0;
        right: 0;
        background: var(--bg-primary);
        border: 1px solid var(--border-color);
        border-top: none;
        border-radius: 0 0 var(--border-radius) var(--border-radius);
        max-height: 200px;
        overflow-y: auto;
        z-index: 100;
        display: none;
        box-shadow: var(--shadow-medium);
    `;
    
    questionInput.parentElement.style.position = 'relative';
    questionInput.parentElement.appendChild(suggestionsDiv);
    
    // Input event listener for auto-complete
    questionInput.addEventListener('input', function() {
        const value = this.value.toLowerCase().trim();
        
        if (value.length < 2) {
            hideSuggestions();
            return;
        }
        
        filteredSuggestions = commonQuestions.filter(q => 
            q.toLowerCase().includes(value)
        ).slice(0, 5);
        
        if (filteredSuggestions.length > 0) {
            showSuggestions(filteredSuggestions);
        } else {
            hideSuggestions();
        }
    });
    
    // Keyboard navigation for suggestions
    questionInput.addEventListener('keydown', function(e) {
        if (suggestionsDiv.style.display === 'none') return;
        
        const suggestionItems = suggestionsDiv.querySelectorAll('.suggestion-item');
        
        switch(e.key) {
            case 'ArrowDown':
                e.preventDefault();
                currentSuggestionIndex = Math.min(currentSuggestionIndex + 1, suggestionItems.length - 1);
                updateSuggestionHighlight(suggestionItems);
                break;
                
            case 'ArrowUp':
                e.preventDefault();
                currentSuggestionIndex = Math.max(currentSuggestionIndex - 1, -1);
                updateSuggestionHighlight(suggestionItems);
                break;
                
            case 'Tab':
                if (currentSuggestionIndex >= 0) {
                    e.preventDefault();
                    selectSuggestion(filteredSuggestions[currentSuggestionIndex]);
                }
                break;
                
            case 'Escape':
                hideSuggestions();
                break;
        }
    });
    
    function showSuggestions(suggestions) {
        currentSuggestionIndex = -1;
        suggestionsDiv.innerHTML = suggestions.map(suggestion => `
            <div class="suggestion-item" style="
                padding: 0.75rem 1rem;
                cursor: pointer;
                transition: var(--transition);
                border-bottom: 1px solid var(--border-color);
            " data-suggestion="${suggestion}">
                <i class="fas fa-search" style="color: var(--text-muted); margin-right: 0.5rem;"></i>
                ${highlightMatch(suggestion, questionInput.value)}
            </div>
        `).join('');
        
        suggestionsDiv.style.display = 'block';
        
        // Add click listeners
        suggestionsDiv.querySelectorAll('.suggestion-item').forEach(item => {
            item.addEventListener('click', () => {
                selectSuggestion(item.dataset.suggestion);
            });
            
            item.addEventListener('mouseenter', () => {
                currentSuggestionIndex = Array.from(item.parentElement.children).indexOf(item);
                updateSuggestionHighlight(suggestionsDiv.querySelectorAll('.suggestion-item'));
            });
        });
    }
    
    function hideSuggestions() {
        suggestionsDiv.style.display = 'none';
        currentSuggestionIndex = -1;
    }
    
    function updateSuggestionHighlight(items) {
        items.forEach((item, index) => {
            if (index === currentSuggestionIndex) {
                item.style.background = 'var(--bg-secondary)';
                item.style.color = 'var(--primary-color)';
            } else {
                item.style.background = 'transparent';
                item.style.color = 'var(--text-primary)';
            }
        });
    }
    
    function selectSuggestion(suggestion) {
        questionInput.value = suggestion;
        hideSuggestions();
        questionInput.focus();
        updateCharacterCount();
    }
    
function highlightMatch(text, query) {
    if (!query) return text;
    // Escape special regex characters in the query
    const escapedQuery = query.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    const regex = new RegExp(`(${escapedQuery})`, 'gi');
    return text.replace(regex, '<strong style="color: var(--primary-color);">$1</strong>');
}
    
    // Hide suggestions when clicking outside
    document.addEventListener('click', function(e) {
        if (!questionInput.parentElement.contains(e.target)) {
            hideSuggestions();
        }
    });
}

// Performance optimization: Debounce function
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

// Enhanced send message with retry mechanism
const debouncedSendMessage = debounce(async function() {
    await sendMessageWithRetry();
}, 300);

async function sendMessageWithRetry(retries = 3) {
    const question = questionInput.value.trim();
    
    for (let attempt = 1; attempt <= retries; attempt++) {
        try {
            const response = await fetch('http://localhost:5000/ask', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ question: question }),
                timeout: 10000 // 10 second timeout
            });
            
            const data = await response.json();
            
            if (response.ok) {
                return { success: true, data };
            } else {
                throw new Error(data.error || `HTTP ${response.status}`);
            }
            
        } catch (error) {
            console.error(`Attempt ${attempt} failed:`, error);
            
            if (attempt === retries) {
                return { 
                    success: false, 
                    error: handleApiError(error, response) 
                };
            }
            
            // Wait before retrying (exponential backoff)
            await new Promise(resolve => setTimeout(resolve, Math.pow(2, attempt) * 1000));
        }
    }
}

// Connection status monitoring
let isOnline = navigator.onLine;
const connectionStatus = document.createElement('div');
connectionStatus.className = 'connection-status';
connectionStatus.style.cssText = `
    position: fixed;
    top: 10px;
    left: 50%;
    transform: translateX(-50%);
    background: var(--error-color);
    color: white;
    padding: 0.5rem 1rem;
    border-radius: var(--border-radius);
    font-size: 0.9rem;
    z-index: 1002;
    display: none;
    animation: slideInDown 0.3s ease-out;
`;
connectionStatus.innerHTML = '<i class="fas fa-wifi"></i> Connection lost. Please check your internet.';
document.body.appendChild(connectionStatus);

window.addEventListener('online', function() {
    isOnline = true;
    connectionStatus.style.display = 'none';
    showNotification('Connection restored', 'success');
});

window.addEventListener('offline', function() {
    isOnline = false;
    connectionStatus.style.display = 'block';
});

// Enhanced initialization with auto-complete
document.addEventListener('DOMContentLoaded', function() {
    setupAutoComplete();
});

// Export functions for external use (if needed)
window.ChatbotAPI = {
    sendMessage: sendMessage,
    clearChat: clearChat,
    toggleTheme: toggleTheme,
    showNotification: showNotification,
    addMessage: addMessage
};

// Service Worker registration for offline support (optional)
if ('serviceWorker' in navigator) {
    window.addEventListener('load', function() {
        navigator.serviceWorker.register('/service-worker.js')
            .then(function(registration) {
                console.log('ServiceWorker registration successful');
            }, function(err) {
                console.log('ServiceWorker registration failed: ', err);
            });
    });
}

// Add CSS for auto-suggestions dynamically
const autoCompleteStyles = document.createElement('style');
autoCompleteStyles.textContent = `
    .auto-suggestions {
        position: absolute;
        background: var(--bg-primary);
        border: 1px solid var(--border-color);
        border-radius: var(--border-radius);
        box-shadow: var(--shadow-medium);
        z-index: 100;
    }
    
    .suggestion-item:hover {
        background: var(--bg-secondary) !important;
        color: var(--primary-color) !important;
    }
    
    .suggestion-item:last-child {
        border-bottom: none;
    }
    
    .connection-status {
        animation: slideInDown 0.3s ease-out;
    }
    
    @keyframes slideInDown {
        from {
            opacity: 0;
            transform: translateX(-50%) translateY(-20px);
        }
        to {
            opacity: 1;
            transform: translateX(-50%) translateY(0);
        }
    }
    
    /* Loading animation for send button */
    .send-btn.loading {
        pointer-events: none;
    }
    
    .send-btn .fa-spinner {
        animation: spin 1s linear infinite;
    }
    
    /* Enhanced scrollbar for suggestions */
    .auto-suggestions::-webkit-scrollbar {
        width: 6px;
    }
    
    .auto-suggestions::-webkit-scrollbar-thumb {
        background: var(--text-muted);
        border-radius: 3px;
    }
    
    /* Mobile responsiveness for suggestions */
    @media (max-width: 768px) {
        .auto-suggestions {
            max-height: 150px;
            font-size: 0.9rem;
        }
        
        .suggestion-item {
            padding: 0.5rem 0.75rem !important;
        }
    }
`;

document.head.appendChild(autoCompleteStyles);