import uuid
from datetime import datetime, date
from decimal import Decimal
from sqlalchemy import Column, String, Boolean, DateTime, Date, ForeignKey, Text, Numeric, Integer, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from app.database import Base


class InvoiceDocument(Base):
    __tablename__ = "invoice_documents"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    invoice_id = Column(UUID(as_uuid=True), ForeignKey("invoices.id"), nullable=True)
    file_name = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_size = Column(Integer, nullable=False)
    mime_type = Column(String(100), nullable=False)
    ocr_text = Column(Text, nullable=True)
    extracted_data = Column(JSONB, default=dict)
    processing_status = Column(String(50), default="pending")  # pending, processing, extracted, failed
    confidence_score = Column(Numeric(5, 4), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    invoice = relationship("Invoice", back_populates="documents")


class Invoice(Base):
    __tablename__ = "invoices"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=False)
    
    # Extracted / Manual Fields
    invoice_number = Column(String(100), nullable=True, index=True)
    vendor_name = Column(String(255), nullable=True, index=True)
    vendor_address = Column(Text, nullable=True)
    vendor_tax_id = Column(String(100), nullable=True)
    bill_to_name = Column(String(255), nullable=True)
    ship_to_name = Column(String(255), nullable=True)
    
    invoice_date = Column(Date, nullable=True)
    due_date = Column(Date, nullable=True)
    po_number = Column(String(100), nullable=True, index=True)
    
    subtotal = Column(Numeric(15, 2), nullable=True)
    tax_amount = Column(Numeric(15, 2), nullable=True)
    total_amount = Column(Numeric(15, 2), nullable=True)
    currency = Column(String(3), default="USD")
    
    # GL Coding (AI-suggested)
    gl_account = Column(String(100), nullable=True)
    cost_center = Column(String(100), nullable=True)
    department = Column(String(100), nullable=True)
    
    # Workflow
    status = Column(String(50), default="extracted", index=True)
    # extracted, pending_review, matching, exception, approved, rejected, posted, paid, archived
    
    assigned_to = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    current_step = Column(Integer, default=0)
    
    # AI / Metadata
    ai_confidence = Column(Numeric(5, 4), nullable=True)
    ai_suggestions = Column(JSONB, default=dict)
    duplicate_check = Column(Boolean, default=False)
    fraud_flags = Column(JSONB, default=list)
    
    # ERP
    erp_system = Column(String(100), nullable=True)
    erp_reference = Column(String(255), nullable=True)
    erp_sync_status = Column(String(50), default="pending")
    
    # Audit
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    posted_at = Column(DateTime, nullable=True)
    paid_at = Column(DateTime, nullable=True)
    
    organization = relationship("Organization", back_populates="invoices")
    documents = relationship("InvoiceDocument", back_populates="invoice", cascade="all, delete-orphan")
    line_items = relationship("InvoiceLineItem", back_populates="invoice", cascade="all, delete-orphan", order_by="InvoiceLineItem.line_number")
    approval_steps = relationship("ApprovalStep", back_populates="invoice", order_by="ApprovalStep.step_number")
    
    __table_args__ = (
        Index("ix_invoices_org_status", "organization_id", "status"),
        Index("ix_invoices_vendor_date", "vendor_name", "invoice_date"),
    )


class InvoiceLineItem(Base):
    __tablename__ = "invoice_line_items"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    invoice_id = Column(UUID(as_uuid=True), ForeignKey("invoices.id"), nullable=False)
    
    line_number = Column(Integer, nullable=False)
    description = Column(Text, nullable=True)
    quantity = Column(Numeric(15, 4), nullable=True)
    unit_price = Column(Numeric(15, 4), nullable=True)
    total_price = Column(Numeric(15, 2), nullable=True)
    tax_amount = Column(Numeric(15, 2), nullable=True)
    
    gl_account = Column(String(100), nullable=True)
    cost_center = Column(String(100), nullable=True)
    po_line_reference = Column(String(100), nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    invoice = relationship("Invoice", back_populates="line_items")
