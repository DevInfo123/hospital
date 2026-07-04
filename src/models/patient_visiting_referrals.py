from sqlalchemy import Column, String, Integer, ForeignKey, Boolean, Text
from sqlalchemy.orm import relationship

from src.helpers.models import BaseModel


class PatientVisitingReferralModel(BaseModel):
    __tablename__ = 'patient_visiting_referrals'

    visiting_id = Column(Integer, ForeignKey("patient_visiting.id"), nullable=False)

    institution_id = Column(Integer, ForeignKey("institutions.id"), nullable=False)

    reason = Column(Text, nullable=False)

    referral_type_id = Column(Integer, ForeignKey("referral_types.id"), nullable=False)

    institution = relationship(
        "InstitutionModel",backref=None, lazy="joined"
    )

    referral_type = relationship(
        "ReferralTypeModel",backref=None,lazy="joined"
    )
