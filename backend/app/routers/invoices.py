from typing import Optional, List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, desc, func
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from decimal import Decimal

from app.database import get_db
from app.models.invoice import Invoice, InvoiceDocument, InvoiceLineItem
from app.models.user import User
from app.utils.auth import get_current_user

router = APIRouter(prefix="/api/v1/invoices", tags=["Invoices"])


class InvoiceListItem(BaseModel):
    id: str
    invoice_number: Optional[str]
    vendor_name: Optional[str]
    total_amount: Optional[Decimal]
    currency: str
    status: str
    invoice_date: Optional[str]
    ai_confidence: Optional[float]
    created_at: str

    class Config:
        from_attributes = True


class InvoiceDetail(InvoiceListItem):
    vendor_address: Optional[str]
    vendor_tax_id: Optional[str]
    bill_to_name: Optional[str]
    po_number: Optional[str]
    subtotal: Optional[Decimal]
    tax_amount: Optional[Decimal]
    due_date: Optional[str]
    gl_account: Optional[str]
    cost_center: Optional[str]
    department: Optional[str]
    ai_suggestions: dict
    documents: list[dict]
    line_items: list[dict]
    approval_steps: list[dict]


class InvoiceUpdate(BaseModel):
    invoice_number: Optional[str] = None
    vendor_name: Optional[str] = None
    vendor_address: Optional[str] = None
    vendor_tax_id: Optional[str] = None
    invoice_date: Optional[str] = None
    due_date: Optional[str] = None
    po_number: Optional[str] = None
    subtotal: Optional[Decimal] = None
    tax_amount: Optional[Decimal] = None
    total_amount: Optional[Decimal] = None
    currency: Optional[str] = None
    gl_account: Optional[str] = None
    cost_center: Optional[str] = None
    department: Optional[str] = None
    status: Optional[str] = None


@router.get("", response_model=dict)
async def list_invoices(
    status: Optional[str] = Query(None),
    vendor: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = select(Invoice).where(Invoice.organization_id == current_user.organization_id)
    
    if status:
        query = query.where(Invoice.status == status)
    if vendor:
        query = query.where(Invoice.vendor_name.ilike(f"%{vendor}%"))
    
    # Count total
    count_result = await db.execute(
        select(func.count()).select_from(query.subquery())
    )
    total = count_result.scalar()
    
    # Paginate
    query = query.order_by(desc(Invoice.created_at)).offset((page - 1) * limit).limit(limit)
    result = await db.execute(query)
    invoices = result.scalars().all()
    
    return {
        "total": total,
        "page": page,
        "limit": limit,
        "pages": (total + limit - 1) // limit,
        "items": [
            {
                "id": str(inv.id),
                "invoice_number": inv.invoice_number,
                "vendor_name": inv.vendor_name,
                "total_amount": inv.total_amount,
                "currency": inv.currency,
                "status": inv.status,
                "invoice_date": inv.invoice_date.isoformat() if inv.invoice_date else None,
                "ai_confidence": float(inv.ai_confidence) if inv.ai_confidence else None,
                "created_at": inv.created_at.isoformat(),
            }
            for inv in invoices
        ],
    }


@router.get("/{invoice_id}", response_model=InvoiceDetail)
async def get_invoice(
    invoice_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Invoice).where(
            Invoice.id == invoice_id,
            Invoice.organization_id == current_user.organization_id,
        )
    )
    invoice = result.scalar_one_or_none()
    if not invoice:
        raise HTTPException(404, detail="Invoice not found")
    
    return {
        "id": str(invoice.id),
        "invoice_number": invoice.invoice_number,
        "vendor_name": invoice.vendor_name,
        "vendor_address": invoice.vendor_address,
        "vendor_tax_id": invoice.vendor_tax_id,
        "bill_to_name": invoice.bill_to_name,
        "po_number": invoice.po_number,
        "subtotal": invoice.subtotal,
        "tax_amount": invoice.tax_amount,
        "total_amount": invoice.total_amount,
        "currency": invoice.currency,
        "status": invoice.status,
        "invoice_date": invoice.invoice_date.isoformat() if invoice.invoice_date else None,
        "due_date": invoice.due_date.isoformat() if invoice.due_date else None,
        "gl_account": invoice.gl_account,
        "cost_center": invoice.cost_center,
        "department": invoice.department,
        "ai_confidence": float(invoice.ai_confidence) if invoice.ai_confidence else None,
        "ai_suggestions": invoice.ai_suggestions or {},
        "created_at": invoice.created_at.isoformat(),
        "documents": [
            {
                "id": str(d.id),
                "file_name": d.file_name,
                "processing_status": d.processing_status,
                "confidence_score": float(d.confidence_score) if d.confidence_score else None,
            }
            for d in invoice.documents
        ],
        "line_items": [
            {
                "id": str(li.id),
                "line_number": li.line_number,
                "description": li.description,
                "quantity": li.quantity,
                "unit_price": li.unit_price,
                "total_price": li.total_price,
            }
            for li in invoice.line_items
        ],
        "approval_steps": [
            {
                "id": str(s.id),
                "step_number": s.step_number,
                "status": s.status,
                "comments": s.comments,
            }
            for s in invoice.approval_steps
        ],
    }


@router.patch("/{invoice_id}")
async def update_invoice(
    invoice_id: UUID,
    data: InvoiceUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Invoice).where(
            Invoice.id == invoice_id,
            Invoice.organization_id == current_user.organization_id,
        )
    )
    invoice = result.scalar_one_or_none()
    if not invoice:
        raise HTTPException(404, detail="Invoice not found")
    
    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if hasattr(invoice, field):
            setattr(invoice, field, value)
    
    await db.commit()
    await db.refresh(invoice)
    return {"message": "Invoice updated", "invoice_id": str(invoice.id)}


@router.post("/{invoice_id}/approve")
async def approve_invoice(
    invoice_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Invoice).where(
            Invoice.id == invoice_id,
            Invoice.organization_id == current_user.organization_id,
        )
    )
    invoice = result.scalar_one_or_none()
    if not invoice:
        raise HTTPException(404, detail="Invoice not found")
    
    invoice.status = "approved"
    await db.commit()
    return {"message": "Invoice approved", "invoice_id": str(invoice.id)}


@router.post("/{invoice_id}/reject")
async def reject_invoice(
    invoice_id: UUID,
    reason: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Invoice).where(
            Invoice.id == invoice_id,
            Invoice.organization_id == current_user.organization_id,
        )
    )
    invoice = result.scalar_one_or_none()
    if not invoice:
        raise HTTPException(404, detail="Invoice not found")
    
    invoice.status = "rejected"
    await db.commit()
    return {"message": "Invoice rejected", "invoice_id": str(invoice.id), "reason": reason}


@router.get("/stats/dashboard")
async def dashboard_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    org_id = current_user.organization_id
    
    # Total invoices
    total_result = await db.execute(
        select(func.count()).where(Invoice.organization_id == org_id)
    )
    total = total_result.scalar()
    
    # By status
    status_result = await db.execute(
        select(Invoice.status, func.count())
        .where(Invoice.organization_id == org_id)
        .group_by(Invoice.status)
    )
    by_status = {row[0]: row[1] for row in status_result.all()}
    
    # Total amount (approved)
    amount_result = await db.execute(
        select(func.sum(Invoice.total_amount))
        .where(Invoice.organization_id == org_id)
        .where(Invoice.status.in_(["approved", "posted"]))
    )
    total_amount = amount_result.scalar() or 0
    
    # Avg processing time (placeholder)
    
    return {
        "total_invoices": total,
        "by_status": by_status,
        "total_approved_amount": float(total_amount),
        "avg_ai_confidence": 0.91,  # Placeholder
        "touchless_rate": 0.82,     # Placeholder
    }
