from datetime import datetime
from typing import List

from sqlalchemy import select, text, func

from src.helpers.strawberry_input import ReportInput
from src.models import PatientVisitingModel, InsuranceModel
from src.modules import ModuleBase
from src.modules.patient_visitings.input import PatientVisitingInput
from src.setup.database import async_session_scope


class PatientVisitingService(ModuleBase[PatientVisitingModel, PatientVisitingInput, PatientVisitingInput]):
    @staticmethod
    async def patient_visiting_list(inputs: ReportInput, created_by: int = None, insurance_id: int = None) -> List[PatientVisitingModel]:
        async with async_session_scope() as session:
            inputs.start_date = datetime.strptime(inputs.start_date, "%Y-%m-%d").replace(hour=0, minute=0, second=0, microsecond=0)
            inputs.end_date = datetime.strptime(inputs.end_date, "%Y-%m-%d").replace(hour=23, minute=59, second=59, microsecond=999999)
            stmt = (
                select(PatientVisitingModel)
                .where(
                    PatientVisitingModel.created_at.between(inputs.start_date, inputs.end_date),
                    PatientVisitingModel.is_deleted.is_(False)
                )
            )
            if created_by is not None:
                stmt = stmt.where(PatientVisitingModel.created_by == created_by)
            if insurance_id is not None:
                stmt = stmt.where(PatientVisitingModel.insurance_id == insurance_id)
            stmt = stmt.order_by(PatientVisitingModel.created_at.asc())
            result = await session.execute(stmt)
            return result.scalars().all()

    @staticmethod
    async def patient_visiting_insurance_summary(inputs: ReportInput) -> List[PatientVisitingModel]:
        async with async_session_scope() as session:
            inputs.start_date = datetime.strptime(inputs.start_date, "%Y-%m-%d").replace(hour=0, minute=0, second=0,
                                                                                         microsecond=0)
            inputs.end_date = datetime.strptime(inputs.end_date, "%Y-%m-%d").replace(hour=23, minute=59, second=59,
                                                                                     microsecond=999999)
            stmt = (
                select(
                    InsuranceModel.guid.label("guid"),
                    InsuranceModel.name.label("name"),
                    InsuranceModel.code.label("code"),
                    func.count(PatientVisitingModel.id).label("total")
                )
                .join(InsuranceModel, InsuranceModel.id == PatientVisitingModel.insurance_id)
                .where(
                    PatientVisitingModel.created_at.between(inputs.start_date, inputs.end_date),
                    PatientVisitingModel.is_deleted.is_(False),
                    PatientVisitingModel.campus_guid == inputs.campus
                )
                .group_by(InsuranceModel.guid, InsuranceModel.name, InsuranceModel.code)
            )
            result = await session.execute(stmt)
            return result.all()

    @staticmethod
    async def patient_visiting_summary(inputs: ReportInput, campus: str, visit_status: bool, other_hospital_visit: bool = False):
        async with async_session_scope() as session:
            inputs.start_date = datetime.strptime(inputs.start_date, "%Y-%m-%d").replace(
                hour=0, minute=0, second=0, microsecond=0
            )
            inputs.end_date = datetime.strptime(inputs.end_date, "%Y-%m-%d").replace(
                hour=23, minute=59, second=59, microsecond=999999
            )

            c_text = "is_new_visiting = :is_new_visiting"
            if other_hospital_visit:
                c_text = "other_hospital_visit = :other_hospital_visit"

            sql = text(f"""
                SELECT CASE
                    -- For less than 1 month
                    WHEN REPLACE(pv.age, '''s', '') ILIKE '%week%' AND LOWER(p.gender) = 'female' THEN 'female_under_1_month'
                    WHEN REPLACE(pv.age, '''s', '') ILIKE '%week%' AND LOWER(p.gender) = 'male' THEN 'male_under_1_month'
                    WHEN REPLACE(pv.age, '''s', '') ILIKE '%month%' AND CAST(SPLIT_PART(REPLACE(pv.age, '''s', ''), ' ', 1) AS INT) < 1 AND LOWER(p.gender) = 'female' THEN 'female_under_1_month'
                    WHEN REPLACE(pv.age, '''s', '') ILIKE '%month%' AND CAST(SPLIT_PART(REPLACE(pv.age, '''s', ''), ' ', 1) AS INT) < 1 AND LOWER(p.gender) = 'male' THEN 'male_under_1_month'

                    -- For 1 month to 1 year
                    WHEN REPLACE(pv.age, '''s', '') ILIKE '%month%' AND CAST(SPLIT_PART(REPLACE(pv.age, '''s', ''), ' ', 1) AS INT) BETWEEN 1 AND 11 AND LOWER(p.gender) = 'female' THEN 'female_1_month_to_1_year'
                    WHEN REPLACE(pv.age, '''s', '') ILIKE '%month%' AND CAST(SPLIT_PART(REPLACE(pv.age, '''s', ''), ' ', 1) AS INT) BETWEEN 1 AND 11 AND LOWER(p.gender) = 'male' THEN 'male_1_month_to_1_year'

                    -- For 1 year to 5 years
                    WHEN REPLACE(pv.age, '''s', '') ILIKE '%year%' AND CAST(SPLIT_PART(REPLACE(pv.age, '''s', ''), ' ', 1) AS INT) BETWEEN 1 AND 4 AND LOWER(p.gender) = 'female' THEN 'female_1_year_to_5_years'
                    WHEN REPLACE(pv.age, '''s', '') ILIKE '%year%' AND CAST(SPLIT_PART(REPLACE(pv.age, '''s', ''), ' ', 1) AS INT) BETWEEN 1 AND 4 AND LOWER(p.gender) = 'male' THEN 'male_1_year_to_5_years'

                    -- For 5 years to 60 years
                    WHEN REPLACE(pv.age, '''s', '') ILIKE '%year%' AND CAST(SPLIT_PART(REPLACE(pv.age, '''s', ''), ' ', 1) AS INT) BETWEEN 5 AND 59 AND LOWER(p.gender) = 'female' THEN 'female_5_years_to_60_years'
                    WHEN REPLACE(pv.age, '''s', '') ILIKE '%year%' AND CAST(SPLIT_PART(REPLACE(pv.age, '''s', ''), ' ', 1) AS INT) BETWEEN 5 AND 59 AND LOWER(p.gender) = 'male' THEN 'male_5_years_to_60_years'

                    -- For 60 years and above
                    WHEN REPLACE(pv.age, '''s', '') ILIKE '%year%' AND CAST(SPLIT_PART(REPLACE(pv.age, '''s', ''), ' ', 1) AS INT) >= 60 AND LOWER(p.gender) = 'female' THEN 'female_60_years_and_above'
                    WHEN REPLACE(pv.age, '''s', '') ILIKE '%year%' AND CAST(SPLIT_PART(REPLACE(pv.age, '''s', ''), ' ', 1) AS INT) >= 60 AND LOWER(p.gender) = 'male' THEN 'male_60_years_and_above'

                    ELSE 'uncategorized'
                END AS gender_age_group,
                COUNT(*) AS total
                FROM patient_visiting pv
                INNER JOIN patients p ON pv.patient_id = p.id
                JOIN patient_visiting_services pvs ON pvs.id = pv.service_id
                WHERE pv.created_at BETWEEN :start_date AND :end_date 
                  AND campus_guid = :campus_guid
                  AND {c_text} AND pvs.file_to = 'opd-doctor'
                GROUP BY gender_age_group
            """)

            if other_hospital_visit:
                result = await session.execute(sql, {
                    "start_date": inputs.start_date,
                    "end_date": inputs.end_date,
                    "campus_guid": campus,
                    "other_hospital_visit": other_hospital_visit,
                })
            else:
                result = await session.execute(sql, {
                    "start_date": inputs.start_date,
                    "end_date": inputs.end_date,
                    "campus_guid": campus,
                    "is_new_visiting": visit_status,
                })

            rows = result.fetchall()
            counts = {row.gender_age_group: row.total for row in rows}

            # Ensure all expected groups exist, even if count = 0
            expected_keys = [
                "female_under_1_month", "male_under_1_month",
                "female_1_month_to_1_year", "male_1_month_to_1_year",
                "female_1_year_to_5_years", "male_1_year_to_5_years",
                "female_5_years_to_60_years", "male_5_years_to_60_years",
                "female_60_years_and_above", "male_60_years_and_above"
            ]

            final_result = {key: counts.get(key, 0) for key in expected_keys}

            return final_result

    @staticmethod
    async def disease_summary(inputs, campus, file_to: str = None):
        async with async_session_scope() as session:
            # Parse and format the start and end dates
            inputs.start_date = datetime.strptime(inputs.start_date, "%Y-%m-%d").replace(
                hour=0, minute=0, second=0, microsecond=0
            )
            inputs.end_date = datetime.strptime(inputs.end_date, "%Y-%m-%d").replace(
                hour=23, minute=59, second=59, microsecond=999999
            )

            # SQL query to fetch disease summary
            sql = text("""
                       SELECT dc.name AS category_name,
                              d.name  AS disease_name,
                              CASE
                                  WHEN REPLACE(pv.age, '''s', '') ILIKE '%week%' AND LOWER(p.gender) = 'female' THEN 'female_under_1_month'
                        WHEN REPLACE(pv.age, '''s', '') ILIKE '%week%' AND LOWER(p.gender) = 'male' THEN 'male_under_1_month'

                        WHEN REPLACE(pv.age, '''s', '') ILIKE '%month%' 
                            AND CAST(SPLIT_PART(REPLACE(pv.age, '''s', ''), ' ', 1) AS INT) < 1 
                            AND LOWER(p.gender) = 'female' THEN 'female_under_1_month'
                        WHEN REPLACE(pv.age, '''s', '') ILIKE '%month%' 
                            AND CAST(SPLIT_PART(REPLACE(pv.age, '''s', ''), ' ', 1) AS INT) < 1 
                            AND LOWER(p.gender) = 'male' THEN 'male_under_1_month'

                        WHEN REPLACE(pv.age, '''s', '') ILIKE '%month%' 
                            AND CAST(SPLIT_PART(REPLACE(pv.age, '''s', ''), ' ', 1) AS INT) BETWEEN 1 AND 11 
                            AND LOWER(p.gender) = 'female' THEN 'female_1_month_to_1_year'
                        WHEN REPLACE(pv.age, '''s', '') ILIKE '%month%' 
                            AND CAST(SPLIT_PART(REPLACE(pv.age, '''s', ''), ' ', 1) AS INT) BETWEEN 1 AND 11 
                            AND LOWER(p.gender) = 'male' THEN 'male_1_month_to_1_year'

                        WHEN REPLACE(pv.age, '''s', '') ILIKE '%year%' 
                            AND CAST(SPLIT_PART(REPLACE(pv.age, '''s', ''), ' ', 1) AS INT) BETWEEN 1 AND 4 
                            AND LOWER(p.gender) = 'female' THEN 'female_1_year_to_5_years'
                        WHEN REPLACE(pv.age, '''s', '') ILIKE '%year%' 
                            AND CAST(SPLIT_PART(REPLACE(pv.age, '''s', ''), ' ', 1) AS INT) BETWEEN 1 AND 4 
                            AND LOWER(p.gender) = 'male' THEN 'male_1_year_to_5_years'

                        WHEN REPLACE(pv.age, '''s', '') ILIKE '%year%' 
                            AND CAST(SPLIT_PART(REPLACE(pv.age, '''s', ''), ' ', 1) AS INT) BETWEEN 5 AND 59 
                            AND LOWER(p.gender) = 'female' THEN 'female_5_years_to_60_years'
                        WHEN REPLACE(pv.age, '''s', '') ILIKE '%year%' 
                            AND CAST(SPLIT_PART(REPLACE(pv.age, '''s', ''), ' ', 1) AS INT) BETWEEN 5 AND 59 
                            AND LOWER(p.gender) = 'male' THEN 'male_5_years_to_60_years'

                        WHEN REPLACE(pv.age, '''s', '') ILIKE '%year%' 
                            AND CAST(SPLIT_PART(REPLACE(pv.age, '''s', ''), ' ', 1) AS INT) >= 60 
                            AND LOWER(p.gender) = 'female' THEN 'female_60_years_and_above'
                        WHEN REPLACE(pv.age, '''s', '') ILIKE '%year%' 
                            AND CAST(SPLIT_PART(REPLACE(pv.age, '''s', ''), ' ', 1) AS INT) >= 60 
                            AND LOWER(p.gender) = 'male' THEN 'male_60_years_and_above'
                       END
                       AS age_gender_group,
                    COUNT(*) AS total
                FROM patient_visiting_diseases pvd
                JOIN diseases d ON pvd.disease_id = d.id
                JOIN diseases_categories dc ON d.category_id = dc.id
                JOIN patient_visiting pv ON pvd.visiting_id = pv.id
                JOIN patient_visiting_services pvs ON pvs.id = pv.service_id
                JOIN patients p ON pv.patient_id = p.id
                WHERE pv.created_at BETWEEN :start_date AND :end_date 
                AND pv.campus_guid = :campus_guid AND pvs.file_to = :file_to
                GROUP BY category_name, disease_name, age_gender_group
                ORDER BY category_name, disease_name;
                       """)

            # Execute the query
            result = await session.execute(sql, {
                "start_date": inputs.start_date,
                "end_date": inputs.end_date,
                "campus_guid": campus,
                "file_to": file_to,
            })

            # Fetch the results
            rows = result.fetchall()

            # Initialize a dictionary with all age/gender groups for each disease
            all_age_groups = [
                'female_under_1_month', 'male_under_1_month',
                'female_1_month_to_1_year', 'male_1_month_to_1_year',
                'female_1_year_to_5_years', 'male_1_year_to_5_years',
                'female_5_years_to_60_years', 'male_5_years_to_60_years',
                'female_60_years_and_above', 'male_60_years_and_above'
            ]

            disease_summary = {}

            for row in rows:
                category_name = row.category_name
                disease_name = row.disease_name
                age_gender_group = row.age_gender_group
                total = row.total

                # If the category does not exist, initialize it
                if category_name not in disease_summary:
                    disease_summary[category_name] = {}

                # If the disease does not exist under the category, initialize it
                if disease_name not in disease_summary[category_name]:
                    disease_summary[category_name][disease_name] = {}

                # Ensure all age/gender groups are initialized with 0
                for group in all_age_groups:
                    if group not in disease_summary[category_name][disease_name]:
                        disease_summary[category_name][disease_name][group] = 0

                # Set the total count for the specific age/gender group
                disease_summary[category_name][disease_name][age_gender_group] = total

            return disease_summary

PatientVisitingBase = PatientVisitingService(PatientVisitingModel)
