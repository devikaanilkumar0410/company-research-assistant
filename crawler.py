import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import re

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/127.0 Safari/537.36"
    )
}

IMPORTANT_KEYWORDS = [
    "about",
    "product",
    "products",
    "service",
    "services",
    "solution",
    "solutions",
    "contact",
    "pricing",
    "career",
    "careers",
]

# Pages that match a keyword above but are never useful for research,
# and would otherwise get pulled in (e.g. "/contact-login").
EXCLUDE_KEYWORDS = [
    "login",
    "signin",
    "sign-in",
    "log-in",
    "signup",
    "sign-up",
    "register",
    "cart",
    "checkout",
    "account",
    "my-account",
    "wp-admin",
    "wp-login",
    ".pdf",
    ".jpg",
    ".jpeg",
    ".png",
    ".zip",
]

# Hard ceiling on how many pages we'll ever fetch beyond the homepage.
# Keeps the app responsive even on large sites with hundreds of matching links.
MAX_PAGES = 8


def normalize_url(url):
    """Strip fragments/trailing slash so equivalent URLs dedupe correctly."""

    parsed = urlparse(url)
    path = parsed.path.rstrip("/") or "/"
    return f"{parsed.scheme}://{parsed.netloc}{path}"


def clean_text(soup):
    """Remove unwanted HTML tags."""

    for tag in soup(["script", "style", "noscript", "svg", "footer"]):
        tag.decompose()

    text = soup.get_text(" ", strip=True)
    return " ".join(text.split())


def extract_contact_info(text):
    """Extract email and phone using regex."""

    emails = list(set(re.findall(r'[\w\.-]+@[\w\.-]+\.\w+', text)))

    phones = list(set(re.findall(
        r'\+?\d[\d\s\-\(\)]{7,}\d',
        text
    )))

    return emails, phones


def crawl_website(base_url, max_pages=MAX_PAGES):

    visited = set()

    pages = []

    try:
        response = requests.get(
            base_url,
            headers=HEADERS,
            timeout=10
        )

        soup = BeautifulSoup(response.text, "lxml")

    except Exception:
        return pages

    domain = urlparse(base_url).netloc

    # dict instead of set so we keep one representative URL per normalized page
    candidate_urls = {normalize_url(base_url): base_url}

    # Discover important internal pages
    for link in soup.find_all("a", href=True):

        href = link["href"]

        full_url = urljoin(base_url, href)

        parsed = urlparse(full_url)

        if parsed.netloc != domain:
            continue

        lower = full_url.lower()

        if any(bad in lower for bad in EXCLUDE_KEYWORDS):
            continue

        if any(keyword in lower for keyword in IMPORTANT_KEYWORDS):
            norm = normalize_url(full_url)
            candidate_urls.setdefault(norm, full_url)

    # Cap total pages so we never crawl more than max_pages, homepage included
    urls_to_crawl = list(candidate_urls.values())[:max_pages]

    # Crawl discovered pages
    for url in urls_to_crawl:

        norm = normalize_url(url)

        if norm in visited:
            continue

        visited.add(norm)

        try:

            response = requests.get(
                url,
                headers=HEADERS,
                timeout=10
            )

            if response.status_code != 200:
                continue

            soup = BeautifulSoup(response.text, "lxml")

            title = soup.title.text.strip() if soup.title else ""

            content = clean_text(soup)

            emails, phones = extract_contact_info(content)

            pages.append({
                "url": url,
                "title": title,
                "content": content,
                "emails": emails,
                "phones": phones
            })

        except Exception:
            continue

    return pages