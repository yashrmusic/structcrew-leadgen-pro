# StructCrew LeadGen - Production Architecture Plan

## Current State Analysis

### Working Features:
1. **Instagram Scraping** - Instaloader-based, downloads real posts from @archijobs
2. **OCR Processing** - Groq API (Llama Vision) with 100% success rate
3. **Email Extraction** - 55% success rate from job posts
4. **Email Sending** - Multi-provider (Resend, Brevo, Gmail)
5. **Database** - SQLite with campaign tracking

### API Keys Configured:
- Groq API (OCR)
- Resend API (Email)
- Brevo SMTP (Email)
- Gmail SMTP (Email)

---

## Production Architecture

### Option 1: Flask + React (Recommended)
**Stack:**
- Backend: Flask (Python) - keeps all existing Python code
- Frontend: React (JavaScript) - modern UI
- Database: PostgreSQL (AWS RDS)
- File Storage: AWS S3
- Deployment: AWS Elastic Beanstalk or EC2

### Option 2: FastAPI + React
**Stack:**
- Backend: FastAPI (modern, async)
- Frontend: React
- Database: PostgreSQL
- File Storage: AWS S3
- Deployment: AWS ECS or Lambda

### Option 3: Django (Full Stack)
**Stack:**
- Backend: Django + Django REST Framework
- Frontend: Django Templates or React
- Database: PostgreSQL
- File Storage: AWS S3
- Deployment: AWS Elastic Beanstalk

---

## Recommended: Flask + React Architecture

### Backend (Flask API)

```
api/
├── app/
│   ├── __init__.py
│   ├── config.py
│   ├── models/
│   │   ├── __init__.py
│   │   ├── campaign.py
│   │   ├── email.py
│   │   └── post.py
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── auth.py
│   │   ├── campaigns.py
│   │   ├── scraper.py
│   │   ├── ocr.py
│   │   └── email_sender.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── instagram_scraper.py
│   │   ├── ocr_processor.py
│   │   └── email_service.py
│   └── utils/
│       ├── __init__.py
│       └── helpers.py
├── migrations/
├── tests/
├── requirements.txt
├── Dockerfile
└── wsgi.py
```

### Frontend (React)

```
frontend/
├── public/
├── src/
│   ├── components/
│   │   ├── Layout/
│   │   ├── Dashboard/
│   │   ├── Campaigns/
│   │   ├── Scraper/
│   │   ├── OCR/
│   │   └── EmailSender/
│   ├── pages/
│   ├── services/
│   │   └── api.js
│   ├── store/
│   ├── App.js
│   └── index.js
├── package.json
└── Dockerfile
```

---

## AWS Deployment Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        AWS Cloud                            │
│                                                             │
│  ┌──────────────┐         ┌──────────────┐                 │
│  │   Route 53   │────────▶│  CloudFront  │                 │
│  │   (DNS)      │         │   (CDN)      │                 │
│  └──────────────┘         └──────┬───────┘                 │
│                                  │                          │
│                                  ▼                          │
│  ┌──────────────────────────────────────────────────────┐  │
│  │              Elastic Beanstalk / ECS                  │  │
│  │  ┌─────────────┐    ┌─────────────┐                  │  │
│  │  │  React App  │    │  Flask API  │                  │  │
│  │  │  (Static)   │    │  (Docker)   │                  │  │
│  │  └─────────────┘    └──────┬──────┘                  │  │
│  │                            │                         │  │
│  │                            ▼                         │  │
│  │                   ┌─────────────┐                     │  │
│  │                   │  Celery     │                     │  │
│  │                   │  Workers    │                     │  │
│  │                   └──────┬──────┘                     │  │
│  │                          │                           │  │
│  └──────────────────────────┼───────────────────────────┘  │
│                             │                              │
│         ┌───────────────────┼───────────────────┐          │
│         ▼                   ▼                   ▼          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │  RDS         │  │  ElastiCache │  │     S3       │     │
│  │  PostgreSQL  │  │  (Redis)     │  │  (Images)    │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## Database Schema (PostgreSQL)

```sql
-- Campaigns table
CREATE TABLE campaigns (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    status VARCHAR(50) DEFAULT 'pending',
    target_username VARCHAR(100),
    max_posts INTEGER DEFAULT 500,
    posts_scraped INTEGER DEFAULT 0,
    emails_found INTEGER DEFAULT 0,
    emails_sent INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Posts table
CREATE TABLE posts (
    id SERIAL PRIMARY KEY,
    campaign_id INTEGER REFERENCES campaigns(id),
    post_id VARCHAR(255) UNIQUE,
    shortcode VARCHAR(255),
    caption TEXT,
    image_url TEXT,
    image_path TEXT,
    ocr_text TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Emails table
CREATE TABLE emails (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    post_id INTEGER REFERENCES posts(id),
    campaign_id INTEGER REFERENCES campaigns(id),
    company_name VARCHAR(255),
    job_title VARCHAR(255),
    status VARCHAR(50) DEFAULT 'pending',
    sent_at TIMESTAMP,
    opened BOOLEAN DEFAULT FALSE,
    replied BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- API Keys table (encrypted)
CREATE TABLE api_keys (
    id SERIAL PRIMARY KEY,
    service VARCHAR(100) NOT NULL,
    key_name VARCHAR(100),
    encrypted_key TEXT NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Users table (for auth)
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

---

## API Endpoints

### Authentication
- `POST /api/auth/login` - User login
- `POST /api/auth/logout` - User logout
- `GET /api/auth/me` - Get current user

### Campaigns
- `GET /api/campaigns` - List all campaigns
- `POST /api/campaigns` - Create new campaign
- `GET /api/campaigns/:id` - Get campaign details
- `DELETE /api/campaigns/:id` - Delete campaign

### Scraper
- `POST /api/scraper/start` - Start scraping
- `GET /api/scraper/status` - Get scraping status
- `POST /api/scraper/stop` - Stop scraping

### OCR
- `POST /api/ocr/process` - Process images with OCR
- `GET /api/ocr/status/:campaign_id` - Get OCR progress

### Email Sender
- `POST /api/emails/send` - Send emails
- `GET /api/emails/status` - Get sending status
- `GET /api/emails/stats` - Get email statistics

### Settings
- `GET /api/settings` - Get all settings
- `PUT /api/settings` - Update settings
- `POST /api/settings/api-keys` - Update API keys

---

## Frontend UI Design

### Pages:
1. **Dashboard** - Overview stats, recent campaigns
2. **Campaigns** - List, create, manage campaigns
3. **Scraper** - Control scraping, view progress
4. **OCR Results** - View extracted text and emails
5. **Email Sender** - Send emails, view status
6. **Settings** - API keys, configuration

### UI Components:
- Sidebar navigation
- Top header with user info
- Cards for statistics
- Progress bars for scraping/OCR/sending
- Data tables with pagination
- Modal forms for creating campaigns
- Toast notifications for status updates

---

## Implementation Phases

### Phase 1: Backend API (Week 1)
- Set up Flask project structure
- Create database models
- Implement API endpoints
- Add authentication

### Phase 2: Frontend (Week 2)
- Set up React project
- Create UI components
- Connect to backend API
- Implement all pages

### Phase 3: Integration (Week 3)
- Integrate existing Python scripts
- Test full pipeline
- Add error handling
- Performance optimization

### Phase 4: AWS Deployment (Week 4)
- Set up AWS infrastructure
- Docker containers
- CI/CD pipeline
- Monitoring and logging

---

## AWS Services Needed

1. **EC2 / Elastic Beanstalk** - Application hosting
2. **RDS PostgreSQL** - Database
3. **S3** - Image storage
4. **ElastiCache Redis** - Task queue / caching
5. **CloudFront** - CDN for static files
6. **Route 53** - DNS
7. **CloudWatch** - Monitoring
8. **IAM** - Security

---

## Cost Estimate (Monthly)

- **EC2 (t3.medium)**: ~$30
- **RDS PostgreSQL**: ~$15
- **S3 Storage**: ~$5
- **ElastiCache**: ~$15
- **CloudFront**: ~$10
- **Total**: ~$75/month

---

## Next Steps

1. Choose final architecture (Flask + React recommended)
2. Set up project structure
3. Implement backend API
4. Build frontend UI
5. Deploy to AWS

Shall I proceed with implementing the Flask + React architecture?