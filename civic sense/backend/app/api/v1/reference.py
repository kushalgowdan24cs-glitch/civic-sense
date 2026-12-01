from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.complaint import IssueCategory
from app.models.user import Department, User
from app.schemas.complaint import CategoryOut, DepartmentOut

router = APIRouter(tags=["Reference Data"])


@router.get("/categories", response_model=List[CategoryOut])
def list_categories(db: Session = Depends(get_db)):
    return db.query(IssueCategory).order_by(IssueCategory.id.asc()).all()


@router.get("/departments", response_model=List[DepartmentOut])
def list_departments(
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
):
    return (
        db.query(Department)
        .filter(Department.is_active.is_(True))
        .order_by(Department.id.asc())
        .all()
    )
