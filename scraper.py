"""
Simple, polite article scraper using requests + BeautifulSoup.
This script checks robots.txt first and aborts if scraping is disallowed.
Use only for learning or when you have explicit permission.
"""

import time
import json
from urllib.parse import urlparse
import urllib.robotparser
import requests
from bs4 import BeautifulSoup

USER_AGENT = "StudentNewsScraper/1.0 (contact: your-email@example.com)"

def allowed_by_robots(url, ua=USER_AGENT):
    parsed = urlparse(url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    rp = urllib.robotparser.RobotFileParser()
    rp.set_url(robots_url)
    try:
        rp.read()
    except Exception:
        # if robots.txt cannot be read, treat as disallowed by default
        return False
    return rp.can_fetch(ua, url)

def clean_soup_for_article(soup):
    # remove common non-article nodes
    for tag in soup(["script", "style", "header", "footer", "nav", "aside", "form", "noscript"]):
        tag.decompose()
    return soup

def extract_article(url):
    if not allowed_by_robots(url):
        raise RuntimeError("Scraping disallowed by robots.txt. Obtain permission before proceeding.")

    headers = {"User-Agent": USER_AGENT}
    resp = requests.get(url, headers=headers, timeout=15)
    resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "html.parser")
    clean_soup_for_article(soup)

    # try to find article container; fallback to whole document
    article = soup.find("article") or soup.find("main") or soup

    # remove widgets with obvious class hints
    for node in article.find_all(class_=lambda c: c and ("related" in c or "share" in c or "social" in c or "carousel" in c)):
        node.decompose()

    # title
    title_tag = article.find(["h1", "h2"]) or soup.find("title")
    title = title_tag.get_text(strip=True) if title_tag else ""

    # author (attempt common meta or span)
    author = None
    author_meta = soup.find("meta", {"name": "author"}) or soup.find(class_=lambda c: c and "author" in c.lower())
    if author_meta:
        author = author_meta.get("content") if author_meta.has_attr("content") else author_meta.get_text(strip=True)

    # publish date (try meta or time tag)
    pub_date = None
    pub_meta = soup.find("meta", {"property": "article:published_time"}) or soup.find("time")
    if pub_meta:
        pub_date = pub_meta.get("content") if pub_meta.has_attr("content") else pub_meta.get_text(strip=True)

    # paragraphs: keep only reasonably long paragraphs to avoid captions and widgets
    paragraphs = []
    for p in article.find_all("p"):
        text = p.get_text(" ", strip=True)
        if len(text) >= 40:
            paragraphs.append(text)

    article_text = "\n\n".join(paragraphs).strip()

    return {
        "url": url,
        "title": title,
        "author": author,
        "publish_date": pub_date,
        "text": article_text,
        "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    }

if __name__ == "__main__":
    url = "https://www.thehindu.com/news/national/tamil-nadu/dhinakaran-urges-tamil-nadu-to-ensure-safety-of-medical-professionals/article70127520.ece"
    try:
        article = extract_article(url)
        print(json.dumps(article, indent=2, ensure_ascii=False))
    except Exception as e:
        print("Error:", e)
