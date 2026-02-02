"""
Instagram Scraper using Instaloader (Most Reliable Method)
Best for downloading 500+ posts/day with built-in rate limiting
Author: StructCrew Lead Generation System
Updated: Dec 2025

REQUIREMENTS:
    pip install instaloader

USAGE:
    1. First run to create session: instaloader --login YOUR_USERNAME
    2. Then run this script

This is the RECOMMENDED method for 500 posts/day as Instaloader:
- Has built-in rate limiting to avoid bans
- Handles Instagram's anti-bot measures
- Resumes interrupted downloads
- Saves metadata automatically
"""

import os
import json
import time
import random
import shutil
from pathlib import Path
from datetime import datetime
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
LOGIN_USER = os.getenv('INSTAGRAM_LOGIN_USER')
LOGIN_PASS = os.getenv('INSTAGRAM_LOGIN_PASS')

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def check_instaloader_installed():
    """Check if instaloader is installed"""
    try:
        import instaloader
        return True
    except ImportError:
        logging.error("Instaloader not installed!")
        logging.error("Run: pip install instaloader")
        return False


def scrape_with_instaloader(username, max_posts=500):
    """Scrape Instagram profile using Instaloader"""
    import instaloader
    
    logging.info(f"Starting Instaloader scrape of @{username}")
    logging.info(f"Target: {max_posts} posts")
    
    # Create Instaloader instance with custom settings
    L = instaloader.Instaloader(
        download_pictures=True,
        download_videos=False,  # Skip videos for faster download
        download_video_thumbnails=False,
        download_geotags=False,
        download_comments=False,
        save_metadata=True,
        compress_json=False,
        post_metadata_txt_pattern='',  # Don't create txt files
        max_connection_attempts=3,
        request_timeout=30,
        quiet=False,
        dirname_pattern=str(OUTPUT_DIR / '{profile}'),
        filename_pattern='{shortcode}'
    )
    
    # Try to load existing session
    session_loaded = False
    if LOGIN_USER:
        try:
            L.load_session_from_file(LOGIN_USER)
            logging.info(f"Loaded session for {LOGIN_USER}")
            session_loaded = True
        except FileNotFoundError:
            logging.info("No saved session found")
        except Exception as e:
            logging.warning(f"Could not load session: {e}")
    
    # Login if needed
    if not session_loaded and LOGIN_USER and LOGIN_PASS:
        try:
            logging.info(f"Logging in as {LOGIN_USER}...")
            L.login(LOGIN_USER, LOGIN_PASS)
            L.save_session_to_file()
            logging.info("Login successful, session saved")
        except Exception as e:
            logging.warning(f"Login failed: {e}")
            logging.info("Continuing without login (may have rate limits)")
    
    try:
        # Get profile
        logging.info(f"Fetching profile for @{username}...")
        profile = instaloader.Profile.from_username(L.context, username)
        
        logging.info(f"Profile: {profile.full_name}")
        logging.info(f"Posts: {profile.mediacount}")
        logging.info(f"Followers: {profile.followers}")
        
        # Download posts
        posts = profile.get_posts()
        downloaded = 0
        
        with tqdm(total=max_posts, desc=f"Downloading @{username}") as pbar:
            for post in posts:
                if downloaded >= max_posts:
                    break
                
                try:
                    # Download the post
                    L.download_post(post, target=username)
                    downloaded += 1
                    pbar.update(1)
                    
                    # Random delay between posts (Instaloader has built-in rate limiting too)
                    time.sleep(random.uniform(0.5, 2))
                    
                except instaloader.exceptions.ConnectionException as e:
                    err_str = str(e).lower()
                    if '429' in str(e) or 'rate' in err_str or '401' in str(e) or 'wait' in err_str:
                        wait_time = 120  # Wait 2 minutes
                        logging.warning(f"Rate limited! Waiting {wait_time} seconds...")
                        time.sleep(wait_time)
                    else:
                        logging.warning(f"Connection error: {e}")
                        time.sleep(30)
                        
                except Exception as e:
                    logging.error(f"Error downloading post: {e}")
                    continue
        
        # Move files to output directory with consistent naming
        logging.info("Organizing downloaded files...")
        profile_dir = OUTPUT_DIR / username
        if profile_dir.exists():
            count = 0
            for i, img_file in enumerate(sorted(profile_dir.glob('*.jpg'))):
                new_name = OUTPUT_DIR / f'post_{count:05d}_{img_file.stem}.jpg'
                shutil.move(str(img_file), str(new_name))
                
                # Also move the json metadata if exists
                json_file = img_file.with_suffix('.json')
                if json_file.exists():
                    new_json = new_name.with_suffix('.json')
                    shutil.move(str(json_file), str(new_json))
                
                count += 1
            
            # Clean up empty directory
            try:
                profile_dir.rmdir()
            except OSError:
                pass
        
        logging.info(f"Successfully downloaded {downloaded} posts from @{username}")
        return downloaded
        
    except instaloader.exceptions.ProfileNotExistsException:
        logging.error(f"Profile @{username} does not exist!")
        return 0
        
    except instaloader.exceptions.PrivateProfileNotFollowedException:
        logging.error(f"Profile @{username} is private and you don't follow them!")
        return 0
        
    except instaloader.exceptions.LoginRequiredException:
        logging.error("Login required to access this content!")
        logging.info("Run: instaloader --login YOUR_USERNAME")
        return 0
        
    except Exception as e:
        logging.error(f"Error scraping profile: {e}")
        return 0


def create_session_interactive():
    """Create Instaloader session interactively"""
    import instaloader
    
    if not LOGIN_USER:
        print("No INSTAGRAM_LOGIN_USER set in .env file")
        LOGIN_USER_INPUT = input("Enter Instagram username: ").strip()
    else:
        LOGIN_USER_INPUT = LOGIN_USER
    
    L = instaloader.Instaloader()
    
    try:
        L.interactive_login(LOGIN_USER_INPUT)
        L.save_session_to_file()
        print(f"Session saved! You can now run the scraper without entering password.")
        return True
    except Exception as e:
        print(f"Login failed: {e}")
        return False


if __name__ == '__main__':
    import sys
    
    if not check_instaloader_installed():
        print("\nInstall instaloader first:")
        print("  pip install instaloader")
        sys.exit(1)
    
    print("=" * 60)
    print("StructCrew Instagram Scraper (Instaloader)")
    print("=" * 60)
    print(f"Targets: {', '.join('@'+u for u in USERNAMES)}")
    print(f"Max Posts: {MAX_POSTS}")
    print(f"Output: {OUTPUT_DIR}")
    print("Method: Instaloader (Most Reliable)")
    print()
    print("NOTE: For best results, first create a session:")
    print("  instaloader --login YOUR_USERNAME")
    print("=" * 60)
    print()
    
    # Check for --create-session flag
    if len(sys.argv) > 1 and sys.argv[1] == '--create-session':
        create_session_interactive()
        sys.exit(0)
    
    total = 0
    for username in USERNAMES:
        result = scrape_with_instaloader(username, MAX_POSTS)
        total += result
        if len(USERNAMES) > 1:
            time.sleep(random.uniform(10, 30))  # Longer delay between profiles
    
    print()
    print("=" * 60)
    print(f"Scraping complete! Downloaded {total} posts")
    print("=" * 60)
