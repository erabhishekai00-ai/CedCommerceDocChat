import requests
from bs4 import BeautifulSoup
import json
import time
from urllib.parse import urljoin
import os
import re

BASE_URL = "https://docs.cedcommerce.com"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
}

# Main BigCommerce documentation entry pages
BIGCOMMERCE_DOCS = [
    "/bigcommerce/fruugo-bigcommerce-integration-guide/",
    "/bigcommerce/newegg-bigcommerce-integration-guide/",
    "/bigcommerce/sears-bigcommerce-integration-guide/",
    "/bigcommerce/walmart-bigcommerce-integration-guide/",
    "/bigcommerce/wish-bigcommerce-integration-guide/",
    "/bigcommerce/bonanza-marketplace-integration-guide/",
    "/bigcommerce/bigcommerce-google-express-user-manual/",
    "/bigcommerce/walmart-canada-bigcommerce-integration/",
]

def fetch_page(url):
    """Fetch a page and return BeautifulSoup object."""
    try:
        response = requests.get(url, headers=HEADERS, timeout=15)
        response.raise_for_status()
        return BeautifulSoup(response.text, 'html.parser')
    except Exception as e:
        print(f"  Error fetching {url}: {e}")
        return None

def extract_doc_content(soup):
    """Extract documentation content from page."""
    content = []

    # Try to find main content area
    main_content = soup.find('article') or soup.find('div', class_=re.compile(r'content|entry|post|doc'))

    if main_content:
        for tag in main_content.find_all(['h1', 'h2', 'h3', 'h4', 'p', 'li', 'td', 'th']):
            text = tag.get_text(strip=True)
            if text and len(text) > 10:
                content.append(text)
    else:
        for tag in soup.find_all(['h1', 'h2', 'h3', 'h4', 'p', 'li']):
            text = tag.get_text(strip=True)
            if text and len(text) > 10:
                content.append(text)

    return content

def get_sidebar_links(soup, base_doc_url):
    """Extract all sub-page links from sidebar navigation."""
    links = set()

    # Find sidebar/navigation elements
    sidebar = soup.find('aside') or soup.find('nav') or soup.find('div', class_=re.compile(r'sidebar|menu|nav|toc'))

    if sidebar:
        for a in sidebar.find_all('a', href=True):
            href = a['href']
            if href.startswith('/'):
                full_url = urljoin(BASE_URL, href)
            elif href.startswith('http'):
                full_url = href
            elif not href.startswith('#'):
                full_url = urljoin(base_doc_url, href)
            else:
                continue

            # Only include docs.cedcommerce.com links
            if 'docs.cedcommerce.com' in full_url and '/bigcommerce' in full_url:
                links.add(full_url)

    # Also look for links in the main content that might be sub-pages
    main_content = soup.find('article') or soup.find('div', class_=re.compile(r'content|entry'))
    if main_content:
        for a in main_content.find_all('a', href=True):
            href = a['href']
            if href.startswith('/bigcommerce'):
                full_url = urljoin(BASE_URL, href)
                links.add(full_url)

    return links

def scrape_doc_page(url):
    """Scrape a documentation page."""
    soup = fetch_page(url)
    if not soup:
        return None, set()

    title = soup.title.string if soup.title else url.split('/')[-2]
    content = extract_doc_content(soup)

    # Get sub-page links
    sub_links = get_sidebar_links(soup, url)

    if not content:
        return None, sub_links

    return {
        "url": url,
        "title": title.replace(" - CedCommerce", "").replace(" Products Documentation", "").replace(" Docs", "").strip(),
        "type": "documentation",
        "content": content
    }, sub_links

def scrape_bigcommerce_docs():
    """Main scraping function - follows all sidebar links."""
    all_data = []
    visited = set()
    to_visit = set()

    # Add main doc pages
    for doc_path in BIGCOMMERCE_DOCS:
        to_visit.add(f"{BASE_URL}{doc_path}")

    print(f"Starting deep scrape of BigCommerce documentation...")
    print(f"Initial pages: {len(to_visit)}\n")

    while to_visit:
        url = to_visit.pop()

        if url in visited:
            continue

        # Normalize URL
        url = url.rstrip('/')
        if url in visited:
            continue

        print(f"Scraping: {url}")
        data, sub_links = scrape_doc_page(url)

        if data and data["content"]:
            all_data.append(data)
            print(f"  -> Extracted {len(data['content'])} text blocks")

            # Add new sub-links to visit
            new_links = sub_links - visited
            if new_links:
                print(f"  -> Found {len(new_links)} sub-pages to scrape")
                to_visit.update(new_links)
        else:
            print(f"  -> No content found")

        visited.add(url)
        visited.add(url + '/')  # Also mark with trailing slash
        time.sleep(0.3)  # Be respectful to the server

    return all_data

def save_data(data, filename="data/raw/bigcommerce_docs.json"):
    """Save scraped data to JSON file."""
    os.makedirs(os.path.dirname(filename), exist_ok=True)
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print(f"\nSaved {len(data)} pages to {filename}")

if __name__ == "__main__":
    scraped_data = scrape_bigcommerce_docs()
    save_data(scraped_data)

    # Print summary
    print("\n--- Scrape Summary ---")
    total_blocks = 0
    for item in scraped_data:
        blocks = len(item['content'])
        total_blocks += blocks
        print(f"- {item['title'][:60]}... ({blocks} blocks)")

    print(f"\nTotal: {len(scraped_data)} pages, {total_blocks} text blocks")
