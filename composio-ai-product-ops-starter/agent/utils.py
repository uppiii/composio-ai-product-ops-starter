import re
from urllib.parse import urljoin, urlparse
import requests
from bs4 import BeautifulSoup
from requests.exceptions import RequestException

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) ComposioResearchAgent/1.0"

AUTH_PATTERNS = {
    "OAuth2": [r"OAuth\s*2", r"OAuth2", r"OAuth 2\.0", r"OAuth 2", r"grant_type", r"authorization code", r"response_type", r"refresh token", r"client_id", r"client_secret", r"authorization header"],
    "API key": [r"API\s*key", r"api_key", r"X-API-KEY", r"X-API-Key", r"API-Key", r"api key", r"API token", r"personal access token", r"PAT", r"access token", r"X-Shopify-Access-Token"],
    "Basic": [r"Basic auth", r"Basic authentication", r"Authorization:\s*Basic"],
    "token": [r"Bearer token", r"Bearer\s+", r"token-based", r"JWT", r"token\b", r"access token", r"Authorization:\s*Bearer"],
    "Other": [r"SAML", r"cookie", r"session cookie", r"service account", r"SSH key"]
}

API_PATTERNS = {
    "REST": [
        r"REST API", r"RESTful", r"RESTful API", r"HTTP API", r"GET /", r"POST /", r"PUT /", r"DELETE /", r"PATCH /",
        r"curl ", r"curl -X", r"OpenAPI", r"Swagger", r"endpoint", r"request body", r"response body", r"status code",
        r"application/json", r"https://api\.", r"http://api\."
    ],
    "GraphQL": [r"GraphQL", r"graphql", r"query \{", r"mutation \{"],
    "Webhooks": [r"webhook"],
    "SDK": [r"SDK", r"client library", r"software development kit", r"npm package", r"pip install"]
}

SELF_SERVE_POSITIVE = [
    r"sign up", r"start for free", r"free trial", r"create an account", r"developer account",
    r"developer portal", r"self[- ]serve", r"sandbox", r"try for free", r"register", r"create app"
]
SELF_SERVE_NEGATIVE = [
    r"contact sales", r"request access", r"partner", r"partner with us", r"enterprise only",
    r"approval", r"paid plan", r"sales team", r"quote", r"demo", r"restricted"
]

BUILDABLE_NEGATIVE = [
    r"not available", r"restricted", r"enterprise", r"partnership", r"contact sales", r"request access",
    r"invite only", r"private preview", r"beta by invitation"
]

def normalize_url(url):
    if not url:
        return url
    url = url.strip()
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    return url


def is_docs_url(url):
    if not url:
        return False
    lowered = url.lower()
    return any(keyword in lowered for keyword in ["docs", "developer", "api", "openapi", "graphql", "swagger", "reference"])


def fetch_html(url, timeout=20):
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"
    }
    try:
        response = requests.get(url, headers=headers, timeout=timeout, allow_redirects=True)
        response.raise_for_status()
        return response.text, response.url, response.status_code
    except RequestException:
        return None, None, None


def fetch_html_playwright(url, timeout=30):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return None, None, None
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(user_agent=USER_AGENT)
            page.goto(url, timeout=timeout * 1000, wait_until='networkidle')
            page.wait_for_timeout(3000)
            content = page.evaluate('document.documentElement.outerHTML')
            final_url = page.url
            browser.close()
            return content, final_url, 200
    except Exception:
        return None, None, None


def clean_text(html):
    if not html:
        return ""
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style", "header", "footer", "nav", "noscript"]):
        tag.decompose()
    text = soup.get_text(separator=" ", strip=True)
    return re.sub(r"\s+", " ", text)


def find_links(html, base_url):
    soup = BeautifulSoup(html or "", "lxml")
    links = []
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if href.startswith("#") or href.lower().startswith("javascript:"):
            continue
        absolute = urljoin(base_url, href)
        links.append((absolute, a.get_text(separator=" ", strip=True)))
    return links


def find_documentation_candidates(html, base_url):
    candidates = []
    for url, text in find_links(html, base_url):
        lowered_text = text.lower()
        if is_docs_url(url) or any(keyword in lowered_text for keyword in ["docs", "developer", "api", "reference", "documentation", "graphql", "authentication", "auth", "openapi", "swagger", "rest", "webhook"]):
            candidates.append(url)
    return list(dict.fromkeys(candidates))


def prioritize_documentation_urls(urls):
    def score(url):
        lower = url.lower()
        score_value = 0
        if 'docs' in lower:
            score_value += 100
        if 'api' in lower:
            score_value += 50
        if 'developer' in lower:
            score_value += 40
        if 'openapi' in lower or 'swagger' in lower:
            score_value += 90
        if 'reference' in lower:
            score_value += 60
        if 'graphql' in lower:
            score_value += 80
        if 'auth' in lower or 'authentication' in lower:
            score_value += 70
        if 'rest' in lower:
            score_value += 45
        if 'webhook' in lower:
            score_value += 30
        if 'event' in lower or 'signup' in lower or 'form' in lower or 'privacy' in lower:
            score_value -= 30
        return -score_value, url
    return sorted(urls, key=score)


def guess_documentation_urls(base_url):
    parsed = urlparse(base_url)
    host = parsed.hostname or ''
    if host.startswith('www.'):
        host = host[4:]

    prefixes = ['', 'developer.', 'developers.', 'docs.', 'api.']
    suffixes = ['', '/docs', '/developer', '/developers', '/developers/docs', '/developers/api', '/docs/api', '/api', '/api/docs']
    guesses = []
    for prefix in prefixes:
        for suffix in suffixes:
            url = f"https://{prefix}{host}{suffix}"
            if url not in guesses:
                guesses.append(url)
    return guesses


def regex_find_any(patterns, text):
    found = []
    for label, patterns_list in patterns.items():
        for pattern in patterns_list:
            if re.search(pattern, text, re.IGNORECASE):
                found.append(label)
                break
    return found


def detect_auth_methods(text):
    methods = regex_find_any(AUTH_PATTERNS, text)
    if not methods:
        if re.search(r"Authorization\s*[:=]\s*Bearer", text, re.IGNORECASE):
            methods.append("token")
        elif re.search(r"\bOAuth\b", text, re.IGNORECASE):
            methods.append("OAuth2")
        elif re.search(r"API\s*(?:key|token)", text, re.IGNORECASE):
            methods.append("API key")
        elif re.search(r"Authorization", text, re.IGNORECASE):
            methods.append("token")
    if not methods and re.search(r"\b(auth|authentica|credential|login|token|key|secret)\b", text, re.IGNORECASE):
        methods.append("token")
    return sorted(set(methods))


def detect_api_surface(text):
    discovered = regex_find_any(API_PATTERNS, text)
    if not discovered:
        if re.search(r"\bAPI\b", text, re.IGNORECASE) and re.search(r"endpoint|request|response|json|status code|curl", text, re.IGNORECASE):
            return "REST"
        return "Unknown or undocumented public API surface"
    pieces = []
    if "GraphQL" in discovered:
        pieces.append("GraphQL")
    if "REST" in discovered:
        pieces.append("REST")
    if "Webhooks" in discovered:
        pieces.append("Webhooks")
    if "SDK" in discovered and len(pieces) == 0:
        pieces.append("SDK / client library coverage")
    return ", ".join(pieces)


def detect_self_serve(text):
    positive = any(re.search(pattern, text, re.IGNORECASE) for pattern in SELF_SERVE_POSITIVE)
    negative = any(re.search(pattern, text, re.IGNORECASE) for pattern in SELF_SERVE_NEGATIVE)
    docs_signal = bool(re.search(r"developer|docs|api|openapi|swagger|reference|authentication|auth", text, re.IGNORECASE))
    if positive and not negative:
        return "self-serve / trial available"
    if negative and not positive:
        return "gated / contact sales"
    if positive and negative:
        return "self-serve with gated features"
    if docs_signal:
        return "self-serve / trial available"
    return "unknown"


def detect_buildability(api_surface, self_serve, text):
    if "Unknown" in api_surface:
        return "unclear / needs more research"
    if (self_serve.startswith("self-serve") and "REST" in api_surface) or "GraphQL" in api_surface:
        return "likely buildable today"
    if self_serve.startswith("gated"):
        return "not buildable without partnership or paid plan"
    if any(re.search(pattern, text, re.IGNORECASE) for pattern in BUILDABLE_NEGATIVE):
        return "not buildable without partnership"
    return "likely buildable with more research"


def select_evidence_urls(base_url, html):
    candidates = find_documentation_candidates(html, base_url)
    candidates = prioritize_documentation_urls(candidates)
    selected = [base_url]
    for url in candidates:
        if url not in selected:
            selected.append(url)

    if len(selected) == 1:
        for guess in guess_documentation_urls(base_url):
            if guess not in selected:
                selected.append(guess)
                if len(selected) >= 3:
                    break
    return selected[:3]
