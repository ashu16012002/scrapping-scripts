import json
import time
import logging
import random
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException, WebDriverException
from bs4 import BeautifulSoup

def setup_driver():
    """Setup and return a configured undetected Chrome driver instance to bypass bot detection."""
    options = uc.ChromeOptions()
    options.headless = False
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--disable-extensions")
    options.add_argument("--disable-popup-blocking")
    options.add_argument("--start-maximized")
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    
    # Add random user agent to appear more human-like
    user_agents = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36 Edg/119.0.0.0"
    ]
    options.add_argument(f"--user-agent={random.choice(user_agents)}")
    
    # Create driver with specified options
    driver = uc.Chrome(options=options)
    
    # Execute JavaScript to make navigator.webdriver undefined
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    
    return driver

def safe_extract_data(driver, url):
    """Comprehensive data extraction with multiple retry mechanisms."""
    missing_fields = {}
    
    try:
        # Navigate to URL with a random delay
        driver.get(url)
        time.sleep(random.uniform(1, 2))

        # Extract data using BeautifulSoup for more reliable parsing
        page_source = driver.page_source
        soup = BeautifulSoup(page_source, 'html.parser')

        # Title extraction using XPath equivalent
        title_elem = soup.select_one("h1[property='name']")
        title = title_elem.get_text().strip() if title_elem else ""
        if not title:
            missing_fields['title'] = 'Missing'

        # Abstract extraction with proper spacing
        abstract_elem = soup.select_one("div.core-content-inner")
        abstract = abstract_elem.get_text(strip=True, separator=' ') if abstract_elem else ""
        abstract_html = abstract_elem.prettify() if abstract_elem else ""
        
        if not abstract:
            missing_fields['abstract'] = 'Missing'
        if not abstract_html:
            missing_fields['abstract_html'] = 'Missing'

        # Author and DOI extraction
        author_elements = soup.select("div.dropBlock__body div.heading")
        affiliation_elements = soup.select("div[property='affiliation'][typeof='Organization']")
        
        author_info_list = []
        for i, author_elem in enumerate(author_elements):
            author_name = author_elem.get_text().strip()
            
            if i < len(affiliation_elements):
                affiliation = affiliation_elements[i].get_text().strip()
                author_info = f"{author_name}; {affiliation}"
            else:
                author_info = author_name
            
            author_info_list.append(author_info)
        
        author_info = ", ".join(author_info_list)
        if not author_info:
            missing_fields['author_info'] = 'Missing'

        # DOI extraction
        doi_elem = soup.select_one("span.doi")
        doi = doi_elem.get_text().strip() if doi_elem else ""
        if not doi:
            missing_fields['doi'] = 'Missing'

        # Construct result dictionary
        result = {
            "link": url,
            "title": title,
            "doi": doi,
            "author_info": author_info,
            "abstract": abstract,
            "abstract_html": abstract_html,
            "abstract_markdown": "",
            "abstract_metadata": {}
        }

        return result, missing_fields if missing_fields else None

    except Exception as e:
        logging.error(f"Error extracting data from {url}: {str(e)}")
        return None, {"url": url, "error": str(e)}

def batch_scrape_urls(urls, batch_size=10):
    """Scrape URLs in batches using a single browser instance."""
    all_results = []
    failed_urls = {}
    missing_field_urls = {}
    
    # Setup a single driver for entire scraping process
    driver = setup_driver()
    
    try:
        total_urls = len(urls)
        
        for batch_start in range(0, total_urls, batch_size):
            batch_urls = urls[batch_start:batch_start + batch_size]
            
            for url in batch_urls:
                try:
                    print(f"Scraping URL {urls.index(url) + 1}/{total_urls}: {url}")
                    
                    result, missing_fields = safe_extract_data(driver, url)
                    
                    if result:
                        all_results.append(result)
                    
                    if missing_fields:
                        if isinstance(missing_fields, dict) and 'url' in missing_fields:
                            failed_urls[url] = missing_fields
                        else:
                            missing_field_urls[url] = missing_fields
                    
                    # Random small delay between requests
                    time.sleep(random.uniform(0.5, 1.5))
                
                except Exception as e:
                    logging.error(f"Error processing {url}: {str(e)}")
                    failed_urls[url] = {"error": str(e)}
    
    except Exception as e:
        logging.error(f"Overall scraping error: {str(e)}")
    
    finally:
        # Close the browser
        driver.quit()
    
    # Save results and failed URLs
    if all_results:
        with open('scraped_results.json', 'w', encoding='utf-8') as f:
            json.dump(all_results, f, indent=4, ensure_ascii=False)
    
    if failed_urls:
        with open('failed_urls.json', 'w', encoding='utf-8') as f:
            json.dump(failed_urls, f, indent=4, ensure_ascii=False)
    
    if missing_field_urls:
        with open('missing_field_urls.json', 'w', encoding='utf-8') as f:
            json.dump(missing_field_urls, f, indent=4, ensure_ascii=False)
    
    return all_results, failed_urls, missing_field_urls

def main():
    """Main function to run the optimized scraper."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler("scraper.log"),
            logging.StreamHandler()
        ]
    )
    
    try:
        # Load URLs
        with open('3_article_urls.json', 'r') as f:   
            urls = json.load(f)
        
        print(f"Loaded {len(urls)} URLs for scraping")
        
        # Batch scrape URLs
        results, failed_urls, missing_field_urls = batch_scrape_urls(urls)
        
        print(f"Successfully scraped {len(results)} URLs")
        print(f"Failed to scrape {len(failed_urls)} URLs")
        print(f"URLs with missing fields: {len(missing_field_urls)}")
    
    except Exception as e:
        print(f"Error in main scraping process: {str(e)}")

if __name__ == "__main__":
    main()