import { useState, useEffect } from 'react';
import Header from './components/Header';
import Sidebar from './components/Sidebar';
import ChatContainer from './components/ChatContainer';
import './App.css';

function App() {
  const [apiUrl, setApiUrl] = useState('http://localhost:8001');
  const [showContext, setShowContext] = useState(false);
  const [status, setStatus] = useState({ status: 'checking', text: 'Checking...' });
  const [messages, setMessages] = useState([]);

  // Load settings from localStorage
  useEffect(() => {
    const savedApiUrl = localStorage.getItem('depwiki_api_url');
    const savedShowContext = localStorage.getItem('depwiki_show_context');
    
    if (savedApiUrl) {
      setApiUrl(savedApiUrl);
    }
    
    if (savedShowContext !== null) {
      setShowContext(savedShowContext === 'true');
    }
  }, []);

  // Save settings to localStorage
  useEffect(() => {
    localStorage.setItem('depwiki_api_url', apiUrl);
    localStorage.setItem('depwiki_show_context', showContext);
  }, [apiUrl, showContext]);

  // Health check
  const checkHealth = async () => {
    try {
      const response = await fetch(`${apiUrl}/health`);
      const data = await response.json();
      
      setStatus({
        status: data.status,
        text: data.rag_initialized && data.chroma_connected 
          ? 'System Ready' 
          : 'System Degraded'
      });
    } catch (error) {
      setStatus({ status: 'error', text: 'Connection Error' });
      console.error('Health check failed:', error);
    }
  };

  // Initial health check and periodic checks
  useEffect(() => {
    checkHealth();
    const interval = setInterval(checkHealth, 30000);
    return () => clearInterval(interval);
  }, [apiUrl]);

  const clearChat = () => {
    setMessages([]);
  };

  return (
    <div className="container">
      <Header status={status} />
      <main className="main-content">
        <Sidebar
          apiUrl={apiUrl}
          setApiUrl={setApiUrl}
          showContext={showContext}
          setShowContext={setShowContext}
          onHealthCheck={checkHealth}
        />
        <ChatContainer
          apiUrl={apiUrl}
          showContext={showContext}
          messages={messages}
          setMessages={setMessages}
          onClearChat={clearChat}
        />
      </main>
    </div>
  );
}

export default App;
