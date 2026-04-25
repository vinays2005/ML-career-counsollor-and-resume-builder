import os


class Config:
    SECRET_KEY = os.environ.get(
        'SECRET_KEY') or 'dev-secret-key-change-in-production'
    DEBUG = True

    # Database configuration
    DATABASE = 'database.db'

    # Upload folder configuration
    UPLOAD_FOLDER = os.path.join(
        os.path.dirname(__file__), 'static', 'uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size

    # Google Cloud Vision API Configuration
    # Pointing directly to your vision-key.json file
    # GOOGLE_APPLICATION_CREDENTIALS = os.path.join(
    #     os.path.dirname(__file__), 'vision-key.json')

    # Allowed file extensions
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'pdf'}
