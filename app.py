import os
import streamlit as st
from dotenv import load_dotenv

from search import search_company, search_competitors
from crawler import crawl_website
from ai import generate_company_report
from pdf_generator import generate_pdf
from chat import ask_company_question
from discord_integration import send_report_to_discord

load_dotenv()

# ---------------- PAGE ---------------- #

st.set_page_config(
    page_title="Company Research",
    page_icon="🏢",
    layout="wide",
    initial_sidebar_state="expanded",
)

BRAND_NAME = "Relu Consultancy"
BRAND_TAGLINE = "COMPANY INTELLIGENCE"

# ---------------- CSS (dark theme, matches reference UI) ---------------- #
# NOTE: Streamlit doesn't expose stable class names for every element, so
# these selectors target data-testid attributes where possible. Some may
# need tweaking if your Streamlit version renders slightly differently —
# this gets close, not pixel-perfect, per your call to keep it fast.

st.markdown("""
<style>
    :root {
        --bg: #0a0b0f;
        --panel: #101218;
        --card: #14161d;
        --border: #23252d;
        --accent: #f0b429;
        --text: #e8e8ec;
        --muted: #8b8d98;
    }

    /* ---- Kill white bleed below/around the app ----
       .stApp is dark, but html/body/root and Streamlit's own view/main
       containers default to white and show through whenever the page
       content is shorter than the viewport (e.g. the empty hero screen
       before any research has run). Paint the whole chain dark. */
    html, body,
    #root,
    div[data-testid="stAppViewContainer"],
    div[data-testid="stMain"],
    section.main,
    div[data-testid="stAppViewBlockContainer"] {
        background-color: var(--bg) !important;
    }

    .stApp {
        background-color: var(--bg);
        color: var(--text);
        min-height: 100vh;
    }

    /* Subtle depth instead of flat black — soft glow behind the hero */
    div[data-testid="stAppViewContainer"] {
        background-image: radial-gradient(
            ellipse 900px 500px at 50% 0%,
            rgba(240, 180, 41, 0.06),
            transparent 70%
        );
    }

    section[data-testid="stSidebar"] {
        background-color: var(--panel);
        border-right: 1px solid var(--border);
    }

    section[data-testid="stSidebar"] * {
        color: var(--text);
    }

    /* Uppercase, letter-spaced field labels like the reference */
    section[data-testid="stSidebar"] label {
        font-family: 'Courier New', monospace;
        font-size: 0.7rem;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: var(--muted) !important;
    }

    /* Text/password inputs. Two layers of defense: style the actual
       <input> element directly (this is what really shows the box and
       the typed text, and doesn't depend on Streamlit's wrapper naming
       which varies by version), then also darken any wrapping div via
       :has() so there's no white edge/halo around it. */
    input, textarea {
        background-color: var(--card) !important;
        color: var(--text) !important;
        border: 1px solid var(--border) !important;
        border-radius: 8px !important;
        caret-color: var(--text) !important;
    }

    input::placeholder, textarea::placeholder {
        color: var(--muted) !important;
        opacity: 1 !important;
    }

    div:has(> input),
    div:has(> div > input) {
        background-color: var(--card) !important;
    }

    /* Password-visibility "eye" icon and any other icon inside an input
       wrapper — defaults to a dark stroke that disappears on our dark
       background. */
    div:has(> input) svg,
    div:has(> div > input) svg {
        fill: var(--muted) !important;
        color: var(--muted) !important;
    }

    div[data-baseweb="select"] > div {
        background-color: var(--card) !important;
        border: 1px solid var(--border) !important;
        border-radius: 8px !important;
        color: var(--text) !important;
    }

    div[data-baseweb="select"] * {
        color: var(--text) !important;
    }

    /* Primary accent buttons (Save Configuration, Research) */
    div.stButton > button, div.stFormSubmitButton > button {
        background-color: var(--card) !important;
        border: 1px solid var(--border) !important;
        color: var(--text) !important;
        border-radius: 8px !important;
        font-weight: 600;
    }

    div.stButton > button:hover {
        border-color: var(--accent) !important;
        color: var(--accent) !important;
    }

    /* "Save Configuration" / primary CTA buttons — mark with type="primary" in code */
    div.stButton > button[kind="primary"] {
        background-color: var(--accent) !important;
        color: #14161d !important;
        border: none !important;
    }

    div.stButton > button[kind="primary"]:hover {
        background-color: #f5c04a !important;
        color: #14161d !important;
    }

    /* Chat input pinned at bottom */
    div[data-testid="stChatInput"],
    div[data-testid="stChatInput"] > div,
    div[data-testid="stChatInput"] div[data-baseweb="base-input"],
    div[data-testid="stChatInput"] div[data-baseweb="textarea"] {
        background: linear-gradient(180deg, #17191f 0%, var(--card) 100%) !important;
        border-color: var(--border) !important;
        border-radius: 14px !important;
    }

    div[data-testid="stChatInput"] {
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35), 0 0 0 1px var(--border) !important;
    }

    div[data-testid="stChatInput"] textarea {
        color: var(--text) !important;
        background-color: transparent !important;
        caret-color: var(--accent) !important;
        font-size: 0.95rem !important;
    }

    div[data-testid="stChatInput"] textarea::placeholder {
        color: var(--muted) !important;
    }

    div[data-testid="stChatInput"] textarea::selection {
        background-color: var(--accent) !important;
        color: #14161d !important;
    }

    div[data-testid="stChatInput"] div[data-baseweb="textarea"]:focus-within,
    div[data-testid="stChatInput"]:focus-within {
        border-color: var(--accent) !important;
        box-shadow: 0 8px 28px rgba(240, 180, 41, 0.15), 0 0 0 1px var(--accent) !important;
        outline: none !important;
        transition: box-shadow 0.2s ease, border-color 0.2s ease;
    }

    div[data-testid="stChatInput"] button {
        background-color: var(--accent) !important;
        border-radius: 8px !important;
        transition: background-color 0.15s ease, transform 0.1s ease;
    }

    div[data-testid="stChatInput"] button:hover {
        background-color: #f5c04a !important;
        transform: translateY(-1px);
    }

    /* The outer bottom container Streamlit wraps the chat input in — its
       internal data-testid naming differs across Streamlit versions, so
       instead of guessing the exact name, force every ancestor <div> of
       the chat input (whatever it's called) to be dark, at any depth. */
    div:has(> div[data-testid="stChatInput"]),
    div:has(div[data-testid="stChatInput"]) {
        background-color: var(--bg) !important;
        background-image: none !important;
        box-shadow: none !important;
    }

    /* Hero heading */
    /* !important throughout this block: Streamlit's own .stMarkdown p
       color rule is more specific than a plain single-class selector and
       was silently winning, rendering this text near-invisible on the
       dark background. */

    div[data-testid="stMarkdownContainer"] .hero-tag,
    .hero-tag {
        font-family: 'Courier New', monospace;
        letter-spacing: 0.15em !important;
        color: var(--accent) !important;
        font-size: 0.85rem !important;
        text-align: center !important;
        display: block !important;
    }

    div[data-testid="stMarkdownContainer"] .hero-heading,
    .hero-heading {
        text-align: center !important;
        font-size: 3.2rem !important;
        font-weight: 800 !important;
        line-height: 1.15 !important;
        margin: 0.5rem 0 1rem 0 !important;
        color: var(--text) !important;
        display: block !important;
    }

    div[data-testid="stMarkdownContainer"] .hero-sub,
    .hero-sub {
        text-align: center !important;
        color: var(--muted) !important;
        font-size: 1.05rem !important;
        max-width: 640px !important;
        margin: 0 auto 2rem auto !important;
        display: block !important;
    }

    div[data-testid="stMarkdownContainer"] .hero-divider,
    .hero-divider {
        text-align: center !important;
        color: var(--muted) !important;
        font-size: 0.85rem !important;
        margin-top: 2rem !important;
        display: block !important;
    }

    div[data-testid="stMarkdownContainer"] .live-badge,
    .live-badge {
        display: inline-block !important;
        background-color: rgba(34, 197, 94, 0.15) !important;
        color: #22c55e !important;
        border: 1px solid rgba(34, 197, 94, 0.35) !important;
        border-radius: 999px !important;
        padding: 2px 10px !important;
        font-size: 0.7rem !important;
        font-family: 'Courier New', monospace;
        letter-spacing: 0.08em !important;
        margin-left: 8px !important;
    }

    /* Example pill buttons — explicit width/display so they sit in their
       column instead of falling back to a full-width native button.
       Streamlit has used both "column" and "stColumn" as the testid
       across versions, so we target both. */
    div[data-testid="column"] div.stButton > button,
    div[data-testid="stColumn"] div.stButton > button,
    div[data-testid="stHorizontalBlock"] div.stButton > button {
        width: 100% !important;
        background-color: var(--card) !important;
        border: 1px solid var(--border) !important;
        color: var(--text) !important;
        border-radius: 999px !important;
        padding: 0.6rem 1rem !important;
    }

    div[data-testid="column"] div.stButton > button:hover,
    div[data-testid="stColumn"] div.stButton > button:hover,
    div[data-testid="stHorizontalBlock"] div.stButton > button:hover {
        border-color: var(--accent) !important;
        color: var(--accent) !important;
    }

    .how-it-works-step {
        display: flex;
        gap: 10px;
        margin-bottom: 10px;
        font-size: 0.85rem;
        color: var(--text) !important;
    }

    .how-it-works-num {
        background-color: var(--card);
        color: var(--accent) !important;
        border: 1px solid var(--border);
        border-radius: 6px;
        width: 20px;
        height: 20px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 0.7rem;
        flex-shrink: 0;
    }

    /* ---- Top Streamlit chrome (header bar + toolbar/Deploy button) ----
       These render with Streamlit's light-theme defaults regardless of
       our custom CSS elsewhere, so they show up as a bright white strip
       across the top unless explicitly overridden. */
    header[data-testid="stHeader"] {
        background-color: var(--bg) !important;
    }

    div[data-testid="stToolbar"] {
        background-color: var(--bg) !important;
    }

    div[data-testid="stToolbar"] button,
    div[data-testid="stToolbar"] span,
    div[data-testid="stToolbar"] p,
    div[data-testid="stStatusWidget"] {
        color: var(--text) !important;
    }

    div[data-testid="stToolbar"] button:hover {
        background-color: var(--card) !important;
    }

    #MainMenu, footer {
        color: var(--text) !important;
    }

    /* ---- Headings & body text inside st.markdown ----
       Streamlit's default markdown color is a near-black gray tuned for
       a light background; it doesn't inherit our --text variable at the
       specificity Streamlit renders with, so headings/paragraphs look
       washed-out on the dark theme unless forced here. */
    div[data-testid="stMarkdownContainer"] h1,
    div[data-testid="stMarkdownContainer"] h2,
    div[data-testid="stMarkdownContainer"] h3,
    div[data-testid="stMarkdownContainer"] h4,
    div[data-testid="stMarkdownContainer"] p,
    div[data-testid="stMarkdownContainer"] li,
    div[data-testid="stMarkdownContainer"] strong {
        color: var(--text) !important;
    }

    div[data-testid="stMarkdownContainer"] a {
        color: var(--accent) !important;
    }

    /* ---- st.metric ---- */
    div[data-testid="stMetric"] {
        background-color: var(--card);
        border: 1px solid var(--border);
        border-radius: 10px;
        padding: 0.75rem 1rem;
    }

    div[data-testid="stMetricLabel"] {
        color: var(--muted) !important;
    }

    div[data-testid="stMetricValue"] {
        color: var(--text) !important;
    }

    /* ---- st.success / st.warning / st.error / st.info ---- */
    div[data-testid="stAlert"] {
        background-color: var(--card) !important;
        border: 1px solid var(--border) !important;
    }

    div[data-testid="stAlert"] p {
        color: var(--text) !important;
    }

    /* ---- st.expander ---- */
    div[data-testid="stExpander"] {
        background-color: var(--card) !important;
        border: 1px solid var(--border) !important;
        border-radius: 10px !important;
    }

    div[data-testid="stExpander"] summary {
        color: var(--text) !important;
    }

    /* ---- st.divider ---- */
    hr {
        border-color: var(--border) !important;
    }

    /* ---- st.link_button / st.download_button ---- */
    a[data-testid="stLinkButton"],
    div[data-testid="stDownloadButton"] > button {
        background-color: var(--card) !important;
        border: 1px solid var(--border) !important;
        color: var(--text) !important;
        border-radius: 8px !important;
    }

    a[data-testid="stLinkButton"]:hover,
    div[data-testid="stDownloadButton"] > button:hover {
        border-color: var(--accent) !important;
        color: var(--accent) !important;
    }

    /* ---- st.caption ---- */
    div[data-testid="stCaptionContainer"] p,
    small {
        color: var(--muted) !important;
    }

    /* ---- st.tabs ---- */
    button[data-baseweb="tab"] {
        color: var(--muted) !important;
    }

    button[data-baseweb="tab"][aria-selected="true"] {
        color: var(--accent) !important;
    }

    div[data-baseweb="tab-highlight"] {
        background-color: var(--accent) !important;
    }

    div[data-baseweb="tab-border"] {
        background-color: var(--border) !important;
    }

    /* ---- Chat message bubbles ---- */
    div[data-testid="stChatMessage"] {
        background-color: var(--card) !important;
        border: 1px solid var(--border) !important;
        border-radius: 12px !important;
    }
</style>
""", unsafe_allow_html=True)

# ---------------- SESSION STATE ---------------- #

defaults = {
    "report": None,
    "pages": None,
    "search_results": None,
    "messages": [],
    "openrouter_api_key": "",
    "serper_api_key": "",
    "discord_bot_token": "",
    "discord_channel_id": "",
    "applicant_name": "",
    "applicant_email": "",
}
for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

# ---------------- SIDEBAR ---------------- #

with st.sidebar:

    st.markdown(f"""
    <div style="display:flex;align-items:center;gap:10px;margin-bottom:1.2rem;">
        <div style="background:#5865f2;border-radius:10px;width:40px;height:40px;
                    display:flex;align-items:center;justify-content:center;font-size:1.2rem;">🏢</div>
        <div>
            <div style="font-weight:700;font-size:1.05rem;">{BRAND_NAME}</div>
            <div style="font-size:0.65rem;letter-spacing:0.1em;color:#8b8d98;">{BRAND_TAGLINE}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    if st.button("＋ New Research", use_container_width=True):
        st.session_state.report = None
        st.session_state.pages = None
        st.session_state.search_results = None
        st.session_state.messages = []
        st.rerun()

    tab_api, tab_discord = st.tabs(["API", "DISCORD"])

    with tab_api:

        openrouter_key_input = st.text_input(
            "OpenRouter API Key", type="password",
            value=st.session_state.openrouter_api_key,
            placeholder="sk-or-v1-...",
        )

        serper_key_input = st.text_input(
            "Serper.dev API Key", type="password",
            value=st.session_state.serper_api_key,
            placeholder="Your Serper key...",
        )

        model_choice = st.selectbox(
            "AI Model",
            [
                "openrouter/free",
                "meta-llama/llama-3.3-70b-instruct",
                "anthropic/claude-sonnet-4.6",
                "anthropic/claude-haiku-4.5",
                "openai/gpt-oss-120b",
                "google/gemini-2.5-flash",
            ],
        )

        custom_model = st.text_input(
            "Custom Model ID (optional)",
            placeholder="overrides dropdown above",
        )

        st.caption("Model availability changes on OpenRouter — check [openrouter.ai/models](https://openrouter.ai/models) if you get a 404.")

        if st.button("Save Configuration", type="primary", use_container_width=True, key="save_api"):
            st.session_state.openrouter_api_key = openrouter_key_input
            st.session_state.serper_api_key = serper_key_input
            st.success("Configuration saved.")

    with tab_discord:

        discord_token_input = st.text_input(
            "Discord Bot Token", type="password",
            value=st.session_state.discord_bot_token,
        )

        discord_channel_input = st.text_input(
            "Discord Channel ID",
            value=st.session_state.discord_channel_id,
        )

        applicant_name_input = st.text_input(
            "Applicant Name",
            value=st.session_state.applicant_name,
        )

        applicant_email_input = st.text_input(
            "Applicant Email",
            value=st.session_state.applicant_email,
        )

        if st.button("Save Configuration", type="primary", use_container_width=True, key="save_discord"):
            st.session_state.discord_bot_token = discord_token_input
            st.session_state.discord_channel_id = discord_channel_input
            st.session_state.applicant_name = applicant_name_input
            st.session_state.applicant_email = applicant_email_input
            st.success("Discord configuration saved.")

    st.divider()

    st.markdown('<div style="font-family:monospace;font-size:0.7rem;letter-spacing:0.08em;color:#8b8d98;margin-bottom:10px;">HOW IT WORKS</div>', unsafe_allow_html=True)

    steps = [
        "Enter a company name or URL",
        "Serper.dev searches and crawls it",
        "OpenRouter AI generates insights",
        "Download a professional PDF report",
    ]
    for i, step in enumerate(steps, start=1):
        st.markdown(f"""
        <div class="how-it-works-step">
            <div class="how-it-works-num">{i}</div>
            <div>{step}</div>
        </div>
        """, unsafe_allow_html=True)

model = custom_model.strip() if custom_model.strip() else model_choice
openrouter_key = st.session_state.openrouter_api_key
serper_key = st.session_state.serper_api_key

# ---------------- TOP BAR ---------------- #

st.markdown(f"""
<div style="display:flex;align-items:center;margin-bottom:1rem;">
    <span style="font-size:1.3rem;font-weight:700;color:#e8e8ec;">Company Research</span>
    <span style="display:inline-block;background-color:rgba(34,197,94,0.15);
                 color:#22c55e;border:1px solid rgba(34,197,94,0.35);
                 border-radius:999px;padding:2px 10px;font-size:0.7rem;
                 font-family:'Courier New',monospace;letter-spacing:0.08em;
                 margin-left:10px;">● LIVE</span>
</div>
""", unsafe_allow_html=True)

# ---------------- CHAT HISTORY ---------------- #

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# ---------------- HERO (only before first research) ---------------- #

pill_clicked = None

if not st.session_state.report and not st.session_state.messages:

    st.markdown(f"""
<div style="text-align:center;padding:1rem 0 2rem 0;">
    <div style="font-family:'Courier New',monospace;letter-spacing:0.15em;
                color:#f0b429;font-size:0.85rem;margin-bottom:0.75rem;">
        AI-POWERED INTELLIGENCE
    </div>
    <div style="font-size:3.2rem;font-weight:800;line-height:1.15;
                color:#e8e8ec;margin-bottom:1rem;">
        Know any company<br>in minutes.
    </div>
    <div style="color:#8b8d98;font-size:1.05rem;max-width:640px;margin:0 auto;">
        Enter a company name or website URL to get AI-powered insights,
        competitor analysis, pain points, and a professional PDF report.
    </div>
</div>
""", unsafe_allow_html=True)

    examples = ["notion.so", "Figma", "Linear", "Vercel"]
    cols = st.columns(len(examples))
    for col, example in zip(cols, examples):
        with col:
            if st.button(example, use_container_width=True, key=f"pill_{example}"):
                pill_clicked = example

    if not (openrouter_key or serper_key):
        st.markdown(
            '<div style="text-align:center;color:#8b8d98;font-size:0.85rem;'
            'margin-top:2rem;">— Configure API keys in the sidebar to get started —</div>',
            unsafe_allow_html=True,
        )

user_input = st.chat_input("Enter a company name (e.g. Aurora Labs) or website URL (e.g. https://aurora.dev)...")

if pill_clicked and not user_input:
    user_input = pill_clicked

# ---------------- STEP 1-3: RUN RESEARCH PIPELINE ---------------- #

if user_input:

    if not user_input.strip():
        st.warning("Please enter a company.")
        st.stop()

    if not openrouter_key and not os.getenv("OPENROUTER_API_KEY"):
        st.warning("Add your OpenRouter API key in the sidebar first.")
        st.stop()

    st.session_state.messages.append({"role": "user", "content": user_input})

    with st.chat_message("user"):
        st.markdown(user_input)

    with st.spinner("Searching company..."):
        search_result = search_company(user_input, api_key=serper_key)

    search_results = search_result["search_results"]
    website = search_result["website"]

    if search_result.get("error"):
        st.error(search_result["error"])
        st.stop()

    if not website:
        st.error("Could not find the company's official website.")
        st.stop()

    with st.chat_message("assistant"):
        st.write(f"🌐 Official Website: {website}")

    with st.spinner("Crawling website..."):
        pages = crawl_website(website)

    if not pages:
        st.error("Could not crawl the website.")
        st.stop()

    st.success(f"{len(pages)} pages crawled.")

    with st.spinner("Researching competitors..."):
        competitor_hints = search_competitors(user_input, api_key=serper_key)

    with st.spinner("Generating AI Report..."):
        report = generate_company_report(
            user_input, pages, model,
            competitor_hints=competitor_hints,
            api_key=openrouter_key,
        )

    if "error" in report:
        st.error(report["error"])
        st.code(report.get("raw_response", ""))
        st.stop()

    st.session_state.report = report
    st.session_state.pages = pages
    st.session_state.search_results = search_results

    response = f"""
## 🏢 {report.get("company_name")}

**Website:** {report.get("website")}

**Industry:** {report.get("industry")}

### Summary

{report.get("summary")}
"""

    with st.chat_message("assistant"):
        st.markdown(response)

    st.session_state.messages.append({"role": "assistant", "content": response})

    st.rerun()

# ---------------- RESULTS SECTION ---------------- #

if st.session_state.report:

    report = st.session_state.report
    pages = st.session_state.pages
    search_results = st.session_state.search_results

    col1, col2, col3 = st.columns(3)
    col1.metric("Pages Crawled", len(pages))
    col2.metric("Competitors", len(report.get("competitors", [])))
    col3.metric("Research Sources", len(search_results))

    st.divider()

    st.header("🏢 Company Information")

    col1, col2 = st.columns(2)

    with col1:
        st.write("**Company**")
        st.write(report.get("company_name"))
        st.write("**Website**")
        st.write(report.get("website"))
        st.write("**Phone**")
        st.write(report.get("phone"))

    with col2:
        st.write("**Address**")
        st.write(report.get("address"))
        st.write("**Industry**")
        st.write(report.get("industry"))

    st.divider()

    st.subheader("📄 Summary")
    st.write(report.get("summary"))

    st.divider()

    st.subheader("🛠 Products / Services")
    for item in report.get("products_services", []):
        st.write("•", item)

    st.divider()

    st.subheader("⚠ AI Generated Pain Points")
    for point in report.get("pain_points", []):
        st.write("•", point)

    st.divider()

    st.subheader("🏆 Competitors")
    for competitor in report.get("competitors", []):
        st.markdown(f"### {competitor.get('name', 'Unknown')}")
        st.write("Website:", competitor.get("website", ""))
        st.write("Reason:", competitor.get("reason", ""))

    st.divider()

    st.subheader("🔗 Research Sources")
    for result in search_results[:5]:
        title = result.get("title", "No Title")
        link = result.get("link", "")
        snippet = result.get("snippet", "")
        st.markdown(f"**{title}**")
        st.link_button("Open Source", link)
        st.caption(snippet)

    st.divider()

    with st.expander("🌐 Crawled Pages"):
        for page in pages:
            st.markdown(f"### {page['title']}")
            st.write(page["url"])
            st.caption(page["content"][:300] + "...")

    st.divider()

    if "pdf_path" not in st.session_state or st.session_state.get("pdf_report_id") != id(report):
        st.session_state.pdf_path = generate_pdf(report)
        st.session_state.pdf_report_id = id(report)

    with open(st.session_state.pdf_path, "rb") as f:
        st.download_button(
            label="📄 Download PDF Report",
            data=f,
            file_name="Company_Report.pdf",
            mime="application/pdf",
            use_container_width=True,
        )

    if st.session_state.get("discord_bot_token") and st.session_state.get("discord_channel_id"):
        if st.session_state.get("discord_sent_for") != st.session_state.pdf_report_id:
            success, message = send_report_to_discord(
                bot_token=st.session_state.discord_bot_token,
                channel_id=st.session_state.discord_channel_id,
                applicant_name=st.session_state.applicant_name,
                applicant_email=st.session_state.applicant_email,
                company_name=report.get("company_name"),
                website=report.get("website"),
                pdf_path=st.session_state.pdf_path,
            )
            st.session_state.discord_sent_for = st.session_state.pdf_report_id
            if success:
                st.toast(message)
            else:
                st.warning(message)

    st.divider()

    st.subheader("💬 Ask Follow-up Questions")

    question = st.text_input("Ask anything about this company", key="followup_question")

    if st.button("Ask AI") and question.strip():
        with st.spinner("Thinking..."):
            answer = ask_company_question(report, question, model, api_key=openrouter_key)

        st.session_state.messages.append({"role": "user", "content": question})
        st.session_state.messages.append({"role": "assistant", "content": answer})

        with st.chat_message("assistant"):
            st.markdown(answer)

    st.divider()

    st.caption("Built using Streamlit • Serper.dev • OpenRouter • BeautifulSoup • ReportLab")