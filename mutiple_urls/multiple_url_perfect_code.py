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
        # Get the outerHTML
        html = element.get_attribute('outerHTML')
        
        # Prettify the HTML using BeautifulSoup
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
        time.sleep(3)  # Initial load wait
        
        # Your scraping logic here (using XPath)
        # For example: scraping title, DOI, abstract, etc.
        title_element = get_text_safely(driver, "//section[@class='titleContent']")
        if not title_element:
            failures.append("title not found")     

        author_info_element = get_text_safely(driver,"//section[@class='field_ChildList_Role']")    
        if not author_info_element:
            failures.append("author_info not found")

        abstract_text_element = get_text_safely(driver, "//section[@class='field_Abstract']") 
        if not abstract_text_element:
            failures.append("abstract_element not found")    

        # Get the abstract HTML
        abstract_html_element = get_html_safely(driver, "//section[@class='field_Abstract']")
        if not abstract_html_element:
            failures.append("abstract_html not found")

        date_element = get_text_safely(driver, "//section[contains(@class, 'itemDateTime')]//p[contains(@class, 'SlotDate')]")
        if not date_element:
            failures.append("date_element not found") 

        venue_elemnt = get_text_safely(driver, "//ul[contains(@class, 'propertyInfo')]//li[contains(@class, 'propertyName')]")
        if not venue_elemnt:
            failures.append("venue_element not found")  

        result = {
            "link": url,
            "title": title_element,
            "author_info": author_info_element,
            "abstract": abstract_text_element,
            "abstract_html": abstract_html_element,  # Added prettified HTML here
            "abstract_markdown": "",
            "abstract_metadata": {
                "date": date_element,
                "venue": venue_elemnt
            }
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
    articles_data = [None] * len(urls)  # Initialize list with None values for each URL
    failed_urls = {}
    total_urls = len(urls)
    completed_urls = 0
    
    print(f"Starting to scrape {total_urls} URLs...")
    
    # Create a dictionary mapping URLs to their original indices
    url_to_index = {url: idx for idx, url in enumerate(urls)}
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_url = {executor.submit(scrape_article, url): url 
                        for url in urls}
        
        for future in concurrent.futures.as_completed(future_to_url):
            url = future_to_url[future]
            original_index = url_to_index[url]  # Get original index of this URL
            try:
                data, failures = future.result()
                if data:
                    articles_data[original_index] = data  # Place data at original index
                if failures:
                    failed_urls[url] = failures
                completed_urls += 1
                print(f"Scraped {completed_urls}/{total_urls} URLs...")
            except Exception as e:
                logging.error(f"Error processing {url}: {str(e)}")
                failed_urls[url] = ["Failed to process URL"]
                completed_urls += 1
                print(f"Failed URL {completed_urls}/{total_urls}")
    
    # Remove any None values from the results (failed scrapes)
    articles_data = [item for item in articles_data if item is not None]
    
    # Save failed URLs to JSON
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
            with open('ONS_congress.json', 'w', encoding='utf-8') as f:
                json.dump(articles_data, f, indent=4, ensure_ascii=False)
            print(f"Successfully scraped {len(articles_data)} articles")
        except Exception as e:
            logging.error(f"Error saving data: {str(e)}")
    else:
        print("No articles were successfully scraped")

if __name__ == "__main__":
    main()