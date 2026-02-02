#!/usr/bin/env python3
"""
Run OCR on downloaded Instagram images using Groq API (Llama Vision)
"""

import os
import base64
import json
import re
from pathlib import Path
from dotenv import load_dotenv
import logging
import time
from groq import Groq

load_dotenv('.env.production')

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/ocr_groq.log'),
        logging.StreamHandler()
    ]
)

INPUT_DIR = Path('data/raw_images')
OUTPUT_DIR = Path('data/extracted_text')
GROQ_API_KEY = os.getenv('GROQ_API_KEY')

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

def encode_image(image_path):
    """Encode image to base64"""
    with open(image_path, 'rb') as img_file:
        return base64.b64encode(img_file.read()).decode('utf-8')

def extract_text_groq(image_path):
    """Extract text using Groq API with Llama Vision"""
    try:
        client = Groq(api_key=GROQ_API_KEY)
        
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

        completion = client.chat.completions.create(
            model="meta-llama/llama-4-scout-17b-16e-instruct",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": prompt
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{image_data}"
                            }
                        }
                    ]
                }
            ],
            temperature=0.3,
            max_tokens=1024
        )
        
        return completion.choices[0].message.content
            
    except Exception as e:
        logging.error(f"Error processing {image_path}: {e}")
        return None

def extract_emails_from_text(text):
    """Extract email addresses from text"""
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    return re.findall(email_pattern, text)

def main():
    print("="*60)
    print("OCR ANALYSIS - Groq API (Llama Vision)")
    print("="*60)
    
    # Get all jpg images
    images = list(INPUT_DIR.glob('*.jpg'))
    print(f"Found {len(images)} images to process")
    
    if not images:
        print("No images found in data/raw_images")
        return
    
    if not GROQ_API_KEY:
        print("ERROR: GROQ_API_KEY not found in environment")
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
        
        text = extract_text_groq(img_path)
        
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
        
        # Rate limiting - Groq has generous limits but let's be nice
        time.sleep(1)
        print()
    
    # Print summary
    print("="*60)
    print("OCR ANALYSIS RESULTS")
    print("="*60)
    print(f"Total images: {results['total_images']}")
    print(f"Processed: {len(test_images)}")
    print(f"Successfully analyzed: {results['successful']} ({results['successful']/len(test_images)*100:.1f}%)")
    print(f"Failed: {results['failed']} ({results['failed']/len(test_images)*100:.1f}%)")
    print(f"Images with emails: {results['with_emails']}")
    print(f"Total emails extracted: {results['total_emails']}")
    if results['successful'] > 0:
        print(f"Email success rate: {results['with_emails']/results['successful']*100:.1f}% of successful OCRs")
    print("-"*60)
    
    if results['emails']:
        print("\nExtracted Emails:")
        for email in set(results['emails']):
            print(f"  - {email}")
    
    print("="*60)
    
    # Save results
    results_file = OUTPUT_DIR / 'ocr_groq_results.json'
    with open(results_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2)
    print(f"\nResults saved to: {results_file}")

if __name__ == "__main__":
    main()
