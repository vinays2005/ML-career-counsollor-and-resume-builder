import sqlite3
import json
from datetime import datetime

def test_save_to_db():
    """Test saving a resume to the database"""
    
    print("="*60)
    print("🔧 TEST SAVING TO DATABASE")
    print("="*60)
    
    # Test data
    test_data = {
        'personal_info': {
            'name': 'Vinay Sutar',
            'email': 'vinay@example.com',
            'phone': '+919876543210',
            'location': 'Goa'
        },
        'professional': {
            'title': 'Software Developer',
            'about': 'Passionate developer with 3 years experience'
        },
        'skills': ['Python', 'JavaScript', 'HTML', 'CSS'],
        'education': 'BCA, Goa University',
        'projects': 'Portfolio Website, E-commerce App',
        'interests': 'Reading, Coding',
        'github': 'github.com/vinay',
        'experience': [
            {
                'job_title': 'Developer',
                'company': 'Tech Co',
                'start_date': '2022',
                'end_date': '2024',
                'description': 'Worked on web applications'
            }
        ],
        'certifications': [],
        'languages': ['English', 'Hindi', 'Konkani'],
        'resume_html': '<html><body><h1>Test Resume</h1></body></html>'
    }
    
    try:
        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        
        # Insert test data
        c.execute("""
            INSERT INTO ocr_resume_data 
            (user_id, name, email, phone, location, title, about, skills, 
             education, experience, projects, interests, github, certifications, 
             languages, raw_text, resume_html) 
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            1,  # user_id (assuming user with id 1 exists)
            test_data['personal_info']['name'],
            test_data['personal_info']['email'],
            test_data['personal_info']['phone'],
            test_data['personal_info']['location'],
            test_data['professional']['title'],
            test_data['professional']['about'],
            json.dumps(test_data['skills']),
            test_data['education'],
            json.dumps(test_data['experience']),
            test_data['projects'],
            test_data['interests'],
            test_data['github'],
            json.dumps(test_data['certifications']),
            json.dumps(test_data['languages']),
            test_data.get('raw_text', ''),
            test_data['resume_html']
        ))
        
        conn.commit()
        resume_id = c.lastrowid
        conn.close()
        
        print(f"✅ Successfully saved to database!")
        print(f"📝 Resume ID: {resume_id}")
        print(f"👤 Name: {test_data['personal_info']['name']}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error saving to database: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    test_save_to_db()