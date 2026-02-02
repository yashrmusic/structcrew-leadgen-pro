# 🚀 Deployment Guide - StructCrew LeadGen Pro

## Current Status: Running Locally ✅

Your application is currently running **locally on your machine** (not on the internet yet). Here's how to access it and deploy it live.

---

## 📍 Local Access (Current)

### Backend API
- **URL:** http://localhost:5000
- **Health Check:** http://localhost:5000/api/health
- **API Base:** http://localhost:5000/api

### Frontend App
- **URL:** http://localhost:3000 (after running `npm start`)
- **Build:** Ready in `frontend/build/` folder

### To Start Local Development:

```bash
# Terminal 1 - Start Backend
cd api
python run.py

# Terminal 2 - Start Frontend
cd frontend
npm start
```

---

## 🌐 Deployment Options (Choose One)

### Option 1: Railway (Recommended - Easiest)
**Cost:** $5-15/month | **Time:** 10 minutes

1. **Sign up:** https://railway.app
2. **Install Railway CLI:**
   ```bash
   npm install -g @railway/cli
   ```
3. **Login and deploy:**
   ```bash
   cd api
   railway login
   railway init
   railway add --database postgres
   railway up
   ```
4. **Get your live URL:** `https://your-app.railway.app`
5. **Deploy frontend:**
   ```bash
   cd frontend
   railway login
   railway init
   railway up
   ```

✅ **Your app is now live!**

---

### Option 2: Render (Most Reliable)
**Cost:** $7+/month | **Time:** 15 minutes

1. **Sign up:** https://render.com
2. **Create PostgreSQL database** (free tier available)
3. **Create Web Service for Backend:**
   - Connect your GitHub repo
   - Root Directory: `api`
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `gunicorn run:app`
   - Environment Variables: Add all from `.env`
4. **Create Static Site for Frontend:**
   - Build Command: `cd frontend && npm install && npm run build`
   - Publish Directory: `frontend/build`
5. **Update API URL** in frontend to point to Render backend

✅ **Live at:** `https://your-app.onrender.com`

---

### Option 3: Google Cloud (Free Tier)
**Cost:** $0/month (within free tier) | **Time:** 30 minutes

1. **Sign up:** https://cloud.google.com/free
2. **Enable services:**
   - Cloud Run
   - Cloud SQL (PostgreSQL)
   - Cloud Storage
3. **Deploy using gcloud CLI:**
   ```bash
   # Install gcloud CLI first
   gcloud auth login
   gcloud config set project YOUR_PROJECT_ID
   
   # Deploy backend
   cd api
   gcloud run deploy leadgen-api --source . --region us-central1
   
   # Deploy frontend
   cd frontend
   gcloud run deploy leadgen-frontend --source . --region us-central1
   ```

✅ **Free hosting for 12 months!**

---

### Option 4: Docker (Self-Hosted)
**Cost:** $0 (your own server) | **Time:** 20 minutes

Perfect if you have a VPS (DigitalOcean, AWS EC2, etc.)

```bash
# Build and run with docker-compose
docker-compose up -d

# Your app will be available at:
# Frontend: http://your-server-ip:3000
# API: http://your-server-ip:5000
```

---

## 🔧 Quick Deploy Script

I've created a deployment script for you:

```bash
# Run this to deploy to Railway (easiest option)
./deploy-railway.sh
```

Or manually:

```bash
# 1. Install Railway CLI
npm install -g @railway/cli

# 2. Login
railway login

# 3. Deploy backend
cd api
railway init --name structcrew-leadgen-api
railway add --database postgres
railway up

# 4. Note your backend URL
export API_URL=$(railway status | grep URL)

# 5. Deploy frontend
cd ../frontend
railway init --name structcrew-leadgen-frontend
railway up

# Done! Your app is live.
```

---

## 🔐 Environment Variables for Production

Create a `.env.production` file with these variables:

```env
# Database
DATABASE_URL=postgresql://user:pass@host:5432/dbname

# Security
SECRET_KEY=your-super-secret-key-here-change-this
JWT_SECRET_KEY=your-jwt-secret-key-here-change-this

# APIs
CLAUDE_API_KEY=your-claude-api-key
GROQ_API_KEY=your-groq-api-key
BREVO_SMTP_USER=your-brevo-username
BREVO_SMTP_PASS=your-brevo-password

# Email
FROM_EMAIL=your@email.com
FROM_NAME=Your Name
EMAIL_SUBJECT=Your Email Subject
API_BASE_URL=https://your-backend-url.com

# CORS
CORS_ORIGINS=https://your-frontend-url.com
```

---

## ✅ Pre-Deployment Checklist

Before deploying, make sure:

- [ ] All API keys are valid and have credits
- [ ] Database migrations are run
- [ ] Frontend build succeeds (`npm run build`)
- [ ] Backend starts without errors (`python run.py`)
- [ ] Environment variables are configured
- [ ] Domain name decided (optional)
- [ ] SSL certificate enabled (usually automatic)

---

## 📊 Post-Deployment Monitoring

Once live, monitor these:

1. **API Health:** Visit `/api/health`
2. **Database:** Check connection limits
3. **Logs:** Railway/Render dashboard
4. **Costs:** Set billing alerts
5. **Performance:** Response times < 2s

---

## 🆘 Troubleshooting

### "Module not found" errors
```bash
cd frontend
rm -rf node_modules package-lock.json
npm install
npm run build
```

### Database connection issues
- Check `DATABASE_URL` format
- Ensure IP whitelist includes your server
- Run migrations: `python -c "from app import create_app, db; app = create_app(); app.app_context().push(); db.create_all()"`

### CORS errors
- Update `CORS_ORIGINS` with your frontend URL
- Restart backend after changes

---

## 📞 Need Help?

**Current Local Status:**
- ✅ Backend: http://localhost:5000
- ✅ Frontend: http://localhost:3000
- ✅ Database: SQLite (local file)

**To see it live right now:**
1. Start the backend: `cd api && python run.py`
2. Start the frontend: `cd frontend && npm start`
3. Open browser: http://localhost:3000

**To deploy live:**
Choose Option 1 (Railway) above - it's the easiest and takes only 10 minutes!

---

**Ready to deploy?** 🚀
