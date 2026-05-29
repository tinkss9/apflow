import os
import uuid
import shutil
from pathlib import Path
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.config import get_settings
from app.models.invoice import Invoice, InvoiceDocument
from app.models.user import User
from app.utils.auth import get_current_user
from app.services.extraction import process_document

router = APIRouter(prefix="/api/v1/upload", tags=["Upload"])
settings = get_settings()


def _ensure_upload_dir():
    Path(settings.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)


def _get_file_ext(filename: str) -> str:
    return Path(filename).suffix.lower().lstrip(".")


@router.post("/invoice")
async def upload_invoice(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _ensure_upload_dir()
    
    # Validate
    ext = _get_file_ext(file.filename)
    if ext not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(400, detail=f"Invalid file type. Allowed: {settings.ALLOWED_EXTENSIONS}")
    
    # Save file
    file_id = uuid.uuid4()
    safe_name = f"{file_id}.{ext}"
    file_path = os.path.join(settings.UPLOAD_DIR, safe_name)
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    # Create invoice placeholder
    invoice = Invoice(
        organization_id=current_user.organization_id,
        status="extracted",
        created_by=current_user.id,
    )
    db.add(invoice)
    await db.flush()
    
    # Create document record
    doc = InvoiceDocument(
        invoice_id=invoice.id,
        file_name=file.filename,
        file_path=file_path,
        file_size=os.path.getsize(file_path),
        mime_type=file.content_type or "application/octet-stream",
        processing_status="pending",
    )
    db.add(doc)
    await db.commit()
    await db.refresh(invoice)
    
    # Queue background extraction
    process_document.delay(str(doc.id))
    
    return {
        "invoice_id": str(invoice.id),
        "document_id": str(doc.id),
        "status": "processing",
        "message": "Invoice uploaded and queued for AI extraction. Check back in 10-30 seconds.",
    }


@router.post("/batch")
async def upload_batch(
    background_tasks: BackgroundTasks,
    files: list[UploadFile] = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _ensure_upload_dir()
    results = []
    
    for file in files:
        ext = _get_file_ext(file.filename)
        if ext not in settings.ALLOWED_EXTENSIONS:
            results.append({"file": file.filename, "status": "skipped", "reason": "Invalid type"})
            continue
        
        file_id = uuid.uuid4()
        safe_name = f"{file_id}.{ext}"
        file_path = os.path.join(settings.UPLOAD_DIR, safe_name)
        
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        invoice = Invoice(
            organization_id=current_user.organization_id,
            status="extracted",
            created_by=current_user.id,
        )
        db.add(invoice)
        await db.flush()
        
        doc = InvoiceDocument(
            invoice_id=invoice.id,
            file_name=file.filename,
            file_path=file_path,
            file_size=os.path.getsize(file_path),
            mime_type=file.content_type or "application/octet-stream",
            processing_status="pending",
        )
        db.add(doc)
        await db.flush()
        
        process_document.delay(str(doc.id))
        
        results.append({
            "file": file.filename,
            "invoice_id": str(invoice.id),
            "status": "processing",
        })
    
    await db.commit()
    return {"processed": len(results), "results": results}
