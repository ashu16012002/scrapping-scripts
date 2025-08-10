from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import json
import time
from collections import OrderedDict

def setup_driver():
    chrome_options = Options()
    chrome_options.add_argument('--start-maximized')
    chrome_options.add_argument('--disable-gpu')
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--disable-dev-shm-usage')
    chrome_options.add_experimental_option('excludeSwitches', ['enable-logging'])
    
    driver = webdriver.Chrome(options=chrome_options)
    return driver

def extract_urls_from_page(driver, page_url, page_number):
    urls = []
    
    try:
        print(f"Navigating to URL: {page_url}") 
        driver.get(page_url)
        
        # Wait for initial page load
        time.sleep(3)
        
        print(f"Looking for article citations on page {page_number}...")
        wait = WebDriverWait(driver, 10)
        
        css_selector = "a.list-conf"
        
        # Scroll to the bottom of the page to load all content
        last_height = driver.execute_script("return document.body.scrollHeight")
        while True:
            # Scroll down to bottom
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            
            # Wait to load page
            time.sleep(2)
            
            # Calculate new scroll height and compare with last scroll height
            new_height = driver.execute_script("return document.body.scrollHeight")
            if new_height == last_height:
                break
            last_height = new_height
        
        # Wait for elements to be present after scrolling
        elements = wait.until(
            EC.presence_of_all_elements_located((By.CSS_SELECTOR, css_selector))
        )
        
        print(f"Found {len(elements)} article citations")
        
        for element in elements:
            urls.append(element.get_attribute('href'))
        
        return urls
        
    except TimeoutException:
        print(f"Timeout error on page {page_number}")
        return []
        
    except Exception as e:
        print(f"Error occurred on page {page_number}: {str(e)}")
        return []

def extract_all_urls():
    # Predefined list of page URLs
    page_urls = [
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31557*marker=5843*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31558*marker=5843*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31559*marker=5843*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31560*marker=5843*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31553*marker=5843*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31584*marker=5843*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31566*marker=5843*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31567*marker=5843*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31556*marker=5843*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31561*marker=5843*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31562*marker=5843*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31563*marker=5843*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31579*marker=5843*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31586*marker=5843*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31575*marker=5843*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31576*marker=5843*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31574*marker=5843*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31570*marker=5843*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31571*marker=5843*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31580*marker=5843*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31581*marker=5843*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31572*marker=5843*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31564*marker=5843*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31565*marker=5843*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31568*marker=5843*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31552*marker=5843*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31569*marker=5843*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31554*marker=5843*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31588*marker=5843*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31583*marker=5843*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31587*marker=5843*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31577*marker=5843*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31555*marker=5843*featured=19595",
  "https://library.ehaweb.org/eha/2025/eha2025-congress/4159332/yanmin.zhao.jak.rock.inhibition.with.rovadicitinib.suppresses.murine.and.human.html?f=menu%3D6%2Abrowseby%3D7%2Asortby%3D2%2Amedia%3D3%2Ace_id%3D2882%2Amarker%3D5843%2Afeatured%3D19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31578*marker=5843*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31585*marker=5843*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31582*marker=5843*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31557*marker=5844*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31558*marker=5844*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31559*marker=5844*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31560*marker=5844*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31553*marker=5844*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31584*marker=5844*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31566*marker=5844*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31567*marker=5844*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31556*marker=5844*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31561*marker=5844*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31562*marker=5844*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31563*marker=5844*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31579*marker=5844*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31586*marker=5844*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31575*marker=5844*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31576*marker=5844*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31574*marker=5844*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31570*marker=5844*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31571*marker=5844*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31580*marker=5844*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31581*marker=5844*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31572*marker=5844*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31564*marker=5844*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31565*marker=5844*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31568*marker=5844*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31552*marker=5844*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31569*marker=5844*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31554*marker=5844*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31588*marker=5844*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31583*marker=5844*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31587*marker=5844*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31577*marker=5844*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31555*marker=5844*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31573*marker=5844*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31578*marker=5844*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31585*marker=5844*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31582*marker=5844*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31557*marker=5845*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31558*marker=5845*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31559*marker=5845*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31560*marker=5845*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31553*marker=5845*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31584*marker=5845*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31566*marker=5845*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31567*marker=5845*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31556*marker=5845*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31561*marker=5845*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31562*marker=5845*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31563*marker=5845*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31579*marker=5845*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31586*marker=5845*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31575*marker=5845*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31576*marker=5845*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31574*marker=5845*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31570*marker=5845*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31571*marker=5845*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31580*marker=5845*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31581*marker=5845*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31572*marker=5845*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31564*marker=5845*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31565*marker=5845*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31568*marker=5845*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31552*marker=5845*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31569*marker=5845*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31554*marker=5845*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31588*marker=5845*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31583*marker=5845*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31587*marker=5845*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31577*marker=5845*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31555*marker=5845*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31573*marker=5845*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31578*marker=5845*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31585*marker=5845*featured=19595",
  "https://library.ehaweb.org/eha/#!*menu=6*browseby=8*sortby=2*media=3*ce_id=2882*ot_id=31582*marker=5845*featured=19595"
]
    
    # Dictionary to maintain order of URLs by page
    all_urls = OrderedDict()
    
    # Initialize a single driver instance to be reused
    driver = setup_driver()
    
    try:
        for page_number, page_url in enumerate(page_urls, 1):
            print(f"\nProcessing page {page_number} of {len(page_urls)}...")
            urls = extract_urls_from_page(driver, page_url, page_number)
            
            if urls:
                all_urls[f"page_{page_number}"] = urls
                print(f"Total URLs collected on page {page_number}: {len(urls)}")
            else:
                print(f"No URLs found on page {page_number}")
                all_urls[f"page_{page_number}"] = []
            
            # Add delay between pages
            time.sleep(1)
    
    finally:
        # Close the browser after all pages have been processed
        print("Closing browser...")
        driver.quit()
    
    return all_urls

def save_to_json(urls_dict):
    if urls_dict:
        with open('all_article_urls.json', 'w', encoding='utf-8') as f:
            json.dump(urls_dict, f, indent=2, ensure_ascii=False)
        
        # Calculate total URLs
        total_urls = sum(len(urls) for urls in urls_dict.values())
        print(f"Successfully saved {total_urls} URLs from {len(urls_dict)} pages to article_urls.json")
    else:
        print("No URLs found to save")

if __name__ == "__main__":
    print("Starting URL extraction...")
    extracted_urls = extract_all_urls()
    save_to_json(extracted_urls)
    print("Script completed.")