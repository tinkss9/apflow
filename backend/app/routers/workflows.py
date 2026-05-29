from typing import Optional, List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel

from app.database import get_db
from app.models.workflow import WorkflowRule
from app.models.user import User
from app.utils.auth import get_current_user

router = APIRouter(prefix="/api/v1/workflows", tags=["Workflows"])


class WorkflowRuleCreate(BaseModel):
    name: str
    description: Optional[str] = None
    conditions: dict
    steps: List[dict]
    priority: int = 0


class WorkflowRuleUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    conditions: Optional[dict] = None
    steps: Optional[List[dict]] = None
    is_active: Optional[bool] = None
    priority: Optional[int] = None


@router.get("")
async def list_workflows(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(WorkflowRule)
        .where(WorkflowRule.organization_id == current_user.organization_id)
        .order_by(WorkflowRule.priority.desc())
    )
    rules = result.scalars().all()
    return {
        "items": [
            {
                "id": str(r.id),
                "name": r.name,
                "description": r.description,
                "is_active": r.is_active,
                "priority": r.priority,
                "conditions": r.conditions,
                "steps": r.steps,
                "created_at": r.created_at.isoformat(),
            }
            for r in rules
        ]
    }


@router.post("")
async def create_workflow(
    data: WorkflowRuleCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rule = WorkflowRule(
        organization_id=current_user.organization_id,
        name=data.name,
        description=data.description,
        conditions=data.conditions,
        steps=data.steps,
        priority=data.priority,
    )
    db.add(rule)
    await db.commit()
    await db.refresh(rule)
    return {"id": str(rule.id), "message": "Workflow rule created"}


@router.get("/{rule_id}")
async def get_workflow(
    rule_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(WorkflowRule).where(
            WorkflowRule.id == rule_id,
            WorkflowRule.organization_id == current_user.organization_id,
        )
    )
    rule = result.scalar_one_or_none()
    if not rule:
        raise HTTPException(404, detail="Workflow rule not found")
    return {
        "id": str(rule.id),
        "name": rule.name,
        "description": rule.description,
        "is_active": rule.is_active,
        "priority": rule.priority,
        "conditions": rule.conditions,
        "steps": rule.steps,
        "created_at": rule.created_at.isoformat(),
    }


@router.patch("/{rule_id}")
async def update_workflow(
    rule_id: UUID,
    data: WorkflowRuleUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(WorkflowRule).where(
            WorkflowRule.id == rule_id,
            WorkflowRule.organization_id == current_user.organization_id,
        )
    )
    rule = result.scalar_one_or_none()
    if not rule:
        raise HTTPException(404, detail="Workflow rule not found")
    
    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if hasattr(rule, field):
            setattr(rule, field, value)
    
    await db.commit()
    return {"message": "Workflow rule updated"}


@router.delete("/{rule_id}")
async def delete_workflow(
    rule_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(WorkflowRule).where(
            WorkflowRule.id == rule_id,
            WorkflowRule.organization_id == current_user.organization_id,
        )
    )
    rule = result.scalar_one_or_none()
    if not rule:
        raise HTTPException(404, detail="Workflow rule not found")
    
    await db.delete(rule)
    await db.commit()
    return {"message": "Workflow rule deleted"}
