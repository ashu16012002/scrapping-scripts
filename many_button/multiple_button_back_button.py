import time
import json
import logging
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

logging.basicConfig(filename='macula_scraping.log', level=logging.DEBUG,
                   format='%(asctime)s - %(levelname)s - %(message)s')

def setup_driver():
    options = Options()
    options.headless = False
    options.add_argument('--start-maximized')
    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=options)

def get_text_or_empty(element):
    try:
        return element.text.strip() if element else ""
    except:
        return ""    

def get_author_text(element):
    try:
        return element.text.strip().replace('\n', '; ') if element else ""
    except:
        return ""

def get_second_buttons(driver):
    """Get all second buttons currently visible on the page"""
    try:
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located(
                (By.XPATH, "//div[contains(@class, 'panel-body')]")
            )
        )
        time.sleep(1)
        second_buttons = driver.find_elements(By.XPATH, "//div[contains(@class, 'panel-body')]//div[contains(@class, 'row') and contains(@class, 'clickableRow') and contains(@class, 'PopProgramDetails')]")
        return second_buttons
    except Exception as e:
        logging.error(f"Error finding second buttons: {str(e)}")
        return []

def click_back_button(driver):
    """Click the back button and wait for navigation"""
    try:
        back_button = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable(
                (By.XPATH, "//span[contains(@class, 'clickableRow') and contains(@class, 'PopProgramDetails') and contains(@class, 'text-large') and contains(@class, 'text-bold') and contains(@class, 'SessionModalBackButton')]")
            )
        )
        driver.execute_script("arguments[0].click();", back_button)
        time.sleep(1)
        return True
    except Exception as e:
        logging.error(f"Error clicking back button: {str(e)}")
        return False

def get_abstract_text(abstract_element):
    """Extract text from direct child tags (<b>, <p>, <ul>) of the panel-body div"""
    try:
        abstract_parts = []
        
        # Only target direct children of panel-body
        xpath_direct_children = "./b | ./p | ./ul"
        child_elements = abstract_element.find_elements(By.XPATH, xpath_direct_children)
        
        for element in child_elements:
            text = get_text_or_empty(element)
            if text:
                abstract_parts.append(text)
        
        return " ".join(abstract_parts)
    except Exception as e:
        logging.error(f"Error extracting abstract text from direct child tags: {str(e)}")
        return ""

def scrape_session_data(driver, first_button):
    """Scrape data from all second buttons within a session"""
    session_data = []
    
    try:
        print("\nClicking first button...")
        driver.execute_script("arguments[0].click();", first_button)
        time.sleep(2)
        
        try:
            date_element = driver.find_element(By.XPATH, "//div[contains(@class, 'row') and contains(@class, 'text-large')]//div[contains(@class, 'col-sm-3') and contains(@class, 'date-time-room-div')]")
            session_date = get_text_or_empty(date_element)
        except:
            session_date = ""
            logging.error("Error extracting date")

        try:
            time_venue_elements = driver.find_elements(By.XPATH, "//div[contains(@class, 'row') and contains(@class, 'text-large')]//div[contains(@class, 'col-sm-3') and contains(@class, 'xcd-border-left') and contains(@class, 'date-time-room-div')]")
            session_time = get_text_or_empty(time_venue_elements[0]) if len(time_venue_elements) > 0 else ""
            venue = get_text_or_empty(time_venue_elements[1]) if len(time_venue_elements) > 1 else ""
        except:
            session_time = ""
            venue = ""
            logging.error("Error extracting session time and venue")
        
        second_buttons = get_second_buttons(driver)
        total_second_buttons = len(second_buttons)
        print(f"Found {total_second_buttons} second buttons in this session")
        
        for idx in range(total_second_buttons):
            try:
                print(f"Processing second button {idx + 1}/{total_second_buttons}")
                
                current_buttons = get_second_buttons(driver)
                if idx < len(current_buttons):
                    # Get abstract time before clicking the button
                    try:
                        time_element = current_buttons[idx].find_element(By.XPATH, ".//div[contains(@class, 'col-sm-2') and contains(@class, 'col-xs-3') and contains(@class, 'text-center')]")
                        abstract_time = time_element.text.strip().replace('\n', ' - ') if time_element else ""
                    except:
                        abstract_time = ""
                        logging.error("Error extracting abstract time")
                    
                    driver.execute_script("arguments[0].click();", current_buttons[idx])
                    time.sleep(1.5)
                    
                    # Get session name from the well element
                    try:
                        session_name_element = driver.find_element(By.XPATH, "//div[contains(@class, 'well well-sm')]//span[contains(@class, 'text-bold') and contains(@class, 'clickableRow') and contains(@class, 'PopProgramDetails')]")
                        session_name = get_text_or_empty(session_name_element)
                    except:
                        session_name = ""
                        logging.error("Error extracting session name")
                    
                    
                    title = get_text_or_empty(
                        driver.find_element(By.XPATH, "//div[contains(@class, 'panel-body')]//h4[contains(@class, 'panel-title-text')]")
                    )
                    
                    authors_list = []
                    author_elements = driver.find_elements(By.XPATH, "//div[contains(@class, 'row') and contains(@class, 'clickableRow') and contains(@class, 'PopProgramDetails')]/div[contains(@class, 'col-sm-9') and contains(@class, 'col-xs-8')]")
                    for author_element in author_elements:
                        # Using get_author_text instead of get_text_or_empty for authors
                        author_text = get_author_text(author_element)
                        if author_text:
                            authors_list.append(author_text)
                    author = "; ".join(authors_list)
                    
                    try:
                        abstract_element = driver.find_element(By.XPATH, "//div[contains(@class, 'panel panel-primary panel-nopadding')]//div[contains(@class, 'panel-body')]")
                        abstract = get_abstract_text(abstract_element)
                        abstract_html = abstract_element.get_attribute('outerHTML') if abstract else ""
                    except:
                        abstract = ""
                        abstract_html = ""
                        logging.error("Error extracting abstract")
                    
                    if title or author:
                        entry = {
                            "link": "https://www.xcdsystem.com/maculasociety/program/5G2onFx/index.cfm",
                            "title": title,
                            "author": author,
                            "doi": "",
                            "number": "",
                            "date": session_date,
                            "session_time": session_time,
                            "venue": venue,
                            "abstract_time": abstract_time,
                            "abstract": abstract,
                            "abstract_html": abstract_html,
                            "session_name": session_name
                        }
                        session_data.append(entry)
                        print(f"Collected data: {title[:50]}... ({len(authors_list)} authors)")
                    
                    if not click_back_button(driver):
                        print("Failed to click back button, skipping to next")
                        continue
                    
                    time.sleep(1.5)
                
            except Exception as e:
                logging.error(f"Error processing second button {idx + 1}: {str(e)}")
                print(f"Error processing second button {idx + 1}, attempting to continue...")
                click_back_button(driver)
                time.sleep(1.5)
                continue
        
        print("Closing session...")
        driver.execute_script("arguments[0].click();", first_button)
        time.sleep(1.5)
        
    except Exception as e:
        logging.error(f"Error in scrape_session_data: {str(e)}")
        try:
            driver.execute_script("arguments[0].click();", first_button)
        except:
            pass
    
    return session_data

def main():
    url = "https://www.xcdsystem.com/maculasociety/program/5G2onFx/index.cfm#021325"
    driver = setup_driver()
    all_data = []
    
    try:
        driver.get(url)
        time.sleep(3)
        
        first_buttons = WebDriverWait(driver, 10).until(
            EC.presence_of_all_elements_located(
                (By.XPATH, "//li[contains(@class, 'list-group-item') and contains(@class, 'list-group-session-item') and contains(@class, 'PopProgramDetails')]")
            )
        )
        
        total_first_buttons = len(first_buttons)
        print(f"Found {total_first_buttons} first buttons")
        
        for index, button in enumerate(first_buttons, 1):
            try:
                print(f"\nProcessing first button {index} of {total_first_buttons}")
                session_data = scrape_session_data(driver, button)
                all_data.extend(session_data)
                print(f"Collected {len(session_data)} entries from session {index}")
                
            except Exception as e:
                logging.error(f"Error processing first button {index}: {str(e)}")
                print(f"Error processing first button {index}, attempting to continue...")
                continue
            
            time.sleep(1.5)
        
        with open('The_Macula_Society_2025_Annual_Meeting.json', 'w', encoding='utf-8') as f:
            json.dump(all_data, f, indent=4, ensure_ascii=False)
            
        print(f"\nScraping complete. Total {len(all_data)} entries saved to 'macula_society_data.json'")
        
    except Exception as e:
        logging.error(f"Error accessing URL {url}: {str(e)}")
    finally:
        driver.quit()

if __name__ == "__main__":
    main()