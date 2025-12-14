# DepWiki Frontend (React)

Modern React-based web interface for DepWiki - a codebase RAG chat application.

## Features

- 🎨 Clean, modern UI with light mode
- 💬 Real-time chat interface with markdown support
- 📁 Easy codebase indexing
- 🔍 Optional code context display
- 💾 Settings persistence (localStorage)
- 📱 Responsive design
- ⚡ Real-time health monitoring
- ⚛️ Built with React + Vite for fast development

## Tech Stack

- **React 18** - Modern React with hooks
- **Vite** - Fast build tool and dev server
- **CSS3** - Component-scoped styling with CSS variables
- **Fetch API** - For backend communication

## Quick Start

### 1. Start the Backend API

Make sure the FastAPI backend is running:

```bash
cd backend
uv run python main.py
```

The API should be running at `http://localhost:8001`

### 2. Install Dependencies

```bash
cd frontend
npm install
```

### 3. Start the Development Server

```bash
npm run dev
```

The app will be available at `http://localhost:5173`

### 4. Build for Production

```bash
npm run build
```

The production build will be in the `dist` folder.

## Usage

### Indexing a Codebase

1. Enter the absolute path to your codebase in the "Directory Path" field
2. Click "Index Codebase"
3. Wait for the indexing to complete
4. The status indicator will show "System Ready" when done

### Chatting with Your Codebase

1. Type your question in the chat input
2. Press Enter or click "Send"
3. View the AI-generated answer based on your codebase
4. Optionally enable "Show code context" to see retrieved code chunks

### Settings

- **Show code context**: Toggle to display retrieved code chunks with answers
- **API URL**: Change if your backend is running on a different address

Settings are automatically saved to localStorage.

## Features in Detail

### Health Monitoring

The status indicator in the header shows:
- 🟢 **System Ready**: RAG initialized and ChromaDB connected
- 🟡 **System Degraded**: Some components not available
- 🔴 **Connection Error**: Cannot reach the API

### Message Formatting

The chat supports basic markdown formatting:
- **Bold text**: `**text**`
- `Inline code`: `` `code` ``
- Code blocks: ` ```language\ncode\n``` `

### Example Questions

Click on any example question to auto-fill the chat input:
- How do I create an application?
- What are the main components?
- How do I run the examples?

### Keyboard Shortcuts

- **Enter**: Send message
- **Shift + Enter**: New line in message

## Architecture

```
┌─────────────────┐
│   React App     │
│  (Vite + React) │
└────────┬────────┘
         │ HTTP/REST
         │
┌────────▼────────┐
│  FastAPI Server │
│  (main.py)      │
└────────┬────────┘
         │
    ┌────┴────┐
    │         │
┌───▼──┐  ┌──▼────┐
│Index │  │ RAG   │
│er    │  │ Chat  │
└───┬──┘  └──┬────┘
    │        │
    └────┬───┘
         │
    ┌────▼────┐
    │ChromaDB │
    └─────────┘
```

## Project Structure

```
frontend/
├── public/              # Static assets
├── src/
│   ├── components/      # React components
│   │   ├── Header.jsx
│   │   ├── Header.css
│   │   ├── Sidebar.jsx
│   │   ├── Sidebar.css
│   │   ├── ChatContainer.jsx
│   │   ├── ChatContainer.css
│   │   ├── Message.jsx
│   │   ├── Message.css
│   │   ├── WelcomeMessage.jsx
│   │   └── WelcomeMessage.css
│   ├── App.jsx          # Main App component
│   ├── App.css          # Global styles
│   ├── main.jsx         # Entry point
│   └── index.css        # Base styles
├── index.html           # HTML template
├── package.json         # Dependencies
├── vite.config.js       # Vite configuration
└── README.md            # This file
```

## Component Overview

### App.jsx
Main application component that manages:
- Global state (API URL, messages, status)
- Health check polling
- Settings persistence

### Header
Displays the logo and system status indicator

### Sidebar
Contains:
- Codebase indexing form
- Settings (show context, API URL)

### ChatContainer
Main chat interface with:
- Message display area
- Input field
- Send button

### Message
Individual message component with:
- Markdown formatting
- Code syntax display
- Context display (optional)

### WelcomeMessage
Initial welcome screen with example questions

## Customization

### Changing Colors

Edit the CSS variables in `src/App.css`:

```css
:root {
    --primary-color: #4F46E5;  /* Main brand color */
    --success-color: #10B981;  /* Success states */
    --error-color: #EF4444;    /* Error states */
    /* ... more variables */
}
```

### Changing API URL

Update the default API URL in `src/App.jsx`:

```javascript
const [apiUrl, setApiUrl] = useState('http://localhost:8001');
```

Or change it in the UI settings panel.

## Browser Compatibility

Tested and working on:
- Chrome/Edge (latest)
- Firefox (latest)
- Safari (latest)

Requires modern browser with:
- ES6+ JavaScript support
- Fetch API
- CSS Grid
- CSS Custom Properties

## Development

### Available Scripts

- `npm run dev` - Start development server
- `npm run build` - Build for production
- `npm run preview` - Preview production build
- `npm run lint` - Run ESLint

### Adding New Features

1. **Components**: Create new components in `src/components/`
2. **Styles**: Add corresponding CSS files
3. **State**: Use React hooks (useState, useEffect, etc.)
4. **API Calls**: Use fetch API with async/await

### Code Style

- Use functional components with hooks
- Keep components small and focused
- Use semantic HTML5 elements
- Follow React best practices
- Use CSS variables for theming

## Troubleshooting

### CORS Errors

If you see CORS errors in the console:
1. Make sure the backend is running
2. Check that CORS is enabled in `backend/main.py`
3. Verify the API URL in settings matches your backend

### Connection Refused

If the status shows "Connection Error":
1. Verify the backend is running: `curl http://localhost:8001/health`
2. Check the API URL in settings
3. Ensure ChromaDB is running: `docker-compose ps`

### Build Errors

If you encounter build errors:
1. Delete `node_modules` and `package-lock.json`
2. Run `npm install` again
3. Clear Vite cache: `rm -rf node_modules/.vite`

### Hot Reload Not Working

If changes aren't reflected:
1. Check that the dev server is running
2. Try refreshing the browser
3. Restart the dev server

## Performance

- Fast refresh with Vite HMR
- Lazy loading of messages
- Efficient React re-renders
- Debounced health checks (30s interval)
- LocalStorage for settings persistence

## Security

- No sensitive data stored in frontend
- API key handled by backend only
- Input sanitization for XSS prevention
- HTTPS recommended for production

## Deployment

### Production Build

```bash
npm run build
```

### Serve Static Files

The `dist` folder can be served by any static file server:

```bash
# Using Python
python3 -m http.server 8080 --directory dist

# Using Node.js
npx serve dist

# Using Nginx (configure nginx.conf)
```

### Environment Variables

Create a `.env` file for environment-specific settings:

```
VITE_API_URL=http://localhost:8001
```

Access in code:
```javascript
const apiUrl = import.meta.env.VITE_API_URL;
```

## Future Enhancements

- [ ] Dark mode support
- [ ] Message export functionality
- [ ] Code syntax highlighting with Prism.js
- [ ] File upload for indexing
- [ ] Multi-language support
- [ ] Voice input
- [ ] Conversation history
- [ ] Shareable chat links
- [ ] TypeScript migration
- [ ] Unit tests with Vitest
- [ ] E2E tests with Playwright

## Migration from Vanilla JS

This React version maintains all functionality from the original vanilla JavaScript implementation while adding:
- Better component organization
- Improved state management
- Faster development with HMR
- Better maintainability
- Modern build tooling

The original vanilla JS files are preserved in `old_files/` for reference.

## License

MIT License

## Support

For issues or questions:
- Check the main project README
- Review API documentation in `backend/API_DOCUMENTATION.md`
- Open an issue on GitHub
