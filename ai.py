import os
import json
import re
from dotenv import load_dotenv
from openai import OpenAI, APIError, APIConnectionError, RateLimitError

load_dotenv()


def _get_client(api_key=None):
    """
    Builds the OpenAI client per-call so a key entered in the sidebar UI
    takes priority over .env, and no client is constructed with a stale/
    missing key at import time.
    """
    return OpenAI(
        api_key=api_key or os.getenv("OPENROUTER_API_KEY"),
        base_url="https://openrouter.ai/api/v1",
    )


def _extract_json(content):
    """
    Best-effort JSON extraction. Handles:
    - Clean JSON (ideal case)
    - JSON wrapped in ```json ... ``` or ``` ... ``` fences
    - JSON with extra prose before/after (grabs the outermost { ... })
    """

    content = content.strip()

    # Strip markdown code fences if present
    if content.startswith("```"):
        content = re.sub(r"^```(json)?", "", content).strip()
        content = re.sub(r"```$", "", content).strip()

    # If there's still leading/trailing prose, grab the outermost braces
    if not content.startswith("{"):
        start = content.find("{")
        end = content.rfind("}")
        if start != -1 and end != -1:
            content = content[start:end + 1]

    return content


FREE_FALLBACK_MODEL = "openrouter/free"


def _create_completion_with_retry(client, model, prompt, max_tokens=4096, temperature=0.3):
    """
    Calls the model, with two layers of resilience:

    - 404 ("model unavailable" / a specific :free slug got delisted):
      retry once against openrouter/free, which auto-selects from
      whatever free models are actually live right now.
    - 402 ("can only afford N tokens"): parse the affordable amount
      out of the error and retry once with a budget that fits,
      instead of failing outright on a low-credit account.
    """

    try:
        return client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature,
            max_tokens=max_tokens,
        )
    except (APIError, APIConnectionError, RateLimitError) as e:
        status = getattr(e, "status_code", None)

        if status == 404 and model != FREE_FALLBACK_MODEL:
            try:
                return client.chat.completions.create(
                    model=FREE_FALLBACK_MODEL,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
            except (APIError, APIConnectionError, RateLimitError):
                raise e  # surface the original error, it's more informative

        match = re.search(r"can only afford (\d+)", str(e))

        if not match:
            raise

        affordable = int(match.group(1))
        retry_budget = max(256, affordable - 50)  # small safety margin

        if retry_budget >= max_tokens:
            raise  # wouldn't help, don't loop pointlessly

        return client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature,
            max_tokens=retry_budget,
        )


def generate_company_report(company_name, crawled_pages, model, competitor_hints=None, api_key=None):

    if not (api_key or os.getenv("OPENROUTER_API_KEY")):
        return {
            "error": "No OpenRouter API key configured. Add one in the sidebar or your .env file.",
            "raw_response": ""
        }

    client = _get_client(api_key)

    website_content = ""

    for page in crawled_pages:
        website_content += f"""

URL:
{page['url']}

TITLE:
{page['title']}

CONTENT:
{page['content'][:4000]}
"""

    # Real search results for competitors, so the model grounds its answer
    # instead of guessing from training data (which can be stale or wrong).
    competitor_context = ""
    if competitor_hints:
        competitor_context = "\n\nReal search results about competitors (use these as your primary source, prefer real names/websites found here over guessing):\n"
        for item in competitor_hints:
            competitor_context += f"- {item.get('title')} | {item.get('link')} | {item.get('snippet')}\n"

    prompt = f"""
You are an expert business analyst.

Analyze the following company information.

Company:
{company_name}

Website Data:
{website_content}
{competitor_context}

Return ONLY valid JSON.

Required JSON format:

{{
  "company_name":"",
  "website":"",
  "phone":"",
  "address":"",
  "industry":"",
  "summary":"",
  "products_services":[],
  "pain_points":[],
  "competitors":[
      {{
        "name":"",
        "website":"",
        "reason":""
      }}
  ]
}}

Return ONLY valid JSON.

Rules:
- Return ONLY JSON.
- Do NOT use markdown.
- Do NOT use ```json.
- Every key MUST be enclosed in double quotes.
- Every string value MUST be enclosed in double quotes.
- Do not include comments.
- For competitors, prefer real companies found in the search results provided above over guessing.
- The JSON must be parseable using Python's json.loads().
"""

    try:
        response = _create_completion_with_retry(client, model, prompt, max_tokens=4096, temperature=0.3)
    except (APIError, APIConnectionError, RateLimitError) as e:
        return {
            "error": f"AI request failed: {str(e)}",
            "raw_response": ""
        }

    content = response.choices[0].message.content or ""

    cleaned = _extract_json(content)

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        print(content)  # optional, for debugging

        return {
            "error": "Invalid JSON returned",
            "raw_response": content
        }