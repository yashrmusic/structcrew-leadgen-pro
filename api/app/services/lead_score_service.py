"""
Lead Score Service - Calculate and manage lead scores
"""
import logging
from datetime import datetime
from typing import Dict, List, Optional
from app import db
from app.models import LeadScore, LeadScoreHistory, Email, Campaign

logger = logging.getLogger(__name__)


class LeadScoreService:
    """Service for calculating and managing lead scores"""
    
    def __init__(self):
        pass
    
    def calculate_campaign_scores(self, campaign_id: int) -> Dict:
        """Calculate scores for all emails in a campaign"""
        try:
            # Get all emails for this campaign
            emails = Email.query.filter_by(campaign_id=campaign_id).all()
            
            calculated_count = 0
            for email in emails:
                self.calculate_email_score(email.id, campaign_id)
                calculated_count += 1
            
            db.session.commit()
            
            logger.info(f"Calculated scores for {calculated_count} leads in campaign {campaign_id}")
            
            return {
                'success': True,
                'message': f'Scores calculated for {calculated_count} leads',
                'calculated_count': calculated_count
            }
            
        except Exception as e:
            logger.error(f"Error calculating campaign scores: {e}")
            return {'success': False, 'error': str(e)}
    
    def calculate_email_score(self, email_id: int, campaign_id: int) -> Optional[LeadScore]:
        """Calculate score for a single email"""
        email = Email.query.get(email_id)
        if not email:
            return None
        
        # Get or create lead score
        lead_score = LeadScore.query.filter_by(email_id=email_id).first()
        if not lead_score:
            lead_score = LeadScore(
                email_id=email_id,
                campaign_id=campaign_id
            )
            db.session.add(lead_score)
        
        # Calculate data quality score (0-100)
        data_quality_score = self._calculate_data_quality_score(email)
        lead_score.data_quality_score = data_quality_score
        
        # Calculate engagement score (0-100)
        engagement_score = self._calculate_engagement_score(email)
        lead_score.engagement_score = engagement_score
        
        # Calculate reply score (0-100)
        reply_score = 100 if email.replied else 0
        lead_score.reply_score = reply_score
        
        # Calculate total and update rating
        lead_score.calculate_total()
        lead_score.updated_at = datetime.utcnow()
        
        # Add history entries for significant changes
        self._add_score_history(lead_score)
        
        return lead_score
    
    def _calculate_data_quality_score(self, email: Email) -> int:
        """Calculate data quality score based on available information"""
        score = 0
        
        # Email exists (base score)
        if email.email:
            score += 40
        
        # Has company name
        if email.company_name:
            score += 30
        
        # Has job title
        if email.job_title:
            score += 20
        
        # Email appears valid (basic check)
        if '@' in email.email and '.' in email.email.split('@')[1]:
            score += 10
        
        return min(score, 100)
    
    def _calculate_engagement_score(self, email: Email) -> int:
        """Calculate engagement score based on interactions"""
        score = 0
        
        # Email was sent
        if email.status in ['sent', 'opened', 'clicked']:
            score += 20
        
        # Email was opened
        if email.opened:
            score += 40
        
        # Email was clicked
        if email.clicked:
            score += 40
            # Bonus for multiple clicks
            if email.click_count > 1:
                score += min(email.click_count * 5, 20)
        
        return min(score, 100)
    
    def _add_score_history(self, lead_score: LeadScore):
        """Add history entries for significant score components"""
        # Check for history entries and add if missing
        existing_types = [h.score_type for h in LeadScoreHistory.query.filter_by(lead_score_id=lead_score.id).all()]
        
        if 'data_quality' not in existing_types:
            history = LeadScoreHistory(
                lead_score_id=lead_score.id,
                score_type='data_quality',
                points=lead_score.data_quality_score,
                reason='Initial data quality assessment'
            )
            db.session.add(history)
        
        if 'engagement' not in existing_types:
            history = LeadScoreHistory(
                lead_score_id=lead_score.id,
                score_type='engagement',
                points=lead_score.engagement_score,
                reason='Initial engagement assessment'
            )
            db.session.add(history)
    
    def update_engagement_score(self, email_id: int) -> Optional[LeadScore]:
        """Update engagement score when new interaction occurs"""
        lead_score = LeadScore.query.filter_by(email_id=email_id).first()
        if not lead_score:
            return None
        
        email = Email.query.get(email_id)
        if not email:
            return None
        
        old_score = lead_score.engagement_score
        new_score = self._calculate_engagement_score(email)
        
        if new_score != old_score:
            lead_score.engagement_score = new_score
            lead_score.calculate_total()
            
            # Add history entry
            history = LeadScoreHistory(
                lead_score_id=lead_score.id,
                score_type='engagement',
                points=new_score - old_score,
                reason=f'Engagement updated: opened={email.opened}, clicked={email.clicked}'
            )
            db.session.add(history)
            
            db.session.commit()
            logger.info(f"Updated engagement score for email {email_id}: {old_score} -> {new_score}")
        
        return lead_score
    
    def get_leads_by_rating(self, campaign_id: int, rating: str) -> List[LeadScore]:
        """Get all leads with a specific rating for a campaign"""
        return LeadScore.query.filter_by(
            campaign_id=campaign_id,
            rating=rating
        ).order_by(LeadScore.total_score.desc()).all()
    
    def get_top_leads(self, campaign_id: int, limit: int = 10) -> List[LeadScore]:
        """Get top scoring leads for a campaign"""
        return LeadScore.query.filter_by(campaign_id=campaign_id)\
            .order_by(LeadScore.total_score.desc())\
            .limit(limit).all()
    
    def recalculate_all_scores(self) -> Dict:
        """Recalculate scores for all leads"""
        try:
            lead_scores = LeadScore.query.all()
            
            for lead_score in lead_scores:
                email = Email.query.get(lead_score.email_id)
                if email:
                    self.calculate_email_score(email.id, lead_score.campaign_id)
            
            db.session.commit()
            
            return {
                'success': True,
                'message': f'Recalculated scores for {len(lead_scores)} leads'
            }
            
        except Exception as e:
            logger.error(f"Error recalculating scores: {e}")
            return {'success': False, 'error': str(e)}
