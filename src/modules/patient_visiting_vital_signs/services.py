from datetime import datetime

from sqlalchemy import select
from collections import defaultdict
from src.helpers.strawberry_input import ReportInput
from src.models import PatientVisitingVitalSignModel, PatientVisitingModel, PatientModel
from src.modules import ModuleBase
from src.modules.patient_visiting_vital_signs.inputs import PatientVisitingVitalSignInput
from src.setup.database import async_session_scope
import re

class PatientVisitingVitalSignService(ModuleBase[PatientVisitingVitalSignModel, PatientVisitingVitalSignInput, PatientVisitingVitalSignInput]):
    @staticmethod
    async def get_vital_signs(inputs: ReportInput, campus: str):
        async with async_session_scope() as session:
            inputs.start_date = datetime.strptime(inputs.start_date, "%Y-%m-%d").replace(hour=0, minute=0, second=0,
                                                                                         microsecond=0)
            inputs.end_date = datetime.strptime(inputs.end_date, "%Y-%m-%d").replace(hour=23, minute=59, second=59,
                                                                                     microsecond=999999)
            stmt = (
                select(PatientVisitingVitalSignModel, PatientModel.gender)
                .join(PatientVisitingModel, PatientVisitingVitalSignModel.visiting_id == PatientVisitingModel.id)  # Adjust FK accordingly
                .join(PatientModel, PatientVisitingModel.patient_id == PatientModel.id)
                .where(
                    PatientVisitingVitalSignModel.created_at.between(inputs.start_date, inputs.end_date),
                    PatientVisitingVitalSignModel.is_deleted.is_(False),
                    PatientVisitingModel.is_deleted.is_(False),
                    PatientVisitingModel.campus_guid == campus,
                )
            )

            stmt = stmt.order_by(PatientVisitingVitalSignModel.created_at.asc())
            result = await session.execute(stmt)
            rows = result.all()
            records = [vital for vital, _ in rows]
            bp_summary = defaultdict(lambda: {"high": 0, "low": 0})
            new_old = defaultdict(lambda: {"new": 0, "old": 0})
            bmi_summary = defaultdict(lambda: defaultdict(int))

            # Initialize keys for known genders
            for gender in ["male", "female", "dual"]:
                bp_summary[gender]
                new_old[gender]
                bmi_summary[gender]  # Triggers default factory

            for vital, gender in rows:
                gender = (gender or "").lower().strip()

                if gender not in ["male", "female", "dual"]:
                    continue

                # NEW vs OLD visits
                if vital.visiting.is_new_visiting:
                    new_old[gender]['new'] += 1
                else:
                    new_old[gender]['old'] += 1

                # Blood Pressure
                if vital.blood_pressure:
                    try:
                        x_str, y_str = vital.blood_pressure.strip().split('/')
                        x = int(x_str)
                        y = int(y_str)

                        if x > 140 and y > 100:
                            bp_summary[gender]["high"] += 1
                        elif x < 90 and y < 60:
                            bp_summary[gender]["low"] += 1
                    except ValueError:
                        continue

                # Body Mass Index
                if vital.body_mass_index:
                    # Match the category inside parentheses
                    match = re.search(r"\(([^)]+)\)", vital.body_mass_index)
                    if match:
                        bmi_category = match.group(1)
                        bmi_summary[gender][bmi_category] += 1

            return records, dict(bp_summary), dict(new_old), {g: dict(cats) for g, cats in bmi_summary.items()}

    @staticmethod
    async def get_hypertension_vital_signs(inputs: ReportInput, campus: str):
        async with async_session_scope() as session:
            inputs.start_date = datetime.strptime(inputs.start_date, "%Y-%m-%d").replace(hour=0, minute=0, second=0,
                                                                                         microsecond=0)
            inputs.end_date = datetime.strptime(inputs.end_date, "%Y-%m-%d").replace(hour=23, minute=59, second=59,
                                                                                     microsecond=999999)
            stmt = (
                select(PatientVisitingVitalSignModel, PatientModel.gender)
                .join(PatientVisitingModel,
                      PatientVisitingVitalSignModel.visiting_id == PatientVisitingModel.id)  # Adjust FK accordingly
                .join(PatientModel, PatientVisitingModel.patient_id == PatientModel.id)
                .where(
                    PatientVisitingVitalSignModel.created_at.between(inputs.start_date, inputs.end_date),
                    PatientVisitingVitalSignModel.is_deleted.is_(False),
                    PatientVisitingModel.is_deleted.is_(False),
                    PatientVisitingModel.campus_guid == campus,
                    PatientVisitingVitalSignModel.blood_pressure != ""
                )
            )

            stmt = stmt.order_by(PatientVisitingVitalSignModel.created_at.asc())
            result = await session.execute(stmt)
            rows = result.all()
            records = [vital for vital, _ in rows]
            new_old = defaultdict(lambda: {"new": 0, "old": 0})

            # Initialize keys for known genders
            for gender in ["male", "female", "dual"]:
                new_old[gender]

            for vital, gender in rows:
                gender = (gender or "").lower().strip()

                if gender not in ["male", "female", "dual"]:
                    continue

                # NEW vs OLD visits
                if vital.visiting.is_new_visiting:
                    new_old[gender]['new'] += 1
                else:
                    new_old[gender]['old'] += 1

            return records, dict(new_old)

PatientVisitingVitalSignBase = PatientVisitingVitalSignService(PatientVisitingVitalSignModel)
