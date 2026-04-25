"""
User Blueprint - Handles all user-related routes including profile, dashboard, and resume management
Supports multiple job experiences per resume
"""

import os
from flask import Blueprint, render_template, request, session, redirect, url_for
from database import get_db
from werkzeug.utils import secure_filename
from datetime import datetime
from flask_weasyprint import HTML, render_pdf

# Create blueprint with URL prefix
user_bp = Blueprint("user", __name__, url_prefix="/user")

# Configuration
UPLOAD_FOLDER = "static/uploads"
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif"}


def allowed_file(filename):
    """
    Check if uploaded file has an allowed extension
    """
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


# ================= RESUME LISTING =================

@user_bp.route('/my-resumes')
def my_resumes():
    """
    Display all resumes created by the logged-in user
    """
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))

    db = get_db()
    resumes = db.execute(
        "SELECT * FROM resumes WHERE user_id = ? ORDER BY created_at DESC",
        (session['user_id'],)
    ).fetchall()
    db.close()

    return render_template('my_resumes.html', resumes=resumes)


# ================= PROFILE =================

@user_bp.route("/profile")
def profile():
    """
    Display user profile information
    """
    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    db = get_db()
    user = db.execute(
        "SELECT * FROM users WHERE id=?",
        (session["user_id"],)
    ).fetchone()
    db.close()

    return render_template("profile.html", user=user)


# ================= DASHBOARD =================

@user_bp.route("/dashboard")
def dashboard():
    """
    Display user dashboard with overview of features
    """
    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    db = get_db()
    user = db.execute(
        "SELECT * FROM users WHERE id=?",
        (session["user_id"],)
    ).fetchone()
    db.close()

    return render_template("dashboard.html", user=user)


# ================= RESUME FORM (CREATE/EDIT) =================

@user_bp.route("/resume", methods=["GET", "POST"])
def resume():
    """
    Handle resume creation and form display
    GET: Display empty resume form
    POST: Save resume data with multiple job experiences
    """
    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    if request.method == "POST":
        # ===== Basic Information =====
        name = request.form.get("name")
        email = request.form.get("email")
        phone = request.form.get("phone")
        location = request.form.get("location")
        title = request.form.get("title")
        about = request.form.get("about")

        # ===== Skills and Education =====
        skills = request.form.get("skills")
        education = request.form.get("education")
        projects = request.form.get("projects")
        interests = request.form.get("interests")
        github = request.form.get("github")

        # ===== Multiple Job Experiences =====
        # Get arrays of values from form (using getlist for fields with [])
        job_titles = request.form.getlist("job_title[]")
        companies = request.form.getlist("company[]")
        start_dates = request.form.getlist("start_date[]")
        end_dates = request.form.getlist("end_date[]")
        job_durations = request.form.getlist("job_duration[]")
        experiences = request.form.getlist("experience[]")

        # Template selection
        selected_template = request.form.get("selected_template", "template1")

        # ===== Handle Photo Upload =====
        photo = request.files.get("photo")
        filename = None

        if photo and photo.filename != "" and allowed_file(photo.filename):
            filename = secure_filename(photo.filename)
            # Add timestamp to prevent duplicates
            name_part, ext = os.path.splitext(filename)
            filename = f"{name_part}_{datetime.now().strftime('%Y%m%d_%H%M%S')}{ext}"
            photo.save(os.path.join(UPLOAD_FOLDER, filename))

        db = get_db()

        # ===== Insert Main Resume Data =====
        cursor = db.execute("""
            INSERT INTO resumes (
                user_id, name, email, phone, location,
                photo, title, about,
                skills, education, projects, interests, github
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            session["user_id"],
            name, email, phone, location,
            filename, title, about,
            skills, education, projects, interests, github
        ))

        db.commit()
        resume_id = cursor.lastrowid

        # ===== Insert Multiple Job Experiences =====
        for i in range(len(job_titles)):
            job_title = job_titles[i] if i < len(job_titles) else ""
            company = companies[i] if i < len(companies) else ""
            start_date = start_dates[i] if i < len(start_dates) else ""
            end_date = end_dates[i] if i < len(end_dates) else ""
            job_duration = job_durations[i] if i < len(job_durations) else ""
            experience = experiences[i] if i < len(experiences) else ""

            # Only insert if at least job title or description is provided
            if job_title or experience:
                db.execute("""
                    INSERT INTO experiences (
                        resume_id, job_title, company, start_date, end_date,
                        job_duration, description, display_order
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    resume_id, job_title, company, start_date, end_date,
                    job_duration, experience, i
                ))

        db.commit()
        db.close()

        # Redirect to preview with selected template
        return redirect(url_for("user.preview", resume_id=resume_id, template=selected_template))

    # GET request - display empty form
    return render_template("resume_form.html", data={})


# ================= EDIT EXISTING RESUME =================

@user_bp.route("/edit-resume/<int:resume_id>")
def edit_resume(resume_id):
    """
    Load existing resume data into form for editing
    """
    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    db = get_db()

    # Get resume data
    resume = db.execute(
        "SELECT * FROM resumes WHERE id = ? AND user_id = ?",
        (resume_id, session['user_id'])
    ).fetchone()

    if not resume:
        db.close()
        return "Resume not found", 404

    # Get multiple job experiences
    experiences = db.execute(
        "SELECT * FROM experiences WHERE resume_id = ? ORDER BY display_order",
        (resume_id,)
    ).fetchall()

    db.close()

    # Convert to dictionary for template
    resume_dict = dict(resume)
    resume_dict['experiences'] = [dict(exp) for exp in experiences]

    return render_template("resume_form.html", data=resume_dict)


# ================= DELETE RESUME =================

@user_bp.route("/delete-resume/<int:resume_id>")
def delete_resume(resume_id):
    """
    Delete a resume and all its associated experiences
    """
    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    db = get_db()

    # Delete experiences first (foreign key constraint)
    db.execute("DELETE FROM experiences WHERE resume_id = ?", (resume_id,))

    # Delete resume
    db.execute("DELETE FROM resumes WHERE id = ? AND user_id = ?",
               (resume_id, session['user_id']))

    db.commit()
    db.close()

    return redirect(url_for('user.my_resumes'))


# ================= RESUME PREVIEW =================

@user_bp.route('/preview/<int:resume_id>')
def preview(resume_id):
    """
    Preview resume with selected template
    Fetches both resume data and multiple job experiences
    """
    user_id = session.get("user_id")

    if not user_id:
        return redirect(url_for("auth.login"))

    template = request.args.get("template", "template1")
    allowed_templates = ["template1", "template2", "template3",
                         "template4", "template5", "template6", "template7"]

    if template not in allowed_templates:
        template = "template1"

    db = get_db()

    # Get resume data
    resume = db.execute(
        "SELECT * FROM resumes WHERE id = ? AND user_id = ?",
        (resume_id, session['user_id'])
    ).fetchone()

    if not resume:
        db.close()
        return "Resume not found", 404

    # Get multiple job experiences
    experiences = db.execute(
        "SELECT * FROM experiences WHERE resume_id = ? ORDER BY display_order",
        (resume_id,)
    ).fetchall()

    db.close()

    # Convert resume to dictionary for easy manipulation
    resume_dict = dict(resume)

    # Add experiences array to resume data
    resume_dict['experiences'] = [dict(exp) for exp in experiences]

    # For backward compatibility, set single values from first experience if exists
    if experiences:
        first_exp = experiences[0]
        resume_dict['job_title'] = first_exp['job_title']
        resume_dict['company'] = first_exp['company']
        resume_dict['start_date'] = first_exp['start_date']
        resume_dict['end_date'] = first_exp['end_date']
        resume_dict['job_duration'] = first_exp['job_duration']
        resume_dict['experience'] = first_exp['description']
    else:
        # Set empty values if no experiences
        resume_dict['job_title'] = ''
        resume_dict['company'] = ''
        resume_dict['start_date'] = ''
        resume_dict['end_date'] = ''
        resume_dict['job_duration'] = ''
        resume_dict['experience'] = ''

    return render_template(f'resume_template/{template}.html', resume=resume_dict, template=template)


# ================= DOWNLOAD PDF =================

@user_bp.route("/download-pdf/<int:resume_id>")
def download_pdf(resume_id):
    """
    Generate and download PDF version of resume
    """
    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    template = request.args.get('template', 'template1')

    db = get_db()

    # Get resume data
    resume = db.execute(
        "SELECT * FROM resumes WHERE id = ? AND user_id = ?",
        (resume_id, session['user_id'])
    ).fetchone()

    if not resume:
        db.close()
        return "Resume not found", 404

    # Get multiple job experiences
    experiences = db.execute(
        "SELECT * FROM experiences WHERE resume_id = ? ORDER BY display_order",
        (resume_id,)
    ).fetchall()

    db.close()

    # Convert resume to dictionary
    resume_dict = dict(resume)

    # Add experiences array to resume data
    resume_dict['experiences'] = [dict(exp) for exp in experiences]

    # For backward compatibility
    if experiences:
        first_exp = experiences[0]
        resume_dict['job_title'] = first_exp['job_title']
        resume_dict['job_duration'] = first_exp['job_duration']
        resume_dict['experience'] = first_exp['description']
    else:
        resume_dict['job_title'] = ''
        resume_dict['job_duration'] = ''
        resume_dict['experience'] = ''

    # Render HTML template
    html = render_template(
        f'resume_template/{template}.html',
        resume=resume_dict,
        for_pdf=True
    )

    # Generate PDF
    return render_pdf(
        HTML(string=html),
        download_filename=f"resume_{resume_dict['name']}_{resume_id}.pdf"
    )


# ================= BACK TO RESUME BUILDER =================

@user_bp.route("/back-to-resumes")
def back_to_resumes():
    """
    Redirect back to resume form
    Used by back buttons in templates
    """
    return redirect(url_for('user.resume'))


# ================= REDIRECTS TO AUTH =================

@user_bp.route("/register")
def register():
    """Redirect to registration page"""
    return redirect(url_for("auth.register"))


@user_bp.route("/login")
def login():
    """Redirect to login page"""
    return redirect(url_for("auth.login"))
