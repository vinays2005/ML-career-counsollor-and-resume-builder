from .ocr_routes import ocr_bp
from .admin import admin_bp
from flask import Blueprint
from .auth import auth_bp
from .user import user_bp
from .career import career_bp
from .ocr_routes import ocr_bp  # Add this line


def register_blueprints(app):
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(user_bp, url_prefix='/user')

    app.register_blueprint(career_bp, url_prefix='/career')
    app.register_blueprint(ocr_bp, url_prefix='/ocr')  # Add this line


def register_blueprints(app):
    """Register all blueprints with the Flask app"""
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(user_bp, url_prefix='/user')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(career_bp, url_prefix='/career')
    app.register_blueprint(ocr_bp, url_prefix='/ocr')

    # Print registered routes for debugging
    print("✅ Blueprints registered successfully!")
    print(f"   - Auth blueprint: /auth")
    print(f"   - User blueprint: /user")
    print(f"   - Admin blueprint: /admin")
    print(f"   - Career blueprint: /career")
    print(f"   - OCR blueprint: /ocr")
