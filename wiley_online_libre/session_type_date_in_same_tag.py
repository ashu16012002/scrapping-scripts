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

def extract_abstract_data(section, current_session_type, current_date):
    """Extract title, number, and presentation_type from a section."""
    try:
        data = {
            'link': "https://onlinelibrary.wiley.com/doi/10.1111/ene.70232",
            'doi': '10.1111/ene.70232',
            'number': '',
            'title': '',
            'author_info': '',
            'abstract': '',
            'abstract_html': '',
            'abstract_markdown': '',
            'abstract_metadata': {
                'session_name': 'Special Session',
                'session_type': current_session_type,
                'date': current_date
            }
            
        }
        
        # Get title
        try:
            title_element = section.find_element(By.XPATH, ".//h3[@class='article-section__sub-title section2']")
            data['title'] = get_text_or_empty(title_element)
        except Exception as e:
            logging.warning(f"Could not find title: {str(e)}")   

        try:
            number_element = section.find_element(By.XPATH, ".//h2[@class='article-section__title section__title section1']")
            data['number'] = get_text_or_empty(number_element)
        except Exception as e:
            logging.warning(f"Could not find number: {str(e)}")        
        
        # Get author from h3
        try:
            author_element = section.find_element(By.XPATH, ".//h4[@class='article-section__sub-title section3']")
            author = get_author_text_with_spaced_sup(author_element, add_after_space=True)
        except Exception as e:
            logging.warning(f"Could not find author: {str(e)}")
            author = ""
            
        # Get affiliation from h4
        try:
            affiliation_element = section.find_element(By.XPATH, ".//h4[@class='article-section__sub-title section4']")
            affiliation = get_author_text_with_spaced_sup(affiliation_element, add_after_space=True)
        except Exception as e:
            logging.warning(f"Could not find affiliation: {str(e)}")
            affiliation = ""
            
            
        # Combine author and affiliation
        if author or affiliation:
            data['author_info'] = f"{author}; {affiliation}"
        
        # Get abstract from p tags and div[@class='paragraph-element']
        try:
            # Get all p tags and paragraph-element divs in order
            p_tags = section.find_elements(By.XPATH, ".//p")
            paragraph_divs = section.find_elements(By.XPATH, ".//div[@class='paragraph-element']")
            table_content = section.find_elements(By.XPATH, ".//div[@class='article-table-content']")
            
            # Combine both lists and sort by their position in the DOM
            all_elements = p_tags + paragraph_divs + table_content
            
            abstract_text = ""
            abstract_html = ""
            
            # Sort elements by their position in the document
            if all_elements:
                # Use JavaScript to get the position of each element for proper ordering
                element_positions = []
                for element in all_elements:
                    try:
                        # Get the element's position in the document
                        position = section.parent.execute_script("""
                            var element = arguments[0];
                            var rect = element.getBoundingClientRect();
                            return rect.top + window.scrollY;
                        """, element)
                        element_positions.append((position, element))
                    except:
                        # Fallback: append at the end if position can't be determined
                        element_positions.append((float('inf'), element))
                
                # Sort by position
                element_positions.sort(key=lambda x: x[0])
                
                # Extract text and HTML in order
                for _, element in element_positions:
                    abstract_text += get_text_or_empty(element) + " "
                    abstract_html += element.get_attribute("outerHTML") + " "
            
            data['abstract'] = abstract_text.strip()
            
            if abstract_html:
                soup = BeautifulSoup(abstract_html, 'html.parser')
                data['abstract_html'] = soup.prettify()
                
        except Exception as e:
            logging.warning(f"Could not extract abstract content: {str(e)}")
        
        # Only return data if we have at least one field with content
        return data if (data['title'] or data['number'] or 
                        data['author_info'] or data['abstract']) else None
        
    except Exception as e:
        logging.error(f"Error extracting section data: {str(e)}")
        return None

def is_date_format(text):
    """Check if text looks like a date format."""
    if not text:
        return False
    
    # Check for common date patterns like "Saturday, June 21 2025", "Day, Month DD YYYY", etc.
    date_patterns = [
        r'\w+day,\s+\w+\s+\d{1,2}\s+\d{4}',  # Saturday, June 21 2025
        r'\w+\s+\d{1,2},?\s+\d{4}',          # June 21, 2025 or June 21 2025
        r'\d{1,2}\s+\w+\s+\d{4}',            # 21 June 2025
        r'\d{1,2}/\d{1,2}/\d{4}',            # 21/06/2025
        r'\d{4}-\d{1,2}-\d{1,2}'             # 2025-06-21
    ]
    
    for pattern in date_patterns:
        if re.search(pattern, text, re.IGNORECASE):
            return True
    return False

def scrape_article_data(url):
    """Main scraping function."""
    driver = setup_driver()
    abstracts_data = []
    
    try:
        driver.get(url)
        # Wait for content to load
        WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.XPATH, "//section[@class='article-section__content']"))
        )
        time.sleep(5)  # Additional wait for dynamic content
        
        # Find all sections with class 'article-section__content'
        all_sections = driver.find_elements(By.XPATH, "//section[@class='article-section__content']")
        
        current_session_type = ""
        current_date = ""
        
        # Process all sections in order
        for section in all_sections:
            try:
                # Check if this section contains h2 elements (could be date or session type)
                h2_elements = section.find_elements(By.XPATH, ".//h2[@class='article-section__title section__title section1']")
                sub_content_sections = section.find_elements(By.XPATH, ".//section[@class='article-section__sub-content']")
                
                # If section has h2 element but no sub-content sections, it could be date or session type
                if h2_elements and not sub_content_sections:
                    h2_text = get_text_or_empty(h2_elements[0])
                    
                    # Check if it's a date format
                    if is_date_format(h2_text):
                        current_date = h2_text
                        logging.info(f"Found date: {current_date}")
                    else:
                        # It's a session type
                        current_session_type = h2_text
                        logging.info(f"Found session type: {current_session_type}")
                
                # If section has sub-content sections, it's a main content section
                elif sub_content_sections:
                    abstract_data = extract_abstract_data(section, current_session_type, current_date)
                    if abstract_data:
                        abstracts_data.append(abstract_data)
                        
            except Exception as e:
                logging.warning(f"Error processing section: {str(e)}")
                continue
        
        return abstracts_data
        
    except Exception as e:
        logging.error(f"Error accessing URL {url}: {str(e)}")
        return []
    finally:
        driver.quit()

def main():
    url = "https://onlinelibrary.wiley.com/doi/10.1111/ene.70232"
    article_data = scrape_article_data(url)
    
    if article_data:
        # Save to JSON file
        output_file = '4_Special Session.json'
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(article_data, f, indent=4, ensure_ascii=False)
        
        print(f"Scraping complete. {len(article_data)} abstracts saved to '{output_file}'")
    else:
        print("No data found to save.")

if __name__ == "__main__":
    main()