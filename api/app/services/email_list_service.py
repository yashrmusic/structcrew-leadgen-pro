"""
Email List Service - Manage blacklist, whitelist, and other email lists
"""
import logging
from typing import Dict, List, Optional
from app import db
from app.models import EmailList, DomainList, Email

logger = logging.getLogger(__name__)


class EmailListService:
    """Service for managing email lists (blacklist, whitelist, etc.)"""
    
    def __init__(self):
        pass
    
    def check_email(self, email: str) -> Dict:
        """Check if an email is on any list"""
        if not email:
            return {'is_listed': False, 'lists': []}
        
        # Normalize email
        email = email.strip().lower()
        
        # Check email lists
        entries = EmailList.query.filter_by(email=email, is_active=True).all()
        
        # Check domain lists
        domain = email.split('@')[1] if '@' in email else None
        domain_entries = []
        if domain:
            domain_entries = DomainList.query.filter_by(domain=domain, is_active=True).all()
        
        is_listed = len(entries) > 0 or len(domain_entries) > 0
        
        lists = []
        for entry in entries:
            lists.append({
                'type': entry.list_type,
                'reason': entry.reason,
                'source': entry.source
            })
        
        for entry in domain_entries:
            lists.append({
                'type': f"domain_{entry.list_type}",
                'reason': entry.reason,
                'domain': entry.domain
            })
        
        # Check if blacklisted
        is_blacklisted = any(e.list_type == 'blacklist' for e in entries)
        is_blacklisted = is_blacklisted or any(e.list_type == 'blacklist' for e in domain_entries)
        
        # Check if unsubscribed
        is_unsubscribed = any(e.list_type == 'unsubscribe' for e in entries)
        
        return {
            'is_listed': is_listed,
            'is_blacklisted': is_blacklisted,
            'is_unsubscribed': is_unsubscribed,
            'lists': lists,
            'can_send': not is_blacklisted and not is_unsubscribed
        }
    
    def add_to_blacklist(self, email: str, reason: str = None, campaign_id: int = None) -> Optional[EmailList]:
        """Add an email to the blacklist"""
        return self._add_to_list(email, 'blacklist', reason, campaign_id)
    
    def add_to_whitelist(self, email: str, reason: str = None) -> Optional[EmailList]:
        """Add an email to the whitelist"""
        return self._add_to_list(email, 'whitelist', reason)
    
    def add_unsubscribe(self, email: str, reason: str = None) -> Optional[EmailList]:
        """Add an email as unsubscribed"""
        return self._add_to_list(email, 'unsubscribe', reason)
    
    def add_bounce(self, email: str, reason: str = None) -> Optional[EmailList]:
        """Add an email as bounced"""
        return self._add_to_list(email, 'bounce', reason)
    
    def _add_to_list(self, email: str, list_type: str, reason: str = None, campaign_id: int = None) -> Optional[EmailList]:
        """Internal method to add email to a list"""
        if not email:
            return None
        
        email = email.strip().lower()
        
        # Check if already exists
        existing = EmailList.query.filter_by(email=email, list_type=list_type).first()
        if existing:
            logger.info(f"Email {email} already in {list_type}")
            return existing
        
        entry = EmailList(
            email=email,
            list_type=list_type,
            source='api',
            campaign_id=campaign_id,
            reason=reason,
            is_active=True
        )
        
        db.session.add(entry)
        db.session.commit()
        
        logger.info(f"Added {email} to {list_type}")
        return entry
    
    def remove_from_list(self, email: str, list_type: str = None) -> bool:
        """Remove an email from list(s)"""
        if not email:
            return False
        
        email = email.strip().lower()
        
        query = EmailList.query.filter_by(email=email)
        if list_type:
            query = query.filter_by(list_type=list_type)
        
        entries = query.all()
        for entry in entries:
            db.session.delete(entry)
        
        db.session.commit()
        
        logger.info(f"Removed {email} from {len(entries)} lists")
        return len(entries) > 0
    
    def add_domain_to_blacklist(self, domain: str, reason: str = None) -> Optional[DomainList]:
        """Add a domain to the blacklist"""
        return self._add_domain_to_list(domain, 'blacklist', reason)
    
    def add_domain_to_whitelist(self, domain: str, reason: str = None) -> Optional[DomainList]:
        """Add a domain to the whitelist"""
        return self._add_domain_to_list(domain, 'whitelist', reason)
    
    def _add_domain_to_list(self, domain: str, list_type: str, reason: str = None) -> Optional[DomainList]:
        """Internal method to add domain to a list"""
        if not domain:
            return None
        
        domain = domain.strip().lower()
        
        # Remove www. prefix if present
        if domain.startswith('www.'):
            domain = domain[4:]
        
        # Check if already exists
        existing = DomainList.query.filter_by(domain=domain, list_type=list_type).first()
        if existing:
            return existing
        
        entry = DomainList(
            domain=domain,
            list_type=list_type,
            source='api',
            reason=reason,
            is_active=True
        )
        
        db.session.add(entry)
        db.session.commit()
        
        logger.info(f"Added domain {domain} to {list_type}")
        return entry
    
    def get_blacklist(self, limit: int = 100) -> List[EmailList]:
        """Get blacklisted emails"""
        return EmailList.query.filter_by(list_type='blacklist', is_active=True)\
            .order_by(EmailList.created_at.desc())\
            .limit(limit).all()
    
    def get_whitelist(self, limit: int = 100) -> List[EmailList]:
        """Get whitelisted emails"""
        return EmailList.query.filter_by(list_type='whitelist', is_active=True)\
            .order_by(EmailList.created_at.desc())\
            .limit(limit).all()
    
    def get_unsubscribes(self, limit: int = 100) -> List[EmailList]:
        """Get unsubscribed emails"""
        return EmailList.query.filter_by(list_type='unsubscribe', is_active=True)\
            .order_by(EmailList.created_at.desc())\
            .limit(limit).all()
    
    def process_unsubscribe_request(self, email: str, source: str = 'manual') -> Dict:
        """Process an unsubscribe request"""
        result = self.check_email(email)
        
        if result['is_unsubscribed']:
            return {
                'success': True,
                'message': 'Email is already unsubscribed',
                'was_already_unsubscribed': True
            }
        
        entry = self.add_unsubscribe(email, f'Unsubscribe request from {source}')
        
        if entry:
            return {
                'success': True,
                'message': 'Email successfully unsubscribed',
                'was_already_unsubscribed': False
            }
        else:
            return {
                'success': False,
                'error': 'Failed to process unsubscribe request'
            }
    
    def filter_sendable_emails(self, emails: List[str]) -> Dict:
        """Filter a list of emails to only those that can be sent"""
        sendable = []
        blocked = []
        
        for email in emails:
            check = self.check_email(email)
            if check['can_send']:
                sendable.append(email)
            else:
                blocked.append({
                    'email': email,
                    'reason': check['lists']
                })
        
        return {
            'sendable': sendable,
            'blocked': blocked,
            'sendable_count': len(sendable),
            'blocked_count': len(blocked)
        }
    
    def bulk_add_to_blacklist(self, emails: List[str], reason: str = None) -> Dict:
        """Bulk add emails to blacklist"""
        added = 0
        skipped = 0
        
        for email in emails:
            existing = EmailList.query.filter_by(email=email.strip().lower(), list_type='blacklist').first()
            if existing:
                skipped += 1
                continue
            
            entry = EmailList(
                email=email.strip().lower(),
                list_type='blacklist',
                source='bulk_import',
                reason=reason,
                is_active=True
            )
            db.session.add(entry)
            added += 1
        
        db.session.commit()
        
        return {
            'success': True,
            'added': added,
            'skipped': skipped
        }
