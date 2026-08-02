# AI Company Research Assistant

A ChatGPT-style research tool that takes a company name or website URL and
produces an AI-generated report: company summary, products/services,
pain points, competitor analysis, and a downloadable PDF — optionally
pushed to a Discord channel.

## Features

- **Dual input** — accepts a company name (e.g. `Stripe`) or a website URL
  (e.g. `https://stripe.com`). If given a name, Serper.dev is used to find
  the official website first.
- **Website crawler** (`crawler.py`) — discovers and fetches Home, About,
  Products, Services, Solutions, Contact, and Pricing pages via keyword
  matching on internal links, skips login/cart/account/asset URLs, and
  deduplicates by normalized URL.
- **Search integration** (`search.py`) — Serper.dev for official-website
  lookup and competitor discovery, so the AI grounds its competitor
  suggestions in real search results instead of guessing from memory.
- **AI integration** (`ai.py`, `chat.py`) — OpenRouter, with a model
  picker (any OpenRouter model ID, including a free-tier default) plus a
  follow-up Q&A chat once a report is generated.
- **PDF generation** (`pdf_generator.py`) — a downloadable report via
  ReportLab, including company info and competitor list.
- **Discord integration** (`discord_integration.py`, bonus) — after a
  report is generated, automatically posts applicant details, company
  info, and the PDF to a configured Discord channel via the Bot API.

## Project Structure

```
app.py                   Streamlit UI, session state, page orchestration
search.py                Serper.dev: official website + competitor search
crawler.py                Website crawler: page discovery + content extraction
ai.py                    OpenRouter: report generation (summary, pain points, competitors)
chat.py                  OpenRouter: follow-up Q&A on a generated report
pdf_generator.py         ReportLab PDF report builder
discord_integration.py   Discord Bot API: message + PDF upload
requirements.txt         Python dependencies
.env.example             Documents required environment variables
```

No database, no auth, no persisted history — state lives in the Streamlit
session for the duration of a run, matching the "no permanent storage"
requirement.

## Setup

1. **Clone and install dependencies**

   ```bash
   git clone <your-repo-url>
   cd research_assistant
   python -m venv venv
   source venv/bin/activate        # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **Configure API keys** — copy `.env.example` to `.env` and fill in your
   keys, or skip this and enter them directly in the app's sidebar at
   runtime (sidebar values take priority over `.env`).

   ```bash
   cp .env.example .env
   ```

   | Variable | Required for | Get a key |
   |---|---|---|
   | `OPENROUTER_API_KEY` | AI report generation | https://openrouter.ai/keys |
   | `SERPER_API_KEY` | Search / official-website lookup / competitors | https://serper.dev |

3. **Run**

   ```bash
   streamlit run app.py
   ```

   Opens at `http://localhost:8501`.

## AI Model Selection

The sidebar model dropdown includes `openrouter/free` — OpenRouter's
free-models router, which auto-selects from whichever free model is
currently live rather than a hardcoded `:free` slug (individual free
slugs get delisted by providers without notice). Paid models
(`anthropic/claude-sonnet-4.6`, `openai/gpt-oss-120b`, etc.) and a custom
model ID field are also available. If a selected model returns a 404
(unavailable), the app automatically retries once against
`openrouter/free` rather than failing the whole request.

## Discord Integration (Bonus)

In the sidebar's **DISCORD** tab, enter:

- Discord Bot Token
- Discord Channel ID
- Applicant Name
- Applicant Email Address

Click **Save Configuration**. After the next report is generated, the app
automatically posts the applicant details, company name/website, and the
generated PDF to that channel via the Discord Bot API. Errors (invalid
token, bot not in channel, wrong channel ID) surface as a specific
in-app warning rather than a silent failure.

## Deployment

**Note on platform choice:** the brief suggests Netlify/Vercel/Cloudflare,
which are built around static sites and short-lived serverless functions.
This app is a stateful Python/Streamlit server (long-lived process,
in-memory session state, server-rendered UI) and isn't a natural fit for
that serverless model without a significant rewrite. It's deployed instead
on **[Streamlit Community Cloud / Render / Railway — fill in which one
you used]**, which are the standard equivalents for Streamlit apps and
are what the brief's "any equivalent platform" language covers.

**Live URL:** `<fill in your deployed URL here>`

### Deploying on Streamlit Community Cloud (free)

1. Push this repo to GitHub.
2. Go to https://share.streamlit.io → **New app** → select the repo and
   `app.py` as the entry point.
3. Under **Advanced settings → Secrets**, add:
   ```toml
   OPENROUTER_API_KEY = "sk-or-v1-..."
   SERPER_API_KEY = "..."
   ```
4. Deploy. Streamlit reads secrets into the environment automatically, so
   no code changes are needed beyond what's already in this repo.

## Known Limitations

- Crawling is capped at 8 pages per site (`MAX_PAGES` in `crawler.py`) to
  keep response times reasonable — configurable if deeper crawls are
  needed.
- No JavaScript rendering — sites that require JS to populate content
  (SPA-heavy marketing sites) may return thin extracted content.
- Free-tier OpenRouter models are rate-limited by OpenRouter itself
  (typically per-minute/per-day caps); heavy repeated testing may hit
  those limits independent of anything in this app.