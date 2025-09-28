import React from 'react';

const VoiceVisualizer = ({ status, onClick }) => {
  // Status can be 'idle', 'listening', or 'speaking'
  
  const getStatusClasses = () => {
    switch(status) {
      case 'listening':
        return 'bg-blue-600 animate-glow';
      case 'speaking':
        return 'bg-green-600 animate-pulse';
      default:
        return 'bg-indigo-600 hover:bg-indigo-700';
    }
  };

  return (
    <div className="flex flex-col items-center justify-center">
      {/* Outer rings */}
      <div className="relative">
        <div className="absolute inset-0 rounded-full bg-indigo-500 opacity-10 animate-pulse-slow" style={{ transform: 'scale(1.4)' }}></div>
        <div className="absolute inset-0 rounded-full bg-indigo-500 opacity-20 animate-pulse-slow" style={{ transform: 'scale(1.2)' }}></div>
        
        {/* Main orb */}
        <button 
          onClick={onClick}
          className={`relative w-40 h-40 rounded-full shadow-lg transition-all duration-300 flex items-center justify-center ${getStatusClasses()}`}
        >
          <div className="text-white font-orbitron font-bold text-xl">
            {status === 'idle' && 'TRAVI'}
            {status === 'listening' && 'LISTENING...'}
            {status === 'speaking' && 'SPEAKING...'}
          </div>
          
          {/* Inner pulse effect */}
          <div className={`absolute inset-0 rounded-full ${status !== 'idle' ? 'opacity-50' : 'opacity-0'} transition-opacity duration-300`}>
            <div className="h-full w-full rounded-full bg-white animate-ping"></div>
          </div>
        </button>
      </div>
    </div>
  );
};

export default VoiceVisualizer;