import './WelcomeMessage.css';

function WelcomeMessage({ onExampleClick }) {
  const examples = [
    'How do I create an application?',
    'What are the main components?',
    'How do I run the examples?'
  ];

  return (
    <div className="welcome-message">
      <h3>👋 Welcome to DepWiki!</h3>
      <p>Index a codebase using the sidebar, then ask questions about it.</p>
      <div className="example-questions">
        <p><strong>Example questions:</strong></p>
        <ul>
          {examples.map((question, index) => (
            <li key={index} onClick={() => onExampleClick(question)}>
              {question}
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}

export default WelcomeMessage;
