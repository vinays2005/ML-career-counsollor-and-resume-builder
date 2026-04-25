"""
ULTRA-ADVANCED Tesseract OCR Service for Scanned PDFs
Multi-engine processing | Intelligent preprocessing | Context-aware correction
"""

import os
import logging
import re
import cv2
import pytesseract
from PIL import Image, ImageEnhance, ImageFilter
import tempfile
import subprocess
import numpy as np
from collections import Counter
import difflib

logger = logging.getLogger(__name__)


class TesseractService:
    """
    Advanced Tesseract OCR service with multiple preprocessing techniques
    Features:
    - Multiple image preprocessing pipelines
    - Adaptive thresholding
    - Deskewing
    - Noise reduction
    - Contrast enhancement
    - Multiple OCR engine modes
    - Context-aware text correction
    - Confidence scoring
    """

    def __init__(self, tesseract_path=None, poppler_path=None):
        """
        Initialize Tesseract OCR with advanced configuration
        """
        # Setup Tesseract with optimal path
        self._setup_tesseract(tesseract_path)

        # Setup Poppler path for PDF processing
        self.poppler_path = poppler_path or r'C:\poppler\Library\bin'

        # Common OCR corrections dictionary
        self.ocr_corrections = {
            # Character-level corrections
            '0': 'O', '1': 'l', '2': 'Z', '3': 'E', '4': 'A',
            '5': 'S', '6': 'G', '7': 'T', '8': 'B', '9': 'g',
            '@': 'a', '#': 'H', '$': 'S', '%': ' ',
            '€': 'E', '£': 'L', '§': 'S', '©': 'C',
            '®': 'R', '™': 'TM', '°': ' ', '·': '.',
            '•': '-', '…': '...', '∩': 'n', '∪': 'U',
            '∑': 'S', '∆': 'A', '√': 'V', '∞': '00',
            '[': 'I', ']': 'I', '{': '(', '}': ')',
            '|': 'I', '\\': '/', '`': "'", '´': "'",
        }

        # Common word corrections
        self.word_corrections = {
            'tesserac': 'tesseract',
            'ocr': 'OCR',
            'pytesserac': 'pytesseract',
            'tesseract': 'Tesseract',
            'opencv': 'OpenCV',
            'python': 'Python',
            'javascript': 'JavaScript',
            'html': 'HTML',
            'css': 'CSS',
            'sql': 'SQL',
            'mysql': 'MySQL',
            'postgresql': 'PostgreSQL',
            'mongodb': 'MongoDB',
            'github': 'GitHub',
            'gitlab': 'GitLab',
            'linkedin': 'LinkedIn',
            'gmail': 'Gmail',
            'yahoo': 'Yahoo',
            'hotmail': 'Hotmail',
            'outlook': 'Outlook',
        }

        # Verify installations
        self._verify_installations()

    def _setup_tesseract(self, tesseract_path):
        """Setup Tesseract with optimal configuration"""
        if tesseract_path:
            pytesseract.pytesseract.tesseract_cmd = tesseract_path
        else:
            common_paths = [
                r'C:\Program Files\Tesseract-OCR\tesseract.exe',
                r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe',
                r'/usr/bin/tesseract',
                r'/usr/local/bin/tesseract',
            ]
            for path in common_paths:
                if os.path.exists(path):
                    pytesseract.pytesseract.tesseract_cmd = path
                    break

    def _verify_installations(self):
        """Verify all required installations"""
        # Check Tesseract
        try:
            version = pytesseract.get_tesseract_version()
            logger.info(f"✅ Tesseract OK (version: {version})")

            # Get available languages
            languages = pytesseract.get_languages(config='')
            logger.info(f"📚 Available languages: {languages}")

        except Exception as e:
            logger.error(f"❌ Tesseract not found: {e}")
            logger.error(
                "Please install Tesseract from: https://github.com/UB-Mannheim/tesseract/wiki")
            raise

        # Check Poppler
        pdftoppm_path = os.path.join(self.poppler_path, 'pdftoppm.exe')
        if os.path.exists(pdftoppm_path):
            logger.info(f"✅ Poppler found at: {pdftoppm_path}")
            try:
                result = subprocess.run([pdftoppm_path, '-v'],
                                        capture_output=True,
                                        text=True)
                logger.info(f"✅ Poppler is working!")
            except Exception as e:
                logger.warning(f"⚠️ Poppler found but may not work: {e}")
        else:
            logger.warning("⚠️ Poppler not found. Scanned PDFs will not work.")

    def preprocess_image(self, image_path):
        """
        Advanced image preprocessing pipeline
        Returns multiple preprocessed versions for best results
        """
        # Read image
        image = cv2.imread(image_path)
        if image is None:
            # Try PIL as fallback
            pil_image = Image.open(image_path)
            image = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)

        preprocessed_versions = []

        # Version 1: Grayscale + Threshold
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        _, thresh1 = cv2.threshold(
            gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        preprocessed_versions.append(('otsu', thresh1))

        # Version 2: Adaptive Thresholding
        thresh2 = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                        cv2.THRESH_BINARY, 11, 2)
        preprocessed_versions.append(('adaptive', thresh2))

        # Version 3: Denoised
        denoised = cv2.fastNlMeansDenoising(gray, None, 10, 7, 21)
        preprocessed_versions.append(('denoised', denoised))

        # Version 4: Sharpened
        kernel = np.array([[-1, -1, -1],
                           [-1,  9, -1],
                           [-1, -1, -1]])
        sharpened = cv2.filter2D(gray, -1, kernel)
        preprocessed_versions.append(('sharpened', sharpened))

        # Version 5: High Contrast
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        contrast = clahe.apply(gray)
        preprocessed_versions.append(('contrast', contrast))

        # Version 6: Dilated/Eroded for thick text
        kernel = np.ones((2, 2), np.uint8)
        dilated = cv2.dilate(gray, kernel, iterations=1)
        preprocessed_versions.append(('dilated', dilated))

        # Deskew all versions
        deskewed_versions = []
        for name, img in preprocessed_versions:
            deskewed = self._deskew(img)
            deskewed_versions.append((f"{name}_deskewed", deskewed))

        return preprocessed_versions + deskewed_versions

    def _deskew(self, image):
        """Correct image skew"""
        coords = np.column_stack(np.where(image > 0))
        if len(coords) < 10:  # Not enough points to determine skew
            return image

        angle = cv2.minAreaRect(coords)[-1]
        if angle < -45:
            angle = 90 + angle
        if angle != 0:
            (h, w) = image.shape[:2]
            center = (w // 2, h // 2)
            M = cv2.getRotationMatrix2D(center, angle, 1.0)
            rotated = cv2.warpAffine(image, M, (w, h),
                                     flags=cv2.INTER_CUBIC,
                                     borderMode=cv2.BORDER_REPLICATE)
            return rotated
        return image

    def ensure_rgb(self, image):
        """Convert any image to RGB format for JPEG saving"""
        if image.mode == 'RGBA':
            # Create white background
            background = Image.new('RGB', image.size, (255, 255, 255))
            # Paste image using alpha as mask
            background.paste(image, mask=image.split()[3])
            return background
        elif image.mode != 'RGB':
            return image.convert('RGB')
        return image

    def extract_text_multiple_engines(self, image, configs):
        """
        Try multiple Tesseract engine configurations
        Returns best result based on confidence
        """
        results = []

        # Different OCR engine modes
        for config in configs:
            try:
                text = pytesseract.image_to_string(image, config=config)
                # Calculate rough confidence (proportion of readable text)
                words = text.split()
                if words:
                    # Simple confidence: proportion of words with reasonable length
                    valid_words = sum(1 for w in words if 2 < len(w) < 20)
                    confidence = valid_words / len(words)
                    results.append((text, confidence, config))
            except Exception:
                continue

        # Return best result
        if results:
            return max(results, key=lambda x: x[1])
        return ("", 0, "")

    def extract_text_from_image(self, image_path):
        """Extract text from image with tracking of best method"""
        try:
            logger.info(f"📄 Processing image: {image_path}")

            # Track all results with their methods
            all_results = []

            # Read image with OpenCV
            image = cv2.imread(image_path)

            if image is None:
                # Fall back to PIL if OpenCV fails
                image_pil = Image.open(image_path)
                image_pil = self.ensure_rgb(image_pil)  # Convert to RGB
                image = cv2.cvtColor(np.array(image_pil), cv2.COLOR_RGB2BGR)

            # Get multiple preprocessed versions
            preprocessed_versions = self.preprocess_image(image_path)

            # OCR Configurations to try
            ocr_configs = [
                r'--oem 3 --psm 3',  # Fully automatic
                r'--oem 3 --psm 4',  # Single column
                r'--oem 3 --psm 6',  # Uniform block
                r'--oem 3 --psm 11',  # Sparse text
            ]

            # Try each preprocessed version with multiple OCR configs
            for version_name, processed_img in preprocessed_versions:
                # Save temporarily
                temp_path = image_path + f'_{version_name}.jpg'
                cv2.imwrite(temp_path, processed_img)

                # Try different OCR configs
                for config in ocr_configs[:3]:
                    text, confidence, used_config = self.extract_text_multiple_engines(
                        processed_img, [config]
                    )
                    if text and len(text.strip()) > 20:
                        all_results.append({
                            'text': text,
                            'confidence': confidence,
                            'method': f'{version_name}_{used_config}',
                            'config': used_config
                        })

                # Clean up
                if os.path.exists(temp_path):
                    os.unlink(temp_path)

            # Also try with PIL enhancements
            try:
                pil_image = Image.open(image_path)
                pil_image = self.ensure_rgb(pil_image)

                enhancers = [
                    ('original', pil_image),
                    ('brightness', ImageEnhance.Brightness(pil_image).enhance(1.2)),
                    ('contrast', ImageEnhance.Contrast(pil_image).enhance(1.5)),
                    ('sharpness', ImageEnhance.Sharpness(pil_image).enhance(2.0)),
                ]

                for enh_name, enh_img in enhancers:
                    temp_path = image_path + f'_pil_{enh_name}.jpg'
                    enh_img = self.ensure_rgb(enh_img)
                    enh_img.save(temp_path, 'JPEG', quality=95)

                    img_cv = cv2.imread(temp_path)
                    if img_cv is not None:
                        gray = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)

                        for config in ocr_configs[:2]:
                            text, confidence, _ = self.extract_text_multiple_engines(gray, [
                                                                                     config])
                            if text and len(text.strip()) > 20:
                                all_results.append({
                                    'text': text,
                                    'confidence': confidence,
                                    'method': f'pil_{enh_name}_{config}',
                                    'config': config
                                })

                    if os.path.exists(temp_path):
                        os.unlink(temp_path)

            except Exception as e:
                logger.warning(f"⚠️ PIL enhancement failed: {e}")

            # Find the best result
            if all_results:
                all_results.sort(key=lambda x: x['confidence'], reverse=True)
                best_result = all_results[0]

                # PRINT THE WINNING METHOD
                print("\n" + "="*60)
                print(f"🏆 BEST OCR METHOD: {best_result['method']}")
                print(f"📊 Confidence Score: {best_result['confidence']:.2f}")
                print("="*60 + "\n")

                # Save all results for debugging
                debug_path = image_path + '_all_methods.txt'
                with open(debug_path, 'w', encoding='utf-8') as f:
                    f.write("=== ALL OCR METHODS RESULTS ===\n\n")
                    f.write(f"Total attempts: {len(all_results)}\n\n")
                    for i, result in enumerate(all_results[:10]):  # Top 10
                        f.write(
                            f"\n--- Method {i+1}: {result['method']} (Confidence: {result['confidence']:.2f}) ---\n")
                        f.write(f"Config: {result.get('config', 'N/A')}\n")
                        f.write("-" * 40 + "\n")
                        f.write(result['text'][:500])
                        f.write("\n" + "-"*50 + "\n")

                # Return the best result
                cleaned_text = self.intelligent_text_cleaning(
                    best_result['text'])

                return {
                    'success': True,
                    'text': cleaned_text,
                    'confidence': best_result['confidence'],
                    'best_method': best_result['method'],
                    'debug_file': debug_path,
                    'total_attempts': len(all_results)
                }

            return {'success': False, 'error': 'No text could be extracted'}

        except Exception as e:
            logger.error(f"❌ Image processing failed: {e}")
            import traceback
            traceback.print_exc()
            return {'success': False, 'error': str(e)}

    def intelligent_text_cleaning(self, text):
        """
        Advanced text cleaning with context awareness
        """
        # Split into lines
        lines = text.split('\n')
        cleaned_lines = []

        for line in lines:
            if not line.strip():
                cleaned_lines.append('')
                continue

            # Apply character-level corrections
            for wrong, correct in self.ocr_corrections.items():
                line = line.replace(wrong, correct)

            # Fix common OCR patterns
            line = re.sub(r'(\w)\s+(\w)', lambda m: m.group(1) + m.group(2)
                          if len(m.group(1)) == 1 and len(m.group(2)) == 1 else m.group(0), line)

            # Remove isolated single characters
            words = line.split()
            filtered_words = []
            for word in words:
                if len(word) == 1 and not word.isdigit():
                    continue
                filtered_words.append(word)

            line = ' '.join(filtered_words)

            # Apply word-level corrections
            words = line.split()
            corrected_words = []
            for word in words:
                # Check if word needs correction
                for wrong, correct in self.word_corrections.items():
                    if word.lower() == wrong.lower():
                        word = correct
                        break
                    elif word.lower().startswith(wrong.lower()):
                        # Partial match at start
                        rest = word[len(wrong):]
                        word = correct + rest
                corrected_words.append(word)

            line = ' '.join(corrected_words)

            # Fix common punctuation errors
            line = re.sub(r'\s+([.,!?;:])', r'\1', line)
            line = re.sub(r'([.,!?;:])\s*', r'\1 ', line)

            # Capitalize first letter of sentences
            sentences = re.split(r'([.!?] +)', line)
            for i in range(0, len(sentences), 2):
                if sentences[i]:
                    sentences[i] = sentences[i][0].upper() + sentences[i][1:]
            line = ''.join(sentences)

            cleaned_lines.append(line)

        # Join lines and fix multiple newlines
        cleaned_text = '\n'.join(cleaned_lines)
        cleaned_text = re.sub(r'\n\s*\n\s*\n', '\n\n', cleaned_text)

        return cleaned_text

    def extract_text_from_scanned_pdf(self, pdf_path):
        """
        Extract text from scanned PDF with advanced processing
        """
        try:
            from pdf2image import convert_from_path

            logger.info(f"📄 Processing scanned PDF: {pdf_path}")
            logger.info(f"🔧 Using poppler path: {self.poppler_path}")

            # Convert PDF to images with optimal settings
            convert_params = {
                'dpi': 300,
                'fmt': 'jpeg',
                'jpegopt': {'quality': 90},
                'thread_count': 4,
                'size': (None, None),
            }

            if os.path.exists(self.poppler_path):
                convert_params['poppler_path'] = self.poppler_path

            images = convert_from_path(pdf_path, **convert_params)

            all_text = []
            page_confidences = []
            total_pages = len(images)

            for page_num, image in enumerate(images, 1):
                logger.info(f"   Processing page {page_num}/{total_pages}")

                # Save temporarily with high quality
                with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as f:
                    temp_path = f.name
                    image.save(temp_path, 'JPEG', quality=95, dpi=(300, 300))

                # Extract text from this page
                result = self.extract_text_from_image(temp_path)

                # Clean up
                if os.path.exists(temp_path):
                    os.unlink(temp_path)

                if result['success']:
                    all_text.append(
                        f"--- Page {page_num} ---\n{result['text']}")
                    page_confidences.append(result.get('confidence', 0.5))

            if all_text:
                combined_text = '\n\n'.join(all_text)
                avg_confidence = sum(
                    page_confidences) / len(page_confidences) if page_confidences else 0.5

                # Save full text
                debug_path = pdf_path + '_full_text.txt'
                with open(debug_path, 'w', encoding='utf-8') as f:
                    f.write(f"=== PDF EXTRACTION SUMMARY ===\n")
                    f.write(f"Total pages: {total_pages}\n")
                    f.write(f"Average confidence: {avg_confidence:.2f}\n\n")
                    f.write(combined_text)

                logger.info(
                    f"✅ Extracted {len(combined_text)} chars from {total_pages} pages")
                logger.info(f"📊 Average confidence: {avg_confidence:.2f}")

                return {
                    'success': True,
                    'text': combined_text,
                    'pages': total_pages,
                    'confidence': avg_confidence,
                    'debug_file': debug_path
                }
            else:
                return {'success': False, 'error': 'No text could be extracted from any page'}

        except ImportError:
            return {'success': False, 'error': 'Install pdf2image: pip install pdf2image'}
        except Exception as e:
            logger.error(f"❌ PDF processing failed: {e}")
            return {'success': False, 'error': str(e)}

    def extract_text(self, file_path):
        """
        Extract text from any file with auto-detection
        """
        file_ext = os.path.splitext(file_path)[1].lower()

        logger.info(f"📁 Processing file: {file_path}")

        if use_advanced:
        from utils.advanced_ocr import AdvancedOCRService
        ocr = AdvancedOCRService(method=method)
        result = ocr.extract_text(file_path)
        ocr.cleanup()
        return result
        else:
        # Use your existing Tesseract implementation
        return self.extract_text_from_image(file_path) if not file_path.endswith('.pdf') else self.extract_text_from_scanned_pdf(file_path)

        else:
             file_ext == '.pdf':
            return self.extract_text_from_scanned_pdf(file_path)
        else:
            return self.extract_text_from_image(file_path)

    def batch_extract(self, file_paths):
        """
        Extract text from multiple files
        """
        results = []
        for file_path in file_paths:
            logger.info(f"🔄 Batch processing: {file_path}")
            result = self.extract_text(file_path)
            results.append({
                'file': file_path,
                'result': result
            })
        return results

    def get_ocr_statistics(self):
        """
        Get OCR engine statistics and capabilities
        """
        stats = {
            'tesseract_version': str(pytesseract.get_tesseract_version()),
            'languages': pytesseract.get_languages(config=''),
            'poppler_path': self.poppler_path,
            'poppler_exists': os.path.exists(self.poppler_path),
        }
        return stats
