
const API = "http://127.0.0.1:8766";

const STORAGE_KEY = "screenpilot_active_conversation";

let conversationId = null;
let sending = false;

const statusEl = document.getElementById("status");
const chatStatusEl = document.getElementById("chatStatus");
const messagesEl = document.getElementById("chatMessages");
const questionEl = document.getElementById("question");
const askBtn = document.getElementById("ask");
const analyzeBtn = document.getElementById("analyze");
const newChatBtn = document.getElementById("newChat");
const openFullViewBtn = document.getElementById("openFullView");
const conversationSelect = document.getElementById("conversationSelect");

if (new URLSearchParams(window.location.search).get("view") === "full") {
    document.body.classList.add("full-page");
}


// ----------------------------------
// API HELPERS
// ----------------------------------

async function apiRequest(path, options = {}) {
    const response = await fetch(`${API}${path}`, options);

    const text = await response.text();
    let data = {};

    try {
        data = text ? JSON.parse(text) : {};
    } catch {
        throw new Error("Invalid response from backend.");
    }

    if (!response.ok) {
        throw new Error(
            data.detail || data.message || `HTTP ${response.status}`
        );
    }

    return data;
}


// ----------------------------------
// MARKDOWN RENDERING
// ----------------------------------

function renderMarkdown(content) {
    if (
        typeof marked === "undefined" ||
        typeof DOMPurify === "undefined"
    ) {
        return null;
    }

    const html = marked.parse(String(content || ""), {
        gfm: true,
        breaks: true
    });

    return DOMPurify.sanitize(html);
}

function restoreDisplayMathLineBreaks(element) {
    element.querySelectorAll("p").forEach(paragraph => {
        const nodes = [...paragraph.childNodes];
        const plainTextAndBreaks = nodes.every(
            node => node.nodeType === Node.TEXT_NODE || node.nodeName === "BR"
        );

        if (!plainTextAndBreaks) return;

        const text = nodes
            .map(node => node.nodeName === "BR" ? "\n" : node.textContent)
            .join("");

        if (/^\s*(?:\$\$[\s\S]*?\$\$|\\\[[\s\S]*?\\\])\s*$/.test(text)) {
            paragraph.textContent = text;
        }
    });
}


// ----------------------------------
// CHAT MESSAGE DISPLAY
// ----------------------------------

function clearMessages() {
    messagesEl.innerHTML = "";
}

function showWelcome() {
    clearMessages();

    const welcome = document.createElement("div");
    welcome.className = "welcome-message";

    const icon = document.createElement("div");
    icon.className = "welcome-icon";
    icon.textContent = "✳";

    const heading = document.createElement("h3");
    heading.textContent = "Hey! I'm ScreenPilot.";

    const paragraph = document.createElement("p");
    paragraph.textContent =
        "I can understand your screen, explain code, solve problems, and remember our conversation.";

    const hint = document.createElement("p");
    hint.textContent = "Ask me anything to get started.";

    welcome.append(icon, heading, paragraph, hint);
    messagesEl.appendChild(welcome);
}

function addMessage(role, content, options = {}) {
    const message = document.createElement("article");
    const hasMath = role !== "user" &&
        /\$\$[\s\S]*?\$\$|\\\([\s\S]*?\\\)|\\\[[\s\S]*?\\\]|\$[^$\n]+\$/.test(
            String(content || "")
        );

    message.className =
        role === "user" ? "message user-message" : "message ai-message";

    if (hasMath) {
        message.classList.add("notebook-message");
    }

    if (options.pending) {
        message.classList.add("pending-message");
    }

    const avatar = document.createElement("div");
    avatar.className = "message-avatar";
    avatar.textContent = role === "user" ? "YOU" : "✳";

    const body = document.createElement("div");
    body.className = "message-body";

    const label = document.createElement("div");
    label.className = "message-label";
    label.textContent = role === "user" ? "YOU" : "SCREENPILOT";
    if (hasMath) {
        label.textContent = "SUBJECT STUDY NOTES";
    }

    const contentEl = document.createElement("div");
    contentEl.className = "message-content";

    if (role === "user") {
        contentEl.textContent = content;
    } else {
        const html = renderMarkdown(content);

        if (html !== null) {
            contentEl.innerHTML = html;
            restoreDisplayMathLineBreaks(contentEl);
            if (typeof renderMathInElement === "function") {
                renderMathInElement(contentEl, {
                    delimiters: [
                        { left: "$$", right: "$$", display: true },
                        { left: "\\[", right: "\\]", display: true },
                        { left: "\\(", right: "\\)", display: false },
                        { left: "$", right: "$", display: false }
                    ],
                    throwOnError: false
                });
            }
        } else {
            contentEl.textContent = content;
        }
    }

    body.append(label, contentEl);
    message.append(avatar, body);

    messagesEl.appendChild(message);

    messagesEl.scrollTop = messagesEl.scrollHeight;

    return message;
}


// ----------------------------------
// LOAD A SAVED CONVERSATION
// ----------------------------------

async function loadConversation(id) {
    if (!id) {
        conversationId = null;
        localStorage.removeItem(STORAGE_KEY);
        showWelcome();
        chatStatusEl.textContent = "New conversation";
        return;
    }

    const conversation = await apiRequest(
        `/conversations/${encodeURIComponent(id)}`
    );

    conversationId = conversation.id;

    localStorage.setItem(STORAGE_KEY, conversation.id);

    clearMessages();

    if (!conversation.messages.length) {
        showWelcome();
    } else {
        conversation.messages.forEach(message => {
            addMessage(message.role, message.content);
        });
    }

    chatStatusEl.textContent = "Conversation restored";
}


// ----------------------------------
// LOAD CONVERSATION LIST
// ----------------------------------

async function refreshConversationList() {
    const data = await apiRequest("/conversations");

    conversationSelect.innerHTML = "";

    const currentOption = document.createElement("option");
    currentOption.value = "";
    currentOption.textContent = "New conversation";

    conversationSelect.appendChild(currentOption);

    (data.conversations || []).forEach(conversation => {
        const option = document.createElement("option");

        option.value = conversation.id;
        option.textContent = conversation.title || "New chat";

        conversationSelect.appendChild(option);
    });

    conversationSelect.value = conversationId || "";
}


// ----------------------------------
// NEW CHAT
// ----------------------------------

newChatBtn.addEventListener("click", async () => {
    if (sending) return;

    conversationId = null;

    localStorage.removeItem(STORAGE_KEY);

    conversationSelect.value = "";

    showWelcome();

    chatStatusEl.textContent = "New conversation";
    statusEl.textContent = "Ready for a new chat.";

    questionEl.value = "";
    questionEl.focus();
});

openFullViewBtn.addEventListener("click", () => {
    chrome.tabs.create({
        url: chrome.runtime.getURL("popup.html?view=full")
    });
});


// ----------------------------------
// SWITCH CONVERSATION
// ----------------------------------

conversationSelect.addEventListener("change", async () => {
    if (sending) return;

    try {
        await loadConversation(conversationSelect.value);
    } catch (error) {
        statusEl.textContent = error.message;
    }
});


// ----------------------------------
// SEND MESSAGE TO GEMINI
// ----------------------------------

async function sendMessage() {
    if (sending) return;

    const question = questionEl.value.trim();

    if (!question) {
        questionEl.focus();
        return;
    }

    sending = true;

    askBtn.disabled = true;
    askBtn.textContent = "THINKING...";

    chatStatusEl.textContent = "ScreenPilot is thinking...";

    addMessage("user", question);

    questionEl.value = "";

    const pending = addMessage(
        "assistant",
        "✳ Thinking...",
        { pending: true }
    );

    try {
        const data = await apiRequest("/chat", {
            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                conversation_id: conversationId,
                question: question,
                include_screenshot: true
            })
        });

        conversationId = data.conversation_id;

        localStorage.setItem(STORAGE_KEY, conversationId);

        pending.remove();

        addMessage("assistant", data.answer);

        chatStatusEl.textContent = "Online · Context retained";

        statusEl.textContent = "Response received successfully.";

        await refreshConversationList();

    } catch (error) {
        pending.remove();

        addMessage(
            "assistant",
            `**Request failed:** ${error.message}\n\nPlease check that your backend and Gemini API are working.`
        );

        chatStatusEl.textContent = "Connection error";

        statusEl.textContent = error.message;

        console.error("ScreenPilot chat error:", error);

    } finally {
        sending = false;

        askBtn.disabled = false;
        askBtn.textContent = "SEND ↑";

        questionEl.focus();
    }
}

askBtn.addEventListener("click", sendMessage);


// Send message using Ctrl + Enter
questionEl.addEventListener("keydown", event => {
    if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) {
        event.preventDefault();
        sendMessage();
    }
});


// ----------------------------------
// ANALYZE CURRENT WEBPAGE
// ----------------------------------

analyzeBtn.addEventListener("click", async () => {
    analyzeBtn.disabled = true;
    analyzeBtn.textContent = "ANALYZING...";

    statusEl.textContent = "Reading the current webpage...";

    try {
        const tabs = await chrome.tabs.query({
            active: true,
            currentWindow: true
        });

        const tab = tabs[0];

        if (!tab?.id) {
            throw new Error("No active tab found.");
        }

        const results = await chrome.scripting.executeScript({
            target: { tabId: tab.id },

            func: () => {
                const clean = value =>
                    (value || "").replace(/\s+/g, " ").trim();

                return {
                    url: location.href,
                    title: document.title,

                    headings: [
                        ...document.querySelectorAll("h1,h2,h3")
                    ]
                        .map(element => clean(element.innerText))
                        .filter(Boolean)
                        .slice(0, 60),

                    selected_text: clean(
                        window.getSelection()?.toString()
                    ).slice(0, 12000),

                    page_text: clean(
                        document.body?.innerText
                    ).slice(0, 30000)
                };
            }
        });

        const page = results?.[0]?.result;

        if (!page?.page_text) {
            throw new Error("No readable webpage content found.");
        }

        // Capture the visible area of the active tab from this user click.
        statusEl.textContent = "Capturing the visible browser tab...";
        const screenshotDataUrl = await chrome.tabs.captureVisibleTab(
            tab.windowId,
            { format: "png" }
        );

        if (!screenshotDataUrl || !screenshotDataUrl.startsWith("data:image/png;base64,")) {
            throw new Error("Chrome did not return a valid PNG screenshot.");
        }

        const screenshotBase64 = screenshotDataUrl.split(",", 2)[1];

        const data = await apiRequest("/context/browser", {
            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                source: "chrome",
                ...page,
                captured_at: new Date().toISOString()
            })
        });

        const screenshotResult = await apiRequest("/context/screenshot", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                screenshot_base64: screenshotBase64
            })
        });

        statusEl.textContent =
            `Page and screenshot captured. ${data.characters} characters · ${Math.round(screenshotResult.bytes / 1024)} KB image.`;

        chatStatusEl.textContent = "Page + screenshot context ready";

        addMessage(
            "assistant",
            `Captured **${page.title || "this webpage"}** and its visible screenshot.

Your next message will include both the webpage text and screenshot for visual analysis.`
        );

    } catch (error) {
        statusEl.textContent = `Analysis failed: ${error.message}`;
        console.error("ScreenPilot analysis error:", error);

    } finally {
        analyzeBtn.disabled = false;
        analyzeBtn.textContent = "ANALYZE THIS PAGE";
    }
});


// ----------------------------------
// INITIALIZE SCREENPILOT
// ----------------------------------

async function initialize() {
    try {
        await apiRequest("/health");

        statusEl.textContent = "Connected to ScreenPilot backend.";

        const savedId = localStorage.getItem(STORAGE_KEY);

        if (savedId) {
            try {
                await loadConversation(savedId);
            } catch (error) {
                console.warn("Previous conversation unavailable:", error);

                conversationId = null;
                localStorage.removeItem(STORAGE_KEY);

                showWelcome();
            }
        } else {
            showWelcome();
        }

        await refreshConversationList();

        console.log("ScreenPilot chat initialized.");

    } catch (error) {
        statusEl.textContent = `Backend connection failed: ${error.message}`;

        showWelcome();

        console.error("Initialization error:", error);
    }
}

initialize();
