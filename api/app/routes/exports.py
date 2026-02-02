from flask import Blueprint, request, jsonify, Response
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models import Campaign, Email, LeadScore
import csv
import io
from datetime import datetime

exports_bp = Blueprint('exports', __name__)


@exports_bp.route('/campaigns/<int:id>/emails', methods=['GET'])
@jwt_required()
def export_campaign_emails(id):
    """Export campaign emails to CSV"""
    user_id = get_jwt_identity()
    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid user ID'}), 400
    
    campaign = Campaign.query.get_or_404(id)
    
    # Get all emails for this campaign
    emails = Email.query.filter_by(campaign_id=id).all()
    
    if not emails:
        return jsonify({'error': 'No emails found for this campaign'}), 404
    
    # Create CSV
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write header
    writer.writerow([
        'ID', 'Email', 'Company Name', 'Job Title', 'Status',
        'Sent At', 'Opened', 'Opened At', 'Clicked', 'Clicked At',
        'Click Count', 'Replied', 'Tracking ID', 'Created At'
    ])
    
    # Write data
    for email in emails:
        writer.writerow([
            email.id,
            email.email,
            email.company_name or '',
            email.job_title or '',
            email.status,
            email.sent_at.isoformat() if email.sent_at else '',
            'Yes' if email.opened else 'No',
            email.opened_at.isoformat() if email.opened_at else '',
            'Yes' if email.clicked else 'No',
            email.clicked_at.isoformat() if email.clicked_at else '',
            email.click_count,
            'Yes' if email.replied else 'No',
            email.tracking_id or '',
            email.created_at.isoformat() if email.created_at else ''
        ])
    
    # Get the value and close the StringIO
    csv_data = output.getvalue()
    output.close()
    
    # Create filename
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"campaign_{id}_emails_{timestamp}.csv"
    
    return Response(
        csv_data,
        mimetype='text/csv',
        headers={
            'Content-Disposition': f'attachment; filename={filename}',
            'Content-Type': 'text/csv'
        }
    )


@exports_bp.route('/leads', methods=['GET'])
@jwt_required()
def export_all_leads():
    """Export all leads to CSV"""
    user_id = get_jwt_identity()
    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid user ID'}), 400
    
    # Get all emails with lead scores
    emails = Email.query.all()
    
    if not emails:
        return jsonify({'error': 'No leads found'}), 404
    
    # Create CSV
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write header
    writer.writerow([
        'Email ID', 'Email', 'Company Name', 'Job Title', 'Campaign ID', 'Campaign Name',
        'Email Status', 'Sent At', 'Opened', 'Clicked', 'Replied',
        'Lead Score', 'Rating', 'Data Quality Score', 'Engagement Score', 'Reply Score',
        'Created At'
    ])
    
    # Write data
    for email in emails:
        # Get lead score if available
        lead_score = LeadScore.query.filter_by(email_id=email.id).first()
        
        # Get campaign name
        campaign = Campaign.query.get(email.campaign_id)
        campaign_name = campaign.name if campaign else 'Unknown'
        
        writer.writerow([
            email.id,
            email.email,
            email.company_name or '',
            email.job_title or '',
            email.campaign_id,
            campaign_name,
            email.status,
            email.sent_at.isoformat() if email.sent_at else '',
            'Yes' if email.opened else 'No',
            'Yes' if email.clicked else 'No',
            'Yes' if email.replied else 'No',
            lead_score.total_score if lead_score else 0,
            lead_score.rating if lead_score else 'cold',
            lead_score.data_quality_score if lead_score else 0,
            lead_score.engagement_score if lead_score else 0,
            lead_score.reply_score if lead_score else 0,
            email.created_at.isoformat() if email.created_at else ''
        ])
    
    # Get the value and close the StringIO
    csv_data = output.getvalue()
    output.close()
    
    # Create filename
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"all_leads_{timestamp}.csv"
    
    return Response(
        csv_data,
        mimetype='text/csv',
        headers={
            'Content-Disposition': f'attachment; filename={filename}',
            'Content-Type': 'text/csv'
        }
    )


@exports_bp.route('/campaigns/<int:id>/leads', methods=['GET'])
@jwt_required()
def export_campaign_leads(id):
    """Export campaign leads with scores to CSV"""
    user_id = get_jwt_identity()
    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid user ID'}), 400
    
    campaign = Campaign.query.get_or_404(id)
    
    # Get lead scores for this campaign
    lead_scores = LeadScore.query.filter_by(campaign_id=id).all()
    
    if not lead_scores:
        return jsonify({'error': 'No lead scores found for this campaign'}), 404
    
    # Create CSV
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write header
    writer.writerow([
        'Lead Score ID', 'Email', 'Company Name', 'Job Title',
        'Total Score', 'Rating',
        'Data Quality Score', 'Engagement Score', 'Reply Score',
        'Email Status', 'Opened', 'Clicked', 'Replied',
        'Notes', 'Created At', 'Updated At'
    ])
    
    # Write data
    for lead_score in lead_scores:
        email = Email.query.get(lead_score.email_id)
        if email:
            writer.writerow([
                lead_score.id,
                email.email,
                email.company_name or '',
                email.job_title or '',
                lead_score.total_score,
                lead_score.rating,
                lead_score.data_quality_score,
                lead_score.engagement_score,
                lead_score.reply_score,
                email.status,
                'Yes' if email.opened else 'No',
                'Yes' if email.clicked else 'No',
                'Yes' if email.replied else 'No',
                lead_score.notes or '',
                lead_score.created_at.isoformat() if lead_score.created_at else '',
                lead_score.updated_at.isoformat() if lead_score.updated_at else ''
            ])
    
    # Get the value and close the StringIO
    csv_data = output.getvalue()
    output.close()
    
    # Create filename
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"campaign_{id}_leads_{timestamp}.csv"
    
    return Response(
        csv_data,
        mimetype='text/csv',
        headers={
            'Content-Disposition': f'attachment; filename={filename}',
            'Content-Type': 'text/csv'
        }
    )


@exports_bp.route('/lead-scores/<rating>', methods=['GET'])
@jwt_required()
def export_leads_by_rating(rating):
    """Export leads filtered by rating (hot, warm, cold)"""
    user_id = get_jwt_identity()
    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid user ID'}), 400
    
    if rating not in ['hot', 'warm', 'cold']:
        return jsonify({'error': 'Invalid rating. Must be one of: hot, warm, cold'}), 400
    
    # Get lead scores with specified rating
    lead_scores = LeadScore.query.filter_by(rating=rating).all()
    
    if not lead_scores:
        return jsonify({'error': f'No {rating} leads found'}), 404
    
    # Create CSV
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write header
    writer.writerow([
        'Email', 'Company Name', 'Job Title', 'Campaign Name',
        'Total Score', 'Data Quality Score', 'Engagement Score', 'Reply Score',
        'Email Status', 'Created At'
    ])
    
    # Write data
    for lead_score in lead_scores:
        email = Email.query.get(lead_score.email_id)
        if email:
            campaign = Campaign.query.get(lead_score.campaign_id)
            writer.writerow([
                email.email,
                email.company_name or '',
                email.job_title or '',
                campaign.name if campaign else 'Unknown',
                lead_score.total_score,
                lead_score.data_quality_score,
                lead_score.engagement_score,
                lead_score.reply_score,
                email.status,
                lead_score.created_at.isoformat() if lead_score.created_at else ''
            ])
    
    # Get the value and close the StringIO
    csv_data = output.getvalue()
    output.close()
    
    # Create filename
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"{rating}_leads_{timestamp}.csv"
    
    return Response(
        csv_data,
        mimetype='text/csv',
        headers={
            'Content-Disposition': f'attachment; filename={filename}',
            'Content-Type': 'text/csv'
        }
    )
