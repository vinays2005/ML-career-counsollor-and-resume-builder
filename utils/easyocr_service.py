"""
EasyOCR Service for Resume Text Extraction
"""

import os
import logging
import easyocr
import cv2
import numpy as np
from pdf2image import convert_from_path
import tempfile

logger = logging.getLogger(__name__)


class EasyOCRService:
    """EasyOCR-based text extraction service"""
    
    def __init__(self, poppler_path=None):
        """
        Initialize EasyOCR reader
        
        Args:
            poppler_path: Path to poppler bin folder for PDF conversion
        """
        self.poppler_path = poppler_path or r'C:\poppler\Library\bin'
        
        # Initialize EasyOCR
        try:
            self.reader = easyocr.Reader(['en'])
            logger.info("✅ EasyOCR initialized successfully")
        except Exception as e:
            logger.error(f"❌ Failed to initialize EasyOCR: {e}")
            raise
    
    def preprocess_image(self, image):
        """Preprocess image for better OCR results"""
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image
        
        _, thresh = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY)
        denoised = cv2.medianBlur(thresh, 1)
        return denoised
    
    def extract_text_from_image(self, image_path):
        """Extract text from image using EasyOCR"""
        try:
            logger.info(f"📄 Processing image: {image_path}")
            
            image = cv2.imread(image_path)
            
            if image is None:
                from PIL import Image
                image_pil = Image.open(image_path)
                if image_pil.mode == 'RGBA':
                    rgb_image = Image.new('RGB', image_pil.size, (255, 255, 255))
                    rgb_image.paste(image_pil, mask=image_pil.split()[3])
                    image_pil = rgb_image
                image = cv2.cvtColor(np.array(image_pil), cv2.COLOR_RGB2BGR)
            
            processed = self.preprocess_image(image)
            results = self.reader.readtext(processed)
            
            extracted_lines = [detection[1] for detection in results]
            extracted_text = '\n'.join(extracted_lines)
            
            debug_path = image_path + '_easyocr.txt'
            with open(debug_path, 'w', encoding='utf-8') as f:
                f.write(extracted_text)
            
            logger.info(f"✅ Extracted {len(extracted_text)} chars")
            
            return {
                'success': True,
                'text': extracted_text,
                'debug_file': debug_path
            }
            
        except Exception as e:
            logger.error(f"❌ Image processing failed: {e}")
            return {'success': False, 'error': str(e)}
    
    def extract_text_from_pdf(self, pdf_path):
        """Extract text from PDF by converting pages to images"""
        try:
            logger.info(f"📄 Processing PDF: {pdf_path}")
            
            if os.path.exists(self.poppler_path):
                images = convert_from_path(pdf_path, dpi=300, poppler_path=self.poppler_path)
            else:
                images = convert_from_path(pdf_path, dpi=300)
            
            all_text = []
            for page_num, image in enumerate(images, 1):
                logger.info(f"   Processing page {page_num}/{len(images)}")
                
                with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as f:
                    temp_path = f.name
                    image.save(temp_path, 'JPEG', quality=95)
                
                result = self.extract_text_from_image(temp_path)
                
                if os.path.exists(temp_path):
                    os.unlink(temp_path)
                
                if result['success']:
                    all_text.append(f"--- Page {page_num} ---\n{result['text']}")
            
            if all_text:
                combined_text = '\n\n'.join(all_text)
                debug_path = pdf_path + '_full_text.txt'
                with open(debug_path, 'w', encoding='utf-8') as f:
                    f.write(combined_text)
                
                return {
                    'success': True,
                    'text': combined_text,
                    'pages': len(images),
                    'debug_file': debug_path
                }
            else:
                return {'success': False, 'error': 'No text extracted'}
            
        except ImportError:
            return {'success': False, 'error': 'Install pdf2image: pip install pdf2image'}
        except Exception as e:
            logger.error(f"❌ PDF processing failed: {e}")
            return {'success': False, 'error': str(e)}
    
    def extract_text(self, file_path):
        """Extract text from any file (image or PDF)"""
        file_ext = os.path.splitext(file_path)[1].lower()
        
        if file_ext == '.pdf':
            return self.extract_text_from_pdf(file_path)
        else:
            return self.extract_text_from_image(file_path)