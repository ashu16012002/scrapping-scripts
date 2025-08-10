# setup driver
# def setup_driver():
#     """Setup and return a configured undetected Chrome driver instance to bypass bot detection."""
#     # Using undetected_chromedriver to bypass bot detection
#     options = uc.ChromeOptions()
#     options.add_argument("--disable-blink-features=AutomationControlled")
#     options.add_argument("--disable-extensions")
#     options.add_argument("--disable-popup-blocking")
#     options.add_argument("--start-maximized")
#     options.add_argument('--no-sandbox')
#     options.add_argument('--disable-dev-shm-usage')
    
#     # Add random user agent to appear more human-like
#     user_agents = [
#         "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
#         "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15",
#         "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36 Edg/119.0.0.0"
#     ]
#     options.add_argument(f"--user-agent={random.choice(user_agents)}")
    
#     # Add more anti-detection options
#     options.add_argument("--disable-automation")
#     options.add_argument("--disable-web-security")
#     options.add_argument("--allow-running-insecure-content")
    
#     # Random viewport size - more natural than fixed size
#     viewports = [
#         (1920, 1080),
#         (1366, 768),
#         (1440, 900),
#         (1536, 864),
#         (1680, 1050),
#         (2560, 1440)
#     ]
#     viewport = random.choice(viewports)
    
#     # Create driver with specified options
#     driver = uc.Chrome(options=options)
    
#     # Set random window size
#     driver.set_window_size(*viewport)
    
#     # Execute JavaScript to make navigator.webdriver undefined
#     driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    
#     # Additional anti-fingerprinting JavaScript
#     driver.execute_script("""
#     // Hide automation-specific properties
#     navigator.__defineGetter__('languages', () => ['en-US', 'en']);
#     navigator.__defineGetter__('plugins', () => {
#         return [1, 2, 3, 4, 5];  // Fake plugins number
#     });
    
#     // Randomize canvas fingerprint
#     const originalToDataURL = HTMLCanvasElement.prototype.toDataURL;
#     HTMLCanvasElement.prototype.toDataURL = function(type) {
#         if (type === 'image/png' && this.width === 16 && this.height === 16) {
#             // This could be a favicon check
#             return originalToDataURL.apply(this, arguments);
#         }
#         return originalToDataURL.apply(this, [type]);
#     };
#     """)
    
#     # Add cookies to simulate a real user
#     driver.get("https://aacrjournals.org")
#     cookies = [
#         {'name': 'visited', 'value': 'true'},
#         {'name': 'session_depth', 'value': '1'},
#         {'name': 'user_pref', 'value': 'site_viewed'},
#         {'name': 'cookie_consent', 'value': 'accepted'}
#     ]
#     for cookie in cookies:
#         driver.add_cookie(cookie)
    
#     return driver









# human like browsing pattern
# def human_like_browsing(driver, url):
#     """Simulate human-like browsing behavior before scraping the target page."""
#     # First visit the main domain
#     domain = "/".join(url.split("/")[:3])
#     driver.get(domain)
#     time.sleep(random.uniform(3, 7))
    
#     # Scroll down a bit
#     for _ in range(random.randint(3, 8)):
#         scroll_height = random.randint(100, 500)
#         driver.execute_script(f"window.scrollBy(0, {scroll_height});")
#         time.sleep(random.uniform(0.5, 2))
    
#     # Move mouse randomly if possible (requires pyautogui or similar)
#     # This is commented out as it's not included in your imports
#     # if pyautogui:
#     #     for _ in range(3):
#     #         pyautogui.moveTo(random.randint(100, 1000), random.randint(100, 700), duration=0.5)
    
#     # Now navigate to a section or category before hitting target URL
#     try:
#         # Try to find links to browse before targeting specific article
#         links = driver.find_elements(By.TAG_NAME, "a")
#         nav_links = [link for link in links if link.is_displayed() and link.text.strip() 
#                      and "login" not in link.text.lower() and "sign" not in link.text.lower()]
        
#         if nav_links and random.random() > 0.3:  # 70% chance to click a random link
#             random_link = random.choice(nav_links)
#             print(f"Browsing to: {random_link.text}")
#             random_link.click()
#             time.sleep(random.uniform(2, 5))
            
#             # Scroll a bit more on this page
#             driver.execute_script(f"window.scrollBy(0, {random.randint(200, 600)});")
#             time.sleep(random.uniform(1, 3))
#     except Exception as e:
#         print(f"Error during human-like browsing: {e}")
#         pass  # Continue even if this step fails
    
#     # Finally navigate to target URL with a slight delay
#     print(f"Now navigating to target URL: {url}")
#     driver.get(url)
#     time.sleep(random.uniform(3, 7))
    
#     # Random scrolling on target page
#     for _ in range(random.randint(2, 5)):
#         scroll_amount = random.randint(100, 400)
#         driver.execute_script(f"window.scrollBy(0, {scroll_amount});")
#         time.sleep(random.uniform(0.3, 1.5))





# update article scrapping pattern
# def scrape_article(url):
#     """Scrape a single article's data."""
#     driver = None
#     failures = []
#     retry_count = 0
#     max_retries = 2
    
#     while retry_count <= max_retries:
#         try:
#             driver = setup_driver()
            
#             # Use human-like browsing pattern instead of direct navigation
#             human_like_browsing(driver, url)
            
#             # Scraping logic goes here
#             title = get_text_safely(driver, "h1.wi-article-title.article-title-main")
#             if not title:
#                 failures.append("Missing title")
                
#                 # Try an alternative selector if the first one failed
#                 title = get_text_safely(driver, "h1.article-title")
#                 if not title:
#                     title = get_text_safely(driver, "h1")  # Even more generic fallback
            
#             result = {
#                 "link": url,
#                 "title": title,
#             }
            
#             if title:  # Only return if we got a title (meaning we likely bypassed detection)
#                 return result, failures
#             else:
#                 retry_count += 1
#                 print(f"Failed to get title, retrying {retry_count}/{max_retries}")
#                 if driver:
#                     driver.quit()
#                     driver = None
#                 time.sleep(random.uniform(30, 60))  # Longer wait between retries
                
#         except Exception as e:
#             logging.error(f"General error scraping {url}: {str(e)}")
#             failures.append(f"General error: {str(e)}")
#             retry_count += 1
#             print(f"Error occurred, retrying {retry_count}/{max_retries}")
#             if driver:
#                 driver.quit()
#                 driver = None
#             time.sleep(random.uniform(30, 60))  # Longer wait between retries
            
#         finally:
#             if driver:
#                 # Add a random delay before quitting to seem more natural
#                 time.sleep(random.uniform(2, 5))
#                 driver.quit()
    
#     # If we've exhausted all retries
#     return None, failures







# proxy rotaion function
# def get_random_proxy():
#     """Return a random proxy from a list of proxies."""
#     # Add your proxy list here
#     # Format: "ip:port" or "username:password@ip:port"
#     proxies = [
#         # Add your proxies here, for example:
#         # "123.45.67.89:8080",
#         # "98.76.54.32:3128",
#     ]
    
#     # If no proxies defined, return None
#     if not proxies:
#         return None
        
#     return random.choice(proxies)

# def update_driver_with_proxy(options):
#     """Update Chrome options with a random proxy if available."""
#     proxy = get_random_proxy()
#     if proxy:
#         options.add_argument(f'--proxy-server={proxy}')
#         print(f"Using proxy: {proxy}")
#     return options