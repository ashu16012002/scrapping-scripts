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

logging.basicConfig(filename='CNS_scraping.log', level=logging.DEBUG,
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

def extract_section_content(driver, section):
    """Extract content from a section using XPath."""
    try:
        # Get section ID
        section_id = section.get_attribute('id')
        
        # Find title section with h3 class='pmc_sec_title'
        title_xpath = f"//section[@id='{section_id}']/h3[@class='pmc_sec_title']"
        title_element = driver.find_element(By.XPATH, title_xpath)
        title = get_text_or_empty(title_element)
        
        # Find authors in p tag within title section
        authors_xpath = f"//section[@id='{section_id}']/h3[@class='pmc_sec_title']/following-sibling::p[1]"
        try:
            authors_element = driver.find_element(By.XPATH, authors_xpath)
            authors_info = get_text_or_empty(authors_element)
        except:
            authors_info = ""
        
        # Find abstract sections that are children of the title section
        # Include both regular abstract sections and ref-list sections
        abstract_sections_xpath = f"//section[@id='{section_id}']//section[.//h4[@class='pmc_sec_title'] or @class='ref-list']"
        abstract_sections = driver.find_elements(By.XPATH, abstract_sections_xpath)
        
        abstract_text = []
        abstract_html = []
        
        for abstract_section in abstract_sections:
            # Get complete section HTML
            section_html = abstract_section.get_attribute('outerHTML')
            section_text = get_text_or_empty(abstract_section)
            
            if section_text:
                # Remove newlines from text but preserve spaces
                cleaned_text = ' '.join(section_text.split())
                abstract_text.append(cleaned_text)
                # Keep HTML as is
                abstract_html.append(section_html)
        
        if title and (authors_info or abstract_text):  # Return if we have at least title and either authors or abstract
            return {
                "title": title,
                "authors_info": authors_info,
                "abstract": " ".join(abstract_text),  # Join with space since newlines are already removed
                "abstract_html": "".join(abstract_html)  # Keep HTML concatenation as is
            }
    except Exception as e:
        logging.error(f"Error extracting section content for section {section_id}: {str(e)}")
    return None

def scrape_article_data(url):
    """Main scraping function using XPath."""
    driver = setup_driver()
    article_data = []
    
    try:
        driver.get(url)
        # Wait for content to load using XPath - waiting for title sections
        WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.XPATH, "//section[.//h3[@class='pmc_sec_title']]"))
        )
        time.sleep(5)  # Additional wait for dynamic content
        
        # Find all sections that contain a title (h3 with class='pmc_sec_title')
        sections = driver.find_elements(By.XPATH, "//section[.//h3[@class='pmc_sec_title']]")   
        
        for section in sections:
            content = extract_section_content(driver, section)
            if content:  # Only add sections that have content
                article_data.append(content)
                
    except Exception as e:
        logging.error(f"Error accessing URL {url}: {str(e)}")
    finally:
        driver.quit()
    
    return article_data

def main():
    url = "https://pmc.ncbi.nlm.nih.gov/articles/PMC10712291/"
    article_data = scrape_article_data(url)
    
    if article_data:
        # Save to JSON file
        output_file = 'CNS_SUMMIT_2023.json'
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(article_data, f, indent=4, ensure_ascii=False)
        
        print(f"Scraping complete. {len(article_data)} sections saved to '{output_file}'")
    else:
        print("No data found to save.")

if __name__ == "__main__":
    main()