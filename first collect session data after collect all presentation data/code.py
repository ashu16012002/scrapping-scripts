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
import re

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
    
    # Create driver with specified options and automatic version matching
    driver = uc.Chrome(
        options=options,
        version_main=135  # This will match ChromeDriver to your Chrome version 135
    )
    
    # Execute JavaScript to make navigator.webdriver undefined
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    
    return driver

def get_formatted_text(element):
    """
    Extract text from an element while preserving spacing between tags.
    This will ensure there's proper spacing between adjacent elements.
    """
    if not element:
        return ""
    
    text_parts = []
    for item in element.contents:
        if item.name:
            # It's a tag, recursively get its text
            text_parts.append(get_formatted_text(item))
        else:
            # It's a text node
            text_parts.append(str(item).strip())
    
    # Join with a space to ensure spacing between elements
    result = " ".join(text_parts)
    # Remove extra spaces
    result = re.sub(r'\s+', ' ', result).strip()
    return result

def safe_extract_data(driver, url):
    """Comprehensive data extraction with multiple retry mechanisms."""
    missing_fields = {}
    all_results = []
    
    try:
        # Navigate to URL with a random delay
        driver.get(url)
        time.sleep(random.uniform(1, 2))

        # Wait explicitly for page to load (20 seconds)
        try:
            WebDriverWait(driver, 20).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "div.card.presentation"))
            )
        except TimeoutException:
            logging.warning(f"Timeout waiting for page content on {url}")
        
        # Extract data using BeautifulSoup for more reliable parsing
        page_source = driver.page_source
        soup = BeautifulSoup(page_source, 'html.parser')
        
        # Chair extraction
        chair_elem = soup.select_one('div.property-container.internal_moderators')
        session_chairs = chair_elem.get_text().strip().replace("\n", " ") if chair_elem else ""
        if not session_chairs:
            missing_fields['session_chairs'] = 'Missing'

        # Description extraction
        description_elem = soup.select_one('div.property-container.internal_description')
        session_description = description_elem.get_text().strip().replace("\n", " ") if description_elem else ""
        if not session_description:
            missing_fields['session_description'] = 'Missing'
            
        # Find all presentation containers on the page
        presentation_containers = soup.select('div.card.presentation')
        
        if not presentation_containers:
            missing_fields['presentation_containers'] = 'Missing'
            
            # Create a base result with just the common information
            result = {
                "link": url,
                "session_chairs": session_chairs,
                "session_description": session_description,
                "title": "",
                "abstract": "",
                "abstract_html": ""
            }
            all_results.append(result)
        else:
            # Process each presentation container
            for container in presentation_containers:
                # Find title within this container
                title_elem = container.select_one('h4.card-title')
                title = title_elem.get_text().strip().replace("\n", " ") if title_elem else ""
                
                # Find abstract within this container
                abstract_elem = container.select_one('div.abstract')
                
                # Use our special function to maintain spacing between tags
                abstract = get_formatted_text(abstract_elem) if abstract_elem else ""
                abstract_html = abstract_elem.prettify() if abstract_elem else ""
                
                # Create a result for this presentation
                result = {
                    "session_link": url,
                    "session_chairs": session_chairs,
                    "session_description": session_description,
                    "title": title,
                    "abstract": abstract,
                    "abstract_html": abstract_html
                }
                all_results.append(result)
        
        return all_results, missing_fields if missing_fields else None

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
            
            for idx, url in enumerate(batch_urls):
                try:
                    print(f"Scraping URL {urls.index(url) + 1}/{total_urls}: {url}")
                    
                    # Add 30-second wait for the very first URL to allow for human verification
                    if batch_start == 0 and idx == 0:
                        print("Waiting 30 seconds for human verification on first URL...")
                        driver.get(url)
                        time.sleep(10)  # Wait for human to solve the verification puzzle
                    
                    url_results, missing_fields = safe_extract_data(driver, url)
                    
                    if url_results:
                        all_results.extend(url_results)
                    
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
        with open('complete_data.json', 'w', encoding='utf-8') as f:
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
        with open('session_urls.json', 'r') as f:   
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