import json
import time
import logging
import random
import threading
from bs4 import BeautifulSoup
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException, ElementClickInterceptedException
import concurrent.futures
from functools import lru_cache

def setup_driver():
    """Setup and return a configured undetected Chrome driver instance to bypass bot detection."""
    # Using undetected_chromedriver to bypass bot detection
    options = uc.ChromeOptions()
    options.headless = True
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--disable-extensions")
    options.add_argument("--disable-popup-blocking")
    options.add_argument("--start-maximized")
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument("--disable-gpu")  # Disable GPU for faster headless operation
    options.add_argument("--disable-infobars")
    options.add_argument("--disable-notifications")
    
    # Add random user agent to appear more human-like
    user_agents = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36 Edg/119.0.0.0"
    ]
    options.add_argument(f"--user-agent={random.choice(user_agents)}")
    
    # Add more anti-detection options
    options.add_argument("--disable-automation")
    options.add_argument("--disable-web-security")
    options.add_argument("--allow-running-insecure-content")

    
    # Performance improvements
    options.add_argument("--js-flags=--expose-gc")
    options.add_argument("--aggressive-cache-discard")
    options.add_argument("--disable-browser-side-navigation")
    options.add_argument("--disable-ipc-flooding-protection")
    
    # Random viewport size - more natural than fixed size
    viewports = [
        (1920, 1080),
        (1366, 768),
        (1440, 900),
        (1536, 864),
        (1680, 1050),
        (2560, 1440)
    ]
    viewport = random.choice(viewports)
    
    # Create driver with specified options
    driver = uc.Chrome(options=options)
    
    # Set random window size
    driver.set_window_size(*viewport)
    
    # Execute JavaScript to make navigator.webdriver undefined
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    
    # Additional anti-fingerprinting JavaScript
    driver.execute_script("""
    // Hide automation-specific properties
    navigator.__defineGetter__('languages', () => ['en-US', 'en']);
    navigator.__defineGetter__('plugins', () => {
        return [1, 2, 3, 4, 5];  // Fake plugins number
    });
    
    // Randomize canvas fingerprint
    const originalToDataURL = HTMLCanvasElement.prototype.toDataURL;
    HTMLCanvasElement.prototype.toDataURL = function(type) {
        if (type === 'image/png' && this.width === 16 && this.height === 16) {
            // This could be a favicon check
            return originalToDataURL.apply(this, arguments);
        }
        return originalToDataURL.apply(this, [type]);
    };
    """)
    
    # Set page load timeout for faster failures
    driver.set_page_load_timeout(30)
    
    # Add cookies to simulate a real user
    driver.get("https://aacrjournals.org")
    cookies = [
        {'name': 'visited', 'value': 'true'},
        {'name': 'session_depth', 'value': '1'},
        {'name': 'user_pref', 'value': 'site_viewed'},
        {'name': 'cookie_consent', 'value': 'accepted'}
    ]
    for cookie in cookies:
        driver.add_cookie(cookie)
    
    return driver

@lru_cache(maxsize=50)
def wait_for_element(driver, selector, by=By.XPATH, timeout=5):
    """Wait for element to be present and return it. Cached for performance."""
    try:
        return WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located((by, selector))
        )
    except TimeoutException:
        logging.error(f"Timeout waiting for element: {selector}")
        return None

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

def scrape_article(url):
    """Scrape a single article's data."""
    driver = None
    failures = []
    try:
        driver = setup_driver()
        
        # Random delay between 0.5 and 2 seconds
        time.sleep(random.uniform(0.5, 2))
        
        # Now navigate to actual target page with short random delay
        driver.get(url)
        time.sleep(random.uniform(1, 3))  # Reduced wait time
        
        # Scraping logic - now using XPath instead of CSS selectors
        title = get_text_safely(driver, "//h1[contains(@class, 'wi-article-title') and contains(@class, 'article-title-main')]")
        if not title:
            failures.append("Missing title")   

        doi = get_text_safely(driver, "//div[contains(@class, 'citation-doi')]/a") 
        if not doi:
            failures.append("missing doi")

        session_name = get_text_safely(driver, "//div[contains(@class, 'article-groups') and contains(@class, 'left-flag')]/span[contains(@class, 'article-client_type')]")
        if not session_name:
            failures.append("missing session name")    

        date = get_text_safely(driver, "//div[contains(@class, 'article-groups') and contains(@class, 'left-flag')]/span[contains(@class, 'article-date')]")  
        if not date:
            failures.append("missing date") 

        # Get HTML once and parse it with BeautifulSoup to extract multiple elements
        page_html = driver.page_source
        soup = BeautifulSoup(page_html, 'html.parser')
        
        # Use BeautifulSoup to extract all authors and affiliations
        author_info = ""
        try:
            # Try multiple selector patterns to find authors
            authors_list = []
            
            # Strategy 1: Look for common author list containers
            author_elements = soup.select('.info-card-name, .author-name, .wi-authors .author-item')
            if author_elements:
                authors_list = [element.text.strip() for element in author_elements if element.text.strip()]
            
            # Strategy 2: If no results, try alternative selectors
            if not authors_list:
                author_elements = soup.select('[class*="author-name"], [class*="authorName"], .contributor-name')
                authors_list = [element.text.strip() for element in author_elements if element.text.strip()]
            
            # Strategy 3: Try to find a container with authors
            if not authors_list:
                # Look for containers that might hold authors
                author_containers = soup.select('.authors-list, .author-group, .contribs, .contributors')
                for container in author_containers:
                    names = container.select('li, .name, span[class*="name"]')
                    if names:
                        authors_list = [name.text.strip() for name in names if name.text.strip()]
                        break
            
            # Get affiliations using the specified tag
            affiliation_elements = soup.select('div.info-card-affilitation')
            affiliations_list = []
            for element in affiliation_elements:
                if element.text.strip():
                    # Extract the span label text and the rest of the text separately
                    span_label = element.select_one('span.label.title-label')
                    if span_label:
                        span_text = span_label.text.strip()
                        full_text = element.text.strip()
                        remaining_text = full_text[len(span_text):].strip()
                        affiliations_list.append(f"{span_text} {remaining_text}")
                    else:
                        affiliations_list.append(element.text.strip())
            
            # Combine authors and affiliations
            combined_list = []
            for i in range(max(len(authors_list), len(affiliations_list))):
                author = authors_list[i] if i < len(authors_list) else "Unknown Author"
                affiliation = affiliations_list[i] if i < len(affiliations_list) else ""
                
                if affiliation:
                    combined_list.append(f"{author}; {affiliation}")
                else:
                    combined_list.append(author)
            
            # Join all combined author-affiliation pairs
            if combined_list:
                author_info = " ".join(combined_list)
            else:
                # Fallback to just author names if pairing fails
                author_info = " ".join(authors_list) if authors_list else ""
            
        except Exception as e:
            failures.append(f"Error extracting authors/affiliations with BeautifulSoup: {str(e)}")
        
        if not author_info:
            failures.append("missing author info")
            
        # Extract abstract using BeautifulSoup
        abstract = ""
        abstract_html = ""
        try:
            # Find abstract directly with BeautifulSoup
            abstract_element = soup.select_one('div.article-section-wrapper.js-article-section.js-content-section')
            if abstract_element:
                abstract = abstract_element.text.strip().replace("\n", " ").replace("\r", " ")
                abstract_html = str(abstract_element.prettify())
            else:
                # Fallback to Selenium if needed
                abstract = get_text_safely(driver, "//div[contains(@class, 'article-section-wrapper') and contains(@class, 'js-article-section') and contains(@class, 'js-content-section')]")
                abstract_element = wait_for_element(driver, "//div[contains(@class, 'article-section-wrapper') and contains(@class, 'js-article-section') and contains(@class, 'js-content-section')]")
                if abstract_element:
                    abstract_html = abstract_element.get_attribute("outerHTML")
                    soup_snippet = BeautifulSoup(abstract_html, 'html.parser')
                    abstract_html = soup_snippet.prettify()
        except Exception as e:
            failures.append(f"Error extracting abstract: {str(e)}")
            
        if not abstract:
            failures.append("missing abstract")
        if not abstract_html:
            failures.append("missing abstract_HTML")

        result = {
            "link": url,
            "doi": doi,
            "title": title,
            "author_info": author_info,
            "abstract": abstract,
            "abstract_htm": abstract_html,
            "abstract_markdown": "",
            "abstract_metadata": {
                "session_name": session_name,
                "date": date
            }
        }
        return result, failures
        
    except Exception as e:
        logging.error(f"General error scraping {url}: {str(e)}")
        failures.append(f"General error: {str(e)}")
        return None, failures
        
    finally:
        if driver:
            # Shorter delay before quitting
            time.sleep(random.uniform(0.5, 1.5))
            try:
                driver.quit()
            except Exception as e:
                print(f"Error closing browser: {e}")

# Driver pool to reuse browsers
driver_pool = []
driver_pool_lock = threading.Lock()

def get_driver_from_pool():
    with driver_pool_lock:
        if driver_pool:
            return driver_pool.pop()
        else:
            return setup_driver()

def return_driver_to_pool(driver):
    with driver_pool_lock:
        if len(driver_pool) < 5:  # Limit pool size
            driver_pool.append(driver)
        else:
            try:
                driver.quit()
            except:
                pass

def scrape_articles_parallel(urls, max_workers=3):  # Increased max_workers
    """Scrape multiple articles in parallel."""
    articles_data = [None] * len(urls)  # Initialize a list to hold results in order
    failed_urls = {}
    total_urls = len(urls)
    completed_urls = 0
    
    print(f"Starting to scrape {total_urls} URLs with {max_workers} workers...")
    
    # Keep track of the order of URLs
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        # Use a batch approach to prevent overloading
        batch_size = 10
        for i in range(0, len(urls), batch_size):
            batch_urls = urls[i:i+batch_size]
            batch_indices = list(range(i, min(i+batch_size, len(urls))))
            
            future_to_url = {executor.submit(scrape_article, url): idx for url, idx in zip(batch_urls, batch_indices)}
            
            # Ensure the order is preserved while collecting results
            for future in concurrent.futures.as_completed(future_to_url):
                idx = future_to_url[future]
                url = urls[idx]  # Get the URL from the original list using the index
                try:
                    data, failures = future.result()
                    if data:
                        articles_data[idx] = data  # Place the result in the correct index
                    if failures:
                        failed_urls[url] = failures
                    completed_urls += 1
                    print(f"Scraped {completed_urls}/{total_urls} URLs...")
                except Exception as e:
                    logging.error(f"Error processing {url}: {str(e)}")
                    failed_urls[url] = ["Failed to process URL"]
                    completed_urls += 1
                    print(f"Failed URL {completed_urls}/{total_urls}")
    
    # Save failed URLs to JSON
    if failed_urls:
        try:
            with open('failed_urls.json', 'w', encoding='utf-8') as f:
                json.dump(failed_urls, f, indent=4, ensure_ascii=False)
            print(f"Saved {len(failed_urls)} failed URLs to failed_urls.json")
        except Exception as e:
            logging.error(f"Error saving failed URLs: {str(e)}")
    
    # Clean up any remaining drivers in pool
    for driver in driver_pool:
        try:
            driver.quit()
        except:
            pass
    driver_pool.clear()
    
    # Filter out None values
    return [item for item in articles_data if item is not None]

def main():
    """Main function to run the scraper."""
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
    
    # Scrape articles with optimized settings
    # Determine optimal number of workers based on system capabilities
    import multiprocessing
    cpu_count = multiprocessing.cpu_count()
    max_workers = min(cpu_count - 1, 5)  # Use N-1 CPUs but max 5 workers
    
    articles_data = scrape_articles_parallel(urls, max_workers=max_workers)
    
    # Save results
    if articles_data:
        try:
            output_filename = 'AACR_SPECIAL_2025.json'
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