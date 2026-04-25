import sqlite3

def add_resume_html_column():
    """Add resume_html column to ocr_resume_data table if it doesn't exist"""
    
    print("="*60)
    print("🔧 ADDING resume_html COLUMN")
    print("="*60)
    
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    
    try:
        # Check if column exists
        cursor.execute("PRAGMA table_info(ocr_resume_data)")
        columns = [col[1] for col in cursor.fetchall()]
        
        if 'resume_html' not in columns:
            print("📝 Adding 'resume_html' column...")
            cursor.execute("ALTER TABLE ocr_resume_data ADD COLUMN resume_html TEXT")
            conn.commit()
            print("✅ Column 'resume_html' added successfully!")
        else:
            print("✅ Column 'resume_html' already exists!")
        
        # Also check for other missing columns
        required_columns = {
            'raw_text': 'TEXT',
            'created_at': 'TIMESTAMP',
            'updated_at': 'TIMESTAMP'
        }
        
        for col_name, col_type in required_columns.items():
            if col_name not in columns:
                print(f"📝 Adding '{col_name}' column...")
                cursor.execute(f"ALTER TABLE ocr_resume_data ADD COLUMN {col_name} {col_type}")
                conn.commit()
                print(f"✅ Column '{col_name}' added successfully!")
        
        # Show final table structure
        print("\n📊 Updated table structure:")
        cursor.execute("PRAGMA table_info(ocr_resume_data)")
        for col in cursor.fetchall():
            print(f"   - {col[1]} ({col[2]})")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
    
    conn.close()
    print("\n" + "="*60)
    print("✅ Update complete!")
    print("="*60)

if __name__ == "__main__":
    add_resume_html_column()