"""
Instagram Scraper Scheduler - Runs Multiple Times Daily to Achieve 500+ Posts
Bypasses rate limits by spreading requests throughout the day
Author: StructCrew Lead Generation System
Updated: Dec 2025

STRATEGY:
- Instagram allows ~12 posts per API call without login
- Run every 30-60 minutes to collect posts gradually  
- With 20 runs/day * ~25 posts each = 500 posts/day
- Uses Windows Task Scheduler or runs as background daemon
"""

import os
import sys
import json
import time
import random
import hashlib
import requests
import subprocess
from pathlib import Path
from datetime import datetime, timedelta
from dotenv import load_dotenv
import logging
import threading
import signal

# Setup
load_dotenv()
if Path('.env.production').exists():
    load_dotenv('.env.production')

Path('logs').mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/scheduler.log'),
        logging.StreamHandler()
    ]
)

# Configuration
TARGET_USERNAME = os.getenv('INSTAGRAM_USERNAME', 'archijobs')
USERNAMES = [u.strip() for u in os.getenv('INSTAGRAM_USERNAMES', TARGET_USERNAME).split(',') if u.strip()]
DAILY_TARGET = int(os.getenv('DAILY_TARGET', 500))
OUTPUT_DIR = Path(os.getenv('RAW_IMAGES_DIR', 'data/raw_images'))
INTERVAL_MINUTES = int(os.getenv('SCRAPE_INTERVAL_MINUTES', 45))  # Run every 45 mins
MAX_PER_RUN = int(os.getenv('MAX_PER_RUN', 30))  # Posts per run

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# State files
STATE_FILE = Path('data/scheduler_state.json')
SCRAPED_URLS_FILE = Path('data/scraped_urls.json')

# Global flag for graceful shutdown
running = True


def load_state():
    """Load scheduler state"""
    if STATE_FILE.exists():
        try:
            with open(STATE_FILE, 'r') as f:
                return json.load(f)
        except:
            pass
    return {
        'total_today': 0,
        'last_run': None,
        'runs_today': 0,
        'date': datetime.now().strftime('%Y-%m-%d')
    }


def save_state(state):
    """Save scheduler state"""
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(STATE_FILE, 'w') as f:
        json.dump(state, f, indent=2)


def load_scraped_urls():
    """Load previously scraped URLs"""
    if SCRAPED_URLS_FILE.exists():
        try:
            with open(SCRAPED_URLS_FILE, 'r') as f:
                return set(json.load(f))
        except:
            pass
    return set()


def save_scraped_urls(urls):
    """Save scraped URLs"""
    SCRAPED_URLS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(SCRAPED_URLS_FILE, 'w') as f:
        json.dump(list(urls), f)


def create_session():
    """Create HTTP session with Instagram headers"""
    session = requests.Session()
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': '*/*',
        'Accept-Language': 'en-US,en;q=0.9',
        'X-IG-App-ID': '936619743392459',
        'X-Requested-With': 'XMLHttpRequest',
        'Referer': 'https://www.instagram.com/',
    })
    return session


def scrape_batch(username, max_posts=30):
    """Scrape a batch of posts from Instagram"""
    logging.info(f"Scraping batch from @{username} (max {max_posts})...")
    
    session = create_session()
    scraped_urls = load_scraped_urls()
    posts = []
    
    try:
        # Get profile data via API
        url = f"https://www.instagram.com/api/v1/users/web_profile_info/?username={username}"
        response = session.get(url, timeout=15)
        
        if response.status_code == 429:
            logging.warning("Rate limited! Will try again next run.")
            return 0
        
        if response.status_code != 200:
            logging.warning(f"API returned {response.status_code}")
            return 0
        
        data = response.json()
        user = data.get('data', {}).get('user', {})
        
        if not user:
            logging.warning("No user data in response")
            return 0
        
        # Extract posts
        media = user.get('edge_owner_to_timeline_media', {})
        edges = media.get('edges', [])
        
        for edge in edges:
            node = edge.get('node', {})
            img_url = node.get('display_url')
            
            if img_url and img_url not in scraped_urls:
                posts.append({
                    'url': img_url,
                    'shortcode': node.get('shortcode', ''),
                    'caption': '',
                })
        
        # Try to get more via pagination if we need more posts
        page_info = media.get('page_info', {})
        end_cursor = page_info.get('end_cursor')
        has_next = page_info.get('has_next_page', False)
        user_id = user.get('id')
        
        while has_next and len(posts) < max_posts and end_cursor:
            time.sleep(random.uniform(3, 6))  # Respectful delay
            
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
                
                if resp.status_code == 429:
                    logging.warning("Rate limited during pagination")
                    break
                    
                if resp.ok:
                    page_data = resp.json()
                    media = page_data.get('data', {}).get('user', {}).get('edge_owner_to_timeline_media', {})
                    
                    for edge in media.get('edges', []):
                        node = edge.get('node', {})
                        img_url = node.get('display_url')
                        
                        if img_url and img_url not in scraped_urls:
                            posts.append({
                                'url': img_url,
                                'shortcode': node.get('shortcode', ''),
                                'caption': '',
                            })
                    
                    page_info = media.get('page_info', {})
                    end_cursor = page_info.get('end_cursor')
                    has_next = page_info.get('has_next_page', False)
                else:
                    break
            except Exception as e:
                logging.warning(f"Pagination error: {e}")
                break
        
        # Download new posts
        downloaded = 0
        posts = posts[:max_posts]
        
        for post in posts:
            try:
                img_url = post['url']
                resp = session.get(img_url, timeout=20)
                
                if resp.ok:
                    url_hash = hashlib.sha1(img_url.encode()).hexdigest()[:12]
                    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                    filename = OUTPUT_DIR / f'post_{timestamp}_{url_hash}.jpg'
                    
                    with open(filename, 'wb') as f:
                        f.write(resp.content)
                    
                    # Save metadata
                    metadata = {
                        'filename': filename.name,
                        'url': img_url,
                        'shortcode': post.get('shortcode', ''),
                        'downloaded_at': datetime.now().isoformat()
                    }
                    with open(filename.with_suffix('.json'), 'w') as f:
                        json.dump(metadata, f, indent=2)
                    
                    scraped_urls.add(img_url)
                    downloaded += 1
                    
                    time.sleep(random.uniform(0.5, 1.5))
                    
            except Exception as e:
                logging.debug(f"Download error: {e}")
                continue
        
        save_scraped_urls(scraped_urls)
        logging.info(f"Downloaded {downloaded} new posts")
        return downloaded
        
    except Exception as e:
        logging.error(f"Scrape error: {e}")
        return 0


def run_scheduled_scrape():
    """Run a scheduled scrape session"""
    state = load_state()
    
    # Reset daily counters if new day
    today = datetime.now().strftime('%Y-%m-%d')
    if state.get('date') != today:
        state = {
            'total_today': 0,
            'last_run': None,
            'runs_today': 0,
            'date': today
        }
    
    # Check if we've reached daily target
    if state['total_today'] >= DAILY_TARGET:
        logging.info(f"Daily target of {DAILY_TARGET} already reached! ({state['total_today']} posts)")
        return state
    
    # Check minimum time between runs
    if state['last_run']:
        last_run = datetime.fromisoformat(state['last_run'])
        min_wait = timedelta(minutes=max(15, INTERVAL_MINUTES - 10))
        if datetime.now() - last_run < min_wait:
            wait_secs = (min_wait - (datetime.now() - last_run)).total_seconds()
            logging.info(f"Waiting {wait_secs:.0f}s before next run...")
            return state
    
    logging.info("=" * 50)
    logging.info(f"Starting scheduled scrape run #{state['runs_today'] + 1}")
    logging.info(f"Progress: {state['total_today']}/{DAILY_TARGET} posts today")
    logging.info("=" * 50)
    
    total_downloaded = 0
    
    for username in USERNAMES:
        posts_needed = min(MAX_PER_RUN, DAILY_TARGET - state['total_today'])
        if posts_needed <= 0:
            break
            
        downloaded = scrape_batch(username, posts_needed)
        total_downloaded += downloaded
        state['total_today'] += downloaded
        
        if len(USERNAMES) > 1:
            time.sleep(random.uniform(5, 15))
    
    state['last_run'] = datetime.now().isoformat()
    state['runs_today'] += 1
    save_state(state)
    
    logging.info(f"Run complete: +{total_downloaded} posts | Total today: {state['total_today']}/{DAILY_TARGET}")
    
    return state


def daemon_loop():
    """Main daemon loop - runs continuously"""
    global running
    
    logging.info("=" * 60)
    logging.info("Instagram Scheduler Daemon Started")
    logging.info(f"Target: {DAILY_TARGET} posts/day")
    logging.info(f"Profiles: {', '.join('@'+u for u in USERNAMES)}")
    logging.info(f"Interval: Every {INTERVAL_MINUTES} minutes")
    logging.info("=" * 60)
    
    while running:
        try:
            state = run_scheduled_scrape()
            
            # Calculate next run time
            if state['total_today'] >= DAILY_TARGET:
                # Wait until next day
                tomorrow = datetime.now().replace(hour=6, minute=0, second=0) + timedelta(days=1)
                wait_seconds = (tomorrow - datetime.now()).total_seconds()
                logging.info(f"Daily target reached! Sleeping until tomorrow ({wait_seconds/3600:.1f} hours)")
            else:
                # Add some randomness to interval
                wait_seconds = INTERVAL_MINUTES * 60 + random.randint(-300, 300)
                next_run = datetime.now() + timedelta(seconds=wait_seconds)
                logging.info(f"Next run at: {next_run.strftime('%H:%M:%S')}")
            
            # Sleep in small chunks so we can respond to shutdown
            sleep_until = datetime.now() + timedelta(seconds=wait_seconds)
            while running and datetime.now() < sleep_until:
                time.sleep(10)
                
        except KeyboardInterrupt:
            logging.info("Received interrupt, shutting down...")
            running = False
            break
        except Exception as e:
            logging.error(f"Error in daemon loop: {e}")
            time.sleep(60)  # Wait a minute before retrying
    
    logging.info("Scheduler daemon stopped")


def signal_handler(signum, frame):
    """Handle shutdown signals"""
    global running
    logging.info("Shutdown signal received...")
    running = False


def create_windows_task():
    """Create Windows Task Scheduler task to run every hour"""
    script_path = Path(__file__).resolve()
    python_path = sys.executable
    
    task_xml = f'''<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <Triggers>
    <CalendarTrigger>
      <Repetition>
        <Interval>PT{INTERVAL_MINUTES}M</Interval>
        <StopAtDurationEnd>false</StopAtDurationEnd>
      </Repetition>
      <StartBoundary>2024-01-01T06:00:00</StartBoundary>
      <Enabled>true</Enabled>
      <ScheduleByDay>
        <DaysInterval>1</DaysInterval>
      </ScheduleByDay>
    </CalendarTrigger>
  </Triggers>
  <Actions Context="Author">
    <Exec>
      <Command>"{python_path}"</Command>
      <Arguments>"{script_path}" --run-once</Arguments>
      <WorkingDirectory>{script_path.parent}</WorkingDirectory>
    </Exec>
  </Actions>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <AllowHardTerminate>true</AllowHardTerminate>
    <StartWhenAvailable>true</StartWhenAvailable>
    <RunOnlyIfNetworkAvailable>true</RunOnlyIfNetworkAvailable>
    <AllowStartOnDemand>true</AllowStartOnDemand>
    <Enabled>true</Enabled>
    <Hidden>false</Hidden>
    <RunOnlyIfIdle>false</RunOnlyIfIdle>
    <WakeToRun>false</WakeToRun>
    <ExecutionTimeLimit>PT1H</ExecutionTimeLimit>
  </Settings>
</Task>'''
    
    task_file = Path('data/instagram_scraper_task.xml')
    task_file.parent.mkdir(parents=True, exist_ok=True)
    with open(task_file, 'w', encoding='utf-16') as f:
        f.write(task_xml)
    
    print(f"\nWindows Task Scheduler XML created: {task_file}")
    print("\nTo install the scheduled task, run this command as Administrator:")
    print(f'  schtasks /create /tn "InstagramScraper" /xml "{task_file.resolve()}"')
    print("\nOr import manually via Task Scheduler GUI.")
    print(f"\nThe scraper will run every {INTERVAL_MINUTES} minutes starting at 6 AM.")


def show_status():
    """Show current scraper status"""
    state = load_state()
    scraped_urls = load_scraped_urls()
    
    print("\n" + "=" * 50)
    print("Instagram Scraper Status")
    print("=" * 50)
    print(f"Date: {state.get('date', 'N/A')}")
    print(f"Posts today: {state.get('total_today', 0)}/{DAILY_TARGET}")
    print(f"Runs today: {state.get('runs_today', 0)}")
    print(f"Last run: {state.get('last_run', 'Never')}")
    print(f"Total URLs scraped (all time): {len(scraped_urls)}")
    print(f"Images in output folder: {len(list(OUTPUT_DIR.glob('*.jpg')))}")
    print("=" * 50)


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Instagram Scraper Scheduler')
    parser.add_argument('--run-once', action='store_true', help='Run once and exit (for Task Scheduler)')
    parser.add_argument('--daemon', action='store_true', help='Run as background daemon')
    parser.add_argument('--create-task', action='store_true', help='Create Windows Task Scheduler task')
    parser.add_argument('--status', action='store_true', help='Show current status')
    
    args = parser.parse_args()
    
    if args.status:
        show_status()
    elif args.create_task:
        create_windows_task()
    elif args.run_once:
        run_scheduled_scrape()
    elif args.daemon:
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        daemon_loop()
    else:
        # Default: run daemon mode
        print("\n" + "=" * 60)
        print("Instagram Scraper Scheduler")
        print("=" * 60)
        print(f"Target: {DAILY_TARGET} posts/day")
        print(f"Profiles: {', '.join('@'+u for u in USERNAMES)}")
        print(f"Interval: {INTERVAL_MINUTES} minutes")
        print()
        print("Options:")
        print("  --daemon      Run continuously in background")
        print("  --run-once    Run single batch and exit")
        print("  --create-task Create Windows scheduled task")
        print("  --status      Show current progress")
        print()
        print("Starting daemon mode... (Press Ctrl+C to stop)")
        print("=" * 60)
        
        signal.signal(signal.SIGINT, signal_handler)
        daemon_loop()
