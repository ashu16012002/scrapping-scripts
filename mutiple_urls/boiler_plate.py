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
from bs4 import BeautifulSoup


def setup_driver():
    """Setup and return a configured Chrome driver instance."""
    options = Options()
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--start-maximized')
    options.add_argument('--headless=new')  # Optional: run in background
    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=options)


def wait_for_element(driver, selector, by=By.XPATH, timeout=60):
    """Wait for element to be present and return it."""
    return WebDriverWait(driver, timeout).until(
        EC.presence_of_element_located((by, selector))
    )


def get_text_safely(driver, selector, by=By.XPATH):
    """Safely get text from an element with error handling."""
    try:
        element = wait_for_element(driver, selector, by)
        return element.text.strip().replace('\n', ' ').replace('\r', ' ')
    except (TimeoutException, NoSuchElementException):
        return ""


def get_html_safely(driver, selector, by=By.XPATH):
    """Safely get HTML from an element with error handling and prettify."""
    try:
        element = wait_for_element(driver, selector, by)
        html = element.get_attribute('outerHTML')
        soup = BeautifulSoup(html, 'html.parser')
        return soup.prettify()
    except (TimeoutException, NoSuchElementException):
        return ""


def scrape_article(url):
    """Scrape a single article's data."""
    driver = None
    failures = []

    try:
        driver = setup_driver()
        driver.get(url)
        time.sleep(3)  # Adjust if needed

        # TODO: Replace below with your own scraping logic and XPaths
        title = get_text_safely(driver, "YOUR_XPATH_HERE")
        abstract = get_text_safely(driver, "YOUR_XPATH_HERE")
        # etc...

        result = {
            "link": url,
            "title": title,
            "abstract": abstract,
            # Add your fields here
        }

        return result, failures

    except Exception as e:
        failures.append(f"General error: {str(e)}")
        return None, failures

    finally:
        if driver:
            driver.quit()


def scrape_articles_parallel(urls, max_workers=3):
    """Scrape multiple articles in parallel."""
    articles_data = [None] * len(urls)
    failed_urls = {}
    total_urls = len(urls)
    completed_urls = 0

    print(f"Starting to scrape {total_urls} URLs...")

    url_to_index = {url: idx for idx, url in enumerate(urls)}

    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_url = {executor.submit(scrape_article, url): url for url in urls}

        for future in concurrent.futures.as_completed(future_to_url):
            url = future_to_url[future]
            index = url_to_index[url]
            try:
                data, failures = future.result()
                if data:
                    articles_data[index] = data
                if failures:
                    failed_urls[url] = failures
                completed_urls += 1
                print(f"Scraped {completed_urls}/{total_urls} URLs...")
            except Exception as e:
                logging.error(f"Error processing {url}: {str(e)}")
                failed_urls[url] = ["Failed to process URL"]
                completed_urls += 1

    articles_data = [item for item in articles_data if item is not None]

    if failed_urls:
        try:
            with open('failed_urls.json', 'w', encoding='utf-8') as f:
                json.dump(failed_urls, f, indent=4, ensure_ascii=False)
        except Exception as e:
            print(f"Error saving failed URLs: {str(e)}")

    return articles_data


def main():
    # Configure logging
    logging.basicConfig(
        filename='scraper.log',
        level=logging.ERROR,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )

    # Load URLs
    try:
        with open('article_urls.json', 'r') as f:
            urls = json.load(f)
    except Exception as e:
        logging.error(f"Error loading URLs: {str(e)}")
        return

    # Scrape articles
    articles_data = scrape_articles_parallel(urls)

    # Save results
    if articles_data:
        try:
            with open('results.json', 'w', encoding='utf-8') as f:
                json.dump(articles_data, f, indent=4, ensure_ascii=False)
            print(f"Successfully scraped {len(articles_data)} articles")
        except Exception as e:
            logging.error(f"Error saving data: {str(e)}")
    else:
        print("No articles were successfully scraped")


if __name__ == "__main__":
    main()
