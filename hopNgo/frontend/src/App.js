import React, { useState, useEffect } from 'react';
import axios from 'axios';
import VoiceVisualizer from './components/VoiceVisualizer';

function App() {
  const [status, setStatus] = useState('idle');
  const [message, setMessage] = useState('Welcome to HopNgo. How can Travi help you today?');
  const [textInput, setTextInput] = useState('');
  const [isProcessing, setIsProcessing] = useState(false);
  const [pollInterval, setPollInterval] = useState(null);

  // Speech recognition setup
  const [recognition, setRecognition] = useState(null);

  useEffect(() => {
    console.log('[Initialization] Setting up speech recognition');
    // Initialize speech recognition
    if ('SpeechRecognition' in window || 'webkitSpeechRecognition' in window) {
      console.log('[Initialization] Speech recognition is supported in this browser');
      const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
      const recognitionInstance = new SpeechRecognition();
      recognitionInstance.continuous = false;
      recognitionInstance.interimResults = false;
      console.log('[Initialization] Speech recognition configured');
      
      recognitionInstance.onresult = (event) => {
        console.log('[Speech Recognition] Result received');
        const transcript = event.results[0][0].transcript;
        console.log('[Speech Recognition] Transcript:', transcript);
        setTextInput(transcript);
        processCommand(transcript);
      };
      
      recognitionInstance.onend = () => {
        console.log('[Speech Recognition] Recognition ended');
        setStatus('idle');
      };
      
      recognitionInstance.onerror = (event) => {
        console.error('[Speech Recognition] Error:', event.error);
      };
      
      setRecognition(recognitionInstance);
      console.log('[Initialization] Speech recognition initialized successfully');
    } else {
      console.warn('[Initialization] Speech recognition is NOT supported in this browser');
      setMessage('Speech recognition is not supported in your browser. Please use the text input.');
    }

    return () => {
      if (pollInterval) {
        clearInterval(pollInterval);
      }
    };
  }, []);

  // Function to toggle voice recognition
  const toggleListening = () => {
    console.log(`[Voice Recognition] Current status: ${status}`);
    
    if (status === 'idle') {
      console.log('[Voice Recognition] Attempting to start listening');
      try {
        setStatus('listening');
        recognition.start();
        console.log('[Voice Recognition] Successfully started listening');
      } catch (error) {
        console.error('[Voice Recognition] Error:', error.message);
        // If recognition is already running, stop it first
        recognition.stop();
        setTimeout(() => {
          console.log('[Voice Recognition] Restarting recognition after stop');
          setStatus('listening');
          recognition.start();
        }, 100);
      }
    } else if (status === 'listening') {
      console.log('[Voice Recognition] Stopping listening');
      recognition.stop();
      setStatus('idle');
      console.log('[Voice Recognition] Listening stopped');
    }
  };

  // Function to process command (from voice or text)
  const processCommand = async (command) => {
    if (!command || isProcessing) return;
    
    console.log(`[Command Processing] Processing command: "${command}"`);
    setIsProcessing(true);
    setMessage(`Processing: "${command}"`);
    
    try {
      console.log('[Command Processing] Sending API request to backend');
      const response = await axios.post('/api/process_voice_command', { command });
      console.log('[Command Processing] Received response:', response.data);
      
      if (response.data.type === 'clarification') {
        console.log('[Command Processing] Clarification needed');
        speakText(response.data.message);
        setMessage(response.data.message);
      } else if (response.data.type === 'confirmation') {
        console.log('[Command Processing] Confirmation received');
        setMessage(response.data.message);
        
        // Start polling for final recommendation
        console.log('[Command Processing] Starting polling for recommendation');
        const interval = setInterval(checkForRecommendation, 3000);
        setPollInterval(interval);
      }
    } catch (error) {
      console.error('[Command Processing] Error:', error);
      console.log('[Command Processing] Error details:', error.response ? error.response.data : 'No response data');
      setMessage('Sorry, there was an error processing your request. Please try again.');
      console.error('Error processing command:', error);
    } finally {
      setIsProcessing(false);
      setTextInput('');
      console.log('[Command Processing] Command processing completed');
    }
  };

  // Function to check for final recommendation
  const checkForRecommendation = async () => {
    console.log('[Recommendation] Polling for final recommendation');
    try {
      console.log('[Recommendation] Sending request to get recommendation');
      const response = await axios.get('/api/get_final_recommendation');
      console.log('[Recommendation] Received response:', response.data);
      
      if (response.data.status === 'completed' || response.data.status === 'complete') {
        console.log('[Recommendation] Automation completed, recommendation available');
        clearInterval(pollInterval);
        setPollInterval(null);
        
        const recommendation = response.data.recommendation;
        console.log('[Recommendation] Final recommendation:', recommendation);
        setMessage(`Recommendation: ${recommendation}`);
        
        // Speak the recommendation if available
        if (recommendation) {
          speakText(recommendation);
        }
      } else {
        console.log('[Recommendation] Automation still in progress, status:', response.data.status);
      }
    } catch (error) {
      console.error('[Recommendation] Error checking for recommendation:', error);
      console.log('[Recommendation] Error details:', error.response ? error.response.data : 'No response data');
    }
  };

  // Function to speak text using Web Speech API
  const speakText = (text) => {
    if ('speechSynthesis' in window) {
      setStatus('speaking');
      
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.onend = () => {
        setStatus('idle');
      };
      
      window.speechSynthesis.speak(utterance);
    }
  };

  // Handle text input submission
  const handleSubmit = (e) => {
    e.preventDefault();
    if (textInput.trim()) {
      processCommand(textInput);
    }
  };

  return (
    <div className="min-h-screen bg-gray-900 flex flex-col items-center justify-center p-4">
      <div className="max-w-md w-full bg-gray-800 rounded-lg shadow-xl p-6 space-y-8">
        <h1 className="text-3xl font-orbitron text-center text-indigo-400">HopNgo</h1>
        
        <div className="text-center mb-6">
          <p className="text-gray-300 mb-4">{message}</p>
        </div>
        
        <VoiceVisualizer status={status} onClick={toggleListening} />
        
        <form onSubmit={handleSubmit} className="mt-8 space-y-4">
          <div className="flex">
            <input
              type="text"
              value={textInput}
              onChange={(e) => setTextInput(e.target.value)}
              placeholder="Type your travel request..."
              className="flex-1 px-4 py-2 bg-gray-700 text-white rounded-l-md focus:outline-none focus:ring-2 focus:ring-indigo-500"
              disabled={isProcessing || status === 'speaking'}
            />
            <button
              type="submit"
              className="bg-indigo-600 hover:bg-indigo-700 text-white px-4 py-2 rounded-r-md transition-colors duration-300"
              disabled={isProcessing || status === 'speaking' || !textInput.trim()}
            >
              Send
            </button>
          </div>
        </form>
        
        <div className="text-xs text-gray-500 text-center mt-6">
          {status === 'idle' ? 'Click the orb to speak' : status === 'listening' ? 'Listening...' : 'Speaking...'}
        </div>
      </div>
    </div>
  );
}

export default App;