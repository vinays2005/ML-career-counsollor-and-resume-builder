import requests
import json
import os
import logging
from werkzeug.utils import secure_filename
import time

logger = logging.getLogger(__name__)

class OCRSpaceService:
    """OCR.space API service for extracting text from images and PDFs"""
    
    def __init__(self, api_key, api_url="https://api.ocr.space/parse/image"):
        self.api_key = api_key
        self.api_url = api_url
        logger.info("✅ OCR.space service initialized")
    
    def extract_text(self, file_path, language='eng', is_overlay_required=False, 
                    detect_orientation=True, scale=True, is_table=False, 
                    ocr_engine=2):
        """
        Extract text from image/PDF using OCR.space API
        
        Args:
            file_path: Path to the file
            language: Language code (eng, ara, etc.)
            is_overlay_required: Whether to return overlay data
            detect_orientation: Auto-rotate image
            scale: Scale image for better OCR
            is_table: Enable table recognition
            ocr_engine: 1=OCR Engine 1, 2=OCR Engine 2 (better for complex layouts)
        
        Returns:
            Dictionary with extracted text and metadata
        """
        try:
            logger.info(f"📄 Sending file to OCR.space: {file_path}")
            
            # Check if file exists
            if not os.path.exists(file_path):
                raise FileNotFoundError(f"File not found: {file_path}")
            
            # Prepare the file for upload
            filename = os.path.basename(file_path)
            
            # Open file in binary mode
            with open(file_path, 'rb') as f:
                files = {
                    'file': (filename, f, self._get_mime_type(file_path))
                }
                
                # Prepare payload
                payload = {
                    'apikey': self.api_key,
                    'language': language,
                    'isOverlayRequired': is_overlay_required,
                    'detectOrientation': detect_orientation,
                    'scale': scale,
                    'isTable': is_table,
                    'OCREngine': ocr_engine,
                }
                
                # Make API request
                response = requests.post(
                    self.api_url,
                    data=payload,
                    files=files,
                    timeout=60  # 60 second timeout
                )
                
                # Check if request was successful
                response.raise_for_status()
                
                # Parse response
                result = response.json()
                
                # Check if OCR was successful
                if result.get('IsErroredOnProcessing'):
                    error_message = result.get('ErrorMessage', ['Unknown error'])[0]
                    logger.error(f"❌ OCR.space error: {error_message}")
                    return {
                        'success': False,
                        'error': error_message,
                        'raw_response': result
                    }
                
                # Extract parsed text
                parsed_results = result.get('ParsedResults', [])
                if parsed_results:
                    parsed_text = parsed_results[0].get('ParsedText', '')
                    
                    # Also get overlay if requested
                    overlay_text = None
                    if is_overlay_required and 'FileParseExitCode' in parsed_results[0]:
                        overlay_text = parsed_results[0].get('Overlay', {})
                    
                    logger.info(f"✅ OCR.space extracted {len(parsed_text)} characters")
                    
                    # Save raw text to file for debugging
                    debug_path = file_path + '_ocrspace.txt'
                    with open(debug_path, 'w', encoding='utf-8') as f:
                        f.write(parsed_text)
                    
                    return {
                        'success': True,
                        'text': parsed_text,
                        'overlay': overlay_text,
                        'raw_response': result,
                        'debug_file': debug_path
                    }
                else:
                    logger.error("❌ No parsed results in OCR.space response")
                    return {
                        'success': False,
                        'error': 'No parsed results',
                        'raw_response': result
                    }
                    
        except requests.exceptions.RequestException as e:
            logger.error(f"❌ OCR.space request failed: {e}")
            return {'success': False, 'error': str(e)}
        except Exception as e:
            logger.error(f"❌ OCR.space processing failed: {e}")
            return {'success': False, 'error': str(e)}
    
    def _get_mime_type(self, file_path):
        """Get MIME type based on file extension"""
        ext = os.path.splitext(file_path)[1].lower()
        mime_types = {
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.png': 'image/png',
            '.gif': 'image/gif',
            '.bmp': 'image/bmp',
            '.tiff': 'image/tiff',
            '.pdf': 'application/pdf'
        }
        return mime_types.get(ext, 'application/octet-stream')
    
    def extract_text_from_url(self, image_url, language='eng'):
        """
        Extract text from a publicly accessible URL
        """
        try:
            payload = {
                'apikey': self.api_key,
                'url': image_url,
                'language': language,
                'isOverlayRequired': False,
                'detectOrientation': True,
                'scale': True,
                'OCREngine': 2
            }
            
            response = requests.post(self.api_url, data=payload, timeout=60)
            response.raise_for_status()
            result = response.json()
            
            if result.get('IsErroredOnProcessing'):
                return {
                    'success': False,
                    'error': result.get('ErrorMessage', ['Unknown error'])[0]
                }
            
            parsed_results = result.get('ParsedResults', [])
            if parsed_results:
                return {
                    'success': True,
                    'text': parsed_results[0].get('ParsedText', '')
                }
            
        except Exception as e:
            return {'success': False, 'error': str(e)}