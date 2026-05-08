import os

class Config:
    # Secret key for session management
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'your-secret-key-here-change-in-production'
    
    # Database configuration
    SQLALCHEMY_DATABASE_URI = 'sqlite:///plagiarism.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # File upload configuration
    UPLOAD_FOLDER = 'uploads'
    OUTPUT_FOLDER = 'output_reports'
    DATASET_FOLDER = 'dataset'
    REPORTS_FOLDER = 'reports'
    
    # Allowed file extensions
    ALLOWED_EXTENSIONS = {'txt', 'pdf', 'doc', 'docx'}
    
    # Plagiarism thresholds (in percentage)
    LOW_THRESHOLD = 20  # Green
    MEDIUM_THRESHOLD = 40  # Yellow
    # Above 40 = Red
    
    # Maximum file size (16 MB)
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024
    
    # Color scheme
    COLORS = {
        'low': '#28a745',      # Green
        'medium': '#ffc107',   # Yellow
        'high': '#dc3545'      # Red
    }