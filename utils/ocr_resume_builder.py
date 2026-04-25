"""
OCR Resume Builder - Uses your existing resume templates
"""

import os
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class OCRResumeBuilder:
    """OCR Resume Builder that uses your existing HTML templates"""

    def __init__(self, templates_path=None):
        """
        Initialize with path to your template files

        Args:
            templates_path: Path to your resume_template folder
        """
        # Set the path to your templates
        if templates_path is None:
            # Default path relative to this file
            base_dir = Path(__file__).parent.parent
            self.templates_path = base_dir / 'templates' / 'resume_template'
        else:
            self.templates_path = Path(templates_path)

        # Debug print
        print(f"📁 Templates path: {self.templates_path}")
        print(f"✅ Templates exist: {self.templates_path.exists()}")

        # List available templates
        if self.templates_path.exists():
            files = list(self.templates_path.glob('*.html'))
            print(f"📄 Available templates: {[f.name for f in files]}")

        logger.info(
            f"✅ Resume Builder initialized with templates from: {self.templates_path}")

        # Map template names to your template files
        self.template_files = {
            'modern': 'template1.html',
            'classic': 'template2.html',
            'minimal': 'template3.html',
            'professional': 'template4.html',
            'template1': 'template1.html',
            'template2': 'template2.html',
            'template3': 'template3.html',
            'template4': 'template4.html',
            'template5': 'template5.html',
            'template6': 'template6.html',
            'template7': 'template7.html',
        }

    def load_template(self, template_name):
        """
        Load a template file

        Args:
            template_name: Name of the template (modern, classic, template1, etc.)

        Returns:
            Template content as string
        """
        try:
            # Get the filename
            filename = self.template_files.get(
                template_name.lower(), 'template1.html')
            template_path = self.templates_path / filename

            print(f"🔍 Looking for template at: {template_path}")

            if not template_path.exists():
                print(f"⚠️ Template not found: {filename}")
                return self._get_fallback_template()

            with open(template_path, 'r', encoding='utf-8') as f:
                content = f.read()
            print(f"✅ Loaded template: {filename} ({len(content)} chars)")
            return content

        except Exception as e:
            print(f"❌ Failed to load template: {e}")
            return self._get_fallback_template()

    def fill_template(self, template_content, data):
        """
        Fill template with extracted data (empty fields become blank)
        """
        try:
            filled = template_content

            # Personal Info - use empty string if missing
            filled = filled.replace('{{ name }}', data.get(
                'personal_info', {}).get('name', ''))
            filled = filled.replace('{{ email }}', data.get(
                'personal_info', {}).get('email', ''))
            filled = filled.replace('{{ phone }}', data.get(
                'personal_info', {}).get('phone', ''))
            filled = filled.replace('{{ location }}', data.get(
                'personal_info', {}).get('location', ''))

            # Professional
            filled = filled.replace('{{ title }}', data.get(
                'professional', {}).get('title', ''))
            filled = filled.replace('{{ about }}', data.get(
                'professional', {}).get('about', ''))

            # Skills
            skills = data.get('skills', [])
            skills_str = ', '.join(skills) if skills else ''
            filled = filled.replace('{{ skills }}', skills_str)

            # Education
            filled = filled.replace(
                '{{ education }}', data.get('education', ''))

            # Projects
            filled = filled.replace('{{ projects }}', data.get('projects', ''))

            # Interests
            filled = filled.replace(
                '{{ interests }}', data.get('interests', ''))

            # GitHub
            filled = filled.replace('{{ github }}', data.get('github', ''))

            # Experience
            experience_html = self._generate_experience_html(
                data.get('experience', []))
            filled = filled.replace('{{ experience }}', experience_html)

            # Individual experience fields
            if data.get('experience') and len(data['experience']) > 0:
                first_exp = data['experience'][0]
                filled = filled.replace(
                    '{{ job_title }}', first_exp.get('job_title', ''))
                filled = filled.replace(
                    '{{ company }}', first_exp.get('company', ''))
                filled = filled.replace(
                    '{{ start_date }}', first_exp.get('start_date', ''))
                filled = filled.replace(
                    '{{ end_date }}', first_exp.get('end_date', ''))
                filled = filled.replace(
                    '{{ job_duration }}', first_exp.get('job_duration', ''))
                filled = filled.replace(
                    '{{ experience_description }}', first_exp.get('description', ''))

            return filled

        except Exception as e:
            print(f"❌ Failed to fill template: {e}")
            return template_content

    def _generate_experience_html(self, experiences):
        """Generate HTML for multiple experience entries (empty if none)"""
        if not experiences:
            return ''

        try:
            html = '<div class="experience-list">'
            for exp in experiences:
                html += f'''
                <div class="experience-item">
                    <h3>{exp.get('job_title', '')}</h3>
                    <p class="company">{exp.get('company', '')}</p>
                    <p class="duration">{exp.get('start_date', '')} - {exp.get('end_date', '')}</p>
                    <p class="description">{exp.get('description', '')}</p>
                </div>
                '''
            html += '</div>'
            return html
        except Exception:
            return ''

    def _get_fallback_template(self):
        """Simple fallback template"""
        return """
        <!DOCTYPE html>
        <html>
        <head>
            <title>{{ name }} - Resume</title>
            <style>
                body { font-family: Arial, sans-serif; padding: 40px; }
                h1 { color: #333; }
                .section { margin: 20px 0; }
            </style>
        </head>
        <body>
            <h1>{{ name }}</h1>
            <p>{{ email }} | {{ phone }} | {{ location }}</p>
            <h2>Professional Title</h2>
            <p>{{ title }}</p>
            <h2>About</h2>
            <p>{{ about }}</p>
            <h2>Skills</h2>
            <p>{{ skills }}</p>
            <h2>Experience</h2>
            <div>{{ experience }}</div>
            <h2>Education</h2>
            <p>{{ education }}</p>
        </body>
        </html>
        """

    def build_resume(self, data, template='modern'):
        """Build resume from extracted data"""
        try:
            print(f"🚀 Building resume with template: {template}")

            template_content = self.load_template(template)
            print(f"📄 Template content length: {len(template_content)}")

            html = self.fill_template(template_content, data)
            print(f"✅ HTML generated - Length: {len(html)}")

            return {
                'success': True,
                'html': html,
                'data': data,
                'template': template
            }

        except Exception as e:
            print(f"❌ Resume building failed: {e}")
            import traceback
            traceback.print_exc()
            return {
                'success': False,
                'error': str(e),
                'html': '<h1>Error Building Resume</h1><p>Please try again.</p>',
                'data': data
            }
