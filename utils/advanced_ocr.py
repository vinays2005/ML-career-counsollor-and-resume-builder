"""
Unified Advanced OCR Service
Supports multiple OCR pipelines with graceful fallbacks
"""

import os
import cv2
import numpy as np
from pdf2image import convert_from_path
import tempfile
import logging

logger = logging.getLogger(__name__)


class AdvancedOCRService:
    """
    Advanced OCR service supporting multiple pipelines
    """
    
    def __init__(self, method='db_paddleocr', lang='en'):
        """
        Initialize OCR service with selected method
        
        Args:
            method: 'craft_easyocr', 'craft_tesseract', or 'db_paddleocr'
            lang: Language code (e.g., 'en', 'hi', 'zh')
        """
        self.method = method
        self.lang = lang
        self._init_ocr_engine()
    
    def _init_ocr_engine(self):
        """Initialize the selected OCR engine with error handling"""
        
        if self.method == 'craft_easyocr':
            try:
                from craft_text_detector import Craft
                import easyocr
                
                self.craft = Craft()
                self.reader = easyocr.Reader([self.lang])
                logger.info("✅ Initialized CRAFT + EasyOCR")
            except ImportError as e:
                logger.error(f"❌ Failed to initialize CRAFT + EasyOCR: {e}")
                raise ImportError(f"CRAFT or EasyOCR not installed: {e}")
                
        elif self.method == 'craft_tesseract':
            try:
                from craft_text_detector import Craft
                import pytesseract
                
                self.craft = Craft()
                # Set Tesseract path if needed
                # pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
                self.tesseract = pytesseract
                logger.info("✅ Initialized CRAFT + Tesseract")
            except ImportError as e:
                logger.error(f"❌ Failed to initialize CRAFT + Tesseract: {e}")
                raise ImportError(f"CRAFT or Tesseract not installed: {e}")
                
        elif self.method == 'db_paddleocr':
            try:
                from paddleocr import PaddleOCR
                self.ocr = PaddleOCR(lang=self.lang, use_angle_cls=True)
                logger.info("✅ Initialized DB + PaddleOCR")
            except ImportError as e:
                logger.error(f"❌ Failed to initialize PaddleOCR: {e}")
                raise ImportError(f"PaddleOCR not installed: {e}")
        
        else:
            raise ValueError(f"Unknown method: {self.method}")
    
    def convert_pdf_to_images(self, pdf_path, dpi=300):
        """Convert PDF to images with preprocessing"""
        try:
            images = convert_from_path(pdf_path, dpi=dpi)
            processed_images = []
            
            for image in images:
                # Convert to numpy array
                image_np = np.array(image)
                
                # Apply histogram equalization for better contrast
                lab = cv2.cvtColor(image_np, cv2.COLOR_RGB2LAB)
                lab[:, :, 0] = cv2.equalizeHist(lab[:, :, 0])
                enhanced = cv2.cvtColor(lab, cv2.COLOR_LAB2RGB)
                
                processed_images.append(enhanced)
            
            return processed_images
        except Exception as e:
            logger.error(f"❌ PDF conversion failed: {e}")
            raise
    
    def extract_text_craft_easyocr(self, image_path):
        """CRAFT detection + EasyOCR recognition"""
        try:
            # Load image
            image = cv2.imread(image_path)
            if image is None:
                return ""
            
            image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            
            # Detect text regions with CRAFT
            result = self.craft.detect_text(image_rgb)
            
            all_text = []
            for box in result.get('boxes', []):
                # Get bounding box
                x_coords = box[:, 0]
                y_coords = box[:, 1]
                x1, y1 = int(min(x_coords)), int(min(y_coords))
                x2, y2 = int(max(x_coords)), int(max(y_coords))
                
                # Ensure valid coordinates
                x1, y1 = max(0, x1), max(0, y1)
                x2, y2 = min(image_rgb.shape[1], x2), min(image_rgb.shape[0], y2)
                
                # Extract region
                if x2 > x1 and y2 > y1:
                    region = image_rgb[y1:y2, x1:x2]
                    
                    # Recognize text with EasyOCR
                    if region.size > 0:
                        text_result = self.reader.readtext(region)
                        for detection in text_result:
                            all_text.append(detection[1])
            
            return '\n'.join(all_text)
        except Exception as e:
            logger.error(f"❌ CRAFT+EasyOCR extraction failed: {e}")
            return ""
    
    def extract_text_craft_tesseract(self, image_path):
        """CRAFT detection + Tesseract recognition"""
        try:
            # Load image
            image = cv2.imread(image_path)
            if image is None:
                return ""
            
            image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            
            # Detect text regions with CRAFT
            result = self.craft.detect_text(image_rgb)
            
            all_text = []
            for box in result.get('boxes', []):
                # Get bounding box
                x_coords = box[:, 0]
                y_coords = box[:, 1]
                x1, y1 = int(min(x_coords)), int(min(y_coords))
                x2, y2 = int(max(x_coords)), int(max(y_coords))
                
                # Ensure valid coordinates
                x1, y1 = max(0, x1), max(0, y1)
                x2, y2 = min(image_rgb.shape[1], x2), min(image_rgb.shape[0], y2)
                
                # Extract region
                if x2 > x1 and y2 > y1:
                    region = image_rgb[y1:y2, x1:x2]
                    
                    # Recognize text with Tesseract
                    if region.size > 0:
                        text = self.tesseract.image_to_string(region, config='--psm 6')
                        if text.strip():
                            all_text.append(text.strip())
            
            return '\n'.join(all_text)
        except Exception as e:
            logger.error(f"❌ CRAFT+Tesseract extraction failed: {e}")
            return ""
    
    def extract_text_db_paddleocr(self, image_path):
        """DB detection + PaddleOCR recognition"""
        try:
            result = self.ocr.ocr(image_path)
            
            if not result or not result[0]:
                return ""
            
            all_text = []
            for line in result[0]:
                text = line[1][0]  # line[1][0] contains the recognized text
                confidence = line[1][1]  # Confidence score
                if confidence > 0.5:  # Only include confident detections
                    all_text.append(text)
            
            return '\n'.join(all_text)
        except Exception as e:
            logger.error(f"❌ PaddleOCR extraction failed: {e}")
            return ""
    
    def extract_text(self, file_path):
        """
        Main entry point - extracts text using selected method
        """
        try:
            # Check if file exists
            if not os.path.exists(file_path):
                return {'success': False, 'error': f'File not found: {file_path}'}
            
            logger.info(f"📄 Processing: {file_path}")
            
            # Check file extension
            file_ext = os.path.splitext(file_path)[1].lower()
            valid_extensions = ['.pdf', '.jpg', '.jpeg', '.png', '.bmp']
            
            if file_ext not in valid_extensions:
                return {
                    'success': False,
                    'error': f'Unsupported file type: {file_ext}. Supported: {valid_extensions}'
                }
            
            # Convert PDF to image if needed
            if file_ext == '.pdf':
                # Convert PDF to images
                images = self.convert_pdf_to_images(file_path)
                all_text = []
                
                for i, image in enumerate(images, 1):
                    # Save temp image
                    with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as f:
                        temp_path = f.name
                        cv2.imwrite(temp_path, cv2.cvtColor(image, cv2.COLOR_RGB2BGR))
                    
                    # Extract text based on method
                    if self.method == 'craft_easyocr':
                        text = self.extract_text_craft_easyocr(temp_path)
                    elif self.method == 'craft_tesseract':
                        text = self.extract_text_craft_tesseract(temp_path)
                    elif self.method == 'db_paddleocr':
                        text = self.extract_text_db_paddleocr(temp_path)
                    else:
                        text = ''
                    
                    if text.strip():
                        all_text.append(f"--- Page {i} ---\n{text}")
                    
                    # Clean up
                    try:
                        os.unlink(temp_path)
                    except:
                        pass
                
                return {
                    'success': True,
                    'text': '\n\n'.join(all_text),
                    'method': self.method,
                    'pages': len(images)
                }
            
            else:
                # Image file
                if self.method == 'craft_easyocr':
                    text = self.extract_text_craft_easyocr(file_path)
                elif self.method == 'craft_tesseract':
                    text = self.extract_text_craft_tesseract(file_path)
                elif self.method == 'db_paddleocr':
                    text = self.extract_text_db_paddleocr(file_path)
                else:
                    text = ''
                
                return {
                    'success': True,
                    'text': text,
                    'method': self.method
                }
        
        except Exception as e:
            logger.error(f"❌ Extraction failed: {e}")
            import traceback
            traceback.print_exc()
            return {'success': False, 'error': str(e)}
    
    def cleanup(self):
        """Clean up resources"""
        if hasattr(self, 'craft') and self.craft:
            self.craft = None
    
  

def get_best_ocr_method(file_path, test_methods=None):
    """
    Test multiple OCR methods and return the best result
    """
    if test_methods is None:
        test_methods = ['db_paddleocr']  # Start with PaddleOCR since it's working
    
    results = []
    
    for method in test_methods:
        try:
            print(f"🔄 Testing method: {method}")
            ocr = AdvancedOCRService(method=method)
            result = ocr.extract_text(file_path)
            ocr.cleanup()
            
            if result['success']:
                # Simple quality metric: number of words extracted
                word_count = len(result['text'].split())
                results.append({
                    'method': method,
                    'word_count': word_count,
                    'text': result['text']
                })
                print(f"   ✅ Extracted {word_count} words")
            else:
                print(f"   ❌ Failed: {result.get('error')}")
        except Exception as e:
            print(f"   ❌ Error: {e}")
    
    # Return best result (most words extracted)
    if results:
        best = max(results, key=lambda x: x['word_count'])
        print(f"\n🏆 Best method: {best['method']} ({best['word_count']} words)")
        return best
    
    return None