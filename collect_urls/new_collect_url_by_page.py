import json
import time
import random
import logging
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

def setup_driver():
    """Setup and return a configured undetected Chrome driver instance."""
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

def collect_urls_from_page(driver, url):
    """
    Collect URLs from a specific conference page.
    
    :param driver: Selenium WebDriver instance
    :param url: URL of the conference page to scrape
    :return: List of collected URLs
    """
    try:
        # Navigate to the URL
        driver.get(url)
        
        # Wait for the page to load
        WebDriverWait(driver, 20).until(
            EC.presence_of_all_elements_located((By.CSS_SELECTOR, "li.SlotDataListItem a"))
        )
        
        # Find all URLs matching the specified selector
        url_elements = driver.find_elements(By.CSS_SELECTOR, "li.SlotDataListItem a")
        
        # Extract href attributes, remove duplicates, create full URLs
        base_url = "https://ascrs.confex.com"
        collected_urls = []
        seen_urls = set()
        
        for element in url_elements:
            href = element.get_attribute('href')
            if href and href not in seen_urls:
                # Ensure full URL
                full_url = href if href.startswith('http') else f"{base_url}{href}"
                collected_urls.append(full_url)
                seen_urls.add(href)
        
        return collected_urls
    
    except Exception as e:
        logging.error(f"Error collecting URLs from {url}: {str(e)}")
        return []

def main():
    """Main function to collect URLs from conference pages."""
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler("url_collection.log"),
            logging.StreamHandler()
        ]
    )
    
    # Conference page URLs
    conference_urls = [
        "https://ascrs.confex.com/ascrs/25am/meetingapp.cgi/Day/2025-04-25",
        "https://ascrs.confex.com/ascrs/25am/meetingapp.cgi/Day/2025-04-26",
        "https://ascrs.confex.com/ascrs/25am/meetingapp.cgi/Day/2025-04-27",
        "https://ascrs.confex.com/ascrs/25am/meetingapp.cgi/Day/2025-04-28"
    ]
    
    # Setup driver
    driver = setup_driver()
    
    try:
        # Collect URLs from all conference pages
        all_collected_urls = []
        
        for url in conference_urls:
            print(f"Collecting URLs from: {url}")
            page_urls = collect_urls_from_page(driver, url)
            all_collected_urls.extend(page_urls)
            
            # Random delay between page scrapes
            time.sleep(random.uniform(1, 3))
        
        # Remove duplicates
        unique_urls = list(dict.fromkeys(all_collected_urls))
        
        # Save collected URLs to JSON
        with open('conference_urls.json', 'w', encoding='utf-8') as f:
            json.dump(unique_urls, f, indent=4, ensure_ascii=False)
        
        print(f"Total unique URLs collected: {len(unique_urls)}")
        print("URLs saved to conference_urls.json")
    
    except Exception as e:
        logging.error(f"Error in main URL collection: {str(e)}")
    
    finally:
        # Close the browser
        driver.quit()

if __name__ == "__main__":
    main()