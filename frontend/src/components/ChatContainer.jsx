import { useState, useRef, useEffect } from 'react';
import Message from './Message';
import WelcomeMessage from './WelcomeMessage';
import './ChatContainer.css';

function ChatContainer({ apiUrl, showContext, messages, setMessages, onClearChat }) {
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);
  const messagesEndRef = useRef(null);
  const textareaRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSend = async () => {
    const question = input.trim();
    if (!question || sending) return;

    // Add user message
    const userMessage = { role: 'user', content: question };
    setMessages(prev => [...prev, userMessage]);
    setInput('');

    // Add loading message
    const loadingMessage = { role: 'assistant', content: '', loading: true };
    setMessages(prev => [...prev, loadingMessage]);
    setSending(true);

    try {
      const response = await fetch(`${apiUrl}/chat`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          question: question,
          show_context: showContext
        })
      });

      const data = await response.json();

      // Remove loading message and add response
      setMessages(prev => {
        const filtered = prev.filter(msg => !msg.loading);
        if (response.ok) {
          return [...filtered, {
            role: 'assistant',
            content: data.answer,
            context: data.context
          }];
        } else {
          return [...filtered, {
            role: 'assistant',
            content: `Error: ${data.detail || 'Failed to get response'}`
          }];
        }
      });
    } catch (error) {
      setMessages(prev => {
        const filtered = prev.filter(msg => !msg.loading);
        return [...filtered, {
          role: 'assistant',
          content: `Error: ${error.message}`
        }];
      });
    } finally {
      setSending(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleExampleClick = (question) => {
    setInput(question);
    textareaRef.current?.focus();
  };

  const handleInputChange = (e) => {
    setInput(e.target.value);
    // Auto-resize textarea
    e.target.style.height = 'auto';
    e.target.style.height = Math.min(e.target.scrollHeight, 120) + 'px';
  };

  return (
    <div className="chat-container">
      <div className="chat-header">
        <h2>Chat with Codebase</h2>
        <button className="btn btn-secondary btn-sm" onClick={onClearChat}>
          Clear Chat
        </button>
      </div>
      
      <div className="chat-messages">
        {messages.length === 0 ? (
          <WelcomeMessage onExampleClick={handleExampleClick} />
        ) : (
          messages.map((msg, index) => (
            <Message key={index} message={msg} />
          ))
        )}
        <div ref={messagesEndRef} />
      </div>
      
      <div className="chat-input-container">
        <textarea 
          ref={textareaRef}
          value={input}
          onChange={handleInputChange}
          onKeyDown={handleKeyDown}
          placeholder="Ask a question about your codebase..."
          rows="1"
        />
        <button 
          className="btn btn-primary" 
          onClick={handleSend}
          disabled={sending || !input.trim()}
        >
          <svg width="16" height="16" viewBox="0 0 16 16" fill="none" xmlns="http://www.w3.org/2000/svg">
            <path d="M14 2L7 9M14 2L10 14L7 9M14 2L2 6L7 9" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
          </svg>
          Send
        </button>
      </div>
    </div>
  );
}

export default ChatContainer;
