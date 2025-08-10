import time
import json
import undetected_chromedriver as uc
from bs4 import BeautifulSoup

def setup_driver():
    """Setup and return a configured undetected Chrome driver."""
    options = uc.ChromeOptions()
    options.headless = False
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--start-maximized")
    
    user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    options.add_argument(f"--user-agent={user_agent}")
    
    driver = uc.Chrome(options=options)
    return driver

def scrape_cureus_data(url):
    """Scrape links and session types from the Cureus URL using the exact CSS selectors provided."""
    print(f"Scraping data from: {url}")
    
    driver = setup_driver()
    results = []
    
    try:
        # Navigate to URL
        driver.get(url)
        time.sleep(2)  # Wait for page to load
        
        # Get page source and parse with BeautifulSoup
        page_source = driver.page_source
        soup = BeautifulSoup(page_source, 'html.parser')
        
        # Use the exact CSS selectors provided
        link_elements = soup.select("div.title.title-mobile a")
        session_type_elements = soup.select("div.categories")
        
        print(f"Found {len(link_elements)} link elements and {len(session_type_elements)} session type elements")
        
        # Process the links
        for i in range(max(len(link_elements), len(session_type_elements))):
            link = None
            session_type = None
            
            # Extract link if available
            if i < len(link_elements) and link_elements[i].has_attr('href'):
                link = link_elements[i]['href']
                # Make the link absolute if it's relative
                if not link.startswith('http'):
                    link = f"https://www.cureus.com{link}"
            
            # Extract session type if available
            if i < len(session_type_elements):
                session_type = session_type_elements[i].get_text().strip()
            
            if link is not None or session_type is not None:
                results.append({
                    "link": link,
                    "session_type": session_type
                })
                
    except Exception as e:
        print(f"Error: {str(e)}")
    
    finally:
        # Close the browser
        driver.quit()
    
    return results

def main():
    url = "https://www.cureus.com/channels/therss/abstracts"
    
    try:
        results = scrape_cureus_data(url)
        
        print(f"Successfully scraped {len(results)} items")
        
        # Save results to JSON file
        with open('cureus_data.json', 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=4, ensure_ascii=False)
        
        print(f"Data saved to cureus_data.json")
        
        # Print sample of the data
        if results:
            print("\nSample of scraped data:")
            for i, item in enumerate(results[:3]):
                print(f"{i+1}. Link: {item['link']}")
                print(f"   Session Type: {item['session_type']}")
    
    except Exception as e:
        print(f"Error in main process: {str(e)}")

if __name__ == "__main__":
    main()