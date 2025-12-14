// API Configuration
let API_URL = 'http://localhost:8001';

// DOM Elements
const statusElement = document.getElementById('status');
const statusText = statusElement.querySelector('.status-text');
const directoryPathInput = document.getElementById('directoryPath');
const indexBtn = document.getElementById('indexBtn');
const indexingStatus = document.getElementById('indexingStatus');
const indexResult = document.getElementById('indexResult');
const showContextCheckbox = document.getElementById('showContext');
const apiUrlInput = document.getElementById('apiUrl');
const chatMessages = document.getElementById('chatMessages');
const chatInput = document.getElementById('chatInput');
const sendBtn = document.getElementById('sendBtn');
const clearChatBtn = document.getElementById('clearChat');

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    checkHealth();
    setupEventListeners();
    loadSettings();
});

// Event Listeners
function setupEventListeners() {
    indexBtn.addEventListener('click', indexCodebase);
    sendBtn.addEventListener('click', sendMessage);
    clearChatBtn.addEventListener('click', clearChat);
    
    chatInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });
    
    apiUrlInput.addEventListener('change', () => {
        API_URL = apiUrlInput.value;
        saveSettings();
        checkHealth();
    });
    
    // Example questions click handler
    document.addEventListener('click', (e) => {
        if (e.target.closest('.example-questions li')) {
            const question = e.target.textContent;
            chatInput.value = question;
            chatInput.focus();
        }
    });
}

// Settings Management
function saveSettings() {
    localStorage.setItem('depwiki_api_url', API_URL);
    localStorage.setItem('depwiki_show_context', showContextCheckbox.checked);
}

function loadSettings() {
    const savedApiUrl = localStorage.getItem('depwiki_api_url');
    const savedShowContext = localStorage.getItem('depwiki_show_context');
    
    if (savedApiUrl) {
        API_URL = savedApiUrl;
        apiUrlInput.value = savedApiUrl;
    }
    
    if (savedShowContext !== null) {
        showContextCheckbox.checked = savedShowContext === 'true';
    }
}

// Health Check
async function checkHealth() {
    try {
        const response = await fetch(`${API_URL}/health`);
        const data = await response.json();
        
        statusElement.className = 'status ' + data.status;
        statusText.textContent = data.rag_initialized && data.chroma_connected 
            ? 'System Ready' 
            : 'System Degraded';
    } catch (error) {
        statusElement.className = 'status error';
        statusText.textContent = 'Connection Error';
        console.error('Health check failed:', error);
    }
}

// Index Codebase
async function indexCodebase() {
    const directoryPath = directoryPathInput.value.trim();
    
    if (!directoryPath) {
        showIndexResult('Please enter a directory path', 'error');
        return;
    }
    
    // Show loading state
    indexBtn.disabled = true;
    indexingStatus.style.display = 'flex';
    indexResult.style.display = 'none';
    
    try {
        const response = await fetch(`${API_URL}/index`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ directory_path: directoryPath })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            showIndexResult(
                `✅ Successfully indexed ${data.processed_files} files (${data.total_chunks} chunks). Skipped: ${data.skipped_files}`,
                'success'
            );
            checkHealth(); // Update status
        } else {
            showIndexResult(`❌ Error: ${data.detail || 'Indexing failed'}`, 'error');
        }
    } catch (error) {
        showIndexResult(`❌ Error: ${error.message}`, 'error');
        console.error('Indexing error:', error);
    } finally {
        indexBtn.disabled = false;
        indexingStatus.style.display = 'none';
    }
}

function showIndexResult(message, type) {
    indexResult.textContent = message;
    indexResult.className = `index-result ${type}`;
    indexResult.style.display = 'block';
}

// Chat Functions
async function sendMessage() {
    const question = chatInput.value.trim();
    
    if (!question) return;
    
    // Clear input
    chatInput.value = '';
    chatInput.style.height = 'auto';
    
    // Remove welcome message if present
    const welcomeMessage = chatMessages.querySelector('.welcome-message');
    if (welcomeMessage) {
        welcomeMessage.remove();
    }
    
    // Add user message
    addMessage(question, 'user');
    
    // Add loading message
    const loadingId = addLoadingMessage();
    
    // Disable send button
    sendBtn.disabled = true;
    
    try {
        const response = await fetch(`${API_URL}/chat`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                question: question,
                show_context: showContextCheckbox.checked
            })
        });
        
        const data = await response.json();
        
        // Remove loading message
        removeLoadingMessage(loadingId);
        
        if (response.ok) {
            addMessage(data.answer, 'assistant', data.context);
        } else {
            addMessage(`Error: ${data.detail || 'Failed to get response'}`, 'assistant');
        }
    } catch (error) {
        removeLoadingMessage(loadingId);
        addMessage(`Error: ${error.message}`, 'assistant');
        console.error('Chat error:', error);
    } finally {
        sendBtn.disabled = false;
        chatInput.focus();
    }
}

function addMessage(content, role, context = null) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message message-${role}`;
    
    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';
    
    // Format content with markdown-like syntax
    const formattedContent = formatMessageContent(content);
    contentDiv.innerHTML = formattedContent;
    
    // Add context if available
    if (context && context.length > 0) {
        const contextDiv = createContextSection(context);
        contentDiv.appendChild(contextDiv);
    }
    
    messageDiv.appendChild(contentDiv);
    chatMessages.appendChild(messageDiv);
    
    // Scroll to bottom
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function formatMessageContent(content) {
    // Simple markdown-like formatting
    let formatted = content;
    
    // Code blocks
    formatted = formatted.replace(/```(\w+)?\n([\s\S]*?)```/g, (match, lang, code) => {
        return `<pre><code>${escapeHtml(code.trim())}</code></pre>`;
    });
    
    // Inline code
    formatted = formatted.replace(/`([^`]+)`/g, '<code>$1</code>');
    
    // Bold
    formatted = formatted.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
    
    // Line breaks
    formatted = formatted.replace(/\n/g, '<br>');
    
    return formatted;
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function createContextSection(context) {
    const contextDiv = document.createElement('div');
    contextDiv.className = 'message-context';
    
    const title = document.createElement('h4');
    title.textContent = `📄 Retrieved Context (${context.length} files)`;
    contextDiv.appendChild(title);
    
    context.forEach((item, index) => {
        const itemDiv = document.createElement('div');
        itemDiv.className = 'context-item';
        
        const header = document.createElement('div');
        header.className = 'context-item-header';
        header.innerHTML = `
            <span><strong>${item.file_path}</strong></span>
            <span>${item.language}</span>
        `;
        
        const contentDiv = document.createElement('div');
        contentDiv.className = 'context-item-content';
        contentDiv.textContent = item.content_preview;
        
        itemDiv.appendChild(header);
        itemDiv.appendChild(contentDiv);
        contextDiv.appendChild(itemDiv);
    });
    
    return contextDiv;
}

function addLoadingMessage() {
    const loadingId = 'loading-' + Date.now();
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message message-assistant';
    messageDiv.id = loadingId;
    
    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content message-loading';
    contentDiv.innerHTML = `
        <div class="spinner"></div>
        <span>Thinking...</span>
    `;
    
    messageDiv.appendChild(contentDiv);
    chatMessages.appendChild(messageDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;
    
    return loadingId;
}

function removeLoadingMessage(loadingId) {
    const loadingMessage = document.getElementById(loadingId);
    if (loadingMessage) {
        loadingMessage.remove();
    }
}

function clearChat() {
    chatMessages.innerHTML = `
        <div class="welcome-message">
            <h3>👋 Welcome to DepWiki!</h3>
            <p>Index a codebase using the sidebar, then ask questions about it.</p>
            <div class="example-questions">
                <p><strong>Example questions:</strong></p>
                <ul>
                    <li>How do I create an application?</li>
                    <li>What are the main components?</li>
                    <li>How do I run the examples?</li>
                </ul>
            </div>
        </div>
    `;
}

// Auto-resize textarea
chatInput.addEventListener('input', function() {
    this.style.height = 'auto';
    this.style.height = Math.min(this.scrollHeight, 200) + 'px';
});

// Periodic health check
setInterval(checkHealth, 30000); // Check every 30 seconds
