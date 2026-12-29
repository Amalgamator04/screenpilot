# ScreenPilot AI

**A browser-aware AI copilot that lets you ask questions about the webpage you're viewing.**

ScreenPilot combines a Chrome Extension (Manifest V3) with a local FastAPI service and Google's Gemini API. Instead of repeatedly copying page content into a separate assistant, users can capture available browser context and ask contextual follow-up questions from the extension.

> **Status:** Local development project / prototype. Features described below reflect the documented implementation. See [Current limitations](#limitations) before assuming full browser or desktop visibility.

## Why this project?

AI assistants are useful, but moving between a browser, documentation, coding tasks and a separate chat window creates repeated context-switching. ScreenPilot explores a more direct workflow: capture page information on demand, pass it to an AI backend, and keep the question-and-answer loop close to the browser.

## Key capabilities

- User-triggered capture of readable content from the active Chrome tab.
- Context-aware questions and follow-ups through an extension chat interface.
- Local FastAPI backend for request validation and model orchestration.
- Gemini integration with API credentials stored on the backend, not in extension JavaScript.
- Health endpoint and interactive API documentation where enabled.
- Optional conversation persistence / screenshot-related modules may exist in some development versions; verify the current checkout before relying on them.

## Architecture

```mermaid
flowchart LR
    U[User] --> E[Chrome Extension]
    E -->|Analyze active tab| C[Page context extraction]
    C -->|Context payload| API[Local FastAPI backend]
    U -->|Question and follow-up| E
    E -->|Question| API
    API --> V[Validate request and retrieve context]
    V --> P[Build model prompt]
    P --> G[Gemini API]
    G --> API
    API --> E
    E --> U
```

### Main components

| Component | Responsibility |
|---|---|
| Chrome Extension (Manifest V3) | Popup/full-view UI, active-tab access, context extraction and chat interaction |
| FastAPI | Local HTTP API, request validation and orchestration |
| Context store | Holds the latest captured browser context for subsequent questions |
| Gemini integration | Sends the question with captured context to the model and returns the response |
| SQLite (where enabled) | Conversation/session persistence in versions containing the chat-history module |

## Technology

- **Frontend / browser:** JavaScript, HTML, CSS, Chrome Extension Manifest V3
- **Backend:** Python, FastAPI, Pydantic, Uvicorn
- **LLM integration:** Google Gemini API / Google GenAI SDK
- **Persistence:** SQLite in the chat-history implementation
- **Development:** Git, environment-based configuration

## Quick start

### Prerequisites

- Python 3.10+ (use the version supported by your current dependencies)
- Google Chrome
- A Gemini API key from Google AI Studio

### 1. Clone

```bash
git clone https://github.com/Amalgamator04/screenpilot.git
cd screenpilot
```

### 2. Create a virtual environment and install dependencies

**Windows PowerShell**

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Configure the API key

Copy `.env.example` to `.env` and add your own key:

```env
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-2.5-flash
```

Use the variable names supported by your current backend configuration. Never commit a real `.env` file or expose API keys in extension JavaScript, screenshots or issue reports.

### 4. Run the backend

The repository documents a Windows launcher:

```powershell
.\run_backend.bat
```

Or start the API directly from the project root:

```bash
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8766
```

Check the health endpoint:

```text
http://127.0.0.1:8766/health
```

If the backend entry point or port has changed in your checkout, use the command and configuration in the current source.

### 5. Load the Chrome extension

1. Open `chrome://extensions`.
2. Enable **Developer mode**.
3. Select **Load unpacked**.
4. Choose the repository's `extension/` directory.
5. Keep the backend running and reload the extension if you change its files.

### 6. Try the workflow

1. Open a normal webpage containing readable text.
2. Open ScreenPilot and select **Analyze This Page**.
3. Wait for the capture confirmation.
4. Ask a question about the captured content.
5. Ask a follow-up without copying the page text again.

Example prompts:
- "Summarise the main points on this page."
- "Explain the code example and identify its assumptions."
- "Compare the options described in this documentation."

## Demo and screenshots

A real UI recording is the best way to demonstrate this project. Capture these moments from a running local instance:

| Suggested asset | What it should show |
|---|---|
| `docs/screenshots/extension-home.png` | ScreenPilot extension open in Chrome |
| `docs/screenshots/page-capture.png` | A page captured after selecting **Analyze This Page** |
| `docs/screenshots/contextual-chat.png` | A question and answer grounded in the captured page |
| `docs/demo/screenpilot-workflow.gif` | Short end-to-end capture → ask → answer workflow |

After adding genuine assets to the repository, embed them here:

```md
![ScreenPilot extension interface](docs/screenshots/extension-home.png)
![Context-aware chat example](docs/screenshots/contextual-chat.png)
```

Do not add fabricated screenshots or sample API keys. A short GIF (5–12 seconds) showing the actual extension is more useful than a decorative banner.

## Security and privacy

- Keep Gemini credentials in backend environment variables.
- Add `.env` to `.gitignore`; keep `.env.example` limited to placeholders.
- Review captured webpage content before sending it to an external model.
- Avoid capturing pages with passwords, payment information, authentication codes or sensitive personal data.
- Treat webpage content as untrusted input; it must not override application instructions.
- A local backend and CORS configuration are not substitutes for authentication or per-user isolation.

## Limitations

- Page capture is based on information exposed through the webpage DOM; it is not guaranteed full-screen visual understanding.
- Cross-origin frames, canvas-based interfaces, protected browser pages and dynamically rendered content may not be fully captured.
- Context can become stale after the page changes.
- The local prototype may keep context in a process-level store rather than isolated user sessions.
- Model responses can be incorrect and should be checked, especially for code or high-impact decisions.
- Screenshot capture and sending an image to Gemini are separate flows; do not assume every request includes a screenshot.

## Engineering roadmap

- Add a visible context preview and user-controlled redaction before model submission.
- Add per-session context isolation, expiry and size limits.
- Add automated tests for extraction, API validation, model failures and prompt-injection handling.
- Add structured logging, latency / token-cost tracking and graceful retry behaviour.
- Add a reproducible demo recording and real screenshots.

## License

No license is specified here. Unless a license is added to the repository, reuse and redistribution permissions should not be assumed.

---

**ScreenPilot AI — less context switching, more focused work.**
