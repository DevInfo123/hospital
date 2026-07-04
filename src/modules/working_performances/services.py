from datetime import datetime
from sqlalchemy import select, func

from src.helpers.strawberry_input import ReportInput
from src.models import WorkingPerformanceModel, PatientVisitingModel
from src.modules import ModuleBase
from src.modules.working_performances.inputs import WorkingPerformanceIn
from src.modules.working_performances.types import MyWorkingPerformanceNode
from src.setup.database import async_session_scope
from src.setup.security import Info


class WorkingPerformanceService(ModuleBase[WorkingPerformanceModel, WorkingPerformanceIn, WorkingPerformanceIn]):
    @staticmethod
    async def get_working_performances(inputs: ReportInput, campus: str):
        async with async_session_scope() as session:
            inputs.start_date = datetime.strptime(inputs.start_date, "%Y-%m-%d").replace(
                hour=0, minute=0, second=0, microsecond=0
            )
            inputs.end_date = datetime.strptime(inputs.end_date, "%Y-%m-%d").replace(
                hour=23, minute=59, second=59, microsecond=999999
            )

            stmt = (
                select(
                    WorkingPerformanceModel.created_by,
                    func.count(WorkingPerformanceModel.id).label("performance")
                )
                .join(
                    PatientVisitingModel,
                    WorkingPerformanceModel.visiting_id == PatientVisitingModel.id
                )
                .where(
                    WorkingPerformanceModel.created_at.between(inputs.start_date, inputs.end_date),
                    WorkingPerformanceModel.is_deleted.is_(False),
                    PatientVisitingModel.is_deleted.is_(False),
                    PatientVisitingModel.campus_guid == campus
                )
                .group_by(WorkingPerformanceModel.created_by)
            )

            result = await session.execute(stmt)
            results = [{"created_by": row[0], "performance": row[1]} for row in result]
            overall = (
                select(func.count(PatientVisitingModel.id).label("performance"))
                .where(
                    PatientVisitingModel.created_at.between(inputs.start_date, inputs.end_date),
                    PatientVisitingModel.is_deleted.is_(False),
                )
            )
            overall = [{"total": row[0]} for row in await session.execute(overall)][0]

            # Step 2: Extract user_ids
            user_ids = {item["created_by"] for item in results if item["created_by"]}
            if user_ids:
                from src.modules.users.services import UserBase
                users_list = await UserBase.get_users_by_ids(list(user_ids))

                if users_list:
                    users_lookup = {user["id"]: user for user in users_list}
                    # Step 3: Attach full name to each item
                    for item in results:
                        user_data = users_lookup.get(item["created_by"])
                        if user_data:
                            del item["created_by"]
                            item["full_name"] = f"{user_data['first_name']} {user_data['last_name']}"
                            if overall['total'] > 0:
                                item["working_percent"] = round((item["performance"] / overall['total']) * 100, 2)
                            else:
                                item["working_percent"] = 0


            return results


    @staticmethod
    async def get_my_working_performances(inputs: ReportInput, info: Info):
        async with async_session_scope() as session:
            inputs.start_date = datetime.strptime(inputs.start_date, "%Y-%m-%d").replace(
                hour=0, minute=0, second=0, microsecond=0
            )
            inputs.end_date = datetime.strptime(inputs.end_date, "%Y-%m-%d").replace(
                hour=23, minute=59, second=59, microsecond=999999
            )

            stmt = (
                select(
                    func.count(WorkingPerformanceModel.id).label("performance")
                )
                .join(
                    PatientVisitingModel,
                    WorkingPerformanceModel.visiting_id == PatientVisitingModel.id
                )
                .where(
                    WorkingPerformanceModel.created_at.between(inputs.start_date, inputs.end_date),
                    WorkingPerformanceModel.is_deleted.is_(False),
                    PatientVisitingModel.is_deleted.is_(False),
                    WorkingPerformanceModel.created_by == info.context.user.id
                )
            )
            result = await session.execute(stmt)
            overall = (
                select(func.count(PatientVisitingModel.id).label("performance"))
                .where(
                    PatientVisitingModel.created_at.between(inputs.start_date, inputs.end_date),
                    PatientVisitingModel.is_deleted.is_(False),
                )
            )
            overall = [{"total": row[0]} for row in await session.execute(overall)][0]
            results = [{"performance": row[0]} for row in result]

            item = results[0]
            return MyWorkingPerformanceNode(
                full_name = f"{info.context.user.first_name.upper()} {info.context.user.last_name.upper()}",
                patients = item["performance"],
                total_patients = overall['total'],
                percent = round((item["performance"] / overall['total']) * 100, 2),
            )

    @staticmethod
    async def register_working_performance(visiting_id, info: Info):
        import datetime
        today = datetime.datetime.now().strftime("%Y-%m-%d")
        check = await WorkingPerformanceBase.is_exist({
            "visiting_id": visiting_id,
            "performance_date": today,
            "created_by": info.context.user.id,
        })

        if not check:
            performance = [WorkingPerformanceIn(**{
                "visiting_id": visiting_id,
                "performance_date": today,
            })]
            await WorkingPerformanceBase.save_records(performance, info)



WorkingPerformanceBase = WorkingPerformanceService(WorkingPerformanceModel)
