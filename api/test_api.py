"""
Test script for API endpoints
"""
import requests
import json
import time

BASE_URL = "http://localhost:5000/api"

class APITester:
    def __init__(self):
        self.token = None
        self.campaign_id = None
        
    def test_health(self):
        """Test health endpoint"""
        print("\n=== Testing Health Endpoint ===")
        resp = requests.get(f"{BASE_URL}/health")
        print(f"Status: {resp.status_code}")
        print(f"Response: {resp.json()}")
        return resp.status_code == 200
    
    def test_register(self):
        """Test user registration"""
        print("\n=== Testing User Registration ===")
        data = {
            "email": "test@example.com",
            "password": "testpassword123",
            "name": "Test User"
        }
        resp = requests.post(f"{BASE_URL}/auth/register", json=data)
        print(f"Status: {resp.status_code}")
        if resp.status_code == 201:
            result = resp.json()
            self.token = result.get("token")
            print(f"Token received: {self.token[:20]}..." if self.token else "No token")
            return True
        elif resp.status_code == 409:
            print("User already exists, will try login")
            return self.test_login()
        else:
            print(f"Response: {resp.text}")
            return False
    
    def test_login(self):
        """Test user login"""
        print("\n=== Testing User Login ===")
        data = {
            "email": "test@example.com",
            "password": "testpassword123"
        }
        resp = requests.post(f"{BASE_URL}/auth/login", json=data)
        print(f"Status: {resp.status_code}")
        if resp.status_code == 200:
            result = resp.json()
            self.token = result.get("token")
            print(f"Token received: {self.token[:20]}..." if self.token else "No token")
            return True
        else:
            print(f"Response: {resp.text}")
            return False
    
    def test_get_user(self):
        """Test get current user"""
        print("\n=== Testing Get Current User ===")
        headers = {"Authorization": f"Bearer {self.token}"}
        resp = requests.get(f"{BASE_URL}/auth/me", headers=headers)
        print(f"Status: {resp.status_code}")
        print(f"Response: {resp.json()}")
        return resp.status_code == 200
    
    def test_create_campaign(self):
        """Test create campaign"""
        print("\n=== Testing Create Campaign ===")
        headers = {"Authorization": f"Bearer {self.token}"}
        data = {
            "name": "Test Campaign",
            "target_username": "archijobs",
            "max_posts": 10
        }
        resp = requests.post(f"{BASE_URL}/campaigns", json=data, headers=headers)
        print(f"Status: {resp.status_code}")
        if resp.status_code == 201:
            result = resp.json()
            self.campaign_id = result.get("id")
            print(f"Campaign created with ID: {self.campaign_id}")
            return True
        else:
            print(f"Response: {resp.text}")
            return False
    
    def test_get_campaigns(self):
        """Test get campaigns list"""
        print("\n=== Testing Get Campaigns ===")
        headers = {"Authorization": f"Bearer {self.token}"}
        resp = requests.get(f"{BASE_URL}/campaigns", headers=headers)
        print(f"Status: {resp.status_code}")
        print(f"Response: {json.dumps(resp.json(), indent=2)[:500]}...")
        return resp.status_code == 200
    
    def test_get_campaign(self):
        """Test get single campaign"""
        print("\n=== Testing Get Single Campaign ===")
        headers = {"Authorization": f"Bearer {self.token}"}
        resp = requests.get(f"{BASE_URL}/campaigns/{self.campaign_id}", headers=headers)
        print(f"Status: {resp.status_code}")
        print(f"Response: {json.dumps(resp.json(), indent=2)}")
        return resp.status_code == 200
    
    def test_start_scrape(self):
        """Test start scraping"""
        print("\n=== Testing Start Scraping ===")
        headers = {"Authorization": f"Bearer {self.token}"}
        data = {
            "username": "archijobs",
            "max_posts": 5
        }
        resp = requests.post(
            f"{BASE_URL}/scraper/start/{self.campaign_id}",
            json=data,
            headers=headers
        )
        print(f"Status: {resp.status_code}")
        print(f"Response: {resp.json()}")
        return resp.status_code == 200
    
    def test_get_scrape_status(self):
        """Test get scrape status"""
        print("\n=== Testing Get Scrape Status ===")
        headers = {"Authorization": f"Bearer {self.token}"}
        resp = requests.get(
            f"{BASE_URL}/scraper/status/{self.campaign_id}",
            headers=headers
        )
        print(f"Status: {resp.status_code}")
        print(f"Response: {resp.json()}")
        return resp.status_code == 200
    
    def test_start_ocr(self):
        """Test start OCR"""
        print("\n=== Testing Start OCR ===")
        headers = {"Authorization": f"Bearer {self.token}"}
        resp = requests.post(
            f"{BASE_URL}/ocr/start/{self.campaign_id}",
            headers=headers
        )
        print(f"Status: {resp.status_code}")
        print(f"Response: {resp.json()}")
        return resp.status_code == 200
    
    def test_get_ocr_status(self):
        """Test get OCR status"""
        print("\n=== Testing Get OCR Status ===")
        headers = {"Authorization": f"Bearer {self.token}"}
        resp = requests.get(
            f"{BASE_URL}/ocr/status/{self.campaign_id}",
            headers=headers
        )
        print(f"Status: {resp.status_code}")
        print(f"Response: {resp.json()}")
        return resp.status_code == 200
    
    def test_start_email(self):
        """Test start email sending"""
        print("\n=== Testing Start Email Sending ===")
        headers = {"Authorization": f"Bearer {self.token}"}
        resp = requests.post(
            f"{BASE_URL}/emails/send/{self.campaign_id}",
            headers=headers
        )
        print(f"Status: {resp.status_code}")
        print(f"Response: {resp.json()}")
        return resp.status_code == 200
    
    def test_get_email_status(self):
        """Test get email status"""
        print("\n=== Testing Get Email Status ===")
        headers = {"Authorization": f"Bearer {self.token}"}
        resp = requests.get(
            f"{BASE_URL}/emails/status/{self.campaign_id}",
            headers=headers
        )
        print(f"Status: {resp.status_code}")
        print(f"Response: {resp.json()}")
        return resp.status_code == 200
    
    def test_dashboard_stats(self):
        """Test dashboard stats"""
        print("\n=== Testing Dashboard Stats ===")
        headers = {"Authorization": f"Bearer {self.token}"}
        resp = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
        print(f"Status: {resp.status_code}")
        print(f"Response: {json.dumps(resp.json(), indent=2)[:500]}...")
        return resp.status_code == 200
    
    def test_system_status(self):
        """Test system status"""
        print("\n=== Testing System Status ===")
        headers = {"Authorization": f"Bearer {self.token}"}
        resp = requests.get(f"{BASE_URL}/settings/system-status", headers=headers)
        print(f"Status: {resp.status_code}")
        print(f"Response: {resp.json()}")
        return resp.status_code == 200
    
    def run_all_tests(self):
        """Run all API tests"""
        print("=" * 60)
        print("API TESTING SUITE")
        print("=" * 60)
        
        results = []
        
        # Health check (no auth required)
        results.append(("Health Check", self.test_health()))
        
        # Auth tests
        results.append(("Register/Login", self.test_register()))
        if self.token:
            results.append(("Get User", self.test_get_user()))
            
            # Campaign tests
            results.append(("Create Campaign", self.test_create_campaign()))
            if self.campaign_id:
                results.append(("Get Campaigns", self.test_get_campaigns()))
                results.append(("Get Campaign", self.test_get_campaign()))
                
                # Scraper tests (commented out for safety - actually runs scraping)
                # results.append(("Start Scrape", self.test_start_scrape()))
                # time.sleep(2)
                # results.append(("Get Scrape Status", self.test_get_scrape_status()))
                
                # OCR tests (commented out for safety - actually runs OCR)
                # results.append(("Start OCR", self.test_start_ocr()))
                # time.sleep(2)
                # results.append(("Get OCR Status", self.test_get_ocr_status()))
                
                # Email tests (commented out for safety - actually sends emails)
                # results.append(("Start Email", self.test_start_email()))
                # time.sleep(2)
                # results.append(("Get Email Status", self.test_get_email_status()))
            
            # Dashboard and settings
            results.append(("Dashboard Stats", self.test_dashboard_stats()))
            results.append(("System Status", self.test_system_status()))
        
        # Print summary
        print("\n" + "=" * 60)
        print("TEST SUMMARY")
        print("=" * 60)
        for name, passed in results:
            status = "PASS" if passed else "FAIL"
            print(f"{name}: {status}")
        
        passed = sum(1 for _, p in results if p)
        total = len(results)
        print(f"\nTotal: {passed}/{total} passed")
        
        return passed == total


if __name__ == "__main__":
    tester = APITester()
    success = tester.run_all_tests()
    exit(0 if success else 1)
