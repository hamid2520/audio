/**
 * Audio Processor for Real-Time Voice Chat
 * Handles microphone input, audio streaming, and playback
 */

class AudioProcessor {
    constructor() {
        this.mediaStream = null;
        this.audioContext = null;
        this.sourceNode = null;
        this.processorNode = null;
        this.analyser = null;
        this.workletNode = null;
        
        // Audio parameters
        this.sampleRate = 16000;
        this.channels = 1;
        this.bufferSize = 1024;
        
        // State
        this.isRecording = false;
        this.audioLevel = 0;
        
        // Callbacks
        this.onAudioData = null;
        this.onAudioLevel = null;
        
        // Audio queue for playback
        this.audioQueue = [];
        this.isPlaying = false;
    }
    
    async initialize() {
        try {
            console.log('Initializing audio processor...');
            
            // Request microphone permission
            this.mediaStream = await navigator.mediaDevices.getUserMedia({
                audio: {
                    sampleRate: this.sampleRate,
                    channelCount: this.channels,
                    echoCancellation: true,
                    noiseSuppression: true,
                    autoGainControl: true
                }
            });
            
            // Create audio context
            this.audioContext = new (window.AudioContext || window.webkitAudioContext)({
                sampleRate: this.sampleRate
            });
            
            // Create source node from microphone
            this.sourceNode = this.audioContext.createMediaStreamSource(this.mediaStream);
            
            // Create analyser for audio level visualization
            this.analyser = this.audioContext.createAnalyser();
            this.analyser.fftSize = 256;
            this.analyser.smoothingTimeConstant = 0.8;
            
            // Connect nodes
            this.sourceNode.connect(this.analyser);
            
            // Try to use AudioWorklet (modern approach)
            try {
                await this.audioContext.audioWorklet.addModule('/static/audio-worklet.js');
                this.workletNode = new AudioWorkletNode(this.audioContext, 'audio-capture-processor');
                
                this.workletNode.port.onmessage = (event) => {
                    if (this.onAudioData && this.isRecording) {
                        this.onAudioData(event.data.audioData);
                    }
                };
                
                this.sourceNode.connect(this.workletNode);
                console.log('AudioWorklet initialized successfully');
                
            } catch (workletError) {
                console.warn('AudioWorklet failed, falling back to ScriptProcessor:', workletError);
                
                // Fallback to ScriptProcessor (deprecated but widely supported)
                this.processorNode = this.audioContext.createScriptProcessor(this.bufferSize, this.channels, this.channels);
                
                this.processorNode.onaudioprocess = (event) => {
                    if (this.onAudioData && this.isRecording) {
                        const inputBuffer = event.inputBuffer;
                        const inputData = inputBuffer.getChannelData(0);
                        
                        // Convert to Int16Array for transmission
                        const int16Data = new Int16Array(inputData.length);
                        for (let i = 0; i < inputData.length; i++) {
                            int16Data[i] = Math.max(-32768, Math.min(32767, inputData[i] * 32768));
                        }
                        
                        this.onAudioData(int16Data.buffer);
                    }
                };
                
                this.sourceNode.connect(this.processorNode);
                this.processorNode.connect(this.audioContext.destination);
            }
            
            // Start audio level monitoring
            this.startAudioLevelMonitoring();
            
            console.log('Audio processor initialized successfully');
            
        } catch (error) {
            console.error('Failed to initialize audio processor:', error);
            throw error;
        }
    }
    
    startAudioLevelMonitoring() {
        const bufferLength = this.analyser.frequencyBinCount;
        const dataArray = new Uint8Array(bufferLength);
        
        const updateLevel = () => {
            if (!this.analyser) return;
            
            this.analyser.getByteFrequencyData(dataArray);
            
            // Calculate RMS level
            let sum = 0;
            for (let i = 0; i < bufferLength; i++) {
                sum += dataArray[i] * dataArray[i];
            }
            
            const rms = Math.sqrt(sum / bufferLength);
            this.audioLevel = rms / 255; // Normalize to 0-1
            
            if (this.onAudioLevel) {
                this.onAudioLevel(this.audioLevel);
            }
            
            requestAnimationFrame(updateLevel);
        };
        
        updateLevel();
    }
    
    async startRecording() {
        if (!this.audioContext) {
            throw new Error('Audio processor not initialized');
        }
        
        // Resume audio context if suspended
        if (this.audioContext.state === 'suspended') {
            await this.audioContext.resume();
        }
        
        this.isRecording = true;
        console.log('Audio recording started');
    }
    
    stopRecording() {
        this.isRecording = false;
        console.log('Audio recording stopped');
    }
    
    async playAudio(audioBuffer) {
        try {
            if (!this.audioContext) {
                console.warn('Audio context not available for playback');
                return;
            }
            
            // Convert Int16Array to AudioBuffer
            const audioData = new Int16Array(audioBuffer);
            const audioBufferObj = this.audioContext.createBuffer(1, audioData.length, this.sampleRate);
            const channelData = audioBufferObj.getChannelData(0);
            
            // Convert Int16 to Float32
            for (let i = 0; i < audioData.length; i++) {
                channelData[i] = audioData[i] / 32768;
            }
            
            // Create and configure source
            const source = this.audioContext.createBufferSource();
            source.buffer = audioBufferObj;
            
            // Add to queue or play immediately
            if (this.isPlaying) {
                this.audioQueue.push(source);
            } else {
                this.playAudioSource(source);
            }
            
        } catch (error) {
            console.error('Error playing audio:', error);
        }
    }
    
    playAudioSource(source) {
        this.isPlaying = true;
        
        source.connect(this.audioContext.destination);
        
        source.onended = () => {
            this.isPlaying = false;
            
            // Play next in queue
            if (this.audioQueue.length > 0) {
                const nextSource = this.audioQueue.shift();
                this.playAudioSource(nextSource);
            }
        };
        
        source.start(0);
    }
    
    stopPlayback() {
        // Clear audio queue
        this.audioQueue = [];
        this.isPlaying = false;
        console.log('Audio playback stopped');
    }
    
    getAudioLevel() {
        return this.audioLevel;
    }
    
    async cleanup() {
        try {
            console.log('Cleaning up audio processor...');
            
            this.stopRecording();
            this.stopPlayback();
            
            // Stop all tracks
            if (this.mediaStream) {
                this.mediaStream.getTracks().forEach(track => track.stop());
                this.mediaStream = null;
            }
            
            // Disconnect and clean up audio nodes
            if (this.sourceNode) {
                this.sourceNode.disconnect();
                this.sourceNode = null;
            }
            
            if (this.processorNode) {
                this.processorNode.disconnect();
                this.processorNode = null;
            }
            
            if (this.workletNode) {
                this.workletNode.disconnect();
                this.workletNode = null;
            }
            
            if (this.analyser) {
                this.analyser.disconnect();
                this.analyser = null;
            }
            
            // Close audio context
            if (this.audioContext) {
                await this.audioContext.close();
                this.audioContext = null;
            }
            
            console.log('Audio processor cleanup completed');
            
        } catch (error) {
            console.error('Error during audio processor cleanup:', error);
        }
    }
    
    // Utility methods
    static async checkMicrophonePermission() {
        try {
            const permission = await navigator.permissions.query({ name: 'microphone' });
            return permission.state;
        } catch (error) {
            console.warn('Cannot check microphone permission:', error);
            return 'unknown';
        }
    }
    
    static async requestMicrophonePermission() {
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            stream.getTracks().forEach(track => track.stop());
            return true;
        } catch (error) {
            console.error('Microphone permission denied:', error);
            return false;
        }
    }
    
    static isWebAudioSupported() {
        return !!(window.AudioContext || window.webkitAudioContext);
    }
    
    static isMediaDevicesSupported() {
        return !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia);
    }
}
