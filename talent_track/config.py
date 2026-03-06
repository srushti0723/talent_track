import os

# Base directory of the project
BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    # Secret key for session management (change in production)
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'talent-track-secret-key-2024'

    # SQLite database (easy for college project, no MySQL setup needed)
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///' + os.path.join(BASE_DIR, 'talent_track.db')

    # Disable modification tracking (saves memory)
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Folder to store uploaded resumes
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads', 'resumes')

    # Allowed file types for resume upload
    ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx'}

    # Max upload size: 5 MB
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024

    # Flask-Mail configuration (optional – uses Gmail SMTP)
    MAIL_SERVER = 'smtp.gmail.com'
    MAIL_PORT = 587
    MAIL_USE_TLS = True
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME') or ''
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD') or ''
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_USERNAME') or 'noreply@talenttrack.com'
