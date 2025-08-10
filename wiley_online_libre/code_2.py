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
        return element.text.strip() if element else ""
    except:
        return ""

def process_author_info_with_sup(html_content):
    """Add space between sup tag text and normal text."""
    if not html_content:
        return ""
    
    soup = BeautifulSoup(html_content, 'html.parser')
    
    # Find all sup tags and add spaces before and after them
    for sup in soup.find_all('sup'):
        # Add space before the sup if there isn't one already
        if sup.previous_sibling and not str(sup.previous_sibling).endswith(' '):
            sup.insert_before(' ')
        
        # Add space after the sup if there isn't one already
        if sup.next_sibling and not str(sup.next_sibling).startswith(' '):
            sup.insert_after(' ')
    
    return soup.get_text()

def extract_abstract_data(section):
    """Extract title, number, and presentation_type from a section."""
    try:
        data = {
            'presentation_type': '',
            'link': "https://onlinelibrary.wiley.com/doi/full/10.1002/ejhf.3616",
            'doi': 'https://doi.org/10.1002/ejhf.3616',
            'date': '23 March 2025',
            'number': '',
            'title': '',
            'author_info': '',
            'abstract': '',
            'abstract_html': '',
            'session_name': 'Poster Session'
        }
        
        # Get presentation type
        try:
            presentation_type_element = section.find_element(By.XPATH, ".//h3[@class='article-section__sub-title section2']")
            data['presentation_type'] = get_text_or_empty(presentation_type_element)
        except Exception as e:
            logging.warning(f"Could not find presentation type: {str(e)}")
        
        # Get number
        try:
            number_element = section.find_element(By.XPATH, ".//h4[@class='article-section__sub-title section3']")
            data['number'] = get_text_or_empty(number_element)
        except Exception as e:
            logging.warning(f"Could not find number: {str(e)}")
        
        # Get title
        try:
            title_element = section.find_element(By.XPATH, ".//h4[@class='article-section__sub-title section4']")
            data['title'] = get_text_or_empty(title_element)
        except Exception as e:
            logging.warning(f"Could not find title: {str(e)}")
        
        # Get author_info, abstract, and abstract_html
        try:
            p_tags = section.find_elements(By.XPATH, ".//p")
            div_paragraphs = section.find_elements(By.XPATH, ".//div[@class='paragraph-element']")
            
            if p_tags:
                # First p tag is author_info - process sup tags to add spaces
                first_p_html = p_tags[0].get_attribute("outerHTML")
                data['author_info'] = process_author_info_with_sup(first_p_html)
                
                # Rest of p tags combined is abstract
                abstract_text = ""
                abstract_html = ""
                
                # Add p tags content (skipping first p tag which is author_info)
                for i in range(1, len(p_tags)):
                    abstract_text += get_text_or_empty(p_tags[i]) + " "
                    abstract_html += p_tags[i].get_attribute("outerHTML") + " "
                
                # Add div.paragraph-element content
                for div in div_paragraphs:
                    abstract_text += get_text_or_empty(div) + " "
                    abstract_html += div.get_attribute("outerHTML") + " "
                
                data['abstract'] = abstract_text.strip()
                
                # Process abstract_html using BeautifulSoup
                if abstract_html:
                    soup = BeautifulSoup(abstract_html, 'html.parser')
                    data['abstract_html'] = soup.prettify()
                
            elif div_paragraphs:  # If no p tags but we have div.paragraph-element
                # Use the first div for author_info in this case
                if div_paragraphs:
                    first_div_html = div_paragraphs[0].get_attribute("outerHTML")
                    data['author_info'] = process_author_info_with_sup(first_div_html)
                
                # Rest of divs for abstract
                abstract_text = ""
                abstract_html = ""
                
                for i in range(1, len(div_paragraphs)):
                    abstract_text += get_text_or_empty(div_paragraphs[i]) + " "
                    abstract_html += div_paragraphs[i].get_attribute("outerHTML") + " "
                
                data['abstract'] = abstract_text.strip()
                
                if abstract_html:
                    soup = BeautifulSoup(abstract_html, 'html.parser')
                    data['abstract_html'] = soup.prettify()
                
        except Exception as e:
            logging.warning(f"Could not extract content data: {str(e)}")
        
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
        sections = driver.find_elements(By.XPATH, "//section[@class='article-section__sub-content']")
        
        # Process only every third section starting with the first one (indices 0, 3, 6, etc.)
        for i in range(0, len(sections), 3):
            section = sections[i]
            # Check if this section has our target elements
            has_target_elements = any([
                len(section.find_elements(By.XPATH, ".//h3[@class='article-section__sub-title section2']")) > 0,
                len(section.find_elements(By.XPATH, ".//h4[@class='article-section__sub-title section3']")) > 0,
                len(section.find_elements(By.XPATH, ".//h4[@class='article-section__sub-title section4']")) > 0
            ])
            
            if has_target_elements:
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
    url = "https://onlinelibrary.wiley.com/doi/full/10.1002/ejhf.3616"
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