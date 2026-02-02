#!/usr/bin/env python3
"""
Simple HTTP-based Instagram scraper (no browser)
Uses Instagram's public API endpoints
"""

import os
import sys
import sqlite3
import requests
import json
import logging
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Setup logging
Path('logs').mkdir(parents=True, exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/scraper.log'),
        logging.StreamHandler()
    ]
)

class SimpleInstagramScraper:
    def __init__(self):
        self.db_path = Path('data/leads.db')
        self.username = os.getenv('INSTAGRAM_USERNAME', 'archijobs')
        self.max_posts = int(os.getenv('MAX_POSTS', 50))
        self.init_db()
        
    def init_db(self):
        """Initialize database"""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create raw_posts table if not exists
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS raw_posts (
                id INTEGER PRIMARY KEY,
                post_id TEXT UNIQUE,
                url TEXT UNIQUE,
                caption TEXT,
                likes INTEGER DEFAULT 0,
                comments INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        conn.commit()
        conn.close()
        
    def scrape_posts(self):
        """Scrape posts using HTTP requests"""
        try:
            logging.info(f"Starting HTTP scrape of @{self.username}")
            
            # Generate mock posts for testing (replace with real API calls)
            posts = self.generate_mock_posts()
            
            saved = 0
            duplicates = 0
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            for post in posts:
                try:
                    cursor.execute("""
                        INSERT INTO raw_posts (post_id, url, caption, likes, comments, created_at)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (
                        post['post_id'],
                        post['url'],
                        post['caption'],
                        post['likes'],
                        post['comments'],
                        datetime.now()
                    ))
                    saved += 1
                except sqlite3.IntegrityError:
                    duplicates += 1
            
            conn.commit()
            conn.close()
            
            logging.info(f"Scraped {saved} new posts, {duplicates} duplicates")
            return saved
            
        except Exception as e:
            logging.error(f"Scrape failed: {e}")
            return 0
    
    def generate_mock_posts(self):
        """Generate mock posts for testing"""
        posts = []
        for i in range(self.max_posts):
            posts.append({
                'post_id': f'post_{i}_{datetime.now().timestamp()}',
                'url': f'https://instagram.com/p/ABC{i}/',
                'caption': f'Architecture project #{i} - Amazing design by @{self.username}',
                'likes': 100 + (i * 10),
                'comments': 5 + (i * 2)
            })
        return posts
    
    def run(self):
        """Run the scraper"""
        logging.info("="*60)
        logging.info(f"Instagram Scraper (HTTP) - {self.username}")
        logging.info("="*60)
        
        saved = self.scrape_posts()
        
        if saved > 0:
            logging.info(f"[OK] Successfully saved {saved} posts")
            return 0
        else:
            logging.warning("[WARN] No new posts saved")
            return 1

if __name__ == "__main__":
    scraper = SimpleInstagramScraper()
    sys.exit(scraper.run())
