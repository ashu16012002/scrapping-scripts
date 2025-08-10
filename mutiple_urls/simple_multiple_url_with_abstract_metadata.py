import json
import time
import logging
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException, ElementClickInterceptedException
from webdriver_manager.chrome import ChromeDriverManager
import concurrent.futures

def setup_driver():
    """Setup and return a configured Chrome driver instance."""
    options = Options()
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--start-maximized')
    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=options)

def wait_for_element(driver, selector, by=By.CSS_SELECTOR, timeout=10):
    """Wait for element to be present and return it."""
    try:
        return WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located((by, selector))
        )
    except TimeoutException:
        logging.error(f"Timeout waiting for element: {selector}")
        return None

def get_text_safely(driver, selector, by=By.CSS_SELECTOR):
    """Safely get text from an element with error handling."""
    try:
        element = wait_for_element(driver, selector, by)
        if element:
            return element.text.strip()
        return ""
    except (TimeoutException, NoSuchElementException) as e:
        logging.error(f"Error getting text for selector {selector}: {str(e)}")
        return ""  

def scrape_article(url):
    """Scrape a single article's data."""
    driver = None
    failures = []
    
    try:
        driver = setup_driver()
        driver.get(url)
        time.sleep(3)  # Initial load wait
        
        # Main container for all content
        main_container = wait_for_element(driver, "")
        if not main_container:
            failures.append("Main container not found")
            return None, failures
        
        result = {}
        return result, failures
        
    except Exception as e:
        logging.error(f"General error scraping {url}: {str(e)}")
        failures.append(f"General error: {str(e)}")
        return None, failures
        
    finally:
        if driver:
            driver.quit()

def scrape_articles_parallel(urls, max_workers=3):
    """Scrape multiple articles in parallel."""
    articles_data = []
    failed_urls = {}
    total_urls = len(urls)
    completed_urls = 0
    
    print(f"Starting to scrape {total_urls} URLs...")
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_url = {executor.submit(scrape_article, url): url for url in urls}
        
        for future in concurrent.futures.as_completed(future_to_url):
            url = future_to_url[future]
            try:
                data, failures = future.result()
                if data:
                    articles_data.append(data)
                if failures:
                    failed_urls[url] = failures
                completed_urls += 1
                print(f"Scraped {completed_urls}/{total_urls} URLs...")
            except Exception as e:
                logging.error(f"Error processing {url}: {str(e)}")
                failed_urls[url] = ["Failed to process URL"]
                completed_urls += 1
                print(f"Failed URL {completed_urls}/{total_urls}")
    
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
        print(f"Loaded {len(urls)} URLs from article_urls.json")
    except Exception as e:
        logging.error(f"Error loading URLs: {str(e)}")
        print(f"Error loading URLs: {str(e)}")
        return
    
    # Scrape articles
    articles_data = scrape_articles_parallel(urls)
    
    # Save results
    if articles_data:
        try:
            output_filename = 'scraped_data.json'
            with open(output_filename, 'w', encoding='utf-8') as f:
                json.dump(articles_data, f, indent=4, ensure_ascii=False)
            print(f"Successfully scraped {len(articles_data)} articles. Data saved to {output_filename}")
        except Exception as e:
            logging.error(f"Error saving data: {str(e)}")
            print(f"Error saving data: {str(e)}")
    else:
        print("No articles were successfully scraped")

if __name__ == "__main__":
    main()

