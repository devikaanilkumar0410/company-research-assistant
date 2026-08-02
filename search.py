import os
import requests
from dotenv import load_dotenv

load_dotenv()


def _get_headers(api_key=None):
    return {
        "X-API-KEY": api_key or os.getenv("SERPER_API_KEY"),
        "Content-Type": "application/json"
    }


def is_url(text):
    return text.startswith("http://") or text.startswith("https://")


def search_company(company, api_key=None):

    # If the user already entered a website
    if is_url(company):
        return {
            "company_name": "",
            "website": company,
            "search_results": []
        }

    if not (api_key or os.getenv("SERPER_API_KEY")):
        return {
            "company_name": company,
            "website": "",
            "search_results": [],
            "error": "No Serper API key configured. Add one in the sidebar or your .env file."
        }

    payload = {
        "q": f"{company} official website"
    }

    try:
        response = requests.post(
            "https://google.serper.dev/search",
            headers=_get_headers(api_key),
            json=payload,
            timeout=10
        )
        response.raise_for_status()
        data = response.json()
    except (requests.RequestException, ValueError):
        # Serper down/timeout/rate-limited — fail soft instead of crashing the app
        return {
            "company_name": company,
            "website": "",
            "search_results": []
        }

    organic = data.get("organic", [])

    website = organic[0]["link"] if organic else ""

    return {
        "company_name": company,
        "website": website,
        "search_results": organic
    }


def search_competitors(company_name, industry="", max_results=5, api_key=None):
    """
    Grounds competitor discovery in real search results instead of
    relying purely on the LLM's memory. Returns a list of
    {"title", "link", "snippet"} the AI prompt can cite from.
    """

    if not company_name or not (api_key or os.getenv("SERPER_API_KEY")):
        return []

    query = f"top competitors of {company_name}"
    if industry:
        query += f" in {industry}"

    payload = {"q": query}

    try:
        response = requests.post(
            "https://google.serper.dev/search",
            headers=_get_headers(api_key),
            json=payload,
            timeout=10
        )
        response.raise_for_status()
        data = response.json()
    except (requests.RequestException, ValueError):
        return []

    organic = data.get("organic", [])[:max_results]

    return [
        {
            "title": item.get("title", ""),
            "link": item.get("link", ""),
            "snippet": item.get("snippet", ""),
        }
        for item in organic
    ]