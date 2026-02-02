from flask import Flask
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_jwt_extended import JWTManager
from dotenv import load_dotenv
import os

load_dotenv()

db = SQLAlchemy()
migrate = Migrate()
jwt = JWTManager()

def create_app():
    app = Flask(__name__)
    
    # Configuration
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    
    # Use absolute path for SQLite database
    db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'app.db')
    app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', f'sqlite:///{db_path}')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'jwt-secret-key-change-in-production')
    app.config['JWT_ACCESS_TOKEN_EXPIRES'] = 86400  # 24 hours
    
    # Upload folders
    app.config['UPLOAD_FOLDER'] = os.getenv('UPLOAD_FOLDER', 'data/uploads')
    app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
    
    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    CORS(app, origins=os.getenv('CORS_ORIGINS', '*').split(','))
    
    # Create upload directory
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    
    # Register blueprints
    from app.routes.auth import auth_bp
    from app.routes.campaigns import campaigns_bp
    from app.routes.scraper import scraper_bp
    from app.routes.ocr import ocr_bp
    from app.routes.email_sender import email_bp
    from app.routes.settings import settings_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.followups import followups_bp
    from app.routes.lead_scores import lead_scores_bp
    from app.routes.email_lists import email_lists_bp
    from app.routes.exports import exports_bp
    
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(campaigns_bp, url_prefix='/api/campaigns')
    app.register_blueprint(scraper_bp, url_prefix='/api/scraper')
    app.register_blueprint(ocr_bp, url_prefix='/api/ocr')
    app.register_blueprint(email_bp, url_prefix='/api/emails')
    app.register_blueprint(settings_bp, url_prefix='/api/settings')
    app.register_blueprint(dashboard_bp, url_prefix='/api/dashboard')
    app.register_blueprint(followups_bp, url_prefix='/api/followups')
    app.register_blueprint(lead_scores_bp, url_prefix='/api/lead-scores')
    app.register_blueprint(email_lists_bp, url_prefix='/api/email-lists')
    app.register_blueprint(exports_bp, url_prefix='/api/exports')
    
    # Create tables
    with app.app_context():
        db.create_all()
    
    # Start automation scheduler
    from app.services.automation_service import start_automation_scheduler
    start_automation_scheduler()
    
    @app.route('/api/health')
    def health_check():
        return {'status': 'healthy', 'version': '1.0.0'}
    
    return app
