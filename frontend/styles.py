"""Apple- and Betterment-inspired minimalist design system (Monochrome Black & White)."""

MAIN_CSS = """
<style>
/* Global App Background & Typography */
.stApp {
    background-color: #ffffff;
    color: #111111;
    font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    -webkit-font-smoothing: antialiased;
}

/* Hide default Streamlit decorative header background */
header[data-testid="stHeader"] {
    background: rgba(255, 255, 255, 0.95);
    backdrop-filter: blur(8px);
    border-bottom: 1px solid #e5e5ea;
}

/* Minimalist Sidebar */
section[data-testid="stSidebar"] {
    background-color: #fafafc;
    border-right: 1px solid #e5e5ea;
}

section[data-testid="stSidebar"] .stMarkdown h2, 
section[data-testid="stSidebar"] .stMarkdown h3 {
    color: #111111;
    font-size: 0.82rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    margin-top: 1rem;
    margin-bottom: 0.5rem;
}

/* Sidebar Brand Header */
.brand-container {
    padding: 0.5rem 0 1rem 0;
    border-bottom: 1px solid #e5e5ea;
    margin-bottom: 1rem;
}

.brand-title {
    font-size: 1.15rem;
    font-weight: 700;
    color: #000000;
    letter-spacing: -0.02em;
    margin-bottom: 0.2rem;
}

.brand-subtitle {
    font-size: 0.78rem;
    color: #737373;
    line-height: 1.4;
}

/* Minimal Service Status Row */
.service-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 0.45rem 0.6rem;
    background: #ffffff;
    border: 1px solid #e5e5ea;
    border-radius: 6px;
    margin-bottom: 0.4rem;
}

.service-name {
    font-size: 0.8rem;
    font-weight: 600;
    color: #111111;
}

.service-port {
    font-size: 0.7rem;
    color: #737373;
    font-family: SFMono-Regular, Menlo, Monaco, Consolas, monospace;
}

.status-dot-container {
    display: flex;
    align-items: center;
    gap: 0.35rem;
    font-size: 0.72rem;
    font-weight: 600;
}

.status-dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    display: inline-block;
}

.dot-online {
    background-color: #000000;
}

.dot-offline {
    background-color: #d1d1d6;
}

/* Minimal Welcome Screen */
.welcome-container {
    max-width: 680px;
    margin: 2rem auto 2.5rem auto;
    text-align: center;
}

.welcome-title {
    font-size: 2.1rem;
    font-weight: 700;
    color: #000000;
    letter-spacing: -0.03em;
    margin-bottom: 0.5rem;
}

.welcome-subtitle {
    font-size: 1.05rem;
    color: #555555;
    line-height: 1.5;
    margin-bottom: 2rem;
}

/* Suggested Prompt Grid */
.suggested-section-label {
    font-size: 0.75rem;
    font-weight: 700;
    color: #888888;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    margin-bottom: 0.75rem;
    text-align: left;
}

/* Custom Prompt Card Buttons */
button[data-testid="baseButton-secondary"] {
    background-color: #ffffff !important;
    color: #111111 !important;
    border: 1px solid #e5e5ea !important;
    border-radius: 8px !important;
    font-weight: 500 !important;
    padding: 0.75rem 1rem !important;
    text-align: left !important;
    transition: all 0.15s ease !important;
}

button[data-testid="baseButton-secondary"]:hover {
    background-color: #f5f5f7 !important;
    border-color: #111111 !important;
    color: #000000 !important;
}

/* Black Primary Action Buttons (Apple Style) */
button[data-testid="baseButton-primary"] {
    background-color: #000000 !important;
    color: #ffffff !important;
    border: 1px solid #000000 !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    padding: 0.6rem 1.2rem !important;
    box-shadow: none !important;
    transition: background-color 0.15s ease !important;
}

button[data-testid="baseButton-primary"]:hover {
    background-color: #262626 !important;
    border-color: #262626 !important;
}

/* Chat Message Layout */
div[data-testid="stChatMessage"] {
    padding: 0.75rem 0 !important;
    background: transparent !important;
}

/* USER MESSAGE: Black bubble, white text, right-aligned */
div[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
    background-color: #000000 !important;
    color: #ffffff !important;
    border-radius: 18px 18px 4px 18px !important;
    margin-left: auto !important;
    margin-right: 0 !important;
    max-width: 78% !important;
    padding: 0.85rem 1.15rem !important;
    box-shadow: 0 1px 2px rgba(0, 0, 0, 0.06) !important;
    border: 1px solid #000000 !important;
}

div[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) p,
div[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) span,
div[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) li {
    color: #ffffff !important;
}

div[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageAvatarUser"] {
    display: none !important;
}

/* AI RESPONSE: Soft light-grey surface, black text, left-aligned */
div[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) {
    background-color: #f7f7f8 !important;
    color: #111111 !important;
    border-radius: 18px 18px 18px 4px !important;
    margin-right: auto !important;
    margin-left: 0 !important;
    max-width: 86% !important;
    padding: 1rem 1.25rem !important;
    border: 1px solid #e5e5ea !important;
}

div[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) p,
div[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) span,
div[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) li,
div[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) h1,
div[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) h2,
div[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) h3,
div[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) h4 {
    color: #111111 !important;
}

div[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) [data-testid="stChatMessageAvatarAssistant"] {
    background-color: #111111 !important;
    color: #ffffff !important;
    border-radius: 6px !important;
}

/* Minimalist Confirmation Box */
.confirm-box {
    background-color: #ffffff;
    border: 2px solid #000000;
    border-radius: 8px;
    padding: 1.15rem;
    margin: 1rem 0;
}

.confirm-title {
    font-size: 0.95rem;
    font-weight: 700;
    color: #000000;
    margin-bottom: 0.35rem;
    letter-spacing: -0.01em;
}

.confirm-body {
    font-size: 0.88rem;
    color: #333333;
    line-height: 1.5;
}

/* Minimalist Tool Trace Expander */
div[data-testid="stExpander"] {
    background-color: #ffffff !important;
    border: 1px solid #e5e5ea !important;
    border-radius: 8px !important;
    box-shadow: none !important;
    margin-top: 0.6rem !important;
}

div[data-testid="stExpander"] details {
    border: none !important;
}

div[data-testid="stExpander"] summary {
    font-size: 0.82rem !important;
    font-weight: 600 !important;
    color: #444444 !important;
}

/* Tables in Assistant Response */
div[data-testid="stChatMessage"] table {
    width: 100% !important;
    border-collapse: collapse !important;
    margin: 0.75rem 0 !important;
    font-size: 0.88rem !important;
}

div[data-testid="stChatMessage"] th {
    background-color: #f0f0f2 !important;
    color: #000000 !important;
    font-weight: 600 !important;
    text-align: left !important;
    padding: 0.5rem 0.75rem !important;
    border-bottom: 1px solid #d1d1d6 !important;
}

div[data-testid="stChatMessage"] td {
    padding: 0.5rem 0.75rem !important;
    border-bottom: 1px solid #e5e5ea !important;
    color: #222222 !important;
}

/* Fixed Bottom Chat Input */
div[data-testid="stChatInput"] {
    background-color: #ffffff !important;
    border-top: 1px solid #e5e5ea !important;
    padding: 0.75rem 0 1rem 0 !important;
}

div[data-testid="stChatInput"] > div {
    background-color: #ffffff !important;
    border: 1px solid #d1d1d6 !important;
    border-radius: 10px !important;
    box-shadow: 0 1px 4px rgba(0, 0, 0, 0.04) !important;
}

div[data-testid="stChatInput"] > div:focus-within {
    border-color: #000000 !important;
}

div[data-testid="stChatInput"] input,
div[data-testid="stChatInput"] textarea {
    color: #111111 !important;
    font-size: 0.95rem !important;
}

/* Subtle Conversation History Items in Sidebar */
.conv-item {
    padding: 0.5rem 0.6rem;
    border-radius: 6px;
    font-size: 0.82rem;
    color: #333333;
    border: 1px solid transparent;
    cursor: pointer;
    transition: all 0.1s ease;
    margin-bottom: 0.25rem;
    text-overflow: ellipsis;
    overflow: hidden;
    white-space: nowrap;
}

.conv-item:hover {
    background-color: #f0f0f2;
    color: #000000;
}

.conv-item-active {
    background-color: #ffffff;
    border-color: #d1d1d6;
    font-weight: 600;
    color: #000000;
}
</style>
"""


def apply_styles() -> str:
    """Return Apple/Betterment minimalist CSS snippet to inject via st.markdown."""
    return MAIN_CSS
