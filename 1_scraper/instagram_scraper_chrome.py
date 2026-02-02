"""
Instagram Scraper - Chrome Headless with undetected-chromedriver
Best for downloading 500+ posts/day without detection
Author: StructCrew Lead Generation System
Updated: Dec 2025
"""

import os
import json
import time
import random
import hashlib
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv
import logging
from tqdm import tqdm
import requests

# Setup
load_dotenv()
if Path('.env.production').exists():
    load_dotenv('.env.production')

Path('logs').mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/scraper.log'),
        logging.StreamHandler()
    ]
)

# Configuration
TARGET_USERNAME = os.getenv('INSTAGRAM_USERNAME', 'archijobs')
USERNAMES = [u.strip() for u in os.getenv('INSTAGRAM_USERNAMES', TARGET_USERNAME).split(',') if u.strip()]
MAX_POSTS = int(os.getenv('MAX_POSTS', 500))
OUTPUT_DIR = Path(os.getenv('RAW_IMAGES_DIR', 'data/raw_images'))
COOKIES_FILE = Path('data/chrome_cookies.json')
HEADLESS = os.getenv('HEADLESS', 'true').lower() == 'true'
LOGIN_USER = os.getenv('INSTAGRAM_LOGIN_USER')
LOGIN_PASS = os.getenv('INSTAGRAM_LOGIN_PASS')

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Anti-detection delays
SCROLL_DELAY = (2, 5)
DOWNLOAD_DELAY = (1, 3)
ACTION_DELAY = (1, 3)


def human_delay(min_sec=1, max_sec=3):
    """Random human-like delay"""
    time.sleep(random.uniform(min_sec, max_sec))


def setup_chrome_driver(headless=True):
    """Setup Chrome with undetected-chromedriver to bypass bot detection"""
    try:
        import undetected_chromedriver as uc
        
        options = uc.ChromeOptions()
        
        if headless:
            options.add_argument('--headless=new')
        
        options.add_argument('--window-size=1920,1080')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-gpu')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_argument('--lang=en-US,en;q=0.9')
        
        # Auto-detect Chrome version and use matching driver
        driver = uc.Chrome(
            options=options, 
            use_subprocess=True,
            version_main=142  # Match your Chrome version
        )
        driver.set_page_load_timeout(30)
        
        logging.info(f"Chrome driver initialized (headless={headless})")
        return driver
        
    except Exception as e:
        logging.warning(f"undetected-chromedriver failed: {e}, falling back to selenium")
        return setup_selenium_driver(headless)


def setup_selenium_driver(headless=True):
    """Fallback to regular Selenium with anti-detection options"""
    from selenium import webdriver
    from selenium.webdriver.chrome.service import Service
    from selenium.webdriver.chrome.options import Options
    
    try:
        from webdriver_manager.chrome import ChromeDriverManager
        service = Service(ChromeDriverManager().install())
    except Exception:
        service = None
    
    options = Options()
    
    if headless:
        options.add_argument('--headless=new')
    
    options.add_argument('--window-size=1920,1080')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--disable-gpu')
    options.add_argument('--disable-blink-features=AutomationControlled')
    options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
    
    options.add_experimental_option('excludeSwitches', ['enable-automation'])
    options.add_experimental_option('useAutomationExtension', False)
    
    if service:
        driver = webdriver.Chrome(service=service, options=options)
    else:
        driver = webdriver.Chrome(options=options)
    
    driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
        'source': '''
            Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
            Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]});
            Object.defineProperty(navigator, 'languages', {get: () => ['en-US', 'en']});
        '''
    })
    
    logging.info(f"Selenium driver initialized (headless={headless})")
    return driver


def save_cookies(driver, filepath):
    """Save browser cookies"""
    cookies = driver.get_cookies()
    with open(filepath, 'w') as f:
        json.dump(cookies, f)
    logging.info(f"Cookies saved to {filepath}")


def load_cookies(driver, filepath):
    """Load saved cookies"""
    if filepath.exists():
        try:
            with open(filepath, 'r') as f:
                cookies = json.load(f)
            for cookie in cookies:
                if 'expiry' in cookie:
                    cookie['expiry'] = int(cookie['expiry'])
                try:
                    driver.add_cookie(cookie)
                except Exception:
                    pass
            logging.info(f"Cookies loaded from {filepath}")
            return True
        except Exception as e:
            logging.warning(f"Could not load cookies: {e}")
    return False


def login_instagram(driver):
    """Login to Instagram"""
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    
    if not LOGIN_USER or not LOGIN_PASS:
        logging.warning("No login credentials set. Set INSTAGRAM_LOGIN_USER and INSTAGRAM_LOGIN_PASS in .env")
        return False
    
    try:
        logging.info(f"Logging in as {LOGIN_USER}...")
        driver.get('https://www.instagram.com/accounts/login/')
        human_delay(3, 5)
        
        # Accept cookies if prompted
        try:
            cookie_btn = WebDriverWait(driver, 5).until(
                EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Allow')]"))
            )
            cookie_btn.click()
            human_delay(1, 2)
        except Exception:
            pass
        
        # Fill login form
        username_input = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.NAME, 'username'))
        )
        username_input.clear()
        for char in LOGIN_USER:
            username_input.send_keys(char)
            time.sleep(random.uniform(0.05, 0.15))
        
        human_delay(0.5, 1)
        
        password_input = driver.find_element(By.NAME, 'password')
        password_input.clear()
        for char in LOGIN_PASS:
            password_input.send_keys(char)
            time.sleep(random.uniform(0.05, 0.15))
        
        human_delay(0.5, 1)
        
        # Click login button
        login_btn = driver.find_element(By.XPATH, "//button[@type='submit']")
        login_btn.click()
        
        logging.info("Clicked login button, waiting for page load...")
        human_delay(5, 8)
        
        # Check if login was successful
        if 'login' not in driver.current_url.lower():
            logging.info("Login successful!")
            save_cookies(driver, COOKIES_FILE)
            
            # Handle "Save Login Info" popup
            try:
                not_now_btn = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Not Now')]"))
                )
                not_now_btn.click()
            except Exception:
                pass
            
            # Handle notifications popup
            try:
                not_now_btn = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Not Now')]"))
                )
                not_now_btn.click()
            except Exception:
                pass
            
            return True
        else:
            logging.error("Login failed - still on login page")
            return False
            
    except Exception as e:
        logging.error(f"Login error: {e}")
        return False


def get_post_image_urls(driver, max_posts=500):
    """Extract post image URLs by scrolling through the profile"""
    from selenium.webdriver.common.by import By
    
    image_urls = []
    seen_urls = set()
    last_height = 0
    no_new_count = 0
    
    logging.info(f"Scrolling to find {max_posts} posts...")
    
    while len(image_urls) < max_posts and no_new_count < 5:
        # Find all images in post grid
        posts = driver.find_elements(By.CSS_SELECTOR, 'article img[src*="cdninstagram.com"]')
        
        for img in posts:
            try:
                src = img.get_attribute('src')
                if src and src not in seen_urls and 'cdninstagram.com' in src:
                    seen_urls.add(src)
                    alt = img.get_attribute('alt') or ''
                    image_urls.append({
                        'url': src,
                        'alt': alt
                    })
            except Exception:
                continue
        
        logging.info(f"Found {len(image_urls)} unique images so far...")
        
        if len(image_urls) >= max_posts:
            break
        
        # Scroll down
        current_height = driver.execute_script("return document.body.scrollHeight")
        if current_height == last_height:
            no_new_count += 1
        else:
            no_new_count = 0
        last_height = current_height
        
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight)")
        human_delay(*SCROLL_DELAY)
    
    return image_urls[:max_posts]


def click_posts_and_extract(driver, max_posts=500):
    """Alternative method: Click on posts to get high-res images"""
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.common.keys import Keys
    
    posts_data = []
    
    # First, scroll to load all post thumbnails
    logging.info("Loading post grid...")
    last_height = 0
    post_links = set()
    
    while len(post_links) < max_posts:
        # Find all post links
        links = driver.find_elements(By.CSS_SELECTOR, 'a[href*="/p/"]')
        for link in links:
            href = link.get_attribute('href')
            if href and '/p/' in href:
                post_links.add(href)
        
        if len(post_links) >= max_posts:
            break
        
        current_height = driver.execute_script("return document.body.scrollHeight")
        if current_height == last_height:
            break
        last_height = current_height
        
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight)")
        human_delay(2, 4)
    
    post_links = list(post_links)[:max_posts]
    logging.info(f"Found {len(post_links)} post links to process")
    
    # Click on first post
    if post_links:
        try:
            first_post = driver.find_element(By.CSS_SELECTOR, 'a[href*="/p/"]')
            first_post.click()
            human_delay(2, 3)
            
            with tqdm(total=min(len(post_links), max_posts), desc="Extracting posts") as pbar:
                for i in range(min(len(post_links), max_posts)):
                    try:
                        # Find the main image in the modal
                        img = WebDriverWait(driver, 5).until(
                            EC.presence_of_element_located((By.CSS_SELECTOR, 'article img[src*="cdninstagram.com"]'))
                        )
                        src = img.get_attribute('src')
                        alt = img.get_attribute('alt') or ''
                        
                        if src:
                            posts_data.append({
                                'url': src,
                                'alt': alt
                            })
                            pbar.update(1)
                        
                        # Press right arrow to go to next post
                        driver.find_element(By.TAG_NAME, 'body').send_keys(Keys.ARROW_RIGHT)
                        human_delay(1, 2)
                        
                    except Exception as e:
                        logging.debug(f"Error on post {i}: {e}")
                        break
                        
        except Exception as e:
            logging.error(f"Error clicking posts: {e}")
    
    return posts_data


def download_images(posts_data, session=None):
    """Download images from URLs"""
    if session is None:
        session = requests.Session()
        session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        })
    
    downloaded = 0
    
    with tqdm(total=len(posts_data), desc="Downloading images") as pbar:
        for i, post in enumerate(posts_data):
            try:
                url = post['url']
                response = session.get(url, timeout=15)
                
                if response.ok:
                    # Create unique filename using hash
                    url_hash = hashlib.sha1(url.encode()).hexdigest()[:12]
                    filename = OUTPUT_DIR / f'post_{i:05d}_{url_hash}.jpg'
                    
                    with open(filename, 'wb') as f:
                        f.write(response.content)
                    
                    # Save metadata
                    metadata = {
                        'filename': filename.name,
                        'url': url,
                        'alt_text': post.get('alt', ''),
                        'downloaded_at': datetime.now().isoformat(),
                        'index': i
                    }
                    
                    metadata_file = filename.with_suffix('.json')
                    with open(metadata_file, 'w', encoding='utf-8') as f:
                        json.dump(metadata, f, indent=2, ensure_ascii=False)
                    
                    downloaded += 1
                    pbar.update(1)
                    
                    human_delay(*DOWNLOAD_DELAY)
                else:
                    logging.warning(f"Failed to download {i}: {response.status_code}")
                    
            except Exception as e:
                logging.error(f"Error downloading {i}: {e}")
                continue
    
    return downloaded


def scrape_instagram_chrome(username):
    """Main scraping function using Chrome"""
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    
    logging.info(f"Starting Chrome scrape of @{username}")
    logging.info(f"Target: {MAX_POSTS} posts | Headless: {HEADLESS}")
    
    driver = None
    
    try:
        driver = setup_chrome_driver(headless=HEADLESS)
        
        # Load Instagram homepage first
        driver.get('https://www.instagram.com/')
        human_delay(2, 4)
        
        # Try to load cookies
        cookies_loaded = load_cookies(driver, COOKIES_FILE)
        if cookies_loaded:
            driver.refresh()
            human_delay(2, 4)
        
        # Navigate to profile
        profile_url = f'https://www.instagram.com/{username}/'
        logging.info(f"Navigating to {profile_url}")
        driver.get(profile_url)
        human_delay(3, 5)
        
        # Check if we need to login
        if 'login' in driver.current_url.lower():
            logging.info("Login required...")
            if not login_instagram(driver):
                logging.error("Failed to login")
                return 0
            
            # Navigate to profile again
            driver.get(profile_url)
            human_delay(3, 5)
        
        # Wait for posts to load
        try:
            WebDriverWait(driver, 15).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, 'article'))
            )
        except Exception:
            logging.warning("Could not find article element, trying anyway...")
        
        # Extract post images
        posts_data = get_post_image_urls(driver, MAX_POSTS)
        
        if not posts_data:
            logging.warning("No images found via scrolling, trying click method...")
            posts_data = click_posts_and_extract(driver, MAX_POSTS)
        
        if not posts_data:
            logging.error("No posts found!")
            return 0
        
        logging.info(f"Found {len(posts_data)} posts, starting download...")
        
        # Download images
        downloaded = download_images(posts_data)
        
        # Save cookies for next run
        save_cookies(driver, COOKIES_FILE)
        
        logging.info(f"Successfully downloaded {downloaded} posts")
        return downloaded
        
    except Exception as e:
        logging.error(f"Error during scraping: {e}")
        return 0
        
    finally:
        if driver:
            driver.quit()
            logging.info("Driver closed")


if __name__ == '__main__':
    print("=" * 60)
    print("StructCrew Instagram Scraper (Chrome Headless)")
    print("=" * 60)
    print(f"Targets: {', '.join('@'+u for u in USERNAMES)}")
    print(f"Max Posts: {MAX_POSTS}")
    print(f"Output: {OUTPUT_DIR}")
    print(f"Headless: {HEADLESS}")
    print("Method: Chrome with undetected-chromedriver")
    print("=" * 60)
    print()
    
    total = 0
    for username in USERNAMES:
        result = scrape_instagram_chrome(username)
        total += result
        if len(USERNAMES) > 1:
            human_delay(5, 10)
    
    print()
    print("=" * 60)
    print(f"Scraping complete! Downloaded {total} posts")
    print("=" * 60)
