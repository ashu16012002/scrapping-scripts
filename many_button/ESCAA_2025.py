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

logging.basicConfig(filename='eventure_scraping.log', level=logging.DEBUG,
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

def get_second_buttons(driver):
    """Get all second buttons currently visible on the page"""
    try:
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located(
                (By.XPATH, "//tr[contains(@class, 'hover') and contains(@class, 'bottom-border') and (contains(@class, 'odd') or contains(@class, 'even'))]")
            )
        )
        time.sleep(1)
        second_buttons = driver.find_elements(By.XPATH, "//tr[contains(@class, 'hover') and contains(@class, 'bottom-border') and (contains(@class, 'odd') or contains(@class, 'even'))]")
        return second_buttons
    except Exception as e:
        logging.error(f"Error finding second buttons: {str(e)}")
        return []

def click_back_button(driver):
    """Click the back button and wait for navigation"""
    try:
        back_button = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, "//button[@id='back_to_session']"))
        )
        driver.execute_script("arguments[0].click();", back_button)
        time.sleep(1)
        return True
    except Exception as e:
        logging.error(f"Error clicking back button: {str(e)}")
        return False

def scrape_session_data(driver, first_button):
    """Scrape data from all second buttons within a session"""
    session_data = []
    
    try:
        print("\nClicking first button...")
        driver.execute_script("arguments[0].click();", first_button)
        time.sleep(2)
        
        # Get session name
        try:
            session_name_element = driver.find_element(By.XPATH, "//div[@class='ui-dialog-titlebar ui-corner-all ui-widget-header ui-helper-clearfix ui-draggable-handle']")
            session_name = get_text_or_empty(session_name_element)
        except:
            session_name = ""
            logging.error("Error extracting session name")
        
        second_buttons = get_second_buttons(driver)
        total_second_buttons = len(second_buttons)
        print(f"Found {total_second_buttons} second buttons in this session")
        
        for idx in range(total_second_buttons):
            try:
                print(f"Processing second button {idx + 1}/{total_second_buttons}")
                
                current_buttons = get_second_buttons(driver)
                if idx < len(current_buttons):
                    driver.execute_script("arguments[0].click();", current_buttons[idx])
                    time.sleep(1.5)
                    
                    # Get title
                    try:
                        title_element = driver.find_element(By.XPATH, "//td[@class='td-title label ']/h3")
                        title = get_text_or_empty(title_element)
                    except:
                        title = ""
                        logging.error("Error extracting title")
                    
                    if title or session_name:
                        entry = {
                            "link": "https://www.eventure-online.com/eventure/login.form?Uee349c49-c2db-47fc-86fe-3d65103fb008",
                            "session_name": session_name,
                            "title": title
                        }
                        session_data.append(entry)
                        print(f"Collected data: {title[:50]}...")
                    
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
    url = "https://www.eventure-online.com/eventure/login.form?Uee349c49-c2db-47fc-86fe-3d65103fb008"
    driver = setup_driver()
    all_data = []
    
    try:
        driver.get(url)
        time.sleep(3)
        
        first_buttons = WebDriverWait(driver, 10).until(
            EC.presence_of_all_elements_located(
                (By.XPATH, "//div[contains(@class, 'session') and contains(@class, 'calendar-tooltip')]")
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
        
        with open('eventure_data.json', 'w', encoding='utf-8') as f:
            json.dump(all_data, f, indent=4, ensure_ascii=False)
            
        print(f"\nScraping complete. Total {len(all_data)} entries saved to 'eventure_data.json'")
        
    except Exception as e:
        logging.error(f"Error accessing URL {url}: {str(e)}")
    finally:
        driver.quit()

if __name__ == "__main__":
    main()