import logging
import pymupdf

logger = logging.getLogger(__name__)


class PDFExtractionError(Exception):
    """Raised when a PDF cannot yield usable study text."""


def validate_pdf_header(uploaded_file):
    """Verify file starts with the %PDF- magic bytes without trusting filename alone."""
    pos = uploaded_file.tell()
    try:
        uploaded_file.seek(0)
        header = uploaded_file.read(5)
    finally:
        uploaded_file.seek(pos)

    if header != b'%PDF-':
        raise ValueError('Invalid file content. Please upload a valid PDF file.')


def extract_pdf_text(material):
    """
    Extract text from a Material's PDF file using PyMuPDF.
    Updates processing_status, page_count, extracted_text, and error_message.
    """
    material.processing_status = material.STATUS_PROCESSING
    material.error_message = ''
    material.save(update_fields=['processing_status', 'error_message', 'updated_at'])

    try:
        file_path = material.file.path
        doc = pymupdf.open(file_path)
    except Exception as exc:
        logger.warning('Corrupt or unreadable PDF for material %s: %s', material.id, type(exc).__name__)
        material.processing_status = material.STATUS_FAILED
        material.error_message = 'The uploaded PDF appears to be corrupt or unreadable.'
        material.save(update_fields=['processing_status', 'error_message', 'updated_at'])
        return material

    try:
        if doc.is_encrypted:
            material.processing_status = material.STATUS_FAILED
            material.error_message = (
                'This PDF is password-protected or encrypted. Please upload an unencrypted PDF.'
            )
            material.save(update_fields=['processing_status', 'error_message', 'updated_at'])
            return material

        page_count = len(doc)
        if page_count == 0:
            material.processing_status = material.STATUS_FAILED
            material.error_message = 'The uploaded PDF has no pages.'
            material.save(update_fields=['processing_status', 'error_message', 'updated_at'])
            return material

        extracted_pages = []
        for page in doc:
            text = page.get_text('text') or ''
            cleaned = text.strip()
            if cleaned:
                extracted_pages.append(cleaned)

        full_text = '\n\n'.join(extracted_pages).strip()
        material.page_count = page_count

        if not full_text:
            material.processing_status = material.STATUS_FAILED
            material.extracted_text = ''
            material.error_message = (
                'No extractable text was found in this PDF. '
                'Scanned or image-only PDFs are not supported in this version.'
            )
            material.save(
                update_fields=['page_count', 'extracted_text', 'processing_status', 'error_message', 'updated_at']
            )
            return material

        material.extracted_text = full_text
        material.processing_status = material.STATUS_PROCESSED
        material.error_message = ''
        material.save(
            update_fields=['page_count', 'extracted_text', 'processing_status', 'error_message', 'updated_at']
        )
        return material
    except Exception as exc:
        logger.error('Unexpected PDF extraction error for material %s: %s', material.id, type(exc).__name__)
        material.processing_status = material.STATUS_FAILED
        material.error_message = 'Failed to extract text from this PDF.'
        material.save(update_fields=['processing_status', 'error_message', 'updated_at'])
        return material
    finally:
        doc.close()
