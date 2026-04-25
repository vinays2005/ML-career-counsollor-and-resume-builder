import sqlite3
import os

DATABASE = "database.db"


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    db = get_db()
    db.executescript("""

        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            email TEXT NOT NULL,
            password TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS resumes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,

            -- Basic Info
            name TEXT,
            email TEXT,
            phone TEXT,
            location TEXT,
            photo TEXT,

            -- Professional Info
            title TEXT,
            about TEXT,

            -- Skills / Education
            skills TEXT,
            education TEXT,
            projects TEXT,        -- NEW COLUMN ADDED
            interests TEXT,       -- NEW COLUMN ADDED
            github TEXT,          -- NEW COLUMN ADDED

            -- Work Experience (legacy single fields)
            job_title TEXT,
            job_duration TEXT,
            experience TEXT,

            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (user_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS ocr_resumes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            name TEXT,
            email TEXT,
            phone TEXT,
            skills TEXT,
            projects TEXT,
            education TEXT,
            experience TEXT,
            links TEXT,
            raw_text TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS experiences (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            resume_id INTEGER,
            job_title TEXT,
            company TEXT,
            start_date TEXT,
            end_date TEXT,
            job_duration TEXT,
            description TEXT,
            display_order INTEGER,
            FOREIGN KEY (resume_id) REFERENCES resumes(id) ON DELETE CASCADE
        );

        -- NEW TABLE: OCR Uploads Tracking
        CREATE TABLE IF NOT EXISTS ocr_uploads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            original_filename TEXT,
            saved_filename TEXT,
            file_path TEXT,
            file_size INTEGER,
            mime_type TEXT,
            processing_status TEXT DEFAULT 'pending',
            confidence_score REAL,
            processing_time REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        -- NEW TABLE: OCR Templates
        CREATE TABLE IF NOT EXISTS ocr_templates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            description TEXT,
            html_template TEXT,
            css_styles TEXT,
            is_active INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        -- NEW TABLE: OCR Extracted Data Details
        CREATE TABLE IF NOT EXISTS ocr_extracted_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ocr_resume_id INTEGER NOT NULL,
            data_type TEXT,  -- 'skill', 'education', 'experience', 'certification', 'language'
            data_value TEXT,
            confidence REAL,
            source_text TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (ocr_resume_id) REFERENCES ocr_resumes(id) ON DELETE CASCADE
        );

        -- NEW TABLE: User OCR History
        CREATE TABLE IF NOT EXISTS user_ocr_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            ocr_resume_id INTEGER NOT NULL,
            action TEXT,  -- 'created', 'downloaded', 'saved', 'edited'
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (ocr_resume_id) REFERENCES ocr_resumes(id) ON DELETE CASCADE
        );

        -- Insert default OCR templates
        INSERT OR IGNORE INTO ocr_templates (name, description, html_template, css_styles) VALUES 
        ('modern', 'Modern gradient design with colorful elements', 'modern_template', 'modern_styles'),
        ('classic', 'Traditional professional resume format', 'classic_template', 'classic_styles'),
        ('minimal', 'Clean and simple minimalist design', 'minimal_template', 'minimal_styles'),
        ('professional', 'Corporate-friendly professional layout', 'professional_template', 'professional_styles');

        -- Create indexes for better performance
        CREATE INDEX IF NOT EXISTS idx_ocr_resumes_user_id ON ocr_resumes(user_id);
        CREATE INDEX IF NOT EXISTS idx_ocr_resumes_created_at ON ocr_resumes(created_at);
        CREATE INDEX IF NOT EXISTS idx_ocr_uploads_user_id ON ocr_uploads(user_id);
        CREATE INDEX IF NOT EXISTS idx_ocr_uploads_status ON ocr_uploads(processing_status);
        CREATE INDEX IF NOT EXISTS idx_ocr_extracted_data_ocr_resume_id ON ocr_extracted_data(ocr_resume_id);
        CREATE INDEX IF NOT EXISTS idx_user_ocr_history_user_id ON user_ocr_history(user_id);
        CREATE INDEX IF NOT EXISTS idx_user_ocr_history_created_at ON user_ocr_history(created_at);

        -- Create view for OCR statistics
        CREATE VIEW IF NOT EXISTS v_ocr_statistics AS
        SELECT 
            u.username,
            COUNT(ocr.id) as total_ocr_scans,
            AVG(up.confidence_score) as avg_confidence,
            MAX(ocr.created_at) as last_scan_date
        FROM users u
        LEFT JOIN ocr_resumes ocr ON u.id = ocr.user_id
        LEFT JOIN ocr_uploads up ON u.id = up.user_id
        GROUP BY u.id, u.username;

        -- Create trigger to log OCR creation
        CREATE TRIGGER IF NOT EXISTS trg_ocr_resume_after_insert
        AFTER INSERT ON ocr_resumes
        BEGIN
            INSERT INTO user_ocr_history (user_id, ocr_resume_id, action)
            VALUES (NEW.user_id, NEW.id, 'created');
        END;

        -- OCR Resume Data Table with all columns including resume_html
        CREATE TABLE IF NOT EXISTS ocr_resume_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            
            -- Personal Info
            name TEXT,
            email TEXT,
            phone TEXT,
            location TEXT,
            photo TEXT,                
            
            -- Professional
            title TEXT,
            about TEXT,
                         
            -- Skills & Education
            skills TEXT,  -- Stored as JSON or comma-separated
            education TEXT,
            
            -- Experience (multiple entries stored as JSON)
            experience TEXT,  -- JSON array of experience objects
            experiences TEXT,
                     
            
            job_title TEXT,            
            job_duration TEXT,
                     
            -- Other fields
            projects TEXT,
            interests TEXT,
            github TEXT,
            certifications TEXT,  -- JSON array
            languages TEXT,  -- JSON array
            
            -- Raw extracted text for reference
            raw_text TEXT,
            
            -- Generated HTML resume
            resume_html TEXT,  -- ADDED THIS COLUMN
            
            -- Metadata
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        -- Add index for faster queries
        CREATE INDEX IF NOT EXISTS idx_ocr_resume_data_user_id ON ocr_resume_data(user_id);
        CREATE INDEX IF NOT EXISTS idx_ocr_resume_data_created_at ON ocr_resume_data(created_at);
                     
    """)

    db.commit()

    # Add sample data for testing (optional)
    add_sample_ocr_templates(db)

    db.close()


def add_sample_ocr_templates(db):
    """Add sample template styles if not exists"""
    cursor = db.cursor()

    # Check if templates have CSS, if not add default styles
    templates = cursor.execute("SELECT id, name FROM ocr_templates").fetchall()

    for template in templates:
        template_id = template['id']
        template_name = template['name']

        # Update CSS styles based on template name
        if template_name == 'modern':
            cursor.execute("""
                UPDATE ocr_templates 
                SET css_styles = ? 
                WHERE id = ?
            """, ("""
                .modern-resume {
                    font-family: 'Segoe UI', sans-serif;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    color: white;
                    padding: 40px;
                    border-radius: 20px;
                }
                .modern-skill-tag {
                    background: rgba(255,255,255,0.2);
                    padding: 8px 20px;
                    border-radius: 25px;
                    display: inline-block;
                    margin: 5px;
                }
            """, template_id))

        elif template_name == 'classic':
            cursor.execute("""
                UPDATE ocr_templates 
                SET css_styles = ? 
                WHERE id = ?
            """, ("""
                .classic-resume {
                    font-family: 'Times New Roman', serif;
                    max-width: 800px;
                    margin: 0 auto;
                    padding: 40px;
                    background: white;
                    box-shadow: 0 0 20px rgba(0,0,0,0.1);
                }
                .classic-header {
                    text-align: center;
                    border-bottom: 2px solid #333;
                    padding-bottom: 20px;
                }
            """, template_id))

        elif template_name == 'minimal':
            cursor.execute("""
                UPDATE ocr_templates 
                SET css_styles = ? 
                WHERE id = ?
            """, ("""
                .minimal-resume {
                    font-family: -apple-system, BlinkMacSystemFont, sans-serif;
                    max-width: 600px;
                    margin: 0 auto;
                    padding: 40px 20px;
                }
                .minimal-section {
                    margin: 30px 0;
                }
                .minimal-skill {
                    display: inline-block;
                    padding: 5px 15px;
                    background: #f0f0f0;
                    border-radius: 20px;
                    margin: 3px;
                }
            """, template_id))

        elif template_name == 'professional':
            cursor.execute("""
                UPDATE ocr_templates 
                SET css_styles = ? 
                WHERE id = ?
            """, ("""
                .professional-resume {
                    font-family: 'Helvetica', Arial, sans-serif;
                    display: grid;
                    grid-template-columns: 250px 1fr;
                    max-width: 900px;
                    margin: 0 auto;
                    background: white;
                    box-shadow: 0 5px 30px rgba(0,0,0,0.1);
                }
                .professional-sidebar {
                    background: #2c3e50;
                    color: white;
                    padding: 30px;
                }
                .professional-main {
                    padding: 30px;
                }
            """, template_id))

    db.commit()


def upgrade_database():
    """Upgrade existing database by adding missing columns"""
    db = get_db()
    cursor = db.cursor()

    # Check if ocr_resume_data exists and add resume_html column if needed
    cursor.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='ocr_resume_data'")
    if cursor.fetchone():
        # Check if resume_html column exists
        cursor.execute("PRAGMA table_info(ocr_resume_data)")
        columns = [col[1] for col in cursor.fetchall()]

        if 'resume_html' not in columns:
            print("📝 Adding resume_html column to ocr_resume_data...")
            try:
                cursor.execute(
                    "ALTER TABLE ocr_resume_data ADD COLUMN resume_html TEXT")
                db.commit()
                print("✅ Added resume_html column")
            except Exception as e:
                print(f"⚠️ Could not add resume_html: {e}")

    db.close()


def get_user_ocr_stats(user_id):
    """Get OCR statistics for a specific user"""
    db = get_db()
    stats = db.execute("""
        SELECT 
            COUNT(*) as total_scans,
            COUNT(DISTINCT strftime('%Y-%m-%d', created_at)) as active_days,
            MAX(created_at) as last_scan,
            (SELECT COUNT(*) FROM ocr_resumes WHERE user_id = ? AND skills != '') as has_skills,
            (SELECT COUNT(*) FROM ocr_resumes WHERE user_id = ? AND education != '') as has_education
        FROM ocr_resumes 
        WHERE user_id = ?
    """, (user_id, user_id, user_id)).fetchone()
    db.close()
    return dict(stats) if stats else {}


def cleanup_old_ocr_uploads(days=30):
    """Clean up old OCR upload files and records"""
    db = get_db()

    # Get old records
    old_records = db.execute("""
        SELECT id, file_path FROM ocr_uploads 
        WHERE julianday('now') - julianday(created_at) > ?
    """, (days,)).fetchall()

    for record in old_records:
        # Delete physical file if exists
        if record['file_path'] and os.path.exists(record['file_path']):
            try:
                os.remove(record['file_path'])
            except:
                pass

    # Delete records from database
    db.execute(
        "DELETE FROM ocr_uploads WHERE julianday('now') - julianday(created_at) > ?", (days,))
    db.commit()
    db.close()


if __name__ == "__main__":
    import os
    init_db()
    upgrade_database()  # Run upgrade to add missing columns
    print("✅ Database initialized successfully with OCR tables!")
