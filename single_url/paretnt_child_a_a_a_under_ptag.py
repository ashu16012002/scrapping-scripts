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
from bs4 import BeautifulSoup

logging.basicConfig(filename='tillu_singh.log', level=logging.DEBUG,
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
        return element.text.strip().replace('\n', ' ') if element else ""
    except:
        return ""

def get_author_text_with_spaced_sup(element, add_after_space=True):
    try:
        if not element:
            return ""
        
        # Get all sup elements within the element
        sup_elements = element.find_elements(By.XPATH, ".//sup")
        
        # Add space before sup text and optionally after
        for sup in sup_elements:
            # Execute JavaScript to add space before the sup content and optionally after
            if add_after_space:
                script = """
                var sup = arguments[0];
                sup.innerHTML = ' ' + sup.innerHTML + ' ';
                """
            else:
                script = """
                var sup = arguments[0];
                sup.innerHTML = ' ' + sup.innerHTML;
                """
            driver = element.parent
            driver.execute_script(script, sup)
            
        return element.text.strip().replace("\n", " ").replace("\r", " ")
    except:
        print("not work")

def extract_abstract_data(section):
    """Extract title, number, and presentation_type from a section."""
    try:
        data = {
            'presentation_type': '',
            'link': "https://onlinelibrary.wiley.com/doi/full/10.1002/pbc.31562",
            'doi': '10.1002/pbc.31562',
            'number': '',
            'title': '',
            'author_info': '',
            'abstract': '',
            'abstract_html': '',
            'abstract_markdown': '',
            'abstract_metadata': {
                'date': '27 January 2025'
            }
            
        }
        
        # Get title
        try:
            title_element = section.find_element(By.XPATH, './/h2[contains(@class, "article-section__title")]')
            data['title'] = get_text_or_empty(title_element)
        except Exception as e:
            logging.warning(f"Could not find title: {str(e)}")    
        
        # Get all p tags within the section
        try:
            p_tags = section.find_elements(By.XPATH, ".//p")
            
            if len(p_tags) >= 2:  # Make sure we have at least 2 p tags for author and affiliation
                # First p tag is author
                author = get_author_text_with_spaced_sup(p_tags[0], add_after_space=True)
                
                # Second p tag is affiliation
                affiliation = get_author_text_with_spaced_sup(p_tags[1], add_after_space=True)
                
                data['author_info'] = f"{author}; {affiliation}"
                
                # Rest of p tags (from third onwards) are abstract content
                abstract_text = ""
                abstract_html = ""
                
                for p_index in range(2, len(p_tags)):
                    abstract_text += get_text_or_empty(p_tags[p_index]) + " "
                    abstract_html += p_tags[p_index].get_attribute("outerHTML") + " "
                
                data['abstract'] = abstract_text.strip()
                
                if abstract_html:
                    soup = BeautifulSoup(abstract_html, 'html.parser')
                    data['abstract_html'] = soup.prettify()
            
        except Exception as e:
            logging.warning(f"Could not extract content from p tags: {str(e)}")
            
            # Fallback to original method if p tag extraction fails
            try:
                all_content_elements = section.find_elements(By.XPATH, ".//p | .//div[contains(@class, 'paragraph-element')] | .//div[@class='article-table-content']")
                
                abstract_text = ""
                abstract_html = ""
                
                for element in all_content_elements:
                    abstract_text += get_text_or_empty(element) + " "
                    abstract_html += element.get_attribute("outerHTML") + " "
                
                data['abstract'] = abstract_text.strip()
                
                if abstract_html:
                    soup = BeautifulSoup(abstract_html, 'html.parser')
                    data['abstract_html'] = soup.prettify()
                    
            except Exception as e:
                logging.warning(f"Could not extract abstract content: {str(e)}")
        
        # Only return data if we have at least one field with content
        return data if (data['title'] or data['number'] or data['presentation_type'] or 
                        data['author_info'] or data['abstract']) else None
        
    except Exception as e:
        logging.error(f"Error extracting section data: {str(e)}")
        return None

def scrape_article_data(url):
    """Main scraping function."""
    driver = setup_driver()
    abstracts_data = []
    
    try:
        driver.get(url)
        # Wait for content to load
        WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.CLASS_NAME, "article-section__content"))
        )
        time.sleep(5)  # Additional wait for dynamic content
        
        # Find all abstract sections
        sections = driver.find_elements(By.XPATH, '//section[contains(@class, "article-section__content")]')
        
        # Process all sections without any condition
        for section in sections:
            abstract_data = extract_abstract_data(section)
            if abstract_data:
                abstracts_data.append(abstract_data)
        
        return abstracts_data
        
    except Exception as e:
        logging.error(f"Error accessing URL {url}: {str(e)}")
        return []
    finally:
        driver.quit()

def main():
    url = "https://onlinelibrary.wiley.com/doi/full/10.1002/pbc.31562"
    article_data = scrape_article_data(url)
    
    if article_data:
        # Save to JSON file
        output_file = 'scraped_data.json'
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(article_data, f, indent=4, ensure_ascii=False)
        
        print(f"Scraping complete. {len(article_data)} abstracts saved to '{output_file}'")
    else:
        print("No data found to save.")

if __name__ == "__main__":
    main()