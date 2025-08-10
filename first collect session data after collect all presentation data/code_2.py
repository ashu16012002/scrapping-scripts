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
    
    # Create driver with specified options and automatic version matching
    driver = uc.Chrome(
        options=options,
        version_main=135  # This will match ChromeDriver to your Chrome version 135
    )
    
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

        # Wait explicitly for presentation containers to load (20 seconds)
        try:
            WebDriverWait(driver, 20).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "div.card.presentation"))
            )
        except TimeoutException:
            logging.warning(f"Timeout waiting for presentation containers on {url}")
        
        # Extract data using BeautifulSoup for more reliable parsing
        page_source = driver.page_source
        soup = BeautifulSoup(page_source, 'html.parser')

        session_elem = soup.select_one('div.item-expand')
        session_name = session_elem.get_text().strip().replace("\n", "") if session_elem else ""

        # Extract session_date and session_time (outside container like session_name)
        session_date_elem = soup.select_one('div.property-container.internal_date')
        session_date = session_date_elem.get_text().strip().replace("\n", "") if session_date_elem else ""

        session_time_elem = soup.select_one('div.property-container.internal_time')
        session_time = session_time_elem.get_text().strip().replace("\n", "") if session_time_elem else ""

        # Extract session_chair, session_description, and location (outside container like session_name)
        session_chair_elem = soup.select_one('div.property-container.internal_moderators')
        session_chair = session_chair_elem.get_text().strip().replace("\n", "") if session_chair_elem else ""

        session_description_elem = soup.select_one('div.property-container.internal_description')
        session_description = session_description_elem.get_text().strip().replace("\n", "") if session_description_elem else ""

        location_elem = soup.select_one('div.property-container.internal_location')
        location = location_elem.get_text().strip().replace("\n", "") if location_elem else ""

        # Find all presentation containers
        presentation_containers = soup.select('div.card.presentation')
        
        
        all_results = []
        
        for container in presentation_containers:
            # Title extraction from each container
            title_elem = container.select_one('h4.card-title')
            title = title_elem.get_text().strip().replace("\n", "") if title_elem else ""
            
            # Session type extraction from each container
            session_type_elem = container.select_one('div.label-container')
            session_type = session_type_elem.get_text().strip().replace("\n", "") if session_type_elem else ""
            
            # Author info and duration extraction from property containers
            author_info = ""
            duration = ""
            property_containers = container.select('div.property-container.internal.p')
            
            for prop_container in property_containers:
                text = prop_container.get_text().strip().replace("\n", "")
                if text.startswith("Authors"):
                    author_info = text
                elif text.startswith("Duration"):
                    duration = text
            
            # Extract abstract from within the container
            abstract_elem = container.select_one('div.abstract')
            abstract = abstract_elem.get_text().strip().replace("\n", "") if abstract_elem else ""
            abstract_html = str(abstract_elem.prettify()) if abstract_elem else ""
            
            # Track missing fields for this container
            container_missing = {}
            if not title:
                container_missing['title'] = 'Missing'
            if not session_type:
                container_missing['session_type'] = 'Missing'
            if not author_info:
                container_missing['author_info'] = 'Missing'
            if not duration:
                container_missing['duration'] = 'Missing'
            if not session_date:
                container_missing['session_date'] = 'Missing'
            if not session_time:
                container_missing['session_time'] = 'Missing'
            if not session_chair:
                container_missing['session_chair'] = 'Missing'
            if not session_description:
                container_missing['session_description'] = 'Missing'
            if not location:
                container_missing['location'] = 'Missing'
            if not abstract:
                container_missing['abstract'] = 'Missing'
            
            # Construct result dictionary for this container
            result = {
                "link": url,
                "title": title,
                "doi": "",
                "number": "",
                "author_info": author_info,
                "abstract": abstract,
                "abstract_html": abstract_html,
                "abstract_markdown": "",
                "abstract_metadata": {
                    "session_name": session_name,
                    "session_type": session_type,
                    "duration": duration,
                    "session_date": session_date,
                    "session_time": session_time,
                    "session_chair": session_chair,
                    "session_description": session_description,
                    "location": location
                }
            }
            
            all_results.append(result)
            
            if container_missing:
                if not missing_fields:
                    missing_fields = {}
                missing_fields[f"container_{len(all_results)}"] = container_missing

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
                        time.sleep(10) # Wait for human to solve the verification puzzle
                    
                    results, missing_fields = safe_extract_data(driver, url)
                    
                    if results:
                        # results is now a list of dictionaries, extend all_results
                        all_results.extend(results)
                    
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
        with open('scraped_data.json', 'w', encoding='utf-8') as f:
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
        with open('article_urls.json', 'r') as f:   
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