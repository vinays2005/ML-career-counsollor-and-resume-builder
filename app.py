from flask import Flask, redirect, render_template, url_for
from database import init_db
from routes.auth import auth_bp
from routes.user import user_bp
from routes.career import career_bp
from routes.ocr_routes import ocr_bp  # Import OCR blueprint

# new changes
from flask_weasyprint import HTML, render_pdf
from config import Config

app = Flask(__name__)
app.config.from_object("config.Config")  # Fixed: use "config.Config" instead of just "config"
app.config['UPLOAD_FOLDER'] = 'static/uploads'

# new changes
app.config['WKF_HTML_OPTIONS'] = {
    'zoom': 1.0
}

# Register all blueprints
app.register_blueprint(auth_bp, url_prefix='/auth')
app.register_blueprint(user_bp, url_prefix='/user')
app.register_blueprint(career_bp, url_prefix='/career')
app.register_blueprint(ocr_bp, url_prefix='/ocr')  # Register OCR blueprint

@app.route("/")
def home():
    """Redirect to login page"""
    return redirect(url_for('auth.login'))  # Use url_for for better practice

@app.route("/dashboard")
def dashboard():
    """Dashboard route - separate from home"""
    return render_template("dashboard.html")

# Add a health check endpoint
@app.route("/health")
def health():
    return {"status": "healthy", "message": "AI Career Counselor is running"}

if __name__ == "__main__":
    init_db()
    print("✅ Database initialized")
    print("🚀 Server starting at http://127.0.0.1:5000")
    print("📝 Available routes:")
    print("   - / -> Redirects to login")
    print("   - /dashboard -> Main dashboard")
    print("   - /auth/* -> Authentication routes")
    print("   - /user/* -> User routes")
    print("   - /career/* -> Career assessment routes")
    print("   - /ocr/* -> OCR resume builder routes")
    app.run(debug=True, host='0.0.0.0', port=5000)