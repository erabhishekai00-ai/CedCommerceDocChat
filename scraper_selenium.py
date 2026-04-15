import json
import time
import os
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException

BASE_URL = "https://docs.cedcommerce.com"

# Main BigCommerce documentation pages
BIGCOMMERCE_DOCS = [
    "/bigcommerce/walmart-bigcommerce-integration-guide/",
    "/bigcommerce/fruugo-bigcommerce-integration-guide/",
    "/bigcommerce/newegg-bigcommerce-integration-guide/",
    "/bigcommerce/sears-bigcommerce-integration-guide/",
    "/bigcommerce/wish-bigcommerce-integration-guide/",
    "/bigcommerce/bonanza-marketplace-integration-guide/",
    "/bigcommerce/bigcommerce-google-express-user-manual/",
    "/bigcommerce/walmart-canada-bigcommerce-integration/",
]

def setup_driver():
    """Setup Chrome driver with headless mode."""
    options = Options()
    options.add_argument('--headless')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--disable-gpu')
    options.add_argument('--window-size=1920,1080')
    options.add_argument('user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36')

    driver = webdriver.Chrome(options=options)
    return driver

def get_section_urls(driver, base_url):
    """Get all section URLs from sidebar."""
    section_urls = []

    try:
        # Find all sidebar links with ?section= parameter
        links = driver.find_elements(By.CSS_SELECTOR, "a[href*='?section=']")

        for link in links:
            try:
                href = link.get_attribute('href')
                text = link.text.strip()
                if href and text:
                    section_urls.append({
                        'name': text,
                        'url': href
                    })
            except:
                continue

    except Exception as e:
        print(f"  Error getting sections: {e}")

    # Remove duplicates
    seen = set()
    unique_sections = []
    for s in section_urls:
        if s['url'] not in seen:
            seen.add(s['url'])
            unique_sections.append(s)

    return unique_sections

def extract_content(driver):
    """Extract all text content from current page."""
    content = []

    try:
        # Wait for content
        time.sleep(1)

        # Get all text elements from content area
        selectors = [
            ".entry-content h1", ".entry-content h2", ".entry-content h3",
            ".entry-content h4", ".entry-content p", ".entry-content li",
            ".entry-content td", ".entry-content th",
            ".doc-sec-content h1", ".doc-sec-content h2", ".doc-sec-content h3",
            ".doc-sec-content p", ".doc-sec-content li"
        ]

        for selector in selectors:
            try:
                elements = driver.find_elements(By.CSS_SELECTOR, selector)
                for el in elements:
                    text = el.text.strip()
                    if text and len(text) > 15 and text not in content:
                        content.append(text)
            except:
                continue

    except Exception as e:
        print(f"  Extract error: {e}")

    return content

def scrape_doc_with_selenium(driver, doc_url):
    """Scrape a doc page by visiting each section URL."""
    all_content = []
    sections_scraped = []

    print(f"\nScraping: {doc_url}")

    # Load main page
    driver.get(doc_url)
    time.sleep(2)

    # Get title
    try:
        title = driver.title.replace(" - CedCommerce", "").replace(" Docs", "").strip()
    except:
        title = doc_url.split('/')[-2]

    # Get all section URLs
    sections = get_section_urls(driver, doc_url)
    print(f"  -> Found {len(sections)} sections")

    # Visit each section URL
    for i, section in enumerate(sections):
        try:
            section_name = section['name'][:25]
            section_url = section['url']

            # Navigate to section
            driver.get(section_url)
            time.sleep(1.5)  # Wait for content to load

            # Extract content
            content = extract_content(driver)

            # Add new content
            new_content = [c for c in content if c not in all_content]

            if new_content:
                all_content.extend(new_content)
                sections_scraped.append(section_name)
                print(f"  -> [{i+1}/{len(sections)}] {section_name}: +{len(new_content)} blocks")
            else:
                print(f"  -> [{i+1}/{len(sections)}] {section_name}: (no new content)")

        except Exception as e:
            print(f"  -> [{i+1}/{len(sections)}] Error: {e}")
            continue

    # Remove duplicates while preserving order
    seen = set()
    unique_content = []
    for item in all_content:
        if item not in seen:
            seen.add(item)
            unique_content.append(item)

    print(f"  -> Total: {len(unique_content)} unique blocks from {len(sections_scraped)} sections")

    if not unique_content:
        return None

    return {
        "url": doc_url,
        "title": title,
        "type": "documentation",
        "sections_scraped": sections_scraped,
        "content": unique_content
    }

def scrape_all_docs():
    """Scrape all BigCommerce documentation pages."""
    driver = setup_driver()
    all_data = []

    print("="*60)
    print("Selenium Deep Scraper - BigCommerce Documentation")
    print("="*60)

    try:
        for doc_path in BIGCOMMERCE_DOCS:
            url = f"{BASE_URL}{doc_path}"

            try:
                data = scrape_doc_with_selenium(driver, url)
                if data:
                    all_data.append(data)
            except Exception as e:
                print(f"  -> Error: {e}")
                continue

    finally:
        driver.quit()

    return all_data

def save_data(data, filename="data/raw/bigcommerce_docs.json"):
    """Save scraped data to JSON file."""
    os.makedirs(os.path.dirname(filename), exist_ok=True)
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print(f"\nSaved {len(data)} pages to {filename}")

if __name__ == "__main__":
    scraped_data = scrape_all_docs()
    save_data(scraped_data)

    # Summary
    print("\n" + "="*60)
    print("SCRAPE SUMMARY")
    print("="*60)

    total_blocks = 0
    total_sections = 0

    for item in scraped_data:
        blocks = len(item['content'])
        sections = len(item.get('sections_scraped', []))
        total_blocks += blocks
        total_sections += sections
        print(f"- {item['title'][:50]}... ({blocks} blocks, {sections} sections)")

    print(f"\nTotal: {len(scraped_data)} docs, {total_sections} sections, {total_blocks} text blocks")
