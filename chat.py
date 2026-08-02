import os
import re
from dotenv import load_dotenv
from openai import OpenAI, APIError, APIConnectionError, RateLimitError

load_dotenv()


def _get_client(api_key=None):
    return OpenAI(
        api_key=api_key or os.getenv("OPENROUTER_API_KEY"),
        base_url="https://openrouter.ai/api/v1"
    )


FREE_FALLBACK_MODEL = "openrouter/free"


def _create_completion_with_retry(client, model, prompt, max_tokens=1024):
    """
    Same 402/404-recovery logic as ai.py: if OpenRouter says we can only
    afford N tokens, retry once with a budget that fits; if the model is
    unavailable (404), retry once against openrouter/free.
    """

    try:
        return client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=max_tokens,
        )
    except (APIError, APIConnectionError, RateLimitError) as e:
        status = getattr(e, "status_code", None)

        if status == 404 and model != FREE_FALLBACK_MODEL:
            try:
                return client.chat.completions.create(
                    model=FREE_FALLBACK_MODEL,
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=max_tokens,
                )
            except (APIError, APIConnectionError, RateLimitError):
                raise e

        match = re.search(r"can only afford (\d+)", str(e))

        if not match:
            raise

        affordable = int(match.group(1))
        retry_budget = max(128, affordable - 50)

        if retry_budget >= max_tokens:
            raise

        return client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=retry_budget,
        )


def ask_company_question(report, question, model, api_key=None):

    if not (api_key or os.getenv("OPENROUTER_API_KEY")):
        return "No OpenRouter API key configured. Add one in the sidebar or your .env file."

    client = _get_client(api_key)

    prompt = f"""
You are an AI Company Research Assistant.

Here is the company report:

{report}

Answer the user's question only using this information.

Question:
{question}
"""

    try:
        response = _create_completion_with_retry(client, model, prompt, max_tokens=1024)
    except (APIError, APIConnectionError, RateLimitError) as e:
        return f"AI request failed: {str(e)}"

    return response.choices[0].message.content