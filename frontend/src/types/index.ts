export interface Campaign {
  id: number;
  name: string;
  status: 'pending' | 'scraping' | 'scraped' | 'ocr' | 'ocr_complete' | 'sending' | 'completed' | 'failed';
  target_username: string;
  max_posts: number;
  posts_scraped: number;
  emails_found: number;
  emails_sent: number;
  created_at: string;
  updated_at: string;
  completed_at?: string;
  error_message?: string;
  progress: number;
}

export interface Post {
  id: number;
  campaign_id: number;
  post_id: string;
  shortcode?: string;
  caption?: string;
  image_url?: string;
  image_path?: string;
  ocr_text?: string;
  created_at: string;
  emails: Email[];
}

export interface Email {
  id: number;
  email: string;
  post_id?: number;
  campaign_id: number;
  company_name?: string;
  job_title?: string;
  status: 'pending' | 'sent' | 'failed' | 'bounced';
  sent_at?: string;
  opened: boolean;
  replied: boolean;
  error_message?: string;
  created_at: string;
}

export interface DashboardStats {
  overview: {
    total_campaigns: number;
    active_campaigns: number;
    completed_campaigns: number;
    total_posts: number;
    posts_with_ocr: number;
    total_emails: number;
    sent_emails: number;
    pending_emails: number;
    failed_emails: number;
    send_rate: number;
  };
  recent_campaigns: Campaign[];
  charts: {
    emails_by_status: {
      sent: number;
      pending: number;
      failed: number;
    };
  };
}

export interface ApiResponse<T> {
  data?: T;
  error?: string;
  message?: string;
}
