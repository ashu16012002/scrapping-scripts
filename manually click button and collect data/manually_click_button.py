import json
import time
import logging
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

logging.basicConfig(filename='asco_presentations.log', level=logging.DEBUG,
                   format='%(asctime)s - %(levelname)s - %(message)s')

def setup_driver():
    options = Options()
    options.headless = False
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--disable-gpu')
    options.add_argument('--start-maximized')
    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=options)

def get_text_or_empty(element):
    try:
        return element.text.strip() if element else ""
    except:
        return ""

def get_href_or_empty(element):
    try:
        return element.get_attribute("href") if element else ""
    except:
        return ""

def extract_presentation_data(driver):
    """Extract title, time_date_venue, all_authors, and abstract."""
    presentations_data = {}
    
    try:
        # Extract title
        try:
            title_element = driver.find_element(By.XPATH, "//div[@class='col-md-9 ']/h1")
            presentations_data['title'] = get_text_or_empty(title_element)
        except Exception as e:
            logging.warning(f"Could not extract title: {str(e)}")
            presentations_data['title'] = ""

        try:
            time_element = driver.find_element(By.XPATH, "(//div[@class='pull-left pres-tidbit tipsytip'])[2]")
            presentations_data['time'] = get_text_or_empty(time_element)
        except Exception as e:
            logging.warning(f"Could not extract title: {str(e)}")
            presentations_data['time'] = "" 

        try:
            venue_element = driver.find_element(By.XPATH, "//div[@class='pull-left pres-tidbit']")
            presentations_data['venue'] = get_text_or_empty(venue_element)
        except Exception as e:
            logging.warning(f"Could not extract title: {str(e)}")
            presentations_data['venue'] = ""        
        
        # Extract date
        try:
            date_element = driver.find_element(By.XPATH, "(//div[@class='pull-left pres-tidbit tipsytip'])[1]")
            presentations_data['date'] = get_text_or_empty(date_element)
        except Exception as e:
            logging.warning(f"Could not extract time_date_venue: {str(e)}")
            presentations_data['date'] = ""
        
        # Extract all_authors
        try:
            all_authors_element = driver.find_element(By.XPATH, "//ul[@class='speakers-wrap']")
            presentations_data['all_authors'] = get_text_or_empty(all_authors_element)
        except Exception as e:
            logging.warning(f"Could not extract all_authors: {str(e)}")
            presentations_data['all_authors'] = ""
        
        # Extract abstract
        try:
            abstract_element = driver.find_element(By.XPATH, "//div[contains(@class, 'PosterAbstractText') and contains(@class, 'mar-top')]")
            presentations_data['abstract'] = get_text_or_empty(abstract_element)
        except Exception as e:
            logging.warning(f"Could not extract abstract: {str(e)}")
            presentations_data['abstract'] = ""
            
        # Extract author_info (authors with their affiliations)
        try:
            # Find all author containers
            author_containers = driver.find_elements(By.XPATH, "//div[@class='col-xs-9']")
            author_info_list = []
            
            for container in author_containers:
                try:
                    # Extract author name and affiliation from each container
                    author_element = container.find_element(By.XPATH, ".//p[contains(@class, 'speaker-name')]")
                    affiliation_element = container.find_element(By.XPATH, ".//p[@class='text-muted prof-text']")
                    
                    author = get_text_or_empty(author_element)
                    affiliation = get_text_or_empty(affiliation_element)
                    
                    if author:  # Only add if author name exists
                        author_info = f"{author}; {affiliation}"
                        author_info_list.append(author_info)
                except Exception as e:
                    logging.warning(f"Error extracting individual author info: {str(e)}")
                    continue
            
            # Join all author info into a single string with newlines between entries
            presentations_data['author_info'] = ', '.join(author_info_list)
        except Exception as e:
            logging.warning(f"Could not extract author_info: {str(e)}")
            presentations_data['author_info'] = ""
        
        return presentations_data
    
    except Exception as e:
        logging.error(f"Error extracting presentation data: {str(e)}")
        return {}

def main():
    url = "https://annualconference.asam.org/posteragenda.asp?pfp=BrowsebyPosterTitle"
    driver = setup_driver()
    all_presentations = []
    button_count = 0
    
    try:
        driver.get(url)
        time.sleep(5)  # Wait for page to load
        
        while True:
            print(f"\nProcessing button {button_count + 1}/192")
            input("Press Enter after clicking a button to extract data...")
            
            # Extract data from the clicked session
            presentations_data = extract_presentation_data(driver)
            button_count += 1
            
            if any(presentations_data.values()):
                print(f"Collected presentation data from this button")
                all_presentations.append(presentations_data)
                
                # Save progress after each button
                output_file = 'scraped_data.json'
                with open(output_file, 'w', encoding='utf-8') as f:
                    json.dump(all_presentations, f, indent=4, ensure_ascii=False)
                
                print(f"Progress saved! Total presentations collected so far: {len(all_presentations)}")
            else:
                print("No presentation data found for this button")
            
            continue_scraping = input("\nDo you want to click another button? (y/n): ").lower()
            if continue_scraping != 'y':
                break
    
    except Exception as e:
        logging.error(f"Error during scraping: {str(e)}")
    finally:
        driver.quit()
        
    print(f"\nScraping complete. Total of {len(all_presentations)} presentations collected.")

if __name__ == "__main__":
    main()