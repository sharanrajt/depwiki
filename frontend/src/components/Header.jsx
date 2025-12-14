import './Header.css';

function Header({ status }) {
  return (
    <header className="header">
      <div className="logo">
        <svg width="32" height="32" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg">
          <rect width="32" height="32" rx="8" fill="#4F46E5"/>
          <path d="M16 8L8 12V20L16 24L24 20V12L16 8Z" stroke="white" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
          <path d="M16 16L8 12" stroke="white" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
          <path d="M16 16V24" stroke="white" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
          <path d="M16 16L24 12" stroke="white" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
        </svg>
        <h1>DepWiki</h1>
      </div>
      <div className={`status ${status.status}`}>
        <span className="status-dot"></span>
        <span className="status-text">{status.text}</span>
      </div>
    </header>
  );
}

export default Header;
