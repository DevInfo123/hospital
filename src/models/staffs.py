from sqlalchemy import Column, String, Integer, ForeignKey
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class StaffModel(BaseModel):
    __tablename__ = "staffs"
    pfa_number: str = Column(String, nullable=False)
    check_number: str = Column(String, nullable=True)
    user_id: int = Column(Integer, ForeignKey("users.id"))
    department_id: int = Column(Integer, ForeignKey("departments.id"), nullable=True)
    user = relationship("UserModel", uselist=False, back_populates="staff", lazy='joined')
    staff_category_id: int = Column(Integer, ForeignKey("staff_categories.id"))
    staff_category = relationship('StaffCategoryModel', lazy='subquery')
    staff_term_id: int = Column(Integer, ForeignKey("staff_terms.id"))
    staff_term = relationship('StaffTermModel', lazy='subquery')
    date_employed = Column(String, nullable=True)
    expected_retire_date = Column(String, nullable=True)
    department = relationship('DepartmentModel', lazy='subquery')
