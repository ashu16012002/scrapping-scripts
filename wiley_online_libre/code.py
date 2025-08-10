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

def get_outer_html(element):
    try:
        return element.get_attribute('outerHTML') if element else ""
    except:
        return ""

def format_author_text(text):
    """Add spaces between numbers and text in author information."""
    # Add space before and after numbers
    text = re.sub(r'(?<=\S)(\d+)(?=\S)', r' \1 ', text)  # Numbers between non-spaces
    text = re.sub(r'(?<=\S)(\d+)', r' \1', text)         # Numbers at the end
    text = re.sub(r'(\d+)(?=\S)', r'\1 ', text)          # Numbers at the start
    # Remove extra spaces
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

def prettify_html(html_text):
    """Prettify HTML using BeautifulSoup."""
    try:
        soup = BeautifulSoup(html_text, 'html.parser')
        return soup.prettify()
    except:
        return html_text

def extract_section_data(section):
    """Extract all required data from a section."""
    try:
        data = {
            'number': '',
            'title': '',
            'author_info': '',
            'abstract': '',
            'abstract_html': '',
            'link': "https://onlinelibrary.wiley.com/doi/10.1111/jsr.13181",
            "doi": "https://doi.org/10.1111/jsr.13181"
        }
        
        # Get number from the main section
        number_element = section.find_element(By.XPATH, ".//h2[@class='article-section__title section__title section1']")
        data['number'] = get_text_or_empty(number_element)
        
        # Find the sub-content section
        sub_content = section.find_element(By.XPATH, ".//section[@class='article-section__sub-content']")
        
        # Get title
        title_element = sub_content.find_element(By.XPATH, ".//h3[@class='article-section__sub-title section2']")
        data['title'] = get_text_or_empty(title_element)
        
        # Get all p tags within sub-content
        p_tags = sub_content.find_elements(By.TAG_NAME, "p")
        
        if len(p_tags) >= 2:
            # First p tag contains author information
            author_info = get_text_or_empty(p_tags[0])
            # Second p tag contains affiliation
            affiliation = get_text_or_empty(p_tags[1])
            # Combine author and affiliation with proper formatting
            combined_text = f"{author_info}; {affiliation}" if affiliation else author_info
            data["author_info"] = format_author_text(combined_text)
            
            # Remaining p tags contain abstract
            abstract_texts = []
            abstract_html_parts = []
            for p in p_tags[2:]:
                text = get_text_or_empty(p)
                html = get_outer_html(p)
                if text:
                    abstract_texts.append(text)
                    abstract_html_parts.append(html)
            
            data['abstract'] = ' '.join(abstract_texts)
            # Prettify the combined HTML
            data['abstract_html'] = prettify_html(' '.join(abstract_html_parts))
        
        # Only return data if we have at least a title and some content
        return data if (data['title'] and (data['author_info'] or data['abstract'])) else None
        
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
            # Check if section has exactly one sub-content section
            sub_sections = section.find_elements(By.XPATH, ".//section[@class='article-section__sub-content']")
            if len(sub_sections) == 1:  # Only process if there's exactly one sub-section
                section_data = extract_section_data(section)
                if section_data:
                    section_data['link'] = url
                    processed_sections.append(section_data)
        
        return processed_sections
        
    except Exception as e:
        logging.error(f"Error accessing URL {url}: {str(e)}")
        return []
    finally:
        driver.quit()

def main():
    url = "https://onlinelibrary.wiley.com/doi/10.1111/jsr.13181"
    article_data = scrape_article_data(url)
    
    if article_data:
        # Save to JSON file
        output_file = 'ESRS_2020_Annual_Conference.json'
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(article_data, f, indent=4, ensure_ascii=False)
        
        print(f"Scraping complete. {len(article_data)} sections saved to '{output_file}'")
    else:
        print("No data found to save.")

if __name__ == "__main__":
    main()