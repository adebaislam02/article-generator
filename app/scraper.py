import trafilatura
import httpx
from app.config import SERPAPI_KEY

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

BLOCKED_DOMAINS = ["zhihu.com", "routard.com", "reddit.com", "twitter.com", "facebook.com"]

def search_similar_articles(headline: str, content: str, max_results: int = 10):
    query = headline
    results = []

    response = httpx.get(
        "https://serpapi.com/search",
        params={
            "q": query,
            "tbm": "nws",
            "num": max_results,
            "api_key": SERPAPI_KEY
        },
        timeout=15
    )

    data = response.json()
    news_results = data.get("news_results", [])

    for result in news_results:
        url = result.get("link")
        if url and not any(domain in url for domain in BLOCKED_DOMAINS):
            results.append({
                "url": url,
                "title": result.get("title", ""),
                "snippet": result.get("snippet", "")
            })

    return results


def scrape_article(url: str):
    try:
        response = httpx.get(url, headers=HEADERS, timeout=10, follow_redirects=True)
        print(f"URL: {url} | Status: {response.status_code}")
        if response.status_code != 200:
            print(f"Skipping {url} - status {response.status_code}")
            return None
        html = response.text
    except Exception as e:
        print(f"Failed to fetch {url}: {e}")
        return None

    metadata = trafilatura.extract_metadata(html)
    content = trafilatura.extract(html)
    if not content:
        print(f"trafilatura returned None for {url}")
        return None

    headline = (metadata.title if metadata and metadata.title else url)

    return {
        "headline": headline,
        "content": content,
        "source_url": url
    }
