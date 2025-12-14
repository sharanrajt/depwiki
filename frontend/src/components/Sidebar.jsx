import { useState } from 'react';
import './Sidebar.css';

function Sidebar({ apiUrl, setApiUrl, showContext, setShowContext, onHealthCheck }) {
  const [directoryPath, setDirectoryPath] = useState('/Users/sharanraj/Projects/adk-go');
  const [indexing, setIndexing] = useState(false);
  const [indexResult, setIndexResult] = useState({ message: '', type: '' });

  const handleIndex = async () => {
    if (!directoryPath.trim()) {
      setIndexResult({ message: 'Please enter a directory path', type: 'error' });
      return;
    }

    setIndexing(true);
    setIndexResult({ message: '', type: '' });

    try {
      const response = await fetch(`${apiUrl}/index`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ directory_path: directoryPath })
      });

      const data = await response.json();

      if (response.ok) {
        setIndexResult({
          message: `✅ Successfully indexed ${data.processed_files} files (${data.total_chunks} chunks). Skipped: ${data.skipped_files}`,
          type: 'success'
        });
        onHealthCheck();
      } else {
        setIndexResult({
          message: `❌ Error: ${data.detail || 'Indexing failed'}`,
          type: 'error'
        });
      }
    } catch (error) {
      setIndexResult({
        message: `❌ Error: ${error.message}`,
        type: 'error'
      });
    } finally {
      setIndexing(false);
    }
  };

  const handleApiUrlChange = (e) => {
    setApiUrl(e.target.value);
  };

  return (
    <aside className="sidebar">
      <div className="sidebar-section">
        <h2>Index Codebase</h2>
        <p className="section-description">Index a codebase directory to enable RAG-based querying</p>
        
        <div className="form-group">
          <label htmlFor="directoryPath">Directory Path</label>
          <input 
            type="text" 
            id="directoryPath" 
            placeholder="/path/to/your/codebase"
            value={directoryPath}
            onChange={(e) => setDirectoryPath(e.target.value)}
          />
        </div>
        
        <button className="btn btn-primary" onClick={handleIndex} disabled={indexing}>
          <svg width="16" height="16" viewBox="0 0 16 16" fill="none" xmlns="http://www.w3.org/2000/svg">
            <path d="M8 2V14M2 8H14" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
          </svg>
          Index Codebase
        </button>
        
        {indexing && (
          <div className="indexing-status">
            <div className="spinner"></div>
            <span>Indexing in progress...</span>
          </div>
        )}
        
        {indexResult.message && (
          <div className={`index-result ${indexResult.type}`}>
            {indexResult.message}
          </div>
        )}
      </div>

      <div className="sidebar-section">
        <h2>Settings</h2>
        <div className="form-group">
          <label htmlFor="showContext">
            <input 
              type="checkbox" 
              id="showContext"
              checked={showContext}
              onChange={(e) => setShowContext(e.target.checked)}
            />
            Show code context in responses
          </label>
        </div>
        <div className="form-group">
          <label htmlFor="apiUrl">API URL</label>
          <input 
            type="text" 
            id="apiUrl" 
            value={apiUrl}
            onChange={handleApiUrlChange}
          />
        </div>
      </div>
    </aside>
  );
}

export default Sidebar;
