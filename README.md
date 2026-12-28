# ScreenPilot AI

**A browser-aware AI copilot that brings webpage context into a chat
interface.**

ScreenPilot is a Chrome extension backed by a local Python API. It helps
users ask questions about the webpage they are currently viewing without
repeatedly switching tabs and copying large blocks of content into a
separate assistant.

When the user chooses **Analyze This Page**, the extension collects
available page information and sends it to the local FastAPI backend.
The user can then ask questions about that captured context. The backend
combines the question with the available context and sends the request
to Google's Gemini model.

> **Project status:** Local development project. The README describes
> the architecture and flows implemented during development. Check the
> current source files before assuming optional desktop capture,
> screenshot upload, or conversation-history features are enabled in
> your working copy.

------------------------------------------------------------------------

## Contents

-   [Problem](#the-problem)
-   [What ScreenPilot does](#what-screenpilot-does)
-   [How it works](#how-it-works)
-   [Architecture](#architecture)
-   [Technology stack](#technology-stack)
-   [Project structure](#project-structure)
-   [Getting started](#getting-started)
-   [Load the Chrome extension](#load-the-chrome-extension)
-   [Using ScreenPilot](#using-screenpilot)
-   [API overview](#api-overview)
-   [Security and privacy](#security-and-privacy)
-   [Current limitations](#current-limitations)
-   [Troubleshooting](#troubleshooting)
-   [Future improvements](#future-improvements)

------------------------------------------------------------------------

## The problem

Working with an AI assistant often involves a repetitive workflow:

1.  Open a webpage, coding challenge, documentation page, or dashboard.
2.  Switch to a separate AI chat.
3.  Copy the relevant content.
4.  Explain the context and ask a question.
5.  Repeat the process whenever the page or task changes.

This interrupts the user's workflow and makes follow-up questions harder
because context has to be explained again.

ScreenPilot aims to reduce this friction by letting the user capture
available browser context on demand and continue the conversation from
the extension.

## What ScreenPilot does

-   **On-demand webpage analysis:** Capture available information from
    the active Chrome tab after the user invokes the extension.
-   **Context-aware questions:** Send a question together with the most
    recently captured browser context.
-   **Chat-style interface:** Ask follow-up questions from the extension
    popup.
-   **Local backend:** Process requests through a FastAPI service
    running on the user's machine.
-   **Gemini integration:** Use Google's Gemini model to generate
    explanations and answers.
-   **Conversation continuity:** The project has a conversation-history
    implementation using SQLite; confirm that the database and chat
    routes are present in your current checkout before relying on this
    feature.
-   **Optional desktop/screenshot path:** The backend design includes
    desktop-context and screenshot handling. Screenshot capture and
    sending an image to Gemini are separate operations; an image is only
    included when the request path explicitly enables it.

## How it works

1.  The user opens a webpage in Chrome.
2.  The user opens ScreenPilot and clicks **Analyze This Page**.
3.  The extension queries the active tab and extracts information
    available through the page DOM, such as its title, URL, selected
    text, headings, and readable page text (depending on the current
    extraction code).
4.  The extension sends the extracted context to the local backend.
5.  The user asks a question in the popup.
6.  FastAPI validates the request and retrieves the latest stored
    context.
7.  The backend sends the question and context to Gemini.
8.  The response is returned to the extension and displayed in the chat
    interface.

``` mermaid
flowchart TD
    A[User opens a webpage] --> B[Chrome extension popup]
    B --> C[User clicks Analyze This Page]
    C --> D[Extract available page context]
    D --> E[POST context to local FastAPI]
    E --> F[Store latest context]
    F --> G[User asks a question]
    G --> H[FastAPI validates request]
    H --> I[Build model request with context]
    I --> J[Google Gemini API]
    J --> K[Return answer]
    K --> L[Display answer in extension]
```

## Architecture

ScreenPilot separates browser interaction from model communication.

  -----------------------------------------------------------------------
  Component                           Responsibility
  ----------------------------------- -----------------------------------
  Chrome Extension                    Popup interface, active-tab access,
                                      page-context extraction, and chat
                                      interaction

  FastAPI Backend                     HTTP endpoints, request validation,
                                      context retrieval, and
                                      orchestration

  Context Store                       Holds the latest browser/desktop
                                      context and optional screenshot in
                                      the running backend process

  Gemini Integration                  Builds the model request and
                                      returns the generated response

  SQLite (if chat-history module is   Stores conversations and messages
  installed)                          between backend restarts
  -----------------------------------------------------------------------

### Request lifecycle

The extension sends browser context to the backend separately from the
user's chat question. This lets the backend reuse the latest captured
context for follow-up questions. The exact endpoint names and payload
fields are defined by `backend/main.py` and `backend/schemas.py`.

### Why a local backend?

The Gemini API key should not be embedded in extension JavaScript.
Extension files can be inspected, so placing a secret there would expose
it. The local backend reads the key from an environment variable and
makes the model request.

------------------------------------------------------------------------

## Technology stack

  -----------------------------------------------------------------------
  Technology                          Purpose
  ----------------------------------- -----------------------------------
  JavaScript                          Chrome extension behaviour and
                                      browser API integration

  HTML                                Popup structure

  CSS                                 Popup styling

  Chrome Extension Manifest V3        Extension configuration and
                                      permissions

  Python                              Backend and AI integration

  FastAPI                             Local HTTP API

  Pydantic                            Request validation

  Uvicorn                             Local ASGI server

  Google GenAI SDK                    Gemini model integration

  Gemini                              Context-aware response generation

  SQLite                              Conversation persistence in the
                                      chat-history version
  -----------------------------------------------------------------------

Optional desktop/screenshot modules may also use tools such as `mss` and
Pillow. Keep those dependencies only if the corresponding feature is
present in your current code.

## Project structure

The core project is organised approximately as follows. Your local
checkout may contain additional files or slightly different names.

``` text
screenpilot-ai/
├── backend/
│   ├── __init__.py
│   ├── main.py
│   ├── ai.py
│   ├── context_store.py
│   └── schemas.py
├── extension/
│   ├── manifest.json
│   ├── popup.html
│   ├── popup.css
│   ├── popup.js
│   └── vendor/                 
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

### Backend modules

-   `backend/main.py` --- creates the FastAPI application and defines
    the HTTP endpoints.
-   `backend/ai.py` --- reads Gemini configuration, assembles model
    input, and calls Gemini.
-   `backend/context_store.py` --- stores the latest browser/desktop
    context and optional screenshot in memory.
-   `backend/schemas.py` --- defines Pydantic request models used by the
    API.

### Extension files

-   `extension/manifest.json` --- declares the extension name, version,
    permissions, and popup entry point.
-   `extension/popup.html` --- defines the popup interface.
-   `extension/popup.css` --- styles the popup.
-   `extension/popup.js` --- handles popup events, Chrome APIs, backend
    requests, and response rendering.

------------------------------------------------------------------------

## Getting started

### Prerequisites

-   Windows, macOS, or Linux
-   Python installed
-   Google Chrome
-   A Gemini API key from Google AI Studio
-   Git (optional, for cloning and version control)

### 1. Get the project

Clone the repository or download the source code, then open a terminal
in the project directory.

``` bash
cd screenpilot-ai
```

### 2. Create and activate a virtual environment

**Windows PowerShell**

``` powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, you can run the environment's Python
directly or adjust the execution policy for the current user according
to your organisation's security requirements.

**macOS / Linux**

``` bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

``` powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If the project uses additional optional desktop or screenshot
dependencies, install them only if they are listed in the current
`requirements.txt` or required by the relevant module.

### 4. Configure environment variables

From the project root, copy `.env.example` to `.env`:

**Windows PowerShell**

``` powershell
Copy-Item .env.example .env
```

**macOS / Linux**

``` bash
cp .env.example .env
```

Then edit `.env` and replace the placeholder:

``` env
GEMINI_API_KEY=replace_with_your_gemini_api_key
GEMINI_API_KEY_2=
GEMINI_MODEL=gemini-2.5-flash
```

Replace the primary key placeholder with your own key. Optionally set
`GEMINI_API_KEY_2` to a second Gemini API key; if a request using the
primary key fails, ScreenPilot retries that request once with the second
key and the same model. Keep the keys private: never commit the real
`.env` file or paste API keys into issues, screenshots, README files, or
source code.

Long captured page context is processed in bounded sections and combined
into one answer, so the extension does not truncate page text at a fixed
character limit. Very large pages can take longer and use more Gemini
requests.

### 5. Start the backend

On Windows, double-click `run_backend.bat` in the project folder. Keep
the console window open while you use the extension; closing it stops
the backend. The script uses the project's `.venv` when available.

On macOS or Linux, start the backend from the project root with:

``` bash
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8766
```

The local API should be available at:

-   API base: `http://127.0.0.1:8766`
-   Health check: `http://127.0.0.1:8766/health`
-   Interactive API docs (if enabled): `http://127.0.0.1:8766/docs`

Keep this terminal running while using the extension.

In a second terminal, verify the backend:

``` powershell
Invoke-RestMethod http://127.0.0.1:8766/health
```

The response should contain `"status": "ok"`.

------------------------------------------------------------------------

## Load the Chrome extension

1.  Open Google Chrome.
2.  Navigate to `chrome://extensions`.
3.  Enable **Developer mode**.
4.  Click **Load unpacked**.
5.  Select the project's `extension` folder.
6.  Pin ScreenPilot to the Chrome toolbar if desired.
7.  Open the extension and check that it can reach the local backend.

If the extension cannot connect, verify that the backend is running and
that the API base URL and manifest host permissions match
`http://127.0.0.1:8766`.

------------------------------------------------------------------------

## Using ScreenPilot

1.  Start the FastAPI backend.
2.  Open a normal webpage in Chrome.
3.  Click the ScreenPilot extension icon.
4.  Choose **Open Full View** when you need more room than Chrome's
    fixed-size extension popup provides.
5.  Choose **Analyze This Page**.
6.  Wait for the extension to confirm that page context was accepted.
7.  Enter a question about the page and send it.
8.  Ask follow-up questions using the captured context.

For example, on a coding challenge page, you could ask:

-   "Explain what this problem is asking in simple terms."
-   "What are the input and output requirements?"
-   "Walk me through the SQL concepts I need to solve this."
-   "Explain this error message."

Math, chemistry, and physics equations in assistant responses are rendered
as formatted notation. Subject-study answers explain what a problem asks,
what information is known, the plan, each solution step, and a final check.
Equation-containing answers use a ruled notebook-style study-notes layout.
Use **Open Full View** to work in a larger browser tab.

The quality of the answer depends on what the extension was able to
extract. If important information is missing, select the relevant text
or provide the missing details in your question.

------------------------------------------------------------------------

## API overview

The backend's exact request models and routes can evolve. The following
endpoints are part of the documented implementation path; confirm their
presence in `backend/main.py` before treating this list as a strict API
contract.

  -----------------------------------------------------------------------
  Endpoint                Method                  Purpose
  ----------------------- ----------------------- -----------------------
  `/health`               GET                     Check whether the local
                                                  API is responding

  `/context/browser`      POST                    Submit captured browser
                                                  context

  `/context/desktop`      POST                    Submit desktop-window
                                                  metadata, if observer
                                                  support is installed

  `/desktop/capture`      POST                    Capture a desktop
                                                  screenshot into backend
                                                  memory, if enabled

  `/ask`                  POST                    Submit a question using
                                                  the current context in
                                                  the earlier
                                                  single-response API

  `/chat`                 POST                    Send a message through
                                                  the
                                                  conversation-history
                                                  version, if installed
  -----------------------------------------------------------------------

The browser-context endpoint stores information for later questions. The
question endpoint retrieves the latest context and passes it to the AI
service.

### Check backend health

Open this URL while the backend is running:

``` text
http://127.0.0.1:8766/health
```

A successful response indicates that FastAPI is running. It does not by
itself verify that the Gemini key is valid or that the external model
service is reachable.

------------------------------------------------------------------------

## Security and privacy

ScreenPilot is designed around explicit, local browser-context capture,
but captured content can still be sensitive.

-   Keep `GEMINI_API_KEY` in `.env`, not in extension JavaScript.
-   Add `.env` to `.gitignore`.
-   Keep `.env.example` limited to placeholder values.
-   Never commit API keys, service-account credentials, passwords,
    tokens, or private screenshots.
-   Review the page content before sending it to an external model.
-   Avoid capturing pages containing passwords, payment information,
    authentication codes, or private personal data.
-   Treat webpage text as untrusted input; page content should not
    override the assistant's system instructions.
-   Remember that CORS is not authentication and does not prevent other
    local programs from calling a local API.
-   The in-memory context store is intended for a local prototype, not
    isolated multi-user sessions.

If a real key has ever been committed or shared, revoke or rotate it.
Removing it from the latest file does not make an exposed credential
safe again.

### Recommended `.gitignore`

``` gitignore
.env
.env.*
!.env.example
.venv/
venv/
__pycache__/
*.py[cod]
*.db
.pytest_cache/
screenshots/
dist/
build/
```

Ensure `.env.example` contains placeholders only, for example:

``` env
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash
```

------------------------------------------------------------------------

## Current limitations

-   **DOM extraction is not full-screen understanding.** The extension
    reads information exposed through the webpage DOM. It does not
    automatically understand every pixel.
-   **Some page elements may be inaccessible.** Cross-origin iframes,
    canvas-based editors, browser-protected pages, and virtualised or
    dynamically loaded content may not be captured.
-   **Capture is user-triggered.** The extension should only collect
    page context when the user invokes the relevant action.
-   **Context may become stale.** The backend's in-memory context
    represents the most recently received capture and may no longer
    match the page if it changes.
-   **Local context is not multi-user isolated.** The prototype's
    in-memory context store is shared within the running backend
    process.
-   **Screenshot capture is a separate flow.** Capturing an image does
    not necessarily mean it has been attached to the next Gemini
    request.
-   **Model output can be incorrect.** Users should verify important
    code, calculations, and factual claims.
-   **Local backend availability is required.** The extension cannot
    complete requests if the local API is stopped or unreachable.

------------------------------------------------------------------------

## Troubleshooting

### Extension says the backend is disconnected

1.  Confirm that the virtual environment is activated.
2.  Start the backend using the Uvicorn command above.
3.  Open `http://127.0.0.1:8766/health`.
4.  Confirm that `API` in `extension/popup.js` uses the same host and
    port.
5.  Confirm that `extension/manifest.json` allows the local backend
    host.
6.  Reload the extension from `chrome://extensions`.

### Gemini is not configured

-   Confirm that `.env` exists in the project root.
-   Check that `GEMINI_API_KEY` is spelled correctly.
-   Confirm that the key is valid and active.
-   Restart Uvicorn after changing `.env`.
-   Do not add the key to `popup.js` or `manifest.json`.

### Analyze This Page does not capture content

-   Try a regular webpage rather than a `chrome://` page or Chrome Web
    Store page.
-   Reload the webpage and try again.
-   Check the extension's permissions.
-   Check the browser console and backend terminal for errors.
-   Remember that some editors and embedded content do not expose
    readable text through the DOM.

### The answer ignores part of the page

The missing content may not have been extracted. Select and include the
relevant text in your question, or try a page area that is exposed in
the DOM. Do not assume the model can see content that was never sent to
it.

### Port 8766 is already in use

Stop the other process using that port, or choose another port and
update both the extension's API base URL and its manifest host
permissions to match.

------------------------------------------------------------------------

## Future improvements

Potential next steps for the project include:

-   More robust extraction for dynamic webpages and supported embedded
    content.
-   Clear context previews so users can inspect what will be sent.
-   Better size limits, timestamps, and stale-context handling.
-   Automated tests for extraction, API validation, and error handling.
-   Per-session context isolation.
-   More explicit screenshot preview and consent controls.
-   Improved logging and user-facing error messages.
-   A polished onboarding flow and demo recording.

------------------------------------------------------------------------

## Contributing

Contributions and feedback are welcome.

1.  Fork the repository.
2.  Create a feature branch.
3.  Make a focused change.
4.  Test the extension and backend locally.
5.  Open a pull request describing the problem and the change.

Please do not include API keys, credentials, private screenshots, or
personal webpage content in commits or issue reports.

## License

Add a license file and name the selected license here before presenting
the project as open source. Until a license is included, do not assume
that others have permission to reuse, modify, or redistribute the code.

------------------------------------------------------------------------

**ScreenPilot AI --- less context switching, more focused work.**
