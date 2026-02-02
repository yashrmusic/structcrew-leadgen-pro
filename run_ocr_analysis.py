#!/usr/bin/env python3
"""
Run OCR on downloaded Instagram images and analyze success rate
"""

import os
import base64
import json
import re
from pathlib import Path
from dotenv import load_dotenv
import logging
import time
import requests

load_dotenv('.env.production')

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/ocr_analysis.log'),
        logging.StreamHandler()
    ]
)

INPUT_DIR = Path('data/raw_images')
OUTPUT_DIR = Path('data/extracted_text')
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

def encode_image(image_path):
    """Encode image to base64"""
    with open(image_path, 'rb') as img_file:
        return base64.b64encode(img_file.read()).decode('utf-8')

def extract_text_gemini(image_path):
    """Extract text using Google Gemini Vision API"""
    try:
        img_data = encode_image(image_path)
        
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={GEMINI_API_KEY}"
        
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
        
        payload = {
            "contents": [{
                "parts": [
                    {"text": prompt},
                    {
                        "inline_data": {
                            "mime_type": "image/jpeg",
                            "data": img_data
                        }
                    }
                ]
            }]
        }
        
        response = requests.post(url, json=payload, timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            text = result.get('candidates', [{}])[0].get('content', {}).get('parts', [{}])[0].get('text', '')
            return text
        else:
            logging.error(f"API error: {response.status_code} - {response.text}")
            return None
            
    except Exception as e:
        logging.error(f"Error processing {image_path}: {e}")
        return None

def extract_emails_from_text(text):
    """Extract email addresses from text"""
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    return re.findall(email_pattern, text)

def main():
    print("="*60)
    print("OCR ANALYSIS - Extracting text from Instagram images")
    print("="*60)
    
    # Get all jpg images
    images = list(INPUT_DIR.glob('*.jpg'))
    print(f"Found {len(images)} images to process")
    
    if not images:
        print("No images found in data/raw_images")
        return
    
    if not GEMINI_API_KEY:
        print("ERROR: GEMINI_API_KEY not found in environment")
        return
    
    results = {
        'total_images': len(images),
        'successful': 0,
        'failed': 0,
        'with_emails': 0,
        'total_emails': 0,
        'emails': []
    }
    
    # Process first 20 images for analysis
    test_images = images[:20]
    print(f"\nProcessing {len(test_images)} images for analysis...")
    print("-"*60)
    
    for i, img_path in enumerate(test_images, 1):
        print(f"[{i}/{len(test_images)}] Processing {img_path.name}...")
        
        text = extract_text_gemini(img_path)
        
        if text:
            results['successful'] += 1
            
            # Save extracted text
            output_file = OUTPUT_DIR / f"{img_path.stem}.txt"
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(text)
            
            # Extract emails
            emails = extract_emails_from_text(text)
            if emails:
                results['with_emails'] += 1
                results['total_emails'] += len(emails)
                results['emails'].extend(emails)
                print(f"  Found {len(emails)} email(s): {', '.join(emails)}")
            else:
                print(f"  No emails found")
            
            # Show preview
            preview = text[:200].replace('\n', ' ')
            print(f"  Preview: {preview}...")
        else:
            results['failed'] += 1
            print(f"  FAILED to extract text")
        
        # Rate limiting
        time.sleep(2)
        print()
    
    # Print summary
    print("="*60)
    print("OCR ANALYSIS RESULTS")
    print("="*60)
    print(f"Total images processed: {results['total_images']}")
    print(f"Successfully analyzed: {results['successful']} ({results['successful']/len(test_images)*100:.1f}%)")
    print(f"Failed: {results['failed']} ({results['failed']/len(test_images)*100:.1f}%)")
    print(f"Images with emails: {results['with_emails']}")
    print(f"Total emails extracted: {results['total_emails']}")
    print(f"Success rate for emails: {results['with_emails']/results['successful']*100:.1f}% of successful OCRs")
    print("-"*60)
    
    if results['emails']:
        print("\nExtracted Emails:")
        for email in set(results['emails']):
            print(f"  - {email}")
    
    print("="*60)
    
    # Save results
    results_file = OUTPUT_DIR / 'ocr_analysis_results.json'
    with open(results_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2)
    print(f"\nResults saved to: {results_file}")

if __name__ == "__main__":
    main()
