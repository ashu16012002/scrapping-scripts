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
        return element.text.strip() if element else ""
    except:
        return ""

def get_outer_html(element):
    """Get the outer HTML of an element."""
    try:
        return element.get_attribute('outerHTML') if element else ""
    except:
        return ""

def extract_authors_with_affiliations(section):
    """Extract authors and their corresponding affiliations for a section."""
    try:
        # Find authors section within the current section
        authors_section = section.find_element(By.XPATH, ".//section[contains(@class, 'article-section__sub-content')]//h3[contains(@class, 'article-section__sub-title section2')]")
        
        # Find affiliations section within the current section
        affiliations_section = section.find_element(By.XPATH, ".//section[contains(@class, 'article-section__sub-content')]//h4[contains(@class, 'article-section__sub-title section3')]")
        
        authors_text = get_text_or_empty(authors_section)
        affiliations_text = get_text_or_empty(affiliations_section)
        
        # Process authors with proper spacing
        authors = []
        for author in authors_text.split(','):
            author = author.strip()
            if author:
                # Add space between asterisk and number if present
                author = author.replace('*', '* ')
                # Add space before numbers
                author = re.sub(r'(\d+)', r' \1', author)
                # Clean up any double spaces that might have been created
                author = ' '.join(author.split())
                authors.append(author)
        
        # Process affiliations with proper spacing
        affiliations = []
        for aff in affiliations_text.split(','):
            aff = aff.strip()
            if aff:
                # Add space after affiliation numbers
                aff = re.sub(r'^(\d+)', r'\1 ', aff)
                affiliations.append(aff)
        
        # Combine authors and affiliations
        result = ", ".join(authors)
        if affiliations:
            result += "; " + ", ".join(affiliations)
        
        return result
    except Exception as e:
        logging.error(f"Error extracting authors and affiliations: {str(e)}")
        return ""

def extract_section_abstract(section):
    """Extract abstract text for a section."""
    try:
        abstract_elements = section.find_elements(By.XPATH, ".//p")
        abstract_texts = []
        abstract_html_parts = []
        
        for element in abstract_elements:
            text = get_text_or_empty(element)
            html = get_outer_html(element)
            if text:
                abstract_texts.append(text)
                abstract_html_parts.append(html)
                
        return ' '.join(abstract_texts), ' '.join(abstract_html_parts)
    except Exception as e:
        logging.error(f"Error extracting abstract: {str(e)}")
        return "", ""

def is_valid_number_or_program_section(section):
    """Check if the section is a valid number or program section (no authors/affiliations)."""
    try:
        return not bool(section.find_elements(By.XPATH, ".//section[contains(@class, 'article-section__sub-content')]"))
    except Exception as e:
        logging.error(f"Error checking section validity: {str(e)}")
        return False

def identify_section_components(driver):
    """Identify sections containing number, program type, and title with authors/affiliations."""
    try:
        sections = driver.find_elements(By.XPATH, "//section[contains(@class, 'article-section__content')]")
        processed_sections = []
        
        i = 0
        while i < len(sections) - 1:  # Need at least 2 sections (program_type and title)
            # Get next two sections
            current_section = sections[i]
            next_section = sections[i + 1]
            
            # Check if next_section (potential title) has authors/affiliations
            has_authors = bool(next_section.find_elements(By.XPATH, ".//section[contains(@class, 'article-section__sub-content')]"))
            
            if has_authors:
                section_data = {'number': ""}  # Initialize with empty number
                
                # If we have 3 sections and first is valid number section
                if i > 0 and is_valid_number_or_program_section(sections[i - 1]):
                    section_data['number'] = get_text_or_empty(sections[i - 1].find_element(By.XPATH, ".//h2"))
                    section_data['program_type'] = get_text_or_empty(current_section.find_element(By.XPATH, ".//h2"))
                    section_data['title'] = get_text_or_empty(next_section.find_element(By.XPATH, ".//h2"))
                    i += 2  # Move past program_type and title
                else:
                    # Handle case with just program_type and title
                    section_data['program_type'] = get_text_or_empty(current_section.find_element(By.XPATH, ".//h2"))
                    section_data['title'] = get_text_or_empty(next_section.find_element(By.XPATH, ".//h2"))
                    i += 2  # Move past program_type and title
                
                # Only process sections that have a title
                if section_data['title']:
                    # Extract authors with affiliations (if present)
                    authors = extract_authors_with_affiliations(next_section)
                    if authors:
                        section_data['authors'] = authors
                    
                    # Extract abstract (if present)
                    abstract_text, abstract_html = extract_section_abstract(next_section)
                    if abstract_text:
                        section_data['abstract'] = abstract_text
                        section_data['abstract_html'] = abstract_html
                    
                    # Only add sections that have either authors or abstract
                    if 'authors' in section_data or 'abstract' in section_data:
                        processed_sections.append(section_data)
            else:
                i += 1  # Move to next section if current pattern doesn't match
                
        return processed_sections
    except Exception as e:
        logging.error(f"Error identifying section components: {str(e)}")
        return []

def scrape_article_data(url):
    """Main scraping function."""
    driver = setup_driver()
    
    try:
        driver.get(url)
        # Wait for content to load
        WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.CLASS_NAME, "article-section__content"))
        )
        time.sleep(5)  # Additional wait for dynamic content
        
        # Process sections using the new identification method
        article_sections = identify_section_components(driver)
        
        return article_sections
        
    except Exception as e:
        logging.error(f"Error accessing URL {url}: {str(e)}")
        return []
    finally:
        driver.quit()

def main():
    url = "https://onlinelibrary.wiley.com/doi/10.1111/jsr.14292"
    article_data = scrape_article_data(url)
    
    if article_data:
        # Add URL and DOI to each section
        for section in article_data:
            section['link'] = url
            section['doi'] = "https://doi.org/10.1111/jsr.14292"
        
        # Save to JSON file
        output_file = 'ORAL SESSIONS_LATE BREAKING ABSTRACTS.json'
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(article_data, f, indent=4, ensure_ascii=False)
        
        print(f"Scraping complete. {len(article_data)} sections saved to '{output_file}'")
    else:
        print("No data found to save.")

if __name__ == "__main__":
    main()