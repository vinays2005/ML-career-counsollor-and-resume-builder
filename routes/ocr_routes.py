from flask import Blueprint, render_template, request, jsonify, session, flash, redirect, url_for
from werkzeug.utils import secure_filename
import os
import uuid
import json
import re
from config import Config
from utils.easyocr_service import EasyOCRService

ocr_bp = Blueprint('ocr', __name__)

# Allowed extensions
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'pdf'}


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


# ==================== OCR UPLOAD PAGE ====================
@ocr_bp.route('/resume-builder')
@ocr_bp.route('/ocr-resume')
def ocr_resume():
    """OCR Resume Builder Page - Shows extracted text only"""
    if 'user_id' not in session:
        flash('Please login to access OCR resume builder', 'warning')
        return redirect(url_for('auth.login'))
    return render_template('ocr_upload.html')


# ==================== PROCESS OCR ====================
@ocr_bp.route('/process', methods=['POST'])
def process_resume():
    """Process uploaded file and return extracted text directly"""
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Not logged in'})

    if 'resume_image' not in request.files:
        return jsonify({'success': False, 'message': 'No file uploaded'})

    file = request.files['resume_image']

    if file.filename == '':
        return jsonify({'success': False, 'message': 'No file selected'})

    if not allowed_file(file.filename):
        return jsonify({'success': False, 'message': f'File type not allowed. Allowed: {ALLOWED_EXTENSIONS}'})

    try:
        # Generate unique filename
        filename = secure_filename(file.filename)
        ext = filename.rsplit('.', 1)[1].lower()
        unique_filename = f"{uuid.uuid4().hex}.{ext}"

        # Save uploaded file
        upload_path = os.path.join('static/uploads', unique_filename)
        file.save(upload_path)

        # Initialize EasyOCR service
        from utils.easyocr_service import EasyOCRService
        from utils.ocr_space_parser import OCRSpaceResumeParser

        ocr_service = EasyOCRService(poppler_path=r'C:\poppler\Library\bin')

        # Extract text using EasyOCR
        extraction_result = ocr_service.extract_text(upload_path)

        if not extraction_result['success']:
            return jsonify({
                'success': False,
                'message': f"OCR failed: {extraction_result.get('error', 'Unknown error')}"
            })

        # Parse the extracted text
        parser = OCRSpaceResumeParser()
        parsed_data = parser.parse(extraction_result['text'])

        # Store in session for the builder
        session['extracted_text'] = extraction_result['text']
        session['parsed_data'] = parsed_data
        session['original_filename'] = filename
        session['extracted_text_for_builder'] = extraction_result['text']
        session['parsed_data_for_builder'] = parsed_data
        session.modified = True

        print("\n" + "="*60)
        print("📦 STORED IN SESSION:")
        print(f"extracted_text length: {len(extraction_result['text'])}")
        print(f"parsed_data keys: {list(parsed_data.keys())}")
        print(
            f"Name: {parsed_data.get('personal_info', {}).get('name', 'NOT FOUND')}")
        print(
            f"Email: {parsed_data.get('personal_info', {}).get('email', 'NOT FOUND')}")
        print(
            f"Phone: {parsed_data.get('personal_info', {}).get('phone', 'NOT FOUND')}")
        print(f"Skills: {parsed_data.get('skills', [])}")
        print("="*60)

        return jsonify({
            'success': True,
            'redirect': url_for('ocr.show_extracted_text')
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)})


# ==================== SHOW EXTRACTED TEXT ====================
@ocr_bp.route('/extracted-result')
@ocr_bp.route('/extracted-text')
def show_extracted_text():
    """Show extracted text page"""
    if 'user_id' not in session:
        flash('Please login', 'warning')
        return redirect(url_for('auth.login'))

    # Get data from session
    extracted_text = session.get('extracted_text', '')
    parsed_data = session.get('parsed_data', {})
    filename = session.get('original_filename', 'Unknown file')

    # Ensure parsed_data has the correct structure
    if not parsed_data:
        parsed_data = {
            'name': '', 'email': '', 'phone': '', 'location': '', 'photo': '',
            'title': '', 'about': '', 'skills': [], 'education': '', 'projects': '',
            'interests': '', 'github': '', 'job_title': '', 'job_duration': '',
            'experience': '', 'experiences': []
        }

    return render_template('ocr_result_direct.html',
                           extracted_text=extracted_text,
                           parsed_data=parsed_data,
                           filename=filename)


# ==================== PARSE FOR BUILDER ====================
@ocr_bp.route('/parse-for-builder', methods=['POST'])
def parse_for_builder():
    """Parse extracted text and prepare for resume builder"""
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Not logged in'})

    try:
        data = request.json
        text = data.get('text', '')

        if not text:
            return jsonify({'success': False, 'message': 'No text provided'})

        # Parse the text
        from utils.ocr_space_parser import OCRSpaceResumeParser
        parser = OCRSpaceResumeParser()
        parsed_data = parser.parse(text)

        # Store in session
        session['extracted_text_for_builder'] = text
        session['parsed_data_for_builder'] = parsed_data
        session.modified = True

        return jsonify({
            'success': True,
            'parsed_data': parsed_data
        })

    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})


# ==================== GENERATE RESUME AJAX ====================
@ocr_bp.route('/generate-resume-ajax', methods=['POST'])
def generate_resume_ajax():
    """Generate resume using OCR templates"""
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Not logged in'})

    try:
        data = request.json

        # Map template numbers to OCR template files
        template_map = {
            'template1': 'ocr_template1.html',
            'template2': 'ocr_template2.html',
            'template3': 'ocr_template3.html',
            'template4': 'ocr_template4.html',
            'template5': 'ocr_template5.html',
            'template6': 'ocr_template6.html',
            'template7': 'ocr_template7.html',
        }

        template_file = template_map.get(
            data.get('template', 'template1'), 'ocr_template1.html')
        template_path = os.path.join(
            'templates', 'resume_template', template_file)

        # Load template
        with open(template_path, 'r', encoding='utf-8') as f:
            template_content = f.read()

        # Prepare resume data
        resume_data = {
            'name': data.get('name', ''),
            'email': data.get('email', ''),
            'phone': data.get('phone', ''),
            'location': data.get('location', ''),
            'photo': data.get('photo', ''),
            'title': data.get('title', ''),
            'about': data.get('about', ''),
            'skills': data.get('skills', []),
            'education': data.get('education', ''),
            'projects': data.get('projects', ''),
            'interests': data.get('interests', ''),
            'github': data.get('github', ''),
            'job_title': data.get('job_title', ''),
            'job_duration': data.get('job_duration', ''),
            'experience': data.get('experience', ''),
            'experiences': data.get('experiences', [])
        }

        # Fill template
        html = template_content

        # Replace basic fields
        html = html.replace('{{ resume.name }}', resume_data['name'])
        html = html.replace('{{ resume.email }}', resume_data['email'])
        html = html.replace('{{ resume.phone }}', resume_data['phone'])
        html = html.replace('{{ resume.location }}', resume_data['location'])
        html = html.replace('{{ resume.title }}', resume_data['title'])
        html = html.replace('{{ resume.about }}', resume_data['about'])
        html = html.replace('{{ resume.education }}', resume_data['education'])
        html = html.replace('{{ resume.projects }}', resume_data['projects'])
        html = html.replace('{{ resume.interests }}', resume_data['interests'])
        html = html.replace('{{ resume.github }}', resume_data['github'])
        html = html.replace('{{ resume.job_title }}', resume_data['job_title'])
        html = html.replace('{{ resume.job_duration }}',
                            resume_data['job_duration'])
        html = html.replace('{{ resume.experience }}',
                            resume_data['experience'])

        # Handle skills loop
        skills_html = ''
        for skill in resume_data['skills']:
            skills_html += f'<span class="skill-tag">{skill.strip()}</span>\n'

        skill_loop_pattern = r'{% for skill in resume\.skills\.split\(\',\'\) %}{{ skill.strip\(\) }}{% endfor %}'
        html = re.sub(skill_loop_pattern, skills_html, html, flags=re.DOTALL)

        # Handle experiences loop
        if resume_data['experiences']:
            exp_html = ''
            for exp in resume_data['experiences']:
                exp_html += f'''
                <div class="mb-2">
                    <strong>{exp.get('job_title', '')}</strong>
                    {f' at {exp.get("company", "")}' if exp.get('company') else ''}
                    {f'<br><small class="text-muted">{exp.get("start_date", "")} - {exp.get("end_date", "")}</small>' if exp.get('start_date') or exp.get('end_date') else ''}
                    {f'<br><small class="text-muted">({exp.get("job_duration", "")})</small>' if exp.get('job_duration') else ''}
                    <p class="small mt-1">{exp.get('description', '')}</p>
                </div>
                '''
            exp_pattern = r'{% if resume\.experiences %}.*?{% else %}.*?{% endif %}'
            html = re.sub(exp_pattern, exp_html, html, flags=re.DOTALL)
        else:
            single_exp = f'''
            <div class="mb-2">
                <strong>{resume_data['job_title']}</strong>
                {f'<br><small class="text-muted">({resume_data["job_duration"]})</small>' if resume_data['job_duration'] else ''}
                <p class="small mt-1">{resume_data['experience']}</p>
            </div>
            '''
            exp_pattern = r'{% if resume\.experiences %}.*?{% else %}.*?{% endif %}'
            html = re.sub(exp_pattern, single_exp, html, flags=re.DOTALL)

        return jsonify({'success': True, 'html': html})

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)})


# ==================== SAVE OCR RESUME DATA ====================
@ocr_bp.route('/save-ocr-resume-data', methods=['POST'])
def save_ocr_resume_data():
    """Save OCR extracted data to database"""
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Not logged in'})

    data = request.json

    try:
        import sqlite3
        import json

        conn = sqlite3.connect('database.db')
        c = conn.cursor()

        # Ensure all columns exist
        columns_to_add = ['job_title', 'job_duration',
                          'experience', 'photo', 'experiences']
        for col in columns_to_add:
            try:
                c.execute(f"ALTER TABLE ocr_resume_data ADD COLUMN {col} TEXT")
            except sqlite3.OperationalError:
                pass

        # Insert the data
        c.execute("""
            INSERT INTO ocr_resume_data 
            (user_id, name, email, phone, location, title, about, 
             skills, education, projects, interests, github, 
             job_title, job_duration, experience, experiences, resume_html, 
             created_at, updated_at) 
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'), datetime('now'))
        """, (
            session['user_id'],
            data.get('name', ''),
            data.get('email', ''),
            data.get('phone', ''),
            data.get('location', ''),
            data.get('title', ''),
            data.get('about', ''),
            json.dumps(data.get('skills', [])),
            data.get('education', ''),
            data.get('projects', ''),
            data.get('interests', ''),
            data.get('github', ''),
            data.get('job_title', ''),
            data.get('job_duration', ''),
            data.get('experience', ''),
            json.dumps(data.get('experiences', [])),
            data.get('resume_html', '')
        ))

        conn.commit()
        resume_id = c.lastrowid
        conn.close()

        return jsonify({'success': True, 'message': 'Resume saved successfully!', 'resume_id': resume_id})

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)})


# ==================== MY OCR RESUMES ====================
@ocr_bp.route('/my-ocr-resumes')
def my_ocr_resumes():
    """List all OCR resumes for the user"""
    if 'user_id' not in session:
        flash('Please login to view your OCR resumes', 'warning')
        return redirect(url_for('auth.login'))

    try:
        import sqlite3
        conn = sqlite3.connect('database.db')
        conn.row_factory = sqlite3.Row
        c = conn.cursor()

        c.execute("""
            SELECT * FROM ocr_resume_data 
            WHERE user_id = ? 
            ORDER BY created_at DESC
        """, (session['user_id'],))

        resumes = c.fetchall()
        conn.close()

        return render_template('my_ocr_resumes.html', resumes=resumes)
    except Exception as e:
        flash(f'Error loading resumes: {str(e)}', 'danger')
        return redirect(url_for('user.dashboard'))


# ==================== MY SAVED RESUMES ====================
@ocr_bp.route('/my-saved-resumes')
def my_saved_resumes():
    """Show all saved OCR resumes"""
    if 'user_id' not in session:
        flash('Please login', 'warning')
        return redirect(url_for('auth.login'))

    try:
        import sqlite3
        conn = sqlite3.connect('database.db')
        conn.row_factory = sqlite3.Row
        c = conn.cursor()

        c.execute("""
            SELECT id, name, email, title, created_at 
            FROM ocr_resume_data 
            WHERE user_id = ? 
            ORDER BY created_at DESC
        """, (session['user_id'],))

        resumes = c.fetchall()
        conn.close()

        return render_template('my_saved_resumes.html', resumes=resumes)

    except Exception as e:
        flash(f'Error: {str(e)}', 'danger')
        return redirect(url_for('user.dashboard'))


# ==================== TEST ENDPOINTS ====================
@ocr_bp.route('/test-generate', methods=['POST'])
def test_generate():
    """Simple test endpoint to debug generation"""
    print("="*60)
    print("🔧 TEST GENERATE ENDPOINT CALLED")
    data = request.json
    print(f"Received data: {data}")
    print("="*60)

    test_html = f"""
    <html>
    <head><title>Test Resume</title></head>
    <body>
        <h1>Test Resume Generated</h1>
        <p>Name: {data.get('personal_info', {}).get('name', 'Not provided')}</p>
        <p>Email: {data.get('personal_info', {}).get('email', 'Not provided')}</p>
        <p>Template: {data.get('template', 'Not specified')}</p>
        <p>Skills: {', '.join(data.get('skills', []))}</p>
        <p>This is a test response to verify the AJAX connection is working.</p>
    </body>
    </html>
    """
    return jsonify({'success': True, 'html': test_html})


@ocr_bp.route('/test-display')
def test_display():
    """Test page for resume display"""
    return render_template('test_display.html')
