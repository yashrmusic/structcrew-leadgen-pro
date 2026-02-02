#!/usr/bin/env python3
"""
Scrape Instagram WITHOUT login - for public profiles only
Slower but avoids account bans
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
Path('data/raw_images').mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/scraper_no_login.log'),
        logging.StreamHandler()
    ]
)

# Configuration
TARGET_USERNAME = os.getenv('INSTAGRAM_USERNAME', 'archijobs')
MAX_POSTS = 50  # Start small without login
OUTPUT_DIR = Path('data/raw_images')

def scrape_without_login(username, max_posts=50):
    """Scrape Instagram profile WITHOUT login"""
    import instaloader
    
    logging.info(f"Starting NO-LOGIN scrape of @{username}")
    logging.info(f"Target: {max_posts} posts")
    
    # Create Instaloader instance WITHOUT login
    L = instaloader.Instaloader(
        download_pictures=True,
        download_videos=False,
        download_video_thumbnails=False,
        download_geotags=False,
        download_comments=False,
        save_metadata=True,
        compress_json=False,
        post_metadata_txt_pattern='',
        max_connection_attempts=3,
        request_timeout=30,
        quiet=False,
        dirname_pattern=str(OUTPUT_DIR / '{profile}'),
        filename_pattern='{shortcode}'
    )
    
    # NO LOGIN - anonymous scraping
    logging.info("Scraping anonymously (no login)")
    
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
                    
                    # LONGER delay without login (5-10 seconds)
                    time.sleep(random.uniform(5, 10))
                    
                except instaloader.exceptions.ConnectionException as e:
                    err_str = str(e).lower()
                    if '429' in str(e) or 'rate' in err_str:
                        wait_time = 300  # Wait 5 minutes
                        logging.warning(f"Rate limited! Waiting {wait_time} seconds...")
                        time.sleep(wait_time)
                    else:
                        logging.warning(f"Connection error: {e}")
                        time.sleep(60)
                        
                except Exception as e:
                    logging.error(f"Error downloading post: {e}")
                    continue
        
        # Organize files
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
        
    except instaloader.exceptions.LoginRequiredException:
        logging.error("Login required to access this content!")
        logging.info("This profile may require login to view")
        return 0
        
    except Exception as e:
        logging.error(f"Error scraping profile: {e}")
        return 0

if __name__ == "__main__":
    print("="*60)
    print("Instagram Scraper (NO LOGIN)")
    print("="*60)
    print(f"Target: @{TARGET_USERNAME}")
    print(f"Max Posts: {MAX_POSTS}")
    print(f"Output: {OUTPUT_DIR}")
    print("Method: Anonymous (slower, no login needed)")
    print("="*60)
    print()
    
    result = scrape_without_login(TARGET_USERNAME, MAX_POSTS)
    
    print()
    print("="*60)
    print(f"Scraping complete! Downloaded {result} posts")
    print("="*60)
