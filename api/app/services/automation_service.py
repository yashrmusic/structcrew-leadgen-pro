"""
Automation Service - Handles scheduled campaign execution
"""
import logging
from datetime import datetime
from threading import Thread, Event
from typing import Optional
from app import db
from app.models import Campaign
from app.services.scraper_service import ScraperService
from app.services.ocr_service import OCRService
from app.services.email_service import EmailService

logger = logging.getLogger(__name__)


class AutomationService:
    """Service for managing and executing scheduled campaigns"""
    
    _instance = None
    _stop_event = None
    _thread = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(AutomationService, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self, check_interval: int = 60):
        if self._initialized:
            return
        
        self.check_interval = check_interval  # seconds between checks
        self._initialized = True
        self._stop_event = Event()
        logger.info("AutomationService initialized")
    
    def start(self):
        """Start the automation scheduler in a background thread"""
        if self._thread and self._thread.is_alive():
            logger.warning("Automation scheduler already running")
            return
        
        self._stop_event.clear()
        self._thread = Thread(target=self._run_scheduler, daemon=True)
        self._thread.start()
        logger.info("Automation scheduler started")
    
    def stop(self):
        """Stop the automation scheduler"""
        if self._thread and self._thread.is_alive():
            self._stop_event.set()
            self._thread.join(timeout=5)
            logger.info("Automation scheduler stopped")
    
    def _run_scheduler(self):
        """Main scheduler loop"""
        while not self._stop_event.is_set():
            try:
                self._check_and_execute_scheduled()
            except Exception as e:
                logger.error(f"Error in scheduler loop: {e}")
            
            # Wait for the interval or until stopped
            self._stop_event.wait(self.check_interval)
    
    def _check_and_execute_scheduled(self):
        """Check for scheduled campaigns and execute them"""
        try:
            # Get campaigns that are scheduled and ready to run
            now = datetime.utcnow()
            scheduled_campaigns = Campaign.query.filter(
                Campaign.auto_run == True,
                Campaign.scheduled_at <= now,
                Campaign.status == 'scheduled'
            ).all()
            
            if scheduled_campaigns:
                logger.info(f"Found {len(scheduled_campaigns)} scheduled campaigns ready to run")
            
            for campaign in scheduled_campaigns:
                self._execute_campaign(campaign)
                
        except Exception as e:
            logger.error(f"Error checking scheduled campaigns: {e}")
    
    def _execute_campaign(self, campaign: Campaign):
        """Execute a scheduled campaign"""
        logger.info(f"Executing scheduled campaign {campaign.id}: {campaign.name}")
        
        try:
            # Mark campaign as running
            campaign.status = 'scraping'
            campaign.auto_run = False  # Clear auto_run flag
            campaign.status_message = 'Auto-run started'
            db.session.commit()
            
            # Start the scraping process
            scraper = ScraperService(campaign.id)
            result = scraper.scrape(campaign.target_username, campaign.max_posts)
            
            if result['success']:
                logger.info(f"Campaign {campaign.id} scraping completed successfully")
                # The OCR and email sending will be handled by the workflow
            else:
                logger.error(f"Campaign {campaign.id} scraping failed: {result.get('error')}")
                campaign.status = 'failed'
                campaign.error_message = result.get('error', 'Scraping failed')
                db.session.commit()
                
        except Exception as e:
            logger.error(f"Error executing campaign {campaign.id}: {e}")
            campaign.status = 'failed'
            campaign.error_message = str(e)
            db.session.commit()
    
    @classmethod
    def get_instance(cls):
        """Get the singleton instance"""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance


# Convenience functions for API usage
def start_automation_scheduler():
    """Start the automation scheduler"""
    service = AutomationService.get_instance()
    service.start()
    return service


def stop_automation_scheduler():
    """Stop the automation scheduler"""
    service = AutomationService.get_instance()
    service.stop()


def get_scheduler_status():
    """Get the status of the automation scheduler"""
    service = AutomationService.get_instance()
    return {
        'running': service._thread is not None and service._thread.is_alive(),
        'check_interval': service.check_interval
    }
