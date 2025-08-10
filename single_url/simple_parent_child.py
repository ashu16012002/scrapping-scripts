import json
import time
import logging
import re
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

logging.basicConfig(filename='wiley_scraping.log', level=logging.DEBUG,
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
        return element.text.strip().replace("\n", " ").replace("\r", " ") if element else ""
    except:
        return ""    

def get_outer_html(element):
    try:
        return element.get_attribute('outerHTML') if element else ""
    except:
        return ""


def extract_section_data(section):
    """Extract all required data from a section."""
    try:
        data = {
            'number': '',
            'title': '',
            'authors': '',
            'abstract': '',
            'abstract_html': ''
        }
        
        # Get number from the main section
        number_element = section.find_element(By.XPATH, ".//h2[@class='article-section__title section__title section1']")
        data['number'] = get_text_or_empty(number_element)
        
        # Get title from sub-section
        title_element = section.find_element(By.XPATH, ".//section[@class='article-section__sub-content']//h3[@class='article-section__sub-title section2']")
        data['title'] = get_text_or_empty(title_element)
        
        # Extract abstract
        abstract_elements = section.find_elements(By.XPATH, ".//p")
        abstract_texts = []
        abstract_html_parts = []
        
        for element in abstract_elements:
            text = get_text_or_empty(element)
            html = get_outer_html(element)
            if text:
                abstract_texts.append(text)
                abstract_html_parts.append(html)
        
        data['abstract'] = ' '.join(abstract_texts)
        data['abstract_html'] = ' '.join(abstract_html_parts)
        
        return data if (data['title'] and (data['authors'] or data['abstract'])) else None
        
    except Exception as e:
        logging.error(f"Error extracting section data: {str(e)}")
        return None

def scrape_article_data(url):
    """Main scraping function."""
    driver = setup_driver()
    processed_sections = []
    
    try:
        driver.get(url)
        # Wait for content to load
        WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.CLASS_NAME, "article-section__content"))
        )
        time.sleep(5)  # Additional wait for dynamic content
        
        # Find all main sections
        sections = driver.find_elements(By.XPATH, "//section[@class='article-section__content']")
        
        for section in sections:
            section_data = extract_section_data(section)
            if section_data:
                section_data['link'] = url
                section_data['doi'] = "https://doi.org/10.1111/jsr.14293"
                processed_sections.append(section_data)
                
        return processed_sections
        
    except Exception as e:
        logging.error(f"Error accessing URL {url}: {str(e)}")
        return []
    finally:
        driver.quit()

def main():
    url = "https://onlinelibrary.wiley.com/doi/10.1111/jsr.14293"
    article_data = scrape_article_data(url)
    
    if article_data:
        # Save to JSON file
        output_file = 'Poster_sessions_late_breaking_abstracts.json'
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(article_data, f, indent=4, ensure_ascii=False)
        
        print(f"Scraping complete. {len(article_data)} sections saved to '{output_file}'")
    else:
        print("No data found to save.")

if __name__ == "__main__":
    main()