#!/usr/bin/env python3
"""
Test Resend API with verified domain
"""

import os
import requests
from dotenv import load_dotenv

load_dotenv('.env.production')

def test_resend():
    api_key = os.getenv('RESEND_API_KEY')
    from_email = os.getenv('FROM_EMAIL', 'structcrew@gmail.com')
    
    if not api_key:
        print("ERROR: RESEND_API_KEY not found")
        return False
    
    print(f"Testing Resend with API key: {api_key[:15]}...")
    
    url = "https://api.resend.com/emails"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    # Try sending with verified domain format
    # Domain: structcrew.online (verified on Hostinger)
    payload = {
        "from": f"StructCrew <team@structcrew.online>",
        "to": ["structcrew@gmail.com"],  # Test to your own email first
        "subject": "Test Email from Resend",
        "text": "This is a test email to verify Resend is working with structcrew.online domain."
    }
    
    try:
        response = requests.post(url, json=payload, headers=headers, timeout=30)
        
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
        
        if response.status_code in [200, 202]:
            print("SUCCESS! Resend is working.")
            return True
        else:
            print(f"FAILED: {response.status_code} - {response.text}")
            return False
            
    except Exception as e:
        print(f"ERROR: {e}")
        return False

if __name__ == "__main__":
    test_resend()
