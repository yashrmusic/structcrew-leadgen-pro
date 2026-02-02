# Services package
from app.services.scraper_service import ScraperService
from app.services.ocr_service import OCRService
from app.services.email_service import EmailService
from app.services.automation_service import AutomationService, start_automation_scheduler, stop_automation_scheduler, get_scheduler_status
from app.services.tracking_service import generate_tracking_id, add_tracking_to_email, track_email_open, track_email_click, get_tracking_stats
from app.services.followup_service import FollowUpService, process_due_followups
from app.services.lead_score_service import LeadScoreService
from app.services.email_list_service import EmailListService

__all__ = ['ScraperService', 'OCRService', 'EmailService', 'AutomationService',
           'start_automation_scheduler', 'stop_automation_scheduler', 'get_scheduler_status',
           'generate_tracking_id', 'add_tracking_to_email', 'track_email_open', 'track_email_click', 'get_tracking_stats',
           'FollowUpService', 'process_due_followups', 'LeadScoreService', 'EmailListService']
