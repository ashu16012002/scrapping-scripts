import json
import time
import logging
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager
import concurrent.futures

def setup_driver():
    """Setup a Chrome WebDriver instance."""
    options = Options()
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--start-maximized')
    return webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

def get_text(driver, selector, by=By.CSS_SELECTOR, timeout=10):
    """Safely extract text from an element."""
    try:
        return WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located((by, selector))
        ).text.strip()
    except (TimeoutException, NoSuchElementException):
        return ""

def extract_author(driver):
    authors_info = []
    
    # Try to find and click the "Show More" button if available
    try:
        button = driver.find_element(By.CSS_SELECTOR, 'button.button-link.button-link-primary.button-link-icon-right[id="show-more-btn"]')
        driver.execute_script("arguments[0].scrollIntoView(true);", button)
        time.sleep(0.5)
        driver.execute_script("arguments[0].click();", button)  # Click the button
        time.sleep(1.5)  # Wait for authors to load
    except NoSuchElementException:
        pass  # If button is not found, continue

    # Get all author elements
    author_elements = driver.find_elements(By.CSS_SELECTOR, "span.react-xocs-alternative-link")
    
    # Extract text from each author element and store it in authors_info list
    for author in author_elements:
        author_text = author.text.strip()
        if author_text:
            authors_info.append(author_text)  # Correctly appending text

    return "; ".join(authors_info) if authors_info else ""  # Now this runs AFTER the loop


def scrape_article(url):
    driver = setup_driver()
    driver.get(url)
    time.sleep(2)

    data = {
        "link": url,
        "doi": get_text(driver, 'div.ArticleIdentifierLinks a.doi.anchor-primary'),
        "title": get_text(driver, 'h1#screen-reader-main-title .title-text'),
        "author_info": extract_author(driver),
        "number": "",
        "abstract": "",
        "abstract_html": ""
    } 

    driver.quit()
    return data

def scrape_articles_parallel(urls, max_workers=3):
    """Scrape multiple articles in parallel."""
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        return list(executor.map(scrape_article, urls))
def main():
    """Main function to read URLs, scrape data, and save results."""
    logging.basicConfig(filename='scraper.log', level=logging.ERROR, format='%(asctime)s - %(levelname)s - %(message)s')

    try:
        with open('article_urls.json', 'r') as f:
            urls = json.load(f)
    except Exception as e:
        logging.error(f"Error loading URLs: {str(e)}")
        return

    articles_data = scrape_articles_parallel(urls)

    with open('scraped_data.json', 'w', encoding='utf-8') as f:
        json.dump(articles_data, f, indent=4, ensure_ascii=False)

    print(f"Successfully scraped {len(articles_data)} articles")

if __name__ == "__main__":
    main()