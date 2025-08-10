from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import undetected_chromedriver as uc
import json
import time
import random
from collections import OrderedDict
from fake_useragent import UserAgent

def setup_driver():
    # Generate random user agent
    ua = UserAgent()
    user_agent = ua.random
    
    # Configure options using undetected_chromedriver
    options = uc.ChromeOptions()
    options.add_argument(f'user-agent={user_agent}')
    options.add_argument('--disable-blink-features=AutomationControlled')
    options.add_argument('--disable-extensions')
    options.add_argument('--profile-directory=Default')
    options.add_argument('--incognito')
    options.add_argument('--disable-plugins-discovery')
    options.add_argument('--start-maximized')
    
    # Create undetected Chrome driver
    driver = uc.Chrome(options=options)
    
    # Additional measures to avoid detection
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    driver.execute_cdp_cmd('Network.setUserAgentOverride', {"userAgent": user_agent})
    
    return driver

def human_like_behavior(driver):
    # Random scrolling
    scroll_range = random.randint(300, 700)
    driver.execute_script(f"window.scrollTo(0, {scroll_range});")
    time.sleep(random.uniform(1.0, 3.0))
    
    # Random mouse movements (simulated)
    driver.execute_script("""
    var event = document.createEvent('MouseEvents');
    event.initMouseEvent('mousemove', true, true, window, 0, 0, 0, 
        Math.floor(Math.random() * window.innerWidth), 
        Math.floor(Math.random() * window.innerHeight), 
        false, false, false, false, 0, null);
    document.dispatchEvent(event);
    """)

def random_delay():
    # Human-like random delay between actions
    return time.sleep(random.uniform(2.0, 5.0))

def extract_urls_from_page(page_url, page_number):
    max_retries = 5
    retry_count = 0
    
    while retry_count < max_retries:
        driver = None
        try:
            driver = setup_driver()
            urls = []
            
            print(f"Navigating to URL: {page_url}")
            
            # Add random delay before visiting page
            random_delay()
            
            # Visit page with random timing
            driver.get(page_url)
            
            # Wait with random time
            time.sleep(random.uniform(4.0, 7.0))
            
            # Perform human-like behavior
            human_like_behavior(driver)
            
            print(f"Looking for article citations on page {page_number}...")
            wait = WebDriverWait(driver, 25)
            
            css_selector = "h5.customLink.item-title a"
            
            # Try to find elements with increasing wait times
            try:
                elements = wait.until(
                    EC.presence_of_all_elements_located((By.CSS_SELECTOR, css_selector))
                )
            except TimeoutException:
                # If timeout, try scrolling and waiting again
                human_like_behavior(driver)
                time.sleep(random.uniform(2.0, 4.0))
                elements = wait.until(
                    EC.presence_of_all_elements_located((By.CSS_SELECTOR, css_selector))
                )
            
            print(f"Found {len(elements)} article citations")
            
            # Extract URLs with random delays between each
            for element in elements:
                urls.append(element.get_attribute('href'))
                # Small random delay between processing elements
                time.sleep(random.uniform(0.1, 0.5))
            
            return urls
            
        except TimeoutException:
            print(f"Timeout error on attempt {retry_count + 1} of {max_retries}")
            retry_count += 1
            if retry_count == max_retries:
                print(f"Failed to load page {page_number} after {max_retries} attempts")
                return []
            time.sleep(random.uniform(10.0, 20.0))  # Longer wait between retries
            
        except Exception as e:
            print(f"Error occurred on page {page_number}: {str(e)}")
            retry_count += 1
            if retry_count == max_retries:
                return []
            time.sleep(random.uniform(8.0, 15.0))
            
        finally:
            if driver:
                print("Closing browser...")
                driver.quit()
                # Add longer delay between sessions
                time.sleep(random.uniform(8.0, 12.0))

def extract_all_urls():
    # Predefined list of page URLs
    page_urls = [
        "https://academic.oup.com/jbcr/issue/44/Supplement_2?page=1",
        "https://academic.oup.com/jbcr/issue/44/Supplement_2?page=2"
    ]
    
    # Dictionary to maintain order of URLs by page
    all_urls = OrderedDict()
    
    for page_number, page_url in enumerate(page_urls, 1):
        print(f"\nProcessing page {page_number} of {len(page_urls)}...")
        urls = extract_urls_from_page(page_url, page_number)
        
        if urls:
            all_urls[f"page_{page_number}"] = urls
            print(f"Total URLs collected on page {page_number}: {len(urls)}")
        else:
            print(f"No URLs found on page {page_number}")
            all_urls[f"page_{page_number}"] = []
        
        # Add longer delay between pages to avoid detection
        time.sleep(random.uniform(15.0, 30.0))
    
    return all_urls

def save_to_json(urls_dict):
    if urls_dict:
        with open('all_article_urls.json', 'w', encoding='utf-8') as f:
            json.dump(urls_dict, f, indent=2, ensure_ascii=False)
        
        # Calculate total URLs
        total_urls = sum(len(urls) for urls in urls_dict.values())
        print(f"Successfully saved {total_urls} URLs from {len(urls_dict)} pages to all_article_urls.json")
    else:
        print("No URLs found to save")

if __name__ == "__main__":
    print("Starting URL extraction...")
    extracted_urls = extract_all_urls()
    save_to_json(extracted_urls)
    print("Script completed.")