import time
import json
import logging
import re
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from selenium.common.exceptions import NoSuchElementException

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
        return element.text.strip() if element else ""
    except:
        return ""

def extract_abstract_sections(section):
    """Extract abstract data after the last author from both p and div elements."""
    # Keywords to identify authors
    author_keywords = ['Presenter:', 'Author:', 'Lead Author:']
    
    # Get all text elements in order (both p and div)
    all_elements = section.find_elements(By.XPATH, 
        ".//p | .//div[contains(@class, 'paragraph-element')] | .//div[contains(@class, 'article-table-content')]")
    
    # Find the index of the last author element
    last_author_index = -1
    abstract_text = ""
    abstract_html = ""
    
    for i, elem in enumerate(all_elements):
        elem_text = get_text_or_empty(elem)
        # Check if element starts with any author keyword
        if any(elem_text.startswith(keyword) for keyword in author_keywords):
            last_author_index = i
    
    # Collect all text after the last author as abstract
    if last_author_index != -1:
        for elem in all_elements[last_author_index + 1:]:
            text = get_text_or_empty(elem)
            html = elem.get_attribute('outerHTML') if elem else ''
            
            if text:
                abstract_text += text + " "
                abstract_html += html
    
    return abstract_text.strip(), abstract_html.strip()

def extract_section_content(section):
    """Extract title, authors, abstract, and abstract HTML from a section."""
    try:
        # Check for nested section tags
        nested_sections = section.find_elements(By.XPATH, ".//section")
        if nested_sections:
            return None

        # Initialize variables
        title = None
        authors = []
        abstract = ""
        abstract_html = ""
        
        # Find h tags using XPath
        h_title_elements = section.find_elements(By.XPATH, ".//h3[contains(@class, 'article-section__sub-title')] | .//h4[contains(@class, 'article-section__sub-title')]")
        
        # Find all text elements
        p_elements = section.find_elements(By.XPATH, ".//p")
        
        # Validate section structure - only one h tag allowed
        if len(h_title_elements) > 1:
            return None
        
        # Keywords to identify authors and prevent false titles
        author_keywords = ['Presenter:', 'Author:', 'Lead Author:']
        
        # If h tag exists, use it as title
        if h_title_elements:
            title = get_text_or_empty(h_title_elements[0])
        
        # If no h title found, look for title in p tags
        if not title and p_elements:
            for i, p_elem in enumerate(p_elements):
                p_text = get_text_or_empty(p_elem)
                
                # Check if this paragraph is a potential title
                if (p_text and 
                    all(not p_text.startswith(keyword) for keyword in author_keywords) and
                    i + 1 < len(p_elements)):
                    
                    # Check if next paragraph starts with an author keyword
                    next_p_text = get_text_or_empty(p_elements[i + 1])
                    if any(next_p_text.startswith(keyword) for keyword in author_keywords):
                        title = p_text
                        break
        
        # Extract authors from all text elements
        all_elements = section.find_elements(By.XPATH, ".//p | .//div[contains(@class, 'paragraph-element')]")
        for elem in all_elements:
            elem_text = get_text_or_empty(elem)
            for keyword in author_keywords:
                if elem_text.startswith(keyword):
                    authors.append(elem_text)
        
        # Extract abstract from the section including div elements
        abstract, abstract_html = extract_abstract_sections(section)
        
        # Create content dictionary if we have meaningful data
        if title or authors or abstract:
            return {
                "title": title or "",
                "authors": "; ".join(authors) if authors else "",
                "abstract": abstract,
                "abstract_html": abstract_html
            }
        
        return None

    except Exception as e:
        logging.error(f"Error extracting section content: {str(e)}")
        return None

def scrape_article_data(url):
    """Main scraping function."""
    driver = setup_driver()
    article_data = []
    
    try:
        driver.get(url)
        # Wait for content to load using XPath
        WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.XPATH, "//section[contains(@class, 'article-section__sub-content')]"))
        )
        time.sleep(5)  # Additional wait for dynamic content
        
        # Find all sections with the specified class using XPath
        sections = driver.find_elements(By.XPATH, "//section[contains(@class, 'article-section__sub-content')] | //section[contains(@class, 'article-section__content')]")
        
        for section in sections:
            content = extract_section_content(section)
            if content:  # Only add sections that have content
                article_data.append(content)
                
    except Exception as e:
        logging.error(f"Error accessing URL {url}: {str(e)}")
    finally:
        driver.quit()
    
    return article_data

def main():
    url = "https://onlinelibrary.wiley.com/doi/full/10.1002/jum.15027"
    article_data = scrape_article_data(url)
    
    if article_data:
        # Add link and DOI to each article
        for article in article_data:
            article['link'] = url
            article['doi'] = "10.1002/jum.15027"
        
        # Save to JSON file
        output_file = 'AIUM_ANNUAL_MEETING_2019.json'
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(article_data, f, indent=4, ensure_ascii=False)
        
        print(f"Scraping complete. {len(article_data)} sections saved to '{output_file}'")
    else:
        print("No data found to save.")

if __name__ == "__main__":
    main()