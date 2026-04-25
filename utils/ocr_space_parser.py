"""
OCR Space Resume Parser - Enhanced for Indian Resumes
"""

import re
import logging
import json

logger = logging.getLogger(__name__)


class OCRSpaceResumeParser:
    """Parse OCR extracted text into structured resume data"""

    def __init__(self):
        logger.info("✅ OCR Resume Parser initialized")

    def parse(self, text):
        """
        Parse extracted text into structured resume data
        """
        data = {
            'name': '',
            'email': '',
            'phone': '',
            'location': '',
            'photo': '',
            'title': '',
            'about': '',
            'skills': [],
            'education': '',
            'projects': '',
            'interests': '',
            'github': '',
            'job_title': '',
            'job_duration': '',
            'experience': '',
            'experiences': []  # For multiple experiences
        }

        if not text:
            return data

        try:
            lines = text.split('\n')
            text_lower = text.lower()

            print("\n" + "="*60)
            print("🔍 PARSING RESUME TEXT")
            print("="*60)

            # ===== NAME =====
            for line in lines[:10]:
                line = line.strip()
                clean_line = re.sub(r'[^a-zA-Z\s]', ' ', line)
                words = clean_line.split()
                if 2 <= len(words) <= 3:
                    if all(w and w[0].isupper() for w in words):
                        data['name'] = ' '.join(words)
                        print(f"👤 Found name: {data['name']}")
                        break

            # ===== EMAIL =====
            email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
            emails = re.findall(email_pattern, text)
            if emails:
                data['email'] = emails[0]
                print(f"📧 Found email: {data['email']}")

            # ===== PHONE =====
            phone_pattern = r'(\+91|0)?[\s-]?(\d{10})'
            phones = re.findall(phone_pattern, text.replace(' ', ''))
            if phones:
                phone = phones[0][1] if isinstance(
                    phones[0], tuple) else phones[0]
                data['phone'] = phone
                print(f"📞 Found phone: {data['phone']}")

            # ===== LOCATION =====
            indian_cities = ['goa', 'mumbai', 'delhi', 'bangalore', 'pune',
                             'chennai', 'kolkata', 'hyderabad', 'ahmedabad']
            for city in indian_cities:
                if city in text_lower:
                    data['location'] = city.title()
                    print(f"📍 Found location: {data['location']}")
                    break

            # ===== TITLE =====
            title_patterns = [
                r'(software|web|full[\s-]*stack|frontend|backend)\s*(developer|engineer)',
                r'(data|business|system)\s*(analyst|scientist)',
                r'(project|product)\s*manager',
                r'app\s*dev',
                r'developer',
                r'engineer'
            ]
            for pattern in title_patterns:
                match = re.search(pattern, text_lower)
                if match:
                    data['title'] = match.group(0).title()
                    print(f"💼 Found title: {data['title']}")
                    break

            # ===== ABOUT =====
            about_patterns = [
                r'(?:about|summary|profile)[:\s]*([^\n]{20,})',
                r'ABOUT\s*ME\s*([^\n]+)'
            ]
            for pattern in about_patterns:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    data['about'] = match.group(1).strip()
                    print(f"📝 Found about: {data['about'][:50]}...")
                    break

            # ===== SKILLS =====
            skill_section = re.search(
                r'SKILLS\s*[-]*\s*([^\n]+)', text, re.IGNORECASE)
            if skill_section:
                skills_text = skill_section.group(1)
                skills = re.split(r'[,•\-|]', skills_text)
                data['skills'] = [s.strip()
                                  for s in skills if s.strip() and len(s) > 1]
                print(f"🔧 Found skills: {data['skills']}")

            # ===== EDUCATION =====
            edu_section = re.search(
                r'EDUCATION\s*[-]*\s*([^\n]+)', text, re.IGNORECASE)
            if edu_section:
                data['education'] = edu_section.group(1).strip()
                print(f"🎓 Found education: {data['education'][:50]}...")

            # ===== PROJECTS =====
            proj_section = re.search(
                r'PROJECTS\s*[-]*\s*([^\n]+)', text, re.IGNORECASE)
            if proj_section:
                data['projects'] = proj_section.group(1).strip()
                print(f"📁 Found projects: {data['projects']}")

            # ===== EXPERIENCES (Multiple) =====
            exp_section = re.search(r'EXPERIENCE\s*[-]*\s*(.*?)(?=SKILLS|EDUCATION|PROJECTS|$)',
                                    text, re.IGNORECASE | re.DOTALL)
            if exp_section:
                exp_text = exp_section.group(1)
                exp_lines = exp_text.strip().split('\n')
                experiences = []
                current_exp = {}

                for line in exp_lines:
                    line = line.strip()
                    if not line:
                        if current_exp:
                            experiences.append(current_exp)
                            current_exp = {}
                        continue

                    # Check for date pattern
                    date_match = re.search(
                        r'(\d{4})\s*[-–]\s*(\d{4}|present|current)', line, re.IGNORECASE)
                    if date_match:
                        if current_exp:
                            experiences.append(current_exp)
                        current_exp = {
                            'job_title': '',
                            'company': '',
                            'start_date': date_match.group(1),
                            'end_date': date_match.group(2),
                            'job_duration': f"{date_match.group(1)} - {date_match.group(2)}",
                            'description': ''
                        }
                    elif current_exp:
                        if not current_exp['job_title']:
                            current_exp['job_title'] = line
                        elif ' at ' in line.lower():
                            company_match = re.search(
                                r'at\s*(.+)', line, re.IGNORECASE)
                            if company_match:
                                current_exp['company'] = company_match.group(
                                    1).strip()
                        else:
                            if current_exp['description']:
                                current_exp['description'] += ' ' + line
                            else:
                                current_exp['description'] = line
                    else:
                        current_exp = {
                            'job_title': line,
                            'company': '',
                            'start_date': '',
                            'end_date': '',
                            'job_duration': '',
                            'description': ''
                        }

                if current_exp:
                    experiences.append(current_exp)

                data['experiences'] = experiences

                # Also set single experience fields for backward compatibility
                if experiences:
                    first_exp = experiences[0]
                    data['job_title'] = first_exp.get('job_title', '')
                    data['job_duration'] = first_exp.get('job_duration', '')
                    data['experience'] = first_exp.get('description', '')

                print(f"💼 Found {len(data['experiences'])} experience entries")

            # ===== GITHUB =====
            github_match = re.search(
                r'github\.com/[^\s]+', text, re.IGNORECASE)
            if github_match:
                data['github'] = github_match.group(0)
                print(f"🔗 Found GitHub: {data['github']}")

            # ===== INTERESTS =====
            interests_section = re.search(
                r'INTERESTS\s*[-]*\s*([^\n]+)', text, re.IGNORECASE)
            if interests_section:
                data['interests'] = interests_section.group(1).strip()
                print(f"🎯 Found interests: {data['interests']}")

            print("\n" + "="*60)
            print("📊 EXTRACTION SUMMARY:")
            print(f"   Name: {data['name'] or 'NOT FOUND'}")
            print(f"   Email: {data['email'] or 'NOT FOUND'}")
            print(f"   Phone: {data['phone'] or 'NOT FOUND'}")
            print(f"   Location: {data['location'] or 'NOT FOUND'}")
            print(f"   Title: {data['title'] or 'NOT FOUND'}")
            print(f"   Skills: {len(data['skills'])} found")
            print(f"   Experiences: {len(data['experiences'])} found")
            print("="*60)

        except Exception as e:
            print(f"❌ Error in parse method: {e}")
            import traceback
            traceback.print_exc()

        return data
