/**
 * Main Application Logic for Real-Time AI Voice Chat
 * Handles UI interactions, WebSocket communication, and audio processing
 */

class VoiceChatApp {
    constructor() {
        // WebSocket connection
        this.websocket = null;
        this.isConnected = false;
        
        // Audio processor
        this.audioProcessor = null;
        
        // UI elements
        this.elements = {};
        
        // State
        this.isActive = false;
        this.isAISpeaking = false;
        this.conversationHistory = [];
        
        // Settings
        this.settings = {
            sensitivity: 0.01,
            silenceDuration: 1.0,
            autoScroll: true
        };
        
        // Voice visualization
        this.voiceCanvas = null;
        this.voiceCtx = null;
        this.animationFrame = null;
        
        this.initialize();
    }
    
    async initialize() {
        try {
            console.log('Initializing Voice Chat App...');
            
            // Get UI elements
            this.getUIElements();
            
            // Setup event listeners
            this.setupEventListeners();
            
            // Initialize voice visualization
            this.initializeVoiceVisualization();
            
            // Load settings
            this.loadSettings();
            
            // Check browser compatibility
            this.checkCompatibility();
            
            console.log('Voice Chat App initialized successfully');
            
        } catch (error) {
            console.error('Failed to initialize app:', error);
            this.showError('Failed to initialize application: ' + error.message);
        }
    }
    
    getUIElements() {
        this.elements = {
            // Status elements
            connectionStatus: document.getElementById('connection-status'),
            micStatus: document.getElementById('mic-status'),
            aiStatus: document.getElementById('ai-status'),
            
            // Control buttons
            startBtn: document.getElementById('start-btn'),
            stopBtn: document.getElementById('stop-btn'),
            interruptBtn: document.getElementById('interrupt-btn'),
            clearBtn: document.getElementById('clear-btn'),
            
            // Transcript
            transcript: document.getElementById('transcript'),
            
            // Voice visualization
            voiceCanvas: document.getElementById('voice-canvas'),
            voiceLevel: document.getElementById('voice-level'),
            
            // Settings
            sensitivity: document.getElementById('sensitivity'),
            sensitivityValue: document.getElementById('sensitivity-value'),
            silenceDuration: document.getElementById('silence-duration'),
            silenceDurationValue: document.getElementById('silence-duration-value'),
            autoScroll: document.getElementById('auto-scroll')
        };
    }
    
    setupEventListeners() {
        // Control buttons
        this.elements.startBtn.addEventListener('click', () => this.startConversation());
        this.elements.stopBtn.addEventListener('click', () => this.stopConversation());
        this.elements.interruptBtn.addEventListener('click', () => this.interruptAI());
        this.elements.clearBtn.addEventListener('click', () => this.clearHistory());
        
        // Settings
        this.elements.sensitivity.addEventListener('input', (e) => {
            this.settings.sensitivity = parseFloat(e.target.value);
            this.elements.sensitivityValue.textContent = e.target.value;
            this.saveSettings();
        });
        
        this.elements.silenceDuration.addEventListener('input', (e) => {
            this.settings.silenceDuration = parseFloat(e.target.value);
            this.elements.silenceDurationValue.textContent = e.target.value;
            this.saveSettings();
        });
        
        this.elements.autoScroll.addEventListener('change', (e) => {
            this.settings.autoScroll = e.target.checked;
            this.saveSettings();
        });
        
        // Window events
        window.addEventListener('beforeunload', () => this.cleanup());
        
        // Keyboard shortcuts
        document.addEventListener('keydown', (e) => {
            if (e.ctrlKey || e.metaKey) {
                switch (e.key) {
                    case ' ':
                        e.preventDefault();
                        if (this.isActive) {
                            this.interruptAI();
                        } else {
                            this.startConversation();
                        }
                        break;
                    case 'Enter':
                        e.preventDefault();
                        if (this.isActive) {
                            this.stopConversation();
                        } else {
                            this.startConversation();
                        }
                        break;
                }
            }
        });
    }
    
    initializeVoiceVisualization() {
        this.voiceCanvas = this.elements.voiceCanvas;
        this.voiceCtx = this.voiceCanvas.getContext('2d');
        
        // Start visualization animation
        this.animateVoiceVisualization();
    }
    
    animateVoiceVisualization() {
        const draw = () => {
            const width = this.voiceCanvas.width;
            const height = this.voiceCanvas.height;
            
            // Clear canvas
            this.voiceCtx.clearRect(0, 0, width, height);
            
            if (this.audioProcessor) {
                const audioLevel = this.audioProcessor.getAudioLevel();
                
                // Update level indicator
                const levelPercent = Math.min(audioLevel * 100, 100);
                this.elements.voiceLevel.style.width = levelPercent + '%';
                
                // Draw waveform visualization
                this.drawWaveform(audioLevel);
            }
            
            this.animationFrame = requestAnimationFrame(draw);
        };
        
        draw();
    }
    
    drawWaveform(audioLevel) {
        const width = this.voiceCanvas.width;
        const height = this.voiceCanvas.height;
        const centerY = height / 2;
        
        this.voiceCtx.strokeStyle = this.isActive ? '#007bff' : '#6c757d';
        this.voiceCtx.lineWidth = 2;
        this.voiceCtx.beginPath();
        
        // Draw animated waveform based on audio level
        const amplitude = audioLevel * centerY * 0.8;
        const frequency = 0.02;
        const time = Date.now() * 0.001;
        
        for (let x = 0; x < width; x++) {
            const y = centerY + Math.sin(x * frequency + time * 3) * amplitude * Math.sin(x * 0.01);
            
            if (x === 0) {
                this.voiceCtx.moveTo(x, y);
            } else {
                this.voiceCtx.lineTo(x, y);
            }
        }
        
        this.voiceCtx.stroke();
        
        // Add glow effect when active
        if (this.isActive && audioLevel > 0.1) {
            this.voiceCtx.shadowColor = '#007bff';
            this.voiceCtx.shadowBlur = 10;
            this.voiceCtx.stroke();
            this.voiceCtx.shadowBlur = 0;
        }
    }
    
    async startConversation() {
        try {
            console.log('Starting conversation...');
            
            // Initialize audio processor
            if (!this.audioProcessor) {
                this.audioProcessor = new AudioProcessor();
                await this.audioProcessor.initialize();
                
                // Set up audio callbacks
                this.audioProcessor.onAudioData = (audioData) => {
                    if (this.websocket && this.websocket.readyState === WebSocket.OPEN) {
                        this.websocket.send(audioData);
                    }
                };
            }
            
            // Connect to WebSocket
            await this.connectWebSocket();
            
            // Start audio recording
            await this.audioProcessor.startRecording();
            
            // Update state and UI
            this.isActive = true;
            this.updateUI();
            
            this.addTranscriptItem('system', 'Conversation started. Speak naturally!');
            
        } catch (error) {
            console.error('Failed to start conversation:', error);
            this.showError('Failed to start conversation: ' + error.message);
        }
    }
    
    async stopConversation() {
        try {
            console.log('Stopping conversation...');
            
            // Stop audio recording
            if (this.audioProcessor) {
                this.audioProcessor.stopRecording();
            }
            
            // Disconnect WebSocket
            this.disconnectWebSocket();
            
            // Update state and UI
            this.isActive = false;
            this.isAISpeaking = false;
            this.updateUI();
            
            this.addTranscriptItem('system', 'Conversation stopped.');
            
        } catch (error) {
            console.error('Failed to stop conversation:', error);
        }
    }
    
    async connectWebSocket() {
        return new Promise((resolve, reject) => {
            try {
                const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
                const wsUrl = `${protocol}//${window.location.host}/ws`;
                
                this.websocket = new WebSocket(wsUrl);
                
                this.websocket.onopen = () => {
                    console.log('WebSocket connected');
                    this.isConnected = true;
                    this.updateConnectionStatus();
                    resolve();
                };
                
                this.websocket.onmessage = (event) => {
                    this.handleWebSocketMessage(event);
                };
                
                this.websocket.onclose = () => {
                    console.log('WebSocket disconnected');
                    this.isConnected = false;
                    this.updateConnectionStatus();
                };
                
                this.websocket.onerror = (error) => {
                    console.error('WebSocket error:', error);
                    reject(error);
                };
                
                // Timeout after 5 seconds
                setTimeout(() => {
                    if (!this.isConnected) {
                        reject(new Error('WebSocket connection timeout'));
                    }
                }, 5000);
                
            } catch (error) {
                reject(error);
            }
        });
    }
    
    disconnectWebSocket() {
        if (this.websocket) {
            this.websocket.close();
            this.websocket = null;
        }
        this.isConnected = false;
        this.updateConnectionStatus();
    }
    
    handleWebSocketMessage(event) {
        try {
            if (typeof event.data === 'string') {
                // Text message (JSON)
                const data = JSON.parse(event.data);
                this.handleTextMessage(data);
            } else {
                // Binary message (audio)
                this.handleAudioMessage(event.data);
            }
        } catch (error) {
            console.error('Error handling WebSocket message:', error);
        }
    }
    
    handleTextMessage(data) {
        console.log('Received message:', data);
        
        switch (data.type) {
            case 'connection':
                this.addTranscriptItem('system', 'Connected to AI voice chat server');
                break;
                
            case 'speech_start':
                this.updateMicStatus('listening');
                break;
                
            case 'partial_transcript':
                this.updatePartialTranscript(data.text);
                break;
                
            case 'transcript':
                this.addTranscriptItem('user', data.text);
                break;
                
            case 'ai_thinking':
                this.updateAIStatus('thinking');
                break;
                
            case 'ai_response':
                this.addTranscriptItem('ai', data.text);
                break;
                
            case 'ai_speaking_start':
                this.isAISpeaking = true;
                this.updateAIStatus('speaking');
                break;
                
            case 'ai_speaking_end':
                this.isAISpeaking = false;
                this.updateAIStatus('idle');
                break;
                
            case 'ai_interrupted':
                this.isAISpeaking = false;
                this.updateAIStatus('idle');
                this.addTranscriptItem('system', 'AI interrupted');
                break;
                
            case 'error':
                this.showError(data.message);
                break;
                
            default:
                console.warn('Unknown message type:', data.type);
        }
        
        this.updateUI();
    }
    
    handleAudioMessage(audioData) {
        // Play received audio
        if (this.audioProcessor) {
            this.audioProcessor.playAudio(audioData);
        }
    }
    
    interruptAI() {
        if (this.websocket && this.isAISpeaking) {
            this.websocket.send(JSON.stringify({
                command: 'interrupt'
            }));
            
            // Stop local audio playback
            if (this.audioProcessor) {
                this.audioProcessor.stopPlayback();
            }
        }
    }
    
    clearHistory() {
        if (this.websocket) {
            this.websocket.send(JSON.stringify({
                command: 'clear_history'
            }));
        }
        
        // Clear UI
        this.elements.transcript.innerHTML = '';
        this.conversationHistory = [];
        
        this.addTranscriptItem('system', 'Conversation history cleared');
    }
    
    addTranscriptItem(type, text, isPartial = false) {
        const item = document.createElement('div');
        item.className = `transcript-item ${type}${isPartial ? ' partial' : ''}`;
        
        const content = document.createElement('div');
        content.className = 'transcript-content';
        content.textContent = text;
        
        const timestamp = document.createElement('div');
        timestamp.className = 'transcript-timestamp';
        timestamp.textContent = new Date().toLocaleTimeString();
        
        item.appendChild(content);
        if (!isPartial) {
            item.appendChild(timestamp);
        }
        
        // Remove existing partial transcript if any
        if (!isPartial) {
            const existing = this.elements.transcript.querySelector('.transcript-item.partial');
            if (existing) {
                existing.remove();
            }
        }
        
        this.elements.transcript.appendChild(item);
        
        // Auto-scroll if enabled
        if (this.settings.autoScroll) {
            this.elements.transcript.scrollTop = this.elements.transcript.scrollHeight;
        }
        
        // Store in history (except partial and system messages)
        if (!isPartial && type !== 'system') {
            this.conversationHistory.push({ type, text, timestamp: new Date() });
        }
    }
    
    updatePartialTranscript(text) {
        let partialItem = this.elements.transcript.querySelector('.transcript-item.partial');
        
        if (!partialItem) {
            this.addTranscriptItem('user', text, true);
        } else {
            const content = partialItem.querySelector('.transcript-content');
            content.textContent = text;
        }
    }
    
    updateUI() {
        // Update button states
        this.elements.startBtn.disabled = this.isActive;
        this.elements.stopBtn.disabled = !this.isActive;
        this.elements.interruptBtn.disabled = !this.isAISpeaking;
        
        // Update status indicators
        this.updateConnectionStatus();
        this.updateMicStatus(this.isActive ? 'active' : 'inactive');
    }
    
    updateConnectionStatus() {
        const status = this.elements.connectionStatus;
        if (this.isConnected) {
            status.textContent = 'Connected';
            status.className = 'status-value connected';
        } else {
            status.textContent = 'Disconnected';
            status.className = 'status-value disconnected';
        }
    }
    
    updateMicStatus(state) {
        const status = this.elements.micStatus;
        status.className = `status-value ${state}`;
        
        switch (state) {
            case 'active':
                status.textContent = 'Active';
                break;
            case 'listening':
                status.textContent = 'Listening';
                break;
            case 'inactive':
            default:
                status.textContent = 'Inactive';
                break;
        }
    }
    
    updateAIStatus(state) {
        const status = this.elements.aiStatus;
        status.className = `status-value ${state}`;
        
        switch (state) {
            case 'thinking':
                status.textContent = 'Thinking';
                break;
            case 'speaking':
                status.textContent = 'Speaking';
                break;
            case 'idle':
            default:
                status.textContent = 'Idle';
                break;
        }
    }
    
    showError(message) {
        console.error('Error:', message);
        this.addTranscriptItem('system', `Error: ${message}`);
        
        // Show browser notification if available
        if ('Notification' in window && Notification.permission === 'granted') {
            new Notification('Voice Chat Error', {
                body: message,
                icon: '/static/favicon.ico'
            });
        }
    }
    
    checkCompatibility() {
        const issues = [];
        
        if (!AudioProcessor.isWebAudioSupported()) {
            issues.push('Web Audio API not supported');
        }
        
        if (!AudioProcessor.isMediaDevicesSupported()) {
            issues.push('Media Devices API not supported');
        }
        
        if (!window.WebSocket) {
            issues.push('WebSocket not supported');
        }
        
        if (issues.length > 0) {
            this.showError(`Browser compatibility issues: ${issues.join(', ')}`);
        }
    }
    
    loadSettings() {
        try {
            const saved = localStorage.getItem('voicechat-settings');
            if (saved) {
                const settings = JSON.parse(saved);
                Object.assign(this.settings, settings);
                
                // Update UI
                this.elements.sensitivity.value = this.settings.sensitivity;
                this.elements.sensitivityValue.textContent = this.settings.sensitivity;
                this.elements.silenceDuration.value = this.settings.silenceDuration;
                this.elements.silenceDurationValue.textContent = this.settings.silenceDuration;
                this.elements.autoScroll.checked = this.settings.autoScroll;
            }
        } catch (error) {
            console.warn('Failed to load settings:', error);
        }
    }
    
    saveSettings() {
        try {
            localStorage.setItem('voicechat-settings', JSON.stringify(this.settings));
        } catch (error) {
            console.warn('Failed to save settings:', error);
        }
    }
    
    async cleanup() {
        try {
            console.log('Cleaning up application...');
            
            // Stop conversation
            if (this.isActive) {
                await this.stopConversation();
            }
            
            // Clean up audio processor
            if (this.audioProcessor) {
                await this.audioProcessor.cleanup();
                this.audioProcessor = null;
            }
            
            // Stop animation
            if (this.animationFrame) {
                cancelAnimationFrame(this.animationFrame);
            }
            
            console.log('Application cleanup completed');
            
        } catch (error) {
            console.error('Error during cleanup:', error);
        }
    }
}

// Settings toggle function (global scope for HTML onclick)
function toggleSettings() {
    const panel = document.getElementById('settings-panel');
    panel.classList.toggle('show');
}

// Initialize app when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.voiceChatApp = new VoiceChatApp();
});
