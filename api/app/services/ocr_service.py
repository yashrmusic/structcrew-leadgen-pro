"""
OCR Service - Extract text and emails from images using Groq API
"""
import os
import re
import base64
import logging
from pathlib import Path
from typing import Optional, Callable, Dict, List
from datetime import datetime
from groq import Groq

from app import db
from app.models import Campaign, Post, Email

logger = logging.getLogger(__name__)


class OCRService:
    """Service for OCR processing of Instagram images"""
    
    def __init__(self, campaign_id: int, progress_callback: Optional[Callable] = None):
        self.campaign_id = campaign_id
        self.campaign = Campaign.query.get(campaign_id)
        self.progress_callback = progress_callback
        self.groq_api_key = os.getenv('GROQ_API_KEY')
        self.client = None
        
        if self.groq_api_key:
            self.client = Groq(api_key=self.groq_api_key)
    
    def update_progress(self, message: str, progress: int):
        """Update campaign progress"""
        if self.campaign:
            self.campaign.status_message = message
            db.session.commit()
        
        if self.progress_callback:
            self.progress_callback({'message': message, 'progress': progress})
        
        logger.info(f"[{self.campaign_id}] {message} ({progress}%)")
    
    def process_campaign(self) -> Dict:
        """
        Process all images in a campaign for OCR
        
        Returns:
            Dict with OCR results
        """
        if not self.campaign:
            return {'success': False, 'error': 'Campaign not found'}
        
        if not self.groq_api_key:
            return {'success': False, 'error': 'GROQ_API_KEY not configured'}
        
        # Update campaign status
        self.campaign.status = 'ocr'
        db.session.commit()
        
        self.update_progress("Starting OCR processing...", 0)
        
        try:
            # Get all posts without OCR text
            posts = Post.query.filter_by(
                campaign_id=self.campaign_id,
                ocr_text=None
            ).all()
            
            if not posts:
                self.update_progress("No posts to process", 100)
                self.campaign.status = 'pending_sending'
                db.session.commit()
                return {'success': True, 'processed': 0, 'emails_found': 0}
            
            total = len(posts)
            processed = 0
            emails_found = 0
            
            for i, post in enumerate(posts):
                if post.image_path and Path(post.image_path).exists():
                    result = self._process_image(post)
                    
                    if result['success']:
                        processed += 1
                        emails_found += result.get('emails_count', 0)
                
                # Update progress
                progress = int(((i + 1) / total) * 100)
                self.update_progress(f"Processed {i + 1}/{total} images", progress)
            
            # Update campaign
            self.campaign.status = 'pending_sending'
            self.campaign.emails_found = emails_found
            db.session.commit()
            
            self.update_progress(f"OCR complete: {emails_found} emails found", 100)
            
            return {
                'success': True,
                'processed': processed,
                'emails_found': emails_found
            }
            
        except Exception as e:
            logger.error(f"OCR error: {e}")
            self.campaign.status = 'failed'
            self.campaign.error_message = str(e)
            db.session.commit()
            return {'success': False, 'error': str(e)}
    
    def _process_image(self, post: Post) -> Dict:
        """Process a single image"""
        try:
            image_path = Path(post.image_path)
            
            # Read and encode image
            with open(image_path, "rb") as image_file:
                image_data = base64.b64encode(image_file.read()).decode('utf-8')
            
            prompt = """Extract ALL text from this job posting image. Focus on:
1. Company/Studio name
2. Email addresses
3. Contact information (phone, website)
4. Job title and description
5. Any other visible text

Output in this structured format:
---
Company: [company name if found, else "Unknown"]
Email: [email addresses, comma-separated if multiple]
Phone: [phone numbers if found]
Website: [website if found]
Job Title: [job title if found]
Description: [brief job description or other relevant text]
---

If any field is not found, write "Not found". Be thorough and extract ALL visible text."""

            completion = self.client.chat.completions.create(
                model="meta-llama/llama-4-scout-17b-16e-instruct",
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {
                                "type": "image_url",
                                "image_url": {"url": f"data:image/jpeg;base64,{image_data}"}
                            }
                        ]
                    }
                ],
                temperature=0.3,
                max_tokens=1024
            )
            
            extracted_text = completion.choices[0].message.content
            
            # Update post with OCR text
            post.ocr_text = extracted_text
            db.session.commit()
            
            # Extract emails
            emails = self._extract_emails(extracted_text)
            
            # Extract company name
            company_name = self._extract_company_name(extracted_text)
            
            # Extract job title
            job_title = self._extract_job_title(extracted_text)
            
            # Save emails to database
            for email in emails:
                email_record = Email(
                    email=email,
                    post_id=post.id,
                    campaign_id=self.campaign_id,
                    company_name=company_name,
                    job_title=job_title,
                    status='pending'
                )
                db.session.add(email_record)
            
            db.session.commit()
            
            return {
                'success': True,
                'emails_count': len(emails),
                'company_name': company_name,
                'job_title': job_title
            }
            
        except Exception as e:
            logger.error(f"Error processing image {post.image_path}: {e}")
            return {'success': False, 'error': str(e)}
    
    def _extract_emails(self, text: str) -> List[str]:
        """Extract email addresses from text"""
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        return list(set(re.findall(email_pattern, text)))
    
    def _extract_company_name(self, text: str) -> Optional[str]:
        """Extract company name from OCR text"""
        # Look for Company: pattern
        match = re.search(r'Company:\s*([^\n]+)', text)
        if match:
            company = match.group(1).strip()
            if company and company.lower() != 'not found':
                return company
        return None
    
    def _extract_job_title(self, text: str) -> Optional[str]:
        """Extract job title from OCR text"""
        # Look for Job Title: pattern
        match = re.search(r'Job Title:\s*([^\n]+)', text)
        if match:
            title = match.group(1).strip()
            if title and title.lower() != 'not found':
                return title
        return None
