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
        time.sleep(random.uniform(0.5, 1))

        # Wait explicitly for author information to load (20 seconds)
        try:
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "div.dropBlock__body div.heading"))
            )
        except TimeoutException:
            logging.warning(f"Timeout waiting for author information on {url}")
        
        # Title extraction
        try:
            title_elem = driver.find_element(By.CSS_SELECTOR, 'span.title-text')
            title = title_elem.text.strip() if title_elem else ""
            if not title:
                missing_fields['title'] = 'Missing'
        except NoSuchElementException:
            title = ""
            missing_fields['title'] = 'Missing'    

        # Abstract extraction
        try:
            abstract_elem = driver.find_element(By.CSS_SELECTOR, 'div.Abstracts.u-font-serif')
            abstract = abstract_elem.text.strip().replace("\n", " ") if abstract_elem else ""
            abstract_html = abstract_elem.get_attribute('outerHTML') if abstract_elem else ""
            
            if not abstract:
                missing_fields['abstract'] = 'Missing'
            if not abstract_html:
                missing_fields['abstract_html'] = 'Missing'
        except NoSuchElementException:
            abstract = ""
            abstract_html = ""
            missing_fields['abstract'] = 'Missing'
            missing_fields['abstract_html'] = 'Missing'
        
        # Number extraction
        try:
            number_elem = driver.find_element(By.CSS_SELECTOR, 'div.article-dochead')
            number = number_elem.text.strip().replace("\n", " ") if number_elem else ""
            if not number:
                missing_fields['number'] = 'Missing'
        except NoSuchElementException:
            number = ""
            missing_fields['number'] = 'Missing'

        # Initialize date variable
        date = ""
        
        # Click the "Show more" button for author information
        try:
            show_more_button = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, "button.button-link.u-margin-s-ver.button-link-primary.button-link-icon-right"))
            )
            show_more_button.click()
            time.sleep(random.uniform(0.5, 1))  # Wait for expanded content to load
            
            # Date extraction (after clicking show more)
            try:
                date_elem = driver.find_element(By.CSS_SELECTOR, 'p.u-margin-s-bottom:first-of-type')
                date = date_elem.text.strip().replace("\n", " ") if date_elem else ""
                if not date:
                    missing_fields['date'] = 'Missing'
            except NoSuchElementException:
                missing_fields['date'] = 'Missing'
                
        except (TimeoutException, NoSuchElementException) as e:
            logging.warning(f"Could not find or click 'Show more' button: {str(e)}")
            missing_fields['date'] = 'Show more button not clicked'
        
        # Get all author buttons and click each one to reveal full author information
        author_info_list = []
        try:
            author_buttons = driver.find_elements(By.CSS_SELECTOR, "button.button-link.button-link-secondary.button-link-underline")
            
            for button in author_buttons:
                try:
                    # Click the button to reveal author details
                    driver.execute_script("arguments[0].click();", button)
                    time.sleep(random.uniform(0.5, 1))  # Wait for details to load
                    
                    # Extract author and affiliation
                    author_containers = driver.find_elements(By.CSS_SELECTOR, "div.SidePanelAuthor#side-panel-author")
                    
                    for container in author_containers:
                        try:
                            author_elem = container.find_element(By.CSS_SELECTOR, "div.author.u-h4")
                            author_name = author_elem.text.strip().replace("\n", " ") if author_elem else ""
                            
                            try:
                                # Find all affiliation elements for the author
                                affiliation_elems = container.find_elements(By.CSS_SELECTOR, "div.affiliation")
                                affiliations = []
                                
                                for affiliation_elem in affiliation_elems:
                                    affiliation_text = affiliation_elem.text.strip().replace("\n", " ")
                                    if affiliation_text:
                                        affiliations.append(affiliation_text)
                                        
                                affiliation = ", ".join(affiliations) if affiliations else ""
                            except NoSuchElementException:
                                affiliation = ""
                            
                            if author_name:
                                if affiliation:
                                    author_info = f"{author_name}; {affiliation}"
                                else:
                                    author_info = author_name
                                    
                                if author_info not in author_info_list:  # Avoid duplicates
                                    author_info_list.append(author_info)
                        except Exception as e:
                            logging.warning(f"Error extracting author info from container: {str(e)}")
                            
                except Exception as e:
                    logging.warning(f"Error clicking author button: {str(e)}")
            
        except Exception as e:
            logging.warning(f"Error processing author buttons: {str(e)}")
        
        author_info = ", ".join(author_info_list)
        if not author_info:
            missing_fields['author_info'] = 'Missing'
                
        # DOI extraction
        try:
            doi_elem = driver.find_element(By.CSS_SELECTOR, "a.anchor.doi.anchor-primary")
            doi = doi_elem.text.strip() if doi_elem else ""
            if not doi:
                missing_fields['doi'] = 'Missing'
        except NoSuchElementException:
            doi = ""
            missing_fields['doi'] = 'Missing'

        # Construct result dictionary
        result = {
            "link": url,
            "title": title,
            "number": number,
            "doi": doi,
            "author_info": author_info,
            "abstract": abstract,
            "abstract_html": abstract_html,
            "abstract_markdown": "",
            "abstract_metadata": {
                "date": date
            }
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
            
            for idx, url in enumerate(batch_urls):
                try:
                    print(f"Scraping URL {urls.index(url) + 1}/{total_urls}: {url}")
                    
                    # Add 30-second wait for the very first URL to allow for human verification
                    if batch_start == 0 and idx == 0:
                        print("Waiting 60 seconds for human verification on first URL...")
                        driver.get(url)
                        time.sleep(10)  # Wait for human to solve the verification puzzle
                    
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
        with open('missing_scraped_data.json', 'w', encoding='utf-8') as f:
            json.dump(all_results, f, indent=4, ensure_ascii=False)
    
    if failed_urls:
        with open('missing_failed_urls.json', 'w', encoding='utf-8') as f:
            json.dump(failed_urls, f, indent=4, ensure_ascii=False)
    
    if missing_field_urls:
        with open('missing_missing_field_urls.json', 'w', encoding='utf-8') as f:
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
        with open('failed_urls.json', 'r') as f:   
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