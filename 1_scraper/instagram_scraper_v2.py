"""
Instagram Scraper V2 - Robust Multi-Method Approach
Designed for 500+ posts/day with automatic fallbacks
Author: StructCrew Lead Generation System
Updated: Dec 2025
"""

import os
import json
import time
import random
import hashlib
import requests
import re
from pathlib import Path
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
from dotenv import load_dotenv
import logging
from tqdm import tqdm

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
HEADLESS = os.getenv('HEADLESS', 'true').lower() == 'true'
LOGIN_USER = os.getenv('INSTAGRAM_LOGIN_USER')
LOGIN_PASS = os.getenv('INSTAGRAM_LOGIN_PASS')

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Session storage
SESSION_FILE = Path('data/instagram_session_v2.json')
SCRAPED_URLS_FILE = Path('data/scraped_urls.json')


def load_scraped_urls():
    """Load previously scraped URLs to avoid duplicates"""
    if SCRAPED_URLS_FILE.exists():
        try:
            with open(SCRAPED_URLS_FILE, 'r') as f:
                return set(json.load(f))
        except:
            pass
    return set()


def save_scraped_urls(urls):
    """Save scraped URLs"""
    with open(SCRAPED_URLS_FILE, 'w') as f:
        json.dump(list(urls), f)


def create_session():
    """Create requests session with Instagram headers"""
    session = requests.Session()
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': '*/*',
        'Accept-Language': 'en-US,en;q=0.9',
        'Accept-Encoding': 'gzip, deflate, br',
        'X-IG-App-ID': '936619743392459',
        'X-Requested-With': 'XMLHttpRequest',
        'Referer': 'https://www.instagram.com/',
        'Origin': 'https://www.instagram.com'
    })
    
    # Load saved cookies
    if SESSION_FILE.exists():
        try:
            with open(SESSION_FILE, 'r') as f:
                data = json.load(f)
            for cookie in data.get('cookies', []):
                session.cookies.set(cookie['name'], cookie['value'])
            logging.info("Loaded saved session")
        except:
            pass
    
    # Initialize session
    try:
        session.get('https://www.instagram.com/', timeout=10)
    except:
        pass
    
    return session


def save_session(session):
    """Save session cookies"""
    cookies = [{'name': c.name, 'value': c.value} for c in session.cookies]
    with open(SESSION_FILE, 'w') as f:
        json.dump({'cookies': cookies, 'saved_at': datetime.now().isoformat()}, f)


def method_1_graphql_api(session, username, max_posts=500):
    """Method 1: Use Instagram's GraphQL API (fastest when it works)"""
    logging.info(f"[Method 1] Trying GraphQL API for @{username}...")
    
    posts = []
    
    try:
        # Get profile info
        url = f"https://www.instagram.com/api/v1/users/web_profile_info/?username={username}"
        response = session.get(url, timeout=15)
        
        if response.status_code != 200:
            logging.warning(f"[Method 1] API returned {response.status_code}")
            return []
        
        data = response.json()
        user = data.get('data', {}).get('user', {})
        
        if not user:
            logging.warning("[Method 1] No user data in response")
            return []
        
        # Get posts from initial response
        media = user.get('edge_owner_to_timeline_media', {})
        edges = media.get('edges', [])
        
        for edge in edges:
            node = edge.get('node', {})
            url = node.get('display_url')
            if url:
                posts.append({
                    'url': url,
                    'shortcode': node.get('shortcode', ''),
                    'caption': '',
                    'timestamp': node.get('taken_at_timestamp', 0)
                })
        
        logging.info(f"[Method 1] Found {len(posts)} posts from API")
        
        # Pagination
        page_info = media.get('page_info', {})
        end_cursor = page_info.get('end_cursor')
        has_next = page_info.get('has_next_page', False)
        user_id = user.get('id')
        
        while has_next and len(posts) < max_posts and end_cursor:
            time.sleep(random.uniform(2, 4))
            
            variables = json.dumps({
                'id': user_id,
                'first': 12,
                'after': end_cursor
            })
            
            params = {
                'query_hash': '69cba40317214236af40e7efa697781d',
                'variables': variables
            }
            
            try:
                resp = session.get('https://www.instagram.com/graphql/query/', params=params, timeout=15)
                if resp.ok:
                    page_data = resp.json()
                    media = page_data.get('data', {}).get('user', {}).get('edge_owner_to_timeline_media', {})
                    
                    for edge in media.get('edges', []):
                        node = edge.get('node', {})
                        url = node.get('display_url')
                        if url:
                            posts.append({
                                'url': url,
                                'shortcode': node.get('shortcode', ''),
                                'caption': '',
                                'timestamp': node.get('taken_at_timestamp', 0)
                            })
                    
                    page_info = media.get('page_info', {})
                    end_cursor = page_info.get('end_cursor')
                    has_next = page_info.get('has_next_page', False)
                    
                    logging.info(f"[Method 1] Collected {len(posts)} posts...")
                else:
                    logging.warning(f"[Method 1] Pagination failed: {resp.status_code}")
                    break
            except Exception as e:
                logging.warning(f"[Method 1] Pagination error: {e}")
                break
        
        return posts[:max_posts]
        
    except Exception as e:
        logging.error(f"[Method 1] Error: {e}")
        return []


def method_2_html_scrape(session, username, max_posts=500):
    """Method 2: Scrape image URLs directly from profile HTML"""
    logging.info(f"[Method 2] Trying HTML scraping for @{username}...")
    
    try:
        url = f"https://www.instagram.com/{username}/"
        response = session.get(url, timeout=15)
        
        if response.status_code != 200:
            logging.warning(f"[Method 2] Page returned {response.status_code}")
            return []
        
        html = response.text
        
        # Extract CDN image URLs
        pattern = r'https://[^"\s]+\.cdninstagram\.com/[^"\s]+\.(?:jpg|webp)[^"\s]*'
        urls = re.findall(pattern, html)
        
        # Remove duplicates and filter for post images
        urls = list(dict.fromkeys(urls))
        urls = [u for u in urls if any(x in u for x in ['s1080x1080', 's640x640', 'e35', 'e15'])]
        
        posts = []
        for url in urls[:max_posts]:
            posts.append({
                'url': url,
                'shortcode': '',
                'caption': '',
                'timestamp': 0
            })
        
        logging.info(f"[Method 2] Found {len(posts)} image URLs from HTML")
        return posts
        
    except Exception as e:
        logging.error(f"[Method 2] Error: {e}")
        return []


def method_3_selenium_chrome(username, max_posts=100):
    """Method 3: Use Selenium Chrome (slower but more reliable)"""
    logging.info(f"[Method 3] Trying Selenium Chrome for @{username}...")
    
    try:
        from selenium import webdriver
        from selenium.webdriver.common.by import By
        from selenium.webdriver.chrome.options import Options
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC
        
        options = Options()
        if HEADLESS:
            options.add_argument('--headless=new')
        options.add_argument('--window-size=1920,1080')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-gpu')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
        options.add_experimental_option('excludeSwitches', ['enable-automation'])
        
        driver = webdriver.Chrome(options=options)
        driver.set_page_load_timeout(30)
        
        try:
            driver.get(f'https://www.instagram.com/{username}/')
            time.sleep(5)
            
            # Dismiss any popups by clicking elsewhere
            try:
                driver.find_element(By.TAG_NAME, 'body').click()
            except:
                pass
            
            posts = []
            seen = set()
            last_height = 0
            no_change = 0
            
            while len(posts) < max_posts and no_change < 3:
                # Find all images
                images = driver.find_elements(By.CSS_SELECTOR, 'img[src*="cdninstagram.com"]')
                
                for img in images:
                    try:
                        src = img.get_attribute('src')
                        if src and src not in seen and 'cdninstagram.com' in src:
                            seen.add(src)
                            posts.append({
                                'url': src,
                                'shortcode': '',
                                'caption': img.get_attribute('alt') or '',
                                'timestamp': 0
                            })
                    except:
                        continue
                
                # Scroll
                height = driver.execute_script("return document.body.scrollHeight")
                if height == last_height:
                    no_change += 1
                else:
                    no_change = 0
                last_height = height
                
                driver.execute_script("window.scrollTo(0, document.body.scrollHeight)")
                time.sleep(random.uniform(2, 4))
            
            logging.info(f"[Method 3] Found {len(posts)} images via Selenium")
            return posts[:max_posts]
            
        finally:
            driver.quit()
            
    except Exception as e:
        logging.error(f"[Method 3] Error: {e}")
        return []


def method_4_instaloader(username, max_posts=500):
    """Method 4: Use Instaloader library"""
    logging.info(f"[Method 4] Trying Instaloader for @{username}...")
    
    try:
        import instaloader
        
        L = instaloader.Instaloader(
            download_pictures=False,  # We'll download ourselves
            download_videos=False,
            download_geotags=False,
            download_comments=False,
            save_metadata=False,
            quiet=True
        )
        
        # Try to load session
        if LOGIN_USER:
            try:
                L.load_session_from_file(LOGIN_USER)
            except:
                if LOGIN_PASS:
                    try:
                        L.login(LOGIN_USER, LOGIN_PASS)
                        L.save_session_to_file()
                    except:
                        pass
        
        profile = instaloader.Profile.from_username(L.context, username)
        
        posts = []
        for post in profile.get_posts():
            if len(posts) >= max_posts:
                break
            posts.append({
                'url': post.url,
                'shortcode': post.shortcode,
                'caption': post.caption or '',
                'timestamp': int(post.date_utc.timestamp()) if post.date_utc else 0
            })
            time.sleep(random.uniform(0.3, 1))
        
        logging.info(f"[Method 4] Found {len(posts)} posts via Instaloader")
        return posts
        
    except Exception as e:
        logging.error(f"[Method 4] Error: {e}")
        return []


def download_images(posts, session=None):
    """Download images from post URLs"""
    if session is None:
        session = requests.Session()
        session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    scraped_urls = load_scraped_urls()
    downloaded = 0
    
    # Filter out already scraped
    new_posts = [p for p in posts if p['url'] not in scraped_urls]
    logging.info(f"Downloading {len(new_posts)} new images (skipping {len(posts) - len(new_posts)} already scraped)")
    
    with tqdm(total=len(new_posts), desc="Downloading") as pbar:
        for i, post in enumerate(new_posts):
            try:
                url = post['url']
                response = session.get(url, timeout=20)
                
                if response.ok:
                    url_hash = hashlib.sha1(url.encode()).hexdigest()[:12]
                    filename = OUTPUT_DIR / f'post_{downloaded:05d}_{url_hash}.jpg'
                    
                    with open(filename, 'wb') as f:
                        f.write(response.content)
                    
                    # Save metadata
                    metadata = {
                        'filename': filename.name,
                        'url': url,
                        'shortcode': post.get('shortcode', ''),
                        'caption': post.get('caption', ''),
                        'downloaded_at': datetime.now().isoformat()
                    }
                    with open(filename.with_suffix('.json'), 'w', encoding='utf-8') as f:
                        json.dump(metadata, f, indent=2, ensure_ascii=False)
                    
                    scraped_urls.add(url)
                    downloaded += 1
                    pbar.update(1)
                    
                    time.sleep(random.uniform(0.5, 1.5))
                    
            except Exception as e:
                logging.debug(f"Download error: {e}")
                continue
    
    save_scraped_urls(scraped_urls)
    return downloaded


def scrape_instagram(username, max_posts=500):
    """Main scraping function - tries multiple methods"""
    logging.info(f"Starting scrape of @{username} - Target: {max_posts} posts")
    
    session = create_session()
    posts = []
    
    # Try methods in order of speed/reliability
    methods = [
        ("GraphQL API", lambda: method_1_graphql_api(session, username, max_posts)),
        ("HTML Scrape", lambda: method_2_html_scrape(session, username, max_posts)),
        ("Selenium Chrome", lambda: method_3_selenium_chrome(username, min(max_posts, 100))),
    ]
    
    for name, method in methods:
        if len(posts) >= max_posts:
            break
            
        try:
            result = method()
            if result:
                # Add new posts
                existing_urls = {p['url'] for p in posts}
                new_posts = [p for p in result if p['url'] not in existing_urls]
                posts.extend(new_posts)
                logging.info(f"Total posts collected: {len(posts)}")
                
                if len(posts) >= max_posts:
                    break
        except Exception as e:
            logging.warning(f"{name} failed: {e}")
            continue
    
    if not posts:
        logging.error("All methods failed! No posts found.")
        return 0
    
    # Download images
    posts = posts[:max_posts]
    downloaded = download_images(posts, session)
    
    save_session(session)
    logging.info(f"Successfully downloaded {downloaded} posts from @{username}")
    
    return downloaded


if __name__ == '__main__':
    print("=" * 60)
    print("StructCrew Instagram Scraper V2")
    print("=" * 60)
    print(f"Targets: {', '.join('@'+u for u in USERNAMES)}")
    print(f"Max Posts: {MAX_POSTS}")
    print(f"Output: {OUTPUT_DIR}")
    print("Methods: GraphQL API -> HTML Scrape -> Selenium")
    print("=" * 60)
    print()
    
    total = 0
    for username in USERNAMES:
        result = scrape_instagram(username, MAX_POSTS)
        total += result
        if len(USERNAMES) > 1:
            time.sleep(random.uniform(5, 10))
    
    print()
    print("=" * 60)
    print(f"Scraping complete! Downloaded {total} posts")
    print("=" * 60)
