"""
OCR Service: Multi-provider strategy for invoice extraction.
- AWS Textract: Best for scanned images + handwriting
- PyMuPDF / pdfplumber: Fast for native PDFs
- OpenAI GPT-4o: Fallback for complex layouts + handwriting
"""
import io
import json
import base64
from typing import Optional, Dict, Any, List
from pathlib import Path

import fitz  # PyMuPDF
import pdfplumber
import boto3
from openai import AsyncOpenAI
from PIL import Image

from app.config import get_settings

settings = get_settings()

# Initialize clients (lazy where possible)
_aws_textract = None
_openai_client = None


def _get_textract():
    global _aws_textract
    if _aws_textract is None and settings.AWS_ACCESS_KEY_ID:
        _aws_textract = boto3.client(
            "textract",
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_REGION,
        )
    return _aws_textract


def _get_openai():
    global _openai_client
    if _openai_client is None and settings.OPENAI_API_KEY:
        _openai_client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
    return _openai_client


class OCRResult:
    def __init__(self, raw_text: str, structured_data: Dict[str, Any], confidence: float, provider: str):
        self.raw_text = raw_text
        self.structured_data = structured_data
        self.confidence = confidence
        self.provider = provider


async def extract_from_native_pdf(file_path: str) -> Optional[OCRResult]:
    """Fast extraction from native/text-based PDFs."""
    try:
        text_parts = []
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
        
        if not text_parts:
            return None
        
        raw_text = "\n".join(text_parts)
        if len(raw_text.strip()) < 50:
            return None  # Likely image-based, fall through
        
        return OCRResult(
            raw_text=raw_text,
            structured_data={"source": "pdfplumber"},
            confidence=0.95,
            provider="pdfplumber"
        )
    except Exception:
        return None


async def extract_with_textract(file_path: str) -> Optional[OCRResult]:
    """AWS Textract: handles scanned docs + handwriting."""
    textract = _get_textract()
    if not textract:
        return None
    
    try:
        with open(file_path, "rb") as f:
            img_bytes = f.read()
        
        response = textract.detect_document_text(Document={"Bytes": img_bytes})
        
        lines = []
        for block in response.get("Blocks", []):
            if block["BlockType"] == "LINE":
                lines.append(block.get("Text", ""))
        
        raw_text = "\n".join(lines)
        confidence = sum(b.get("Confidence", 0) for b in response.get("Blocks", []) if b["BlockType"] == "LINE")
        avg_confidence = confidence / max(len(lines), 1) / 100.0
        
        return OCRResult(
            raw_text=raw_text,
            structured_data={"source": "textract", "blocks": len(response.get("Blocks", []))},
            confidence=round(avg_confidence, 4),
            provider="aws_textract"
        )
    except Exception:
        return None


async def extract_with_openai_vision(file_path: str) -> Optional[OCRResult]:
    """GPT-4o vision: ultimate fallback for complex layouts + handwriting."""
    client = _get_openai()
    if not client:
        return None
    
    try:
        # Convert to image if PDF
        ext = Path(file_path).suffix.lower()
        if ext == ".pdf":
            doc = fitz.open(file_path)
            page = doc.load_page(0)
            pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))  # 2x zoom for better OCR
            img_bytes = pix.tobytes("png")
            doc.close()
        else:
            with open(file_path, "rb") as f:
                img_bytes = f.read()
        
        b64_image = base64.b64encode(img_bytes).decode("utf-8")
        
        system_prompt = """You are an expert invoice data extraction engine.
Extract ALL fields from this invoice image and return ONLY a valid JSON object.

Required fields (use null if missing):
- invoice_number
- vendor_name
- vendor_address
- vendor_tax_id
- bill_to_name
- invoice_date (YYYY-MM-DD)
- due_date (YYYY-MM-DD)
- po_number
- currency (3-letter code)
- subtotal (numeric)
- tax_amount (numeric)
- total_amount (numeric)
- line_items (array of objects with: description, quantity, unit_price, total_price)

If the invoice is handwritten, transcribe it carefully."""

        response = await client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": "Extract invoice data from this image. Return only JSON."},
                        {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64_image}"}},
                    ],
                },
            ],
            max_tokens=2000,
            temperature=0.0,
            response_format={"type": "json_object"},
        )
        
        content = response.choices[0].message.content
        structured = json.loads(content)
        
        # Build raw text from structured data for searchability
        raw_text = json.dumps(structured, indent=2)
        
        return OCRResult(
            raw_text=raw_text,
            structured_data=structured,
            confidence=0.85,  # GPT-4o is generally reliable
            provider="openai_gpt4o"
        )
    except Exception:
        return None


async def extract_invoice(file_path: str, mime_type: str) -> OCRResult:
    """
    Smart extraction pipeline:
    1. Try native PDF extraction (fastest, cheapest)
    2. Try AWS Textract (best for scanned + handwriting)
    3. Fallback to GPT-4o Vision (most accurate, most expensive)
    """
    ext = Path(file_path).suffix.lower()
    is_pdf = ext == ".pdf" or "pdf" in mime_type
    
    # Step 1: Native PDF
    if is_pdf:
        result = await extract_from_native_pdf(file_path)
        if result and result.confidence >= 0.9:
            return result
    
    # Step 2: AWS Textract (scanned docs, handwriting)
    result = await extract_with_textract(file_path)
    if result and result.confidence >= 0.8:
        return result
    
    # Step 3: OpenAI Vision (ultimate fallback)
    result = await extract_with_openai_vision(file_path)
    if result:
        return result
    
    # Ultimate fallback: empty result
    return OCRResult(
        raw_text="",
        structured_data={},
        confidence=0.0,
        provider="failed"
    )
