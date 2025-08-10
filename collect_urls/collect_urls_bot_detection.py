# First install: pip install undetected-chromedriver

import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from selenium.webdriver.common.action_chains import ActionChains
import json
import time
import random
from collections import OrderedDict

def setup_undetected_driver():
    """Setup undetected ChromeDriver with optimal options"""
    options = uc.ChromeOptions()
    
    # Basic options
    options.add_argument('--start-maximized')
    options.add_argument('--disable-gpu')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    
    # Create undetected chrome driver
    driver = uc.Chrome(options=options, version_main=None)
    
    return driver

def wait_and_verify_page_load(driver, expected_selectors, timeout=120):
    """Wait for page to load and verify content is available"""
    print("Waiting for page to load completely...")
    
    start_time = time.time()
    while time.time() - start_time < timeout:
        try:
            # Check if any of the expected selectors are present
            for selector in expected_selectors:
                elements = driver.find_elements(By.CSS_SELECTOR, selector)
                if elements:
                    print(f"Page loaded successfully! Found elements with selector: {selector}")
                    return True
            
            # Check for Cloudflare or verification pages
            verification_texts = ["checking your browser", "cloudflare", "please wait", "verifying"]
            page_text = driver.page_source.lower()
            
            if any(text in page_text for text in verification_texts):
                print("Verification in progress...")
                time.sleep(60)
                continue
            
            # Random human-like actions while waiting
            if random.random() < 0.1:  # 10% chance
                try:
                    driver.execute_script("window.scrollBy(0, 100);")
                    time.sleep(1)
                    driver.execute_script("window.scrollBy(0, -100);")
                except:
                    pass
            
            time.sleep(2)
            
        except Exception as e:
            print(f"Error while waiting for page load: {e}")
            time.sleep(3)
    
    print("Timeout reached while waiting for page load")
    return False

def extract_urls_from_page(page_url, page_number):
    max_retries = 2
    retry_count = 0
    
    while retry_count < max_retries:
        driver = None
        urls = []
        
        try:
            print(f"Attempt {retry_count + 1}: Navigating to URL: {page_url}")
            driver = setup_undetected_driver()
            
            # Navigate to the page
            driver.get(page_url)
            
            # Expected selectors to look for
            expected_selectors = [
                "div.highwire-cite.highwire-cite-highwire-article.highwire-citation-jcore-list-complete.clearfix a",
            ]
            
            # Wait for page to load properly
            if not wait_and_verify_page_load(driver, expected_selectors):
                print("Page failed to load properly")
                retry_count += 1
                continue
            
            print(f"Looking for article citations on page {page_number}...")
            
            # Additional human-like behavior
            time.sleep(random.uniform(3, 8))
            
            # Try multiple selectors
            selectors_to_try = [
                "div.highwire-cite.highwire-cite-highwire-article.highwire-citation-jcore-list-complete.clearfix a",
            ]
            
            found_elements = False
            for selector in selectors_to_try:
                try:
                    print(f"Trying selector: {selector}")
                    wait = WebDriverWait(driver, 15)
                    elements = wait.until(
                        EC.presence_of_all_elements_located((By.CSS_SELECTOR, selector))
                    )
                    
                    if elements:
                        print(f"Found {len(elements)} elements with selector: {selector}")
                        
                        for element in elements:
                            href = element.get_attribute('href')
                            print(f"Debug - Found href: {href}")  # Debug line
                            
                            # Fixed URL filtering logic - look for URLs that start with /search/
                            if href and ('/search/' in href or href.startswith('/search/')):
                                # Convert relative URLs to absolute URLs
                                if href.startswith('/'):
                                    full_url = 'https://jnm.snmjournals.org' + href
                                else:
                                    full_url = href
                                urls.append(full_url)
                                print(f"Debug - Added URL: {full_url}")  # Debug line
                        
                        found_elements = True
                        break
                        
                except TimeoutException:
                    print(f"No elements found with selector: {selector}")
                    continue
                except Exception as e:
                    print(f"Error with selector {selector}: {e}")
                    continue
            
            if not found_elements:
                # Last resort: get all links and filter
                print("Trying to get all links as last resort...")
                try:
                    all_links = driver.find_elements(By.TAG_NAME, "a")
                    for link in all_links:
                        href = link.get_attribute('href')
                        if href and '/search/' in href:
                            if href.startswith('/'):
                                full_url = 'https://jnm.snmjournals.org' + href
                            else:
                                full_url = href
                            urls.append(full_url)
                except Exception as e:
                    print(f"Error getting all links: {e}")
            
            if urls:
                print(f"Successfully extracted {len(urls)} URLs")
                return urls
            else:
                print("No URLs found, retrying...")
                retry_count += 1
                
        except Exception as e:
            print(f"Error occurred on page {page_number}: {str(e)}")
            retry_count += 1
            
        finally:
            if driver:
                try:
                    driver.quit()
                except:
                    pass
            
            # Wait before retry
            if retry_count < max_retries:
                wait_time = random.uniform(15, 30)
                print(f"Waiting {wait_time:.1f} seconds before retry...")
                time.sleep(wait_time)
    
    return []

def extract_all_urls():
    # Predefined list of page URLs
    page_urls = [
        "https://jnm.snmjournals.org/content/66/supplement_1"
    ]
    
    # Dictionary to maintain order of URLs by page
    all_urls = OrderedDict()
    
    for page_number, page_url in enumerate(page_urls, 1):
        print(f"\n{'='*50}")
        print(f"Processing page {page_number} of {len(page_urls)}...")
        print(f"{'='*50}")
        
        urls = extract_urls_from_page(page_url, page_number)
        
        if urls:
            all_urls[f"page_{page_number}"] = urls
            print(f"Total URLs collected on page {page_number}: {len(urls)}")
            
            # Show first few URLs as sample
            print("Sample URLs:")
            for i, url in enumerate(urls[:3]):
                print(f"  {i+1}. {url}")
            if len(urls) > 3:
                print(f"  ... and {len(urls)-3} more")
        else:
            print(f"No URLs found on page {page_number}")
            all_urls[f"page_{page_number}"] = []
        
        # Add delay between pages if processing multiple pages
        if page_number < len(page_urls):
            delay = random.uniform(20, 45)
            print(f"Waiting {delay:.1f} seconds before next page...")
            time.sleep(delay)
    
    return all_urls

def save_to_json(urls_dict):
    if urls_dict:
        filename = '1_all_article_urls.json'
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(urls_dict, f, indent=2, ensure_ascii=False)
        
        # Calculate total URLs
        total_urls = sum(len(urls) for urls in urls_dict.values())
        print(f"Successfully saved {total_urls} URLs from {len(urls_dict)} pages to {filename}")
        
        # Print summary
        print("\nSummary:")
        for page, urls in urls_dict.items():
            print(f"  {page}: {len(urls)} URLs")
    else:
        print("No URLs found to save")

if __name__ == "__main__":
    print("Starting URL extraction with undetected ChromeDriver...")
    try:
        extracted_urls = extract_all_urls()
        save_to_json(extracted_urls)
        print("Script completed successfully!")
    except Exception as e:
        print(f"Script failed with error: {e}")
        import traceback
        traceback.print_exc()