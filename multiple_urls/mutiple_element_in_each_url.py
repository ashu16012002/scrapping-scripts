import json
import time
import logging
import random
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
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
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36 Edg/119.0.0.0"
    ]
    options.add_argument(f"--user-agent={random.choice(user_agents)}")
    
    try:
        # Create driver with specified options and version matching
        driver = uc.Chrome(
            options=options,
            version_main=134,  # Specify the Chrome version you have installed
            use_subprocess=True
        )
        
        # Execute JavaScript to make navigator.webdriver undefined
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
        return driver
    except Exception as e:
        logging.error(f"Error initializing Chrome driver: {str(e)}")
        raise

def wait_for_element(driver, selector, by=By.XPATH, timeout=15):
    """Wait for element to be present and return it."""
    try:
        return WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located((by, selector))
        )
    except TimeoutException:
        logging.error(f"Timeout waiting for element: {selector}")
        return None

def wait_for_elements(driver, selector, by=By.XPATH, timeout=15):
    """Wait for elements to be present and return them."""
    try:
        return WebDriverWait(driver, timeout).until(
            EC.presence_of_all_elements_located((by, selector))
        )
    except TimeoutException:
        logging.error(f"Timeout waiting for elements: {selector}")
        return []

def get_text_safely(driver, selector, by=By.XPATH):
    """Safely get text from an element with error handling."""
    try:
        element = wait_for_element(driver, selector, by)
        if element:
            return element.text.strip().replace("\n", " ").replace("\r", " ")
        return ""
    except (TimeoutException, NoSuchElementException) as e:
        logging.error(f"Error getting text for selector {selector}: {str(e)}")
        return ""

def scrape_data(driver, url):
    """Scrape all titles and related info from the page."""
    results = []
    errors = []
    
    try:
        # Navigate to target page with random delay
        driver.get(url)
        time.sleep(random.uniform(2, 3))  # Increased initial load wait

        # Get session name (common for all titles on this page)
        session_name = get_text_safely(driver, '//h1[@class="mb-2 text-xl leading-7 font-medium text-gray-800"]')

        session_date_time_venue = get_text_safely(driver, "//div[contains(@class, 'flex') and contains(@class, 'justify-between') and contains(@class, 'py-5')]")
        
        # Get all title elements
        title_elements = wait_for_elements(driver, '//div[@class="raw-html mb-2 font-medium"]')

        session_moderator = get_text_safely(driver, '//div[@class="raw-html prose lg:prose-lg"]')
        
        # Get all session number elements
        session_number_elements = wait_for_elements(driver, '//div[@class="flex justify-between text-xs mb-2 text-gray-600"]')
        
        # Get all session track elements
        session_track_elements = get_text_safely(driver, '//div[@class="text-sm text-gray-800 mt-4"]')
        
        # Get all author elements
        author_elements = wait_for_elements(driver, '//div[@class="text-xs text-gray-600"][1]')
        
        # Get all affiliation elements
        affiliation_elements = wait_for_elements(driver, '//div[@class="text-xs text-gray-600"][2]')
        
        if not title_elements:
            logging.warning(f"No title elements found at {url}")
            return [], {"error": "No title elements found", "url": url}
        
        print(f"Found {len(title_elements)} titles on page {url}")
        print(f"Found {len(session_number_elements)} session numbers on page {url}")
        print(f"Found {len(author_elements)} author elements on page {url}")
        print(f"Found {len(affiliation_elements)} affiliation elements on page {url}")
        
        # Process each title
        for i, title_element in enumerate(title_elements):
            try:
                title_text = title_element.text.strip().replace("\n", " ").replace("\r", " ")
                
                # Get corresponding session number (if available)
                session_number = ""
                if i < len(session_number_elements):
                    session_number = session_number_elements[i].text.strip().replace("\n", " ").replace("\r", " ")
                
                # Get corresponding author (if available)
                author = ""
                if i < len(author_elements):
                    author = author_elements[i].text.strip().replace("\n", " ").replace("\r", " ")
                
                # Get corresponding affiliation (if available)
                affiliation = ""
                if i < len(affiliation_elements):
                    affiliation = affiliation_elements[i].text.strip().replace("\n", " ").replace("\r", " ")
                
                # Combine author and affiliation
                author_info = ""
                if author and affiliation:
                    author_info = f"{author}; {affiliation}"
                elif author:
                    author_info = author
                elif affiliation:
                    author_info = f"; {affiliation}"
        
                result = {
                    "link": url,
                    "title": title_text,
                    "doi": "",
                    "author_info": author_info,
                    "abstract": "",
                    "abstract_html": "",
                    "abstract_markdown": "",
                    "abstract_metadata": {
                        "session_name": session_name,
                        "session_number": session_number,
                        "session_track": session_track_elements,
                        "session_date_time_venue": session_date_time_venue,
                        "session_moderator": session_moderator
                    }
                }
                
                # Add to results
                results.append(result)
                
            except Exception as e:
                logging.error(f"Error processing a title on {url}: {str(e)}")
                errors.append({"error": str(e), "url": url, "title_index": i})
        
        return results, errors if errors else None
        
    except Exception as e:
        logging.error(f"Error scraping {url}: {str(e)}")
        return [], {"error": str(e), "url": url}

def scrape_urls(urls):
    """Scrape titles from multiple URLs."""
    all_results = []
    failed_urls = {}
    missing_fields = []
    total_urls = len(urls)
    completed_urls = 0
    
    print(f"Starting to scrape {total_urls} URLs...")
    
    # Setup a single driver
    driver = None
    try:
        driver = setup_driver()
        
        # Process each URL sequentially
        for url in urls:
            try:
                print(f"Scraping URL {completed_urls + 1}/{total_urls}: {url}")
                results, errors = scrape_data(driver, url)
                
                # Add results to the main list
                if results:
                    all_results.extend(results)
                    print(f"Added {len(results)} titles from {url}")
                else:
                    # Complete failure for this URL
                    failed_urls[url] = errors.get("error", "Unknown error") if errors else "No results"
                    
                completed_urls += 1
                print(f"Completed {completed_urls}/{total_urls} URLs")
                
                # Add random delay between requests to seem more natural
                time.sleep(random.uniform(1, 2))
                
            except Exception as e:
                logging.error(f"Error processing {url}: {str(e)}")
                failed_urls[url] = str(e)
                completed_urls += 1
                print(f"Failed URL {completed_urls}/{total_urls}")
    
    except Exception as e:
        logging.error(f"Error setting up driver: {str(e)}")
        print(f"Error setting up driver: {str(e)}")
    
    finally:
        if driver:
            # Add a random delay before quitting to seem more natural
            time.sleep(random.uniform(0.5, 1))
            try:
                driver.quit()
            except Exception as e:
                print(f"Error closing browser: {e}")
    
    # Save failed URLs to JSON
    if failed_urls:
        try:
            with open('failed_urls.json', 'w', encoding='utf-8') as f:
                json.dump(failed_urls, f, indent=4, ensure_ascii=False)
            print(f"Saved {len(failed_urls)} failed URLs to failed_urls.json")
        except Exception as e:
            logging.error(f"Error saving failed URLs: {str(e)}")

    if missing_fields:
        try:
            with open('missing_fields.json', 'w', encoding='utf-8') as f:
                json.dump(missing_fields, f, indent=4, ensure_ascii=False)
            print(f"Saved {len(missing_fields)} URLs with missing fields to missing_fields.json")
        except Exception as e:
            logging.error(f"Error saving missing fields: {str(e)}")        
    
    return all_results

def main():
    """Main function to run the scraper."""
    # Configure basic logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler("scraper.log"),
            logging.StreamHandler()
        ]
    )
    
    # Load URLs
    try:
        with open('article_urls.json', 'r') as f:   
            urls = json.load(f)
        print(f"Loaded {len(urls)} URLs from article_urls.json")
    except Exception as e:
        print(f"Error loading URLs: {str(e)}")
        return
    
    # Scrape titles
    results = scrape_urls(urls)
    
    # Save results
    if results:
        try:
            output_filename = 'scraped_data.json'
            with open(output_filename, 'w', encoding='utf-8') as f:
                json.dump(results, f, indent=4, ensure_ascii=False)
            print(f"Successfully scraped {len(results)} items. Data saved to {output_filename}")
        except Exception as e:
            print(f"Error saving data: {str(e)}")
    else:
        print("No items were successfully scraped")

if __name__ == "__main__":
    main()