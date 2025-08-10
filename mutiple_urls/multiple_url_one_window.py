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

def setup_driver():
    """Setup and return a configured Chrome driver instance.""" 
    options = Options()
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--start-maximized')
    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=options)

def wait_for_element(driver, selector, by=By.CSS_SELECTOR, timeout=10):  
    """Wait for element to be present and return it."""
    return WebDriverWait(driver, timeout).until(
        EC.presence_of_element_located((by, selector))
    )                           

def get_text_safely(driver, selector, by=By.CSS_SELECTOR):
    """Safely get text from an element with error handling."""
    try:
        element = wait_for_element(driver, selector, by)
        return element.text.strip().replace('\n', ' ').replace('\r', ' ')
    except (TimeoutException, NoSuchElementException):
        return ""

def click_author_buttons(driver):
    """Click all author buttons to reveal hidden information."""
    try:
        # Find all author flex buttons
        buttons = driver.find_elements(By.CSS_SELECTOR, 
            'button.button-link-secondary[data-sd-ui-side-panel-opener="true"]')
        
        all_author_info = []
        
        # Click each button and collect information
        for button in buttons:
            try:
                # Scroll button into view
                driver.execute_script("arguments[0].scrollIntoView(true);", button)
                time.sleep(0.5)
                
                # Click button
                driver.execute_script("arguments[0].click();", button)
                time.sleep(2)  # Wait for panel to open
                
                # Get author and affiliation text after clicking this button
                author_text = get_author_after_click(driver)
                if author_text:
                    all_author_info.append(author_text)
                
            except Exception as e:
                logging.error(f"Error clicking individual author button: {str(e)}")
                continue
                
        return " | ".join(all_author_info).replace('\n', ' ').replace('\r', ' ') if all_author_info else ""
                
    except Exception as e:
        logging.error(f"Error in click_author_buttons: {str(e)}")
        return ""

def get_author_after_click(driver):
    """Get author information after clicking a button."""
    try:
        # Wait for author and affiliation elements
        time.sleep(2)
        
        # Find author in the opened panel
        author = driver.find_element(By.CSS_SELECTOR, 'div.author.u-h4')
        author_text = author.text.strip().replace('\n', ' ').replace('\r', ' ')
        
        try:
            # Try to find affiliation - might not be available
            affiliation = driver.find_element(By.CSS_SELECTOR, 'div.affiliation')
            affiliation_text = affiliation.text.strip().replace('\n', ' ').replace('\r', ' ')
            
            # If both author and affiliation are available, return both
            if author_text and affiliation_text:
                return f"{author_text}; {affiliation_text}"
        except NoSuchElementException:
            # If no affiliation element found, just return author data
            pass
        except Exception as e:
            logging.error(f"Error getting affiliation: {str(e)}")
            # Continue with author data only
            pass
            
        # Return author text alone if we reached here (no affiliation or error getting it)
        if author_text:
            return author_text
        return ""
        
    except Exception as e:
        logging.error(f"Error getting author after click: {str(e)}")
        return ""

def scrape_article(driver, url):
    """Scrape a single article's data using the provided driver."""
    failures = []
    
    try:
        driver.get(url)
        time.sleep(3)  # Initial load wait
        
        # Set default empty values
        title = ""
        session = ""
        date_time = ""
        doi = ""
        author_info = ""
        abstract = ""
        abstract_html = ""
        
        # Try to get title
        try:
            title_element = wait_for_element(driver, 'h1#screen-reader-main-title .title-text')
            title = title_element.text.strip().replace('\n', ' ').replace('\r', ' ')
            if not title:
                failures.append("Missing title")
        except:
            failures.append("Failed to get title")

        # Try to get dochead_div for session and date_time
        try:
            dochead_div = driver.find_element(By.XPATH, '//div[contains(@class, "article-dochead")]')
            
            # Try to get session
            try:
                session_span = dochead_div.find_element(By.XPATH, './span[1]')
                session = session_span.text.strip().replace('\n', ' ').replace('\r', ' ')
            except:
                failures.append("Failed to get session")

            # Try to get date_time
            try:
                date_time_div = dochead_div.find_element(By.XPATH, './div[1]')
                date_time_span = date_time_div.find_element(By.XPATH, './span')
                date_time = date_time_span.text.strip().replace('\n', ' ').replace('\r', ' ')
            except:
                failures.append("Failed to get date_time")
                
        except:
            failures.append("Failed to get dochead div")
    
        # Try to get doi
        try:
            doi_element = wait_for_element(driver, 'div.ArticleIdentifierLinks.u-margin-xs-bottom.text-xs a.anchor.doi.anchor-primary')
            doi = doi_element.text.strip().replace('\n', ' ').replace('\r', ' ')
        except:
            failures.append("Failed to get DOI")

        # Get author information by clicking each button
        author_info = click_author_buttons(driver)
        if not author_info:
            failures.append("Missing author information")
        
        # Get abstract
        abstract = get_text_safely(driver, 'div.abstract.author')
        if not abstract:
            failures.append("Missing abstract")
        
        # Get abstract HTML
        try:
            abstract_element = wait_for_element(driver, 'div.abstract.author')
            abstract_html = abstract_element.get_attribute('outerHTML').strip()                                                                                 
        except:
            failures.append("Failed to get abstract HTML")
        
        result = {
            "link": url,
            "doi": doi,
            "title": title,
            "number": "",
            "author_info": author_info,
            "abstract": abstract,
            "abstract_html": abstract_html,
            "session_name": session,
            "date_time": date_time
        }
        
        return result, failures
        
    except Exception as e:
        failures.append(f"General error: {str(e)}")
        return None, failures

def scrape_articles_sequential(urls):
    """Scrape multiple articles sequentially using a single Chrome window."""
    articles_data = []
    failed_urls = {}
    total_urls = len(urls)
    completed_urls = 0
    
    print(f"Starting to scrape {total_urls} URLs...")
    
    # Setup a single driver for all scraping
    driver = None
    try:
        driver = setup_driver()
        
        for url in urls:
            try:
                data, failures = scrape_article(driver, url)
                if data:
                    articles_data.append(data)
                if failures:
                    failed_urls[url] = failures
                completed_urls += 1
                print(f"Scraped {completed_urls}/{total_urls} URLs...")
            except Exception as e:
                logging.error(f"Error processing {url}: {str(e)}")
                failed_urls[url] = ["Failed to process URL"]
                completed_urls += 1
                print(f"Failed URL {completed_urls}/{total_urls}")
    finally:
        if driver:
            driver.quit()
    
    # Save failed URLs to JSON
    if failed_urls:
        try:
            with open('failed_urls_2.json', 'w', encoding='utf-8') as f:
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
    articles_data = scrape_articles_sequential(urls)
    
    # Save results
    if articles_data:
        try:
            with open('AAGL_2023_world_congress.json', 'w', encoding='utf-8') as f:
                json.dump(articles_data, f, indent=4, ensure_ascii=False)
            print(f"Successfully scraped {len(articles_data)} articles")
        except Exception as e:
            logging.error(f"Error saving data: {str(e)}")
    else:
        print("No articles were successfully scraped")

if __name__ == "__main__":
    main()