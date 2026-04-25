"""
Google Cloud Vision API service for resume text extraction
Using native Google Vision PDF support (no poppler needed)
"""

import io
import os
import json
import logging
from google.cloud import vision
from google.cloud.vision_v1 import types
import re

logger = logging.getLogger(__name__)


class GoogleVisionService:
    """Google Cloud Vision API service for extracting text from images and PDFs"""

    def __init__(self, credentials_path=None):
        """
        Initialize Google Vision client

        Args:
            credentials_path: Path to Google service account JSON key file
        """
        try:
            if credentials_path and os.path.exists(credentials_path):
                self.client = vision.ImageAnnotatorClient.from_service_account_json(
                    credentials_path)
                logger.info(
                    f"✅ Google Vision initialized with credentials: {credentials_path}")
            else:
                # Try default credentials
                self.client = vision.ImageAnnotatorClient()
                logger.info(
                    "✅ Google Vision initialized with default credentials")
        except Exception as e:
            logger.error(f"❌ Failed to initialize Google Vision: {e}")
            raise

    def extract_text_from_image(self, image_path):
        """
        Extract text from image using Google Vision API

        Args:
            image_path: Path to the image file

        Returns:
            Dictionary with extracted text and metadata
        """
        try:
            logger.info(f"📄 Processing image: {image_path}")

            # Read image file
            with io.open(image_path, 'rb') as image_file:
                content = image_file.read()

            # Create image object
            image = vision.Image(content=content)

            # Perform text detection
            response = self.client.text_detection(image=image)

            if response.error.message:
                logger.error(
                    f"❌ Google Vision error: {response.error.message}")
                return {
                    'success': False,
                    'error': response.error.message
                }

            # Extract text
            texts = response.text_annotations
            if texts:
                extracted_text = texts[0].description

                # Save raw text for debugging
                debug_path = image_path + '_google.txt'
                with open(debug_path, 'w', encoding='utf-8') as f:
                    f.write(extracted_text)

                logger.info(f"✅ Extracted {len(extracted_text)} characters")

                return {
                    'success': True,
                    'text': extracted_text,
                    'debug_file': debug_path
                }
            else:
                return {
                    'success': False,
                    'error': 'No text detected in image'
                }

        except Exception as e:
            logger.error(f"❌ Processing failed: {e}")
            return {'success': False, 'error': str(e)}

    def extract_text_from_pdf(self, pdf_path):
        """
        Extract text from PDF using Google Vision's native PDF support
        No poppler required!

        Args:
            pdf_path: Path to the PDF file

        Returns:
            Dictionary with extracted text and metadata
        """
        try:
            logger.info(
                f"📄 Processing PDF with Google Vision native support: {pdf_path}")

            # Read the PDF file
            with io.open(pdf_path, 'rb') as pdf_file:
                pdf_content = pdf_file.read()

            # Store PDF in Google Cloud Storage (required for async batch annotate)
            # For simplicity, we'll use the inline PDF feature
            input_config = vision.InputConfig(
                content=pdf_content,
                mime_type='application/pdf'
            )

            # Configure the feature to extract text
            feature = vision.Feature(
                type_=vision.Feature.Type.DOCUMENT_TEXT_DETECTION
            )

            # Create the request
            request = vision.AsyncBatchAnnotateFilesRequest(
                requests=[{
                    'input_config': input_config,
                    'features': [feature]
                }]
            )

            # Start the async operation
            operation = self.client.async_batch_annotate_files(request)
            logger.info("⏳ Waiting for PDF processing to complete...")

            # Wait for operation to complete
            response = operation.result(timeout=300)  # 5 minute timeout

            # Process the response
            all_text = []

            # The response contains output_config with the results
            for response in response.responses:
                if response.error.message:
                    logger.error(
                        f"❌ Error processing page: {response.error.message}")
                    continue

                # Get the annotation results
                if response.full_text_annotation:
                    text = response.full_text_annotation.text
                    all_text.append(text)

            if all_text:
                combined_text = '\n\n'.join(all_text)

                # Save raw text for debugging
                debug_path = pdf_path + '_google.txt'
                with open(debug_path, 'w', encoding='utf-8') as f:
                    f.write(combined_text)

                logger.info(
                    f"✅ Extracted {len(combined_text)} characters from PDF")

                return {
                    'success': True,
                    'text': combined_text,
                    'debug_file': debug_path
                }
            else:
                return {
                    'success': False,
                    'error': 'No text could be extracted from PDF'
                }

        except Exception as e:
            logger.error(f"❌ PDF processing failed: {e}")
            # Fallback to simple method for debugging
            return self.extract_text_from_pdf_simple(pdf_path)

    def extract_text_from_pdf_simple(self, pdf_path):
        """
        Simplified PDF text extraction using PyPDF2 (fallback method)
        """
        try:
            import PyPDF2

            logger.info(f"📄 Trying PyPDF2 fallback: {pdf_path}")

            with open(pdf_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                all_text = []

                for page_num in range(len(reader.pages)):
                    page = reader.pages[page_num]
                    text = page.extract_text()
                    if text and text.strip():
                        all_text.append(
                            f"--- Page {page_num + 1} ---\n{text.strip()}")

                if all_text:
                    combined_text = '\n\n'.join(all_text)

                    debug_path = pdf_path + '_google.txt'
                    with open(debug_path, 'w', encoding='utf-8') as f:
                        f.write(combined_text)

                    return {
                        'success': True,
                        'text': combined_text,
                        'method': 'pypdf2',
                        'debug_file': debug_path
                    }
                else:
                    return {'success': False, 'error': 'No text extracted with PyPDF2'}

        except ImportError:
            return {'success': False, 'error': 'PyPDF2 not installed. Run: pip install PyPDF2'}
        except Exception as e:
            return {'success': False, 'error': str(e)}

    def extract_text(self, file_path):
        """
        Extract text from file (auto-detect if image or PDF)

        Args:
            file_path: Path to the file

        Returns:
            Dictionary with extracted text and metadata
        """
        file_ext = os.path.splitext(file_path)[1].lower()

        if file_ext == '.pdf':
            # Try native Google Vision PDF support first
            result = self.extract_text_from_pdf(file_path)

            # If native method fails, try PyPDF2
            if not result['success']:
                logger.info(
                    "⚠️ Native PDF method failed, trying PyPDF2 fallback...")
                result = self.extract_text_from_pdf_simple(file_path)

            return result
        else:
            return self.extract_text_from_image(file_path)
