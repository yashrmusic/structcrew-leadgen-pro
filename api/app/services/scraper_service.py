"""
Instagram Scraper Service - Integrates with Flask API
"""
import os
import json
import time
import random
import shutil
import logging
from pathlib import Path
from datetime import datetime
from typing import Optional, Callable, Dict, List
import instaloader

from app import db
from app.models import Campaign, Post

logger = logging.getLogger(__name__)


class ScraperService:
    """Service for scraping Instagram posts"""
    
    def __init__(self, campaign_id: int, progress_callback: Optional[Callable] = None):
        self.campaign_id = campaign_id
        self.campaign = Campaign.query.get(campaign_id)
        self.progress_callback = progress_callback
        self.output_dir = Path('data') / f'campaign_{campaign_id}' / 'raw_images'
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
    def update_progress(self, message: str, progress: int):
        """Update campaign progress"""
        if self.campaign:
            self.campaign.status_message = message
            db.session.commit()
        
        if self.progress_callback:
            self.progress_callback({'message': message, 'progress': progress})
        
        logger.info(f"[{self.campaign_id}] {message} ({progress}%)")
    
    def scrape(self, username: str, max_posts: int = 50) -> Dict:
        """
        Scrape Instagram posts without login
        
        Args:
            username: Instagram username to scrape
            max_posts: Maximum number of posts to download
            
        Returns:
            Dict with scraping results
        """
        if not self.campaign:
            return {'success': False, 'error': 'Campaign not found'}
        
        # Update campaign status
        self.campaign.status = 'scraping'
        db.session.commit()
        
        self.update_progress(f"Starting scrape of @{username}", 0)
        
        try:
            result = self._scrape_without_login(username, max_posts)
            
            if result['success']:
                self.campaign.status = 'pending_ocr'
                self.campaign.posts_scraped = result['posts_downloaded']
                db.session.commit()
                self.update_progress(f"Scraping complete: {result['posts_downloaded']} posts", 100)
            else:
                self.campaign.status = 'failed'
                self.campaign.error_message = result.get('error', 'Unknown error')
                db.session.commit()
            
            return result
            
        except Exception as e:
            logger.error(f"Scraping error: {e}")
            self.campaign.status = 'failed'
            self.campaign.error_message = str(e)
            db.session.commit()
            return {'success': False, 'error': str(e)}
    
    def _scrape_without_login(self, username: str, max_posts: int) -> Dict:
        """Internal scraping logic"""
        
        logger.info(f"Starting NO-LOGIN scrape of @{username}")
        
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
            quiet=True,
            dirname_pattern=str(self.output_dir / '{profile}'),
            filename_pattern='{shortcode}'
        )
        
        try:
            # Get profile
            self.update_progress(f"Fetching profile @{username}...", 5)
            profile = instaloader.Profile.from_username(L.context, username)
            
            logger.info(f"Profile: {profile.full_name}, Posts: {profile.mediacount}")
            
            # Download posts
            posts = profile.get_posts()
            downloaded = 0
            posts_data = []
            
            for post in posts:
                if downloaded >= max_posts:
                    break
                
                try:
                    # Download the post
                    L.download_post(post, target=username)
                    downloaded += 1
                    
                    # Store post data
                    post_data = {
                        'post_id': str(post.mediaid),
                        'shortcode': post.shortcode,
                        'caption': post.caption if post.caption else '',
                        'image_url': post.url,
                        'campaign_id': self.campaign_id
                    }
                    posts_data.append(post_data)
                    
                    # Update progress
                    progress = min(90, int((downloaded / max_posts) * 90))
                    self.update_progress(f"Downloaded {downloaded}/{max_posts} posts", progress)
                    
                    # Delay between requests
                    time.sleep(random.uniform(5, 10))
                    
                except instaloader.exceptions.ConnectionException as e:
                    err_str = str(e).lower()
                    if '429' in str(e) or 'rate' in err_str:
                        wait_time = 300
                        logger.warning(f"Rate limited! Waiting {wait_time} seconds...")
                        time.sleep(wait_time)
                    else:
                        logger.warning(f"Connection error: {e}")
                        time.sleep(60)
                        
                except Exception as e:
                    logger.error(f"Error downloading post: {e}")
                    continue
            
            # Organize files and save to database
            self._organize_files(username, posts_data)
            
            return {
                'success': True,
                'posts_downloaded': downloaded,
                'profile_name': profile.full_name,
                'total_posts': profile.mediacount
            }
            
        except instaloader.exceptions.ProfileNotExistsException:
            return {'success': False, 'error': f'Profile @{username} does not exist'}
            
        except instaloader.exceptions.LoginRequiredException:
            return {'success': False, 'error': 'Login required to access this profile'}
            
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def _organize_files(self, username: str, posts_data: List[Dict]):
        """Organize downloaded files and save posts to database"""
        
        self.update_progress("Organizing files...", 95)
        
        profile_dir = self.output_dir / username
        if profile_dir.exists():
            count = 0
            for i, img_file in enumerate(sorted(profile_dir.glob('*.jpg'))):
                new_name = self.output_dir / f'post_{count:05d}_{img_file.stem}.jpg'
                shutil.move(str(img_file), str(new_name))
                
                # Update post with image path
                if count < len(posts_data):
                    posts_data[count]['image_path'] = str(new_name)
                
                # Move JSON metadata if exists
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
        
        # Save posts to database
        for post_data in posts_data:
            post = Post(**post_data)
            db.session.add(post)
        
        db.session.commit()
        logger.info(f"Saved {len(posts_data)} posts to database")
