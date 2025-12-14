import './Message.css';

function Message({ message }) {
  const formatContent = (content) => {
    if (!content) return '';
    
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
  };

  const escapeHtml = (text) => {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
  };

  if (message.loading) {
    return (
      <div className="message message-assistant">
        <div className="message-content message-loading">
          <div className="spinner"></div>
          <span>Thinking...</span>
        </div>
      </div>
    );
  }

  return (
    <div className={`message message-${message.role}`}>
      <div className="message-content">
        <div dangerouslySetInnerHTML={{ __html: formatContent(message.content) }} />
        
        {message.context && message.context.length > 0 && (
          <div className="message-context">
            <h4>📄 Retrieved Context ({message.context.length} files)</h4>
            {message.context.map((item, index) => (
              <div key={index} className="context-item">
                <div className="context-item-header">
                  <span><strong>{item.file_path}</strong></span>
                  <span>{item.language}</span>
                </div>
                <div className="context-item-content">
                  {item.content_preview}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

export default Message;
