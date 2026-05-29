import uuid
from datetime import datetime
from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, Text, Integer, Numeric
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from app.database import Base


class WorkflowRule(Base):
    __tablename__ = "workflow_rules"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=False)
    
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    priority = Column(Integer, default=0)
    
    # Conditions (JSON logic)
    conditions = Column(JSONB, default=dict)
    # e.g., {"amount_gt": 1000, "vendor_in": [...], "requires_po": true}
    
    # Approval chain
    steps = Column(JSONB, default=list)
    # e.g., [{"step": 1, "role": "ap_manager", "auto_approve_below": 500},
    #        {"step": 2, "role": "cfo", "auto_approve_below": 5000}]
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    organization = relationship("Organization", back_populates="workflow_rules")


class ApprovalStep(Base):
    __tablename__ = "approval_steps"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    invoice_id = Column(UUID(as_uuid=True), ForeignKey("invoices.id"), nullable=False)
    approver_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    
    step_number = Column(Integer, nullable=False)
    status = Column(String(50), default="pending")  # pending, approved, rejected, delegated
    
    comments = Column(Text, nullable=True)
    delegated_to = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    
    due_date = Column(DateTime, nullable=True)
    acted_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    invoice = relationship("Invoice", back_populates="approval_steps")
    approver = relationship("User", foreign_keys=[approver_id], back_populates="approval_steps")


class AuditLog(Base):
    __tablename__ = "audit_logs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    invoice_id = Column(UUID(as_uuid=True), ForeignKey("invoices.id"), nullable=True)
    
    action = Column(String(100), nullable=False)  # created, updated, approved, rejected, extracted, posted
    entity_type = Column(String(50), nullable=False)  # invoice, workflow, user
    entity_id = Column(String(100), nullable=False)
    old_values = Column(JSONB, nullable=True)
    new_values = Column(JSONB, nullable=True)
    ip_address = Column(String(100), nullable=True)
    user_agent = Column(String(500), nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    user = relationship("User", back_populates="audit_logs")
