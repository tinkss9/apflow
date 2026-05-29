"""
Extraction Service: Orchestrates invoice extraction from uploaded documents.
Runs as Celery background task for async processing.
"""
from decimal import Decimal, InvalidOperation
from datetime import datetime
from typing import Optional
import json

try:
    from celery import shared_task
except ImportError:
    # Fallback for environments without Celery (Windows demo mode)
    def shared_task(*args, **kwargs):
        def decorator(func):
            def delay(*fargs, **fkwargs):
                import asyncio
                asyncio.run(func(*fargs, **fkwargs))
            func.delay = delay
            return func
        return decorator

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import AsyncSessionLocal
from app.models.invoice import Invoice, InvoiceDocument, InvoiceLineItem
from app.models.workflow import AuditLog
from app.services.ocr import extract_invoice, OCRResult


@shared_task(bind=True, max_retries=3)
def process_document(self, document_id: str):
    """Celery task to process an uploaded document."""
    import asyncio
    asyncio.run(_process_document_async(document_id))


async def _process_document_async(document_id: str):
    async with AsyncSessionLocal() as db:
        # Fetch document
        result = await db.execute(
            select(InvoiceDocument).where(InvoiceDocument.id == document_id)
        )
        doc = result.scalar_one_or_none()
        if not doc:
            return
        
        doc.processing_status = "processing"
        await db.commit()
        
        try:
            # Run extraction
            ocr_result = await extract_invoice(doc.file_path, doc.mime_type)
            
            doc.ocr_text = ocr_result.raw_text
            doc.extracted_data = ocr_result.structured_data
            doc.confidence_score = Decimal(str(ocr_result.confidence))
            doc.processing_status = "extracted"
            
            # If linked to invoice, populate invoice fields
            if doc.invoice_id:
                await _populate_invoice_from_extraction(db, doc.invoice_id, ocr_result)
            
            await db.commit()
            
        except Exception as exc:
            doc.processing_status = "failed"
            await db.commit()
            # In fallback mode (no Celery), just log and return
            import structlog
            logger = structlog.get_logger()
            logger.error("Document processing failed", document_id=document_id, error=str(exc))
            return


async def _populate_invoice_from_extraction(db: AsyncSession, invoice_id: str, ocr: OCRResult):
    """Map OCR structured data to Invoice model fields."""
    result = await db.execute(select(Invoice).where(Invoice.id == invoice_id))
    invoice = result.scalar_one_or_none()
    if not invoice:
        return
    
    data = ocr.structured_data
    
    # Basic fields
    invoice.invoice_number = _safe_str(data.get("invoice_number"))
    invoice.vendor_name = _safe_str(data.get("vendor_name"))
    invoice.vendor_address = _safe_str(data.get("vendor_address"))
    invoice.vendor_tax_id = _safe_str(data.get("vendor_tax_id"))
    invoice.bill_to_name = _safe_str(data.get("bill_to_name"))
    invoice.po_number = _safe_str(data.get("po_number"))
    invoice.currency = _safe_str(data.get("currency"), "USD")
    
    # Dates
    invoice.invoice_date = _parse_date(data.get("invoice_date"))
    invoice.due_date = _parse_date(data.get("due_date"))
    
    # Amounts
    invoice.subtotal = _safe_decimal(data.get("subtotal"))
    invoice.tax_amount = _safe_decimal(data.get("tax_amount"))
    invoice.total_amount = _safe_decimal(data.get("total_amount"))
    
    # AI metadata
    invoice.ai_confidence = Decimal(str(ocr.confidence))
    invoice.ai_suggestions = {
        "extraction_provider": ocr.provider,
        "raw_extracted": data,
    }
    
    # Status: if confidence is high, auto-advance
    if ocr.confidence >= 0.92:
        invoice.status = "pending_review"
    else:
        invoice.status = "extracted"  # Needs human review
    
    # Line items
    line_items = data.get("line_items", [])
    for idx, item in enumerate(line_items, start=1):
        li = InvoiceLineItem(
            invoice_id=invoice.id,
            line_number=idx,
            description=_safe_str(item.get("description")),
            quantity=_safe_decimal(item.get("quantity")),
            unit_price=_safe_decimal(item.get("unit_price")),
            total_price=_safe_decimal(item.get("total_price")),
        )
        db.add(li)
    
    await db.flush()


def _safe_str(value, default=None) -> Optional[str]:
    if value is None:
        return default
    s = str(value).strip()
    return s if s else default


def _safe_decimal(value) -> Optional[Decimal]:
    if value is None:
        return None
    try:
        if isinstance(value, str):
            # Remove currency symbols and commas
            cleaned = value.replace(",", "").replace("$", "").replace("€", "").replace("£", "").strip()
            return Decimal(cleaned)
        return Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None


def _parse_date(value) -> Optional[datetime]:
    if value is None:
        return None
    try:
        if isinstance(value, str):
            for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y", "%m-%d-%Y", "%d-%m-%Y", "%B %d, %Y", "%b %d, %Y"):
                try:
                    return datetime.strptime(value.strip(), fmt)
                except ValueError:
                    continue
        return None
    except Exception:
        return None
