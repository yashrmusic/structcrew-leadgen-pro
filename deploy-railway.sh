#!/bin/bash
# Railway Deployment Script for StructCrew LeadGen Pro
# This script deploys both backend and frontend to Railway

echo "🚀 StructCrew LeadGen Pro - Railway Deploy Script"
echo "=================================================="

# Check if Railway CLI is installed
if ! command -v railway &> /dev/null; then
    echo "📦 Installing Railway CLI..."
    npm install -g @railway/cli
fi

# Check if user is logged in
echo "🔐 Checking Railway login..."
railway whoami || railway login

echo ""
echo "📁 Project: $(basename $(pwd))"
echo ""

# Deploy Backend
echo "🎯 Step 1: Deploying Backend API..."
echo "----------------------------------------"
cd api

# Check if already initialized
if [ ! -d ".railway" ]; then
    echo "Initializing Railway project for backend..."
    railway init --name structcrew-leadgen-api
    
    echo "Adding PostgreSQL database..."
    railway add --database postgres
else
    echo "Backend already initialized."
fi

echo "Deploying backend..."
railway up

# Get backend URL
BACKEND_URL=$(railway status 2>/dev/null | grep -o 'https://[^[:space:]]*' | head -1)
if [ -z "$BACKEND_URL" ]; then
    echo "⚠️  Could not detect backend URL automatically."
    echo "Please check Railway dashboard for the URL."
    read -p "Enter backend URL (e.g., https://structcrew-leadgen-api.up.railway.app): " BACKEND_URL
fi

echo ""
echo "✅ Backend deployed at: $BACKEND_URL"
echo ""

# Deploy Frontend
echo "🎨 Step 2: Deploying Frontend..."
echo "----------------------------------------"
cd ../frontend

# Update API URL in the frontend config
if [ -f "src/config.ts" ]; then
    echo "Updating API URL in frontend config..."
    sed -i '' "s|http://localhost:5000|$BACKEND_URL|g" src/config.ts 2>/dev/null || sed -i "s|http://localhost:5000|$BACKEND_URL|g" src/config.ts
fi

# Check if already initialized
if [ ! -d ".railway" ]; then
    echo "Initializing Railway project for frontend..."
    railway init --name structcrew-leadgen-frontend
else
    echo "Frontend already initialized."
fi

echo "Deploying frontend..."
railway up

# Get frontend URL
FRONTEND_URL=$(railway status 2>/dev/null | grep -o 'https://[^[:space:]]*' | head -1)
if [ -z "$FRONTEND_URL" ]; then
    echo "⚠️  Could not detect frontend URL automatically."
    echo "Please check Railway dashboard for the URL."
    read -p "Enter frontend URL (e.g., https://structcrew-leadgen-frontend.up.railway.app): " FRONTEND_URL
fi

echo ""
echo "✅ Frontend deployed at: $FRONTEND_URL"
echo ""

# Summary
echo "🎉 DEPLOYMENT COMPLETE!"
echo "=================================================="
echo ""
echo "🔗 Your Live URLs:"
echo "   Frontend (App): $FRONTEND_URL"
echo "   Backend (API):  $BACKEND_URL"
echo ""
echo "📊 Monitoring:"
echo "   Railway Dashboard: https://railway.app/dashboard"
echo ""
echo "🔧 Next Steps:"
echo "   1. Visit your frontend URL to see the live app"
echo "   2. Add your API keys in the Settings page"
echo "   3. Create your first campaign!"
echo ""
echo "💡 Pro Tips:"
echo "   - Set up custom domain in Railway dashboard"
echo "   - Enable auto-deploy for Git pushes"
echo "   - Set up environment variables in Railway dashboard"
echo ""
echo "🚀 Happy Lead Generating!"
echo ""

# Save URLs to file
echo "FRONTEND_URL=$FRONTEND_URL" > .deployed-urls
echo "BACKEND_URL=$BACKEND_URL" >> .deployed-urls
echo "Deployed at: $(date)" >> .deployed-urls

echo "📄 URLs saved to .deployed-urls file"
