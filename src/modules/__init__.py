import uuid
from copy import copy
from datetime import datetime
from functools import reduce
from typing import Any, Generic, List, Optional, Type, TypeVar, Union, Dict, Tuple

import pendulum
from fastapi.encoders import jsonable_encoder
from sqlalchemy import func, or_, desc, asc, true
from sqlalchemy.future import select
from sqlalchemy.orm import joinedload, aliased

from src.helpers.models import Base, BaseModel
from src.setup.database import async_session_scope
from src.setup.redis import get_redis_data
from src.setup.security import Info

ModelType = TypeVar("ModelType", bound=Base)
RelatedModelType = TypeVar("RelatedModelType", bound=Base)
CreateSchemaType = TypeVar("CreateSchemaType", bound=BaseModel)
UpdateSchemaType = TypeVar("UpdateSchemaType", bound=BaseModel)
SearchOutput = TypeVar("SearchOutput", bound=BaseModel)


async def _attach_creators(items: List[Any]) -> None:
    """
    Attach a `creator` (CreatedBy) to every item based on its `created_by` id.

    This replaces the old get-created-by-key RabbitMQ RPC (mhcs/macs would
    publish a request and wait up to 10s for muas to reply over a temporary
    queue). Now that everything lives in one process, it's just a direct
    call into the identity/HR domain's UserBase.
    """
    user_ids = {getattr(item, "created_by", None) for item in items if hasattr(item, "created_by")}
    user_ids.discard(None)
    if not user_ids:
        return

    from src.helpers.strawberry_types import CreatedBy
    from src.modules.users.services import UserBase
    users_list = await UserBase.get_users_by_ids(list(user_ids))
    if not users_list:
        return

    users_lookup = {user['id']: user for user in users_list}
    for item in items:
        created_by_id = getattr(item, "created_by", None)
        if created_by_id and created_by_id in users_lookup:
            created_by_data = dict(users_lookup[created_by_id])
            created_by_data.pop('id', None)
            item.creator = CreatedBy(**created_by_data)


async def _attach_updaters(items: List[Any]) -> None:
    """Same as `_attach_creators` but for the `updater` (`updated_by`) field."""
    from src.helpers.strawberry_types import CreatedBy
    from src.modules.users.services import UserBase

    user_ids = {getattr(item, "updated_by", None) for item in items if getattr(item, "updated_by", None) is not None}
    if not user_ids:
        for item in items:
            item.updater = None
        return

    users_list = await UserBase.get_users_by_ids(list(user_ids))
    users_lookup = {user['id']: user for user in users_list} if users_list else {}
    for item in items:
        updated_by = getattr(item, "updated_by", None)
        if updated_by and updated_by in users_lookup:
            updated_by_data = dict(users_lookup[updated_by])
            updated_by_data.pop('id', None)
            item.updater = CreatedBy(**updated_by_data)
        else:
            item.updater = None


async def _attach_campus(items: List[Any]) -> None:
    """Attach a `campus` (CampusNode) to any item that has a `campus_guid`, from the Redis campus cache."""
    from src.helpers.strawberry_types import CampusNode

    for item in items:
        item.campus = None
        if hasattr(item, "campus_guid"):
            guid = getattr(item, "campus_guid", None)
            campus = await get_redis_data('campuses', guid)
            if campus:
                item.campus = CampusNode(**campus)


class ModuleBase(Generic[ModelType, CreateSchemaType, UpdateSchemaType]):
    def __init__(self, model: Type[ModelType]):
        """
        CRUD object with default methods to Create, Read, Update, Delete (CRUD).
        **Parameters**
        * `model`: A SQLAlchemy model class
        """
        self.model = model

    async def get(self, guid: Any) -> Optional[ModelType]:
        """Get a record by GUID."""
        if guid == '':
            guid = None
        async with async_session_scope() as session:
            stmt = select(self.model).filter(self.model.guid == guid, self.model.is_deleted == False)
            result = await session.execute(stmt)
            data = result.scalar_one_or_none()
            if data and hasattr(self.model, "campus_guid"):
                await _attach_campus([data])
            return data

    async def by_id(self, id: int) -> Optional[ModelType]:
        """Get a record by numeric id (hospital-ops domain)."""
        async with async_session_scope() as session:
            stmt = select(self.model).filter(self.model.id == id, self.model.is_deleted == False)
            result = await session.execute(stmt)
            return result.scalar_one_or_none()

    async def get_for_deleted(self, guid: Any) -> Optional[ModelType]:
        """Get a soft-deleted record by GUID."""
        if guid == '':
            guid = None
        async with async_session_scope() as session:
            stmt = select(self.model).filter(self.model.guid == guid, self.model.is_deleted == True)
            result = await session.execute(stmt)
            return result.scalar_one_or_none()

    async def registration(self, registration_number: str) -> Optional[ModelType]:
        """Get a record by registration number."""
        if registration_number == '':
            registration_number = None
        async with async_session_scope() as session:
            stmt = select(self.model).filter(self.model.registration_number == registration_number)
            result = await session.execute(stmt)
            return result.scalar_one_or_none()

    async def is_exist(
            self,
            query: Dict[str, Union[str, int]],
            return_one: bool = True,
            sort_by: Optional[Union[str, Tuple[str, str]]] = None,
            limit: Optional[int] = None,
            offset: Optional[int] = None,
            logical_operator: str = "AND",
            with_creator: Optional[bool] = False,
            with_updater: Optional[bool] = False,
    ) -> Union[Optional[ModelType], List[ModelType]]:
        """
        Get a record based on dynamic fields passed as a dictionary.

        Supports sorting (ascending/descending), pagination, and logical operators.
        Uses a case-insensitive *exact* match for string fields.
        """
        if not query:
            raise ValueError("A query dictionary must be provided to fetch a record.")

        async with async_session_scope() as session:
            filters = []
            for key, value in query.items():
                if value is not None:  # Skip None values
                    if isinstance(value, str):
                        filters.append(func.lower(getattr(self.model, key)) == value.lower())
                    else:
                        filters.append(getattr(self.model, key) == value)

            if filters:
                if logical_operator.upper() == "OR":
                    filter_condition = or_(*filters)
                else:
                    filter_condition = reduce(lambda a, b: a & b, filters)
            else:
                filter_condition = true()

            stmt = select(self.model).where(filter_condition, self.model.is_deleted == False)
            if sort_by:
                if isinstance(sort_by, tuple):
                    field, order = sort_by
                    order_func = desc if order.lower() == "desc" else asc
                    stmt = stmt.order_by(order_func(getattr(self.model, field)))
                else:
                    stmt = stmt.order_by(getattr(self.model, sort_by))

            if limit:
                stmt = stmt.limit(limit)
            if offset:
                stmt = stmt.offset(offset)

            result = await session.execute(stmt)
            results = result.scalars().all()
            if not results:
                return None
            if return_one:
                return results[0]
            if with_creator:
                await _attach_creators(results)
            if with_updater:
                await _attach_updaters(results)

            return results

    async def get_sum(self, filters: dict, sum_field: str) -> Optional[float]:
        """
        Sum a numeric field across records matching `filters` (hospital-ops domain).
        Use dot notation for related fields (e.g. 'store_distribution.status').
        """
        async with async_session_scope() as session:
            stmt = select(func.sum(getattr(self.model, sum_field)))
            joins = {}
            conditions = []

            for key, value in filters.items():
                if '.' in key:
                    relation_name, attr_name = key.split('.', 1)
                    related_model = getattr(self.model, relation_name).property.mapper.class_
                    if relation_name not in joins:
                        alias = aliased(related_model)
                        joins[relation_name] = alias
                        stmt = stmt.join(alias, getattr(self.model, relation_name))
                    else:
                        alias = joins[relation_name]
                    conditions.append(getattr(alias, attr_name) == value)
                else:
                    conditions.append(getattr(self.model, key) == value)

            conditions.append(self.model.is_deleted == False)
            stmt = stmt.filter(*conditions)

            result = await session.execute(stmt)
            total = result.scalar_one_or_none()
            return total if total else 0

    async def get_multi(self) -> List[ModelType]:
        """Get all records ordered by updated_at."""
        async with async_session_scope() as session:
            stmt = select(self.model).order_by(self.model.updated_at.desc())
            result = await session.execute(stmt)
            return result.scalars().all()

    async def get_multi_by_attributes(self, field: str, attrs: List[str]) -> List[ModelType]:
        """Get multiple records filtered by a specific field and list of attributes."""
        model_field = getattr(self.model, field)
        async with async_session_scope() as session:
            stmt = select(self.model).filter(model_field.in_(attrs))
            result = await session.execute(stmt)
            return result.scalars().all()

    async def get_username(self, id_value: int) -> Optional[str]:
        """Look up a single `username`-like field by numeric id (identity/HR domain)."""
        async with async_session_scope() as session:
            stmt = select(self.model.username).filter(self.model.id == id_value)
            result = await session.execute(stmt)
            return result.scalar_one_or_none()

    def is_valid_guid(self, guid: str) -> bool:
        """Helper function to validate if a string is a valid UUID."""
        try:
            uuid.UUID(guid)
            return True
        except ValueError:
            return False

    @staticmethod
    def check_changes(current_obj, db_obj) -> dict:
        """Diff two instances of the same model (hospital-ops domain, used by the chain-of-approval hook)."""
        changes = {}
        for key, value in current_obj.__dict__.items():
            if key in ['status', 'updated_by']:
                continue
            if db_obj.__dict__.get(key) != value:
                changes[key] = {'old': value, 'new': db_obj.__dict__.get(key)}
        return changes

    async def save_records(
            self,
            inputs: List[BaseModel],
            info: Optional[Info] = None,
            option: Optional[set] = None,
            combine_option: bool = False,
            user: Optional[int] = None,
    ) -> List[BaseModel]:
        """
        Save records (create or update) dynamically based on the input type.

        Models with a `chain_approval_name` attribute (hospital-ops domain)
        get their status transitions validated/committed against the
        workflow engine. This used to go over the `chain-of-approval-key`
        RabbitMQ exchange (mhcs -> macs, RPC for validation + fire-and-forget
        for the commit); now it's a direct call into
        src.modules.workflows.services.WorkflowBase.
        """
        db_obj_list = []
        reason = None

        async with async_session_scope() as session:
            for input_obj in inputs:
                if hasattr(input_obj, 'validate'):
                    input_obj.validate()

                if hasattr(self.model, "chain_approval_name") and hasattr(input_obj, 'reason'):
                    reason = input_obj.reason
                    delattr(input_obj, 'reason')

                if input_obj.guid:
                    if not self.is_valid_guid(input_obj.guid):
                        raise ValueError("Unknown MUST-key is passed.")

                if option:
                    for field in option:
                        field_value = getattr(input_obj, field, None)

                        if field_value is None:
                            raise ValueError(f"The field '{field}' is missing in the input data.")

                        if input_obj.guid is None or input_obj.guid == "":  # Create operation
                            if combine_option:
                                filters = [getattr(self.model, field) == field_value for field in option]
                                filters.append(self.model.is_deleted == False)
                                query = select(self.model.guid).filter(*filters)
                                db_obj = await session.execute(query)
                                db_obj = db_obj.scalar_one_or_none()
                                if db_obj:
                                    raise ValueError(f"A record with {', '.join(option)} already exists.")
                            else:
                                query = select(self.model.guid).filter(
                                    getattr(self.model, field) == field_value,
                                    self.model.is_deleted == False
                                )
                                db_obj = await session.execute(query)
                                db_obj = db_obj.scalar_one_or_none()
                                if db_obj:
                                    raise ValueError(f"A record with {field} '{field_value}' already exists.")
                        elif input_obj.guid:  # Update operation
                            if combine_option:
                                filters = [getattr(self.model, field) == field_value for field in option]
                                filters.append(self.model.is_deleted == False)
                                query = select(self.model.guid).filter(*filters, self.model.guid != input_obj.guid)
                                db_obj = await session.execute(query)
                                db_obj = db_obj.scalar_one_or_none()
                                if db_obj:
                                    raise ValueError(
                                        f"Another record with {', '.join(option)} exists, but it doesn't belong to the given guid.")
                            else:
                                query = select(self.model.guid).filter(
                                    getattr(self.model, field) == field_value,
                                    self.model.is_deleted == False,
                                    self.model.guid != input_obj.guid
                                )
                                db_obj = await session.execute(query)
                                db_obj = db_obj.scalar_one_or_none()
                                if db_obj:
                                    raise ValueError(
                                        f"Another record with {field} = '{field_value}' exists, but it doesn't belong to the given guid.")

                if input_obj.guid and input_obj.guid is not None:  # Update operation
                    db_obj = await session.execute(select(self.model).filter_by(guid=input_obj.guid))
                    db_obj = db_obj.scalar_one_or_none()
                    if db_obj:
                        current_obj = copy(db_obj)
                        for key, value in input_obj.__dict__.items():
                            if key.startswith('_'):
                                continue
                            setattr(db_obj, key, getattr(input_obj, key))

                        if info and hasattr(info.context, 'user') and info.context.user:
                            db_obj.updated_by = info.context.user.id

                        if hasattr(self.model, "chain_approval_name"):
                            from src.modules.workflows.services import WorkflowBase
                            previous_status = getattr(current_obj, "status", None)
                            new_status = getattr(input_obj, "status", None) or previous_status
                            validation = await WorkflowBase.validate_chain_of_approval_request({
                                "guid": db_obj.guid,
                                "name": getattr(self.model, "chain_approval_name", ""),
                                "action": "UPDATE",
                                "other_field_changed": bool(self.check_changes(current_obj, db_obj)),
                                "previous_status": previous_status,
                                "new_status": new_status,
                                "user": info.context.user.id,
                            })
                            if not validation.get("status"):
                                raise ValueError(validation.get("message") or "Chain of approval validation failed.")

                        db_obj.updated_at = datetime.now()
                        db_obj_list.append(db_obj)

                        if hasattr(self.model, "chain_approval_name"):
                            previous_status = getattr(current_obj, "status", None)
                            new_status = getattr(input_obj, "status", None)
                            if previous_status != new_status and new_status:
                                await WorkflowBase.commit_chain_of_approval({
                                    "guid": db_obj.guid,
                                    "name": getattr(self.model, "chain_approval_name", ""),
                                    "status": new_status,
                                    "reason": reason,
                                    "user": info.context.user.id,
                                })
                    else:
                        raise ValueError(f"Record with guid {input_obj.guid} not found.")
                else:  # Create operation
                    input_obj.guid = str(uuid.uuid4())
                    if hasattr(self.model, "chain_approval_name"):
                        from src.modules.workflows.services import WorkflowBase
                        validation = await WorkflowBase.validate_chain_of_approval_request({
                            "guid": input_obj.guid,
                            "name": getattr(self.model, "chain_approval_name", ""),
                            "action": "INITIAL",
                            "user": info.context.user.id,
                        })
                        if not validation.get("status"):
                            raise ValueError(validation.get("message") or "Chain of approval validation failed.")
                        input_obj.status = validation.get("data")

                    obj_data = jsonable_encoder(input_obj)
                    db_obj = self.model(**obj_data)

                    if info and not user and hasattr(info.context, 'user') and info.context.user:
                        db_obj.created_by = info.context.user.id
                    if user:
                        db_obj.created_by = user

                    db_obj.created_at = datetime.now()
                    db_obj.updated_at = datetime.now()
                    db_obj_list.append(db_obj)

                    if hasattr(self.model, "chain_approval_name"):
                        from src.modules.workflows.services import WorkflowBase
                        await WorkflowBase.commit_chain_of_approval({
                            "guid": db_obj.guid,
                            "name": getattr(self.model, "chain_approval_name", ""),
                            "status": db_obj.status,
                            "action": "CREATE",
                            "reason": None,
                            "user": info.context.user.id,
                        })

            session.add_all(db_obj_list)
            await session.commit()

            if len(db_obj_list) == 1:
                return db_obj_list[0]
            return db_obj_list

    @staticmethod
    async def update(db_obj: ModelType, input_obj: UpdateSchemaType, info: Optional[Info] = None) -> ModelType:
        """Update an existing record, only setting fields that have a non-None value."""
        async with async_session_scope() as session:
            if not isinstance(input_obj, dict):
                input_obj = input_obj.dict() if hasattr(input_obj, "dict") else input_obj

            for key, value in input_obj.items():
                if value is not None:
                    setattr(db_obj, key, value)

            if info and hasattr(info.context, 'user') and info.context.user:
                db_obj.updated_by = info.context.user.id

            session.add(db_obj)
            await session.commit()
            await session.refresh(db_obj)
            return db_obj

    @staticmethod
    async def update_without_context(db_obj: ModelType, input_obj: UpdateSchemaType, user: int) -> ModelType:
        """Same as `update`, but stamps `updated_by` from a raw user id instead of a GraphQL `info` context
        (used by the dispensing pipeline, which runs outside a request context)."""
        async with async_session_scope() as session:
            if not isinstance(input_obj, dict):
                input_obj = input_obj.dict() if hasattr(input_obj, "dict") else input_obj
            for key, value in input_obj.items():
                if value is not None:
                    setattr(db_obj, key, value)
            db_obj.updated_by = user
            session.add(db_obj)
            await session.commit()
            await session.refresh(db_obj)
            return db_obj

    @staticmethod
    async def delete(db_obj: ModelType, info: Info) -> ModelType:
        """Soft delete a record."""
        async with async_session_scope() as session:
            if info and hasattr(info.context, 'user') and info.context.user:
                db_obj.deleted_by = info.context.user.id
                db_obj.updated_by = info.context.user.id
            db_obj.is_deleted = True
            session.add(db_obj)
            await session.commit()
            await session.refresh(db_obj)
            return db_obj

    @staticmethod
    async def lock_user_account(db_obj: ModelType, info: Info) -> ModelType:
        """Soft delete + deactivate a record (used for locking staff/user accounts)."""
        async with async_session_scope() as session:
            if info and hasattr(info.context, 'user') and info.context.user:
                db_obj.deleted_by = info.context.user.id
                db_obj.updated_by = info.context.user.id
            db_obj.is_deleted = True
            db_obj.is_active = False
            session.add(db_obj)
            await session.commit()
            await session.refresh(db_obj)
            return db_obj

    @staticmethod
    async def restore_deleted(db_obj: ModelType, info: Info) -> ModelType:
        """Restore a soft-deleted record."""
        async with async_session_scope() as session:
            if info and hasattr(info.context, 'user') and info.context.user:
                db_obj.updated_by = info.context.user.id
            db_obj.is_deleted = False
            db_obj.deleted_by = None
            db_obj.is_active = True
            session.add(db_obj)
            await session.commit()
            await session.refresh(db_obj)
            return db_obj

    async def remove_check_relations(self, guid: str, parent_id: str, child_models: List[RelatedModelType],
                                     info: Info) -> ModelType:
        """Soft delete a record, checking for relationships with child models."""
        async with async_session_scope() as session:
            stmt = select(self.model).filter_by(guid=guid)
            result = await session.execute(stmt)
            obj = result.scalar_one_or_none()
            if not obj:
                raise ValueError("Provided Entry not found!")

            for child_table in child_models:
                model_field = getattr(child_table, parent_id)
                child_entries = await session.execute(select(child_table).filter(model_field == obj.id))
                if child_entries.scalars().all():
                    raise ValueError("Cannot delete. Entry in use.")
            obj.deleted_at = pendulum.now()
            obj.deleted_by = info.context.user.id
            await session.commit()
            return obj

    async def get_multi_paginated(
            self,
            pagination,
            search_columns: List[str],
            search_node,
            relationships_to_join: List[str] = None,
            fields_to_load: List[str] = None,
            where_content: dict = None,
            group_by_columns: List[str] = None,
            order_by_columns: List[Tuple[str, str]] = None,
            comparison_filters: dict = None,
            with_creator: bool = False,
            with_updater: bool = False,
            _is_deleted: bool = False,
            _campus_guid_filter: Optional[str] = None,
    ) -> SearchOutput:
        async with async_session_scope() as session:
            model_attrs = (
                [getattr(self.model, field) for field in fields_to_load]
                if fields_to_load
                else [self.model]
            )
            stmt = select(*model_attrs).filter(self.model.is_deleted == _is_deleted)

            if _campus_guid_filter and hasattr(self.model, "campus_guid"):
                stmt = stmt.filter(self.model.campus_guid == _campus_guid_filter)

            # Pagination's own single-field filter (distinct from the free-text search below)
            if getattr(pagination, "filter", None) and pagination.filter.value:
                column_attr = getattr(self.model, pagination.filter.key, None)
                if column_attr:
                    stmt = stmt.filter(column_attr == pagination.filter.value)

            if comparison_filters:
                operators = {
                    ">": lambda c, v: c > v, "<": lambda c, v: c < v,
                    ">=": lambda c, v: c >= v, "<=": lambda c, v: c <= v,
                    "!=": lambda c, v: c != v, "=": lambda c, v: c == v,
                }
                for key, (operator, value) in comparison_filters.items():
                    column_attr = getattr(self.model, key, None)
                    if column_attr is not None and operator in operators:
                        stmt = stmt.filter(operators[operator](column_attr, value))

            if where_content:
                for key, value in where_content.items():
                    if "." in key:
                        relation_name, column_name = key.split(".", 1)
                        relation = getattr(self.model, relation_name, None)
                        if relation:
                            related_class = relation.mapper.class_
                            related_column = getattr(related_class, column_name, None)
                            if related_column:
                                stmt = stmt.join(related_class).filter(related_column == value)
                    else:
                        column_attr = getattr(self.model, key, None)
                        if column_attr:
                            stmt = stmt.filter(column_attr == value)

            search_q = pagination.search if pagination.search else ""
            filter_conditions = []
            joins = []

            for search_column in search_columns:
                if "." in search_column:  # Related field
                    relation_name, column_name = search_column.split(".", 1)
                    relation = getattr(self.model, relation_name, None)
                    if relation:
                        related_class = relation.mapper.class_
                        related_column = getattr(related_class, column_name, None)
                        if related_column:
                            filter_conditions.append(related_column.ilike(f"%{search_q}%"))
                            if relation_name not in joins:
                                joins.append(relation_name)
                else:
                    column_attr = getattr(self.model, search_column, None)
                    if column_attr:
                        filter_conditions.append(column_attr.ilike(f"%{search_q}%"))

            if joins:
                for join in joins:
                    stmt = stmt.join(getattr(self.model, join))

            if filter_conditions:
                stmt = stmt.filter(or_(*filter_conditions))

            if group_by_columns:
                group_by_attrs = [getattr(self.model, col) for col in group_by_columns if hasattr(self.model, col)]
                stmt = stmt.group_by(*group_by_attrs)

            if order_by_columns:
                for col, direction in order_by_columns:
                    column_attr = getattr(self.model, col, None)
                    if column_attr is not None:
                        stmt = stmt.order_by(column_attr.asc() if direction.lower() == "asc" else column_attr.desc())
            else:
                stmt = stmt.order_by(self.model.updated_at.desc())

            if relationships_to_join:
                for relationship_name in relationships_to_join:
                    stmt = stmt.options(joinedload(getattr(self.model, relationship_name)))

            total_count_stmt = select(func.count()).select_from(stmt)
            result = await session.execute(total_count_stmt)
            total_count = result.scalar()

            stmt = stmt.limit(pagination.limit).offset(pagination.offset * pagination.limit)

            result = await session.execute(stmt)
            items = result.scalars().all()
            if with_creator:
                await _attach_creators(items)
            if with_updater:
                await _attach_updaters(items)
            if hasattr(self.model, "campus_guid"):
                await _attach_campus(items)

            return search_node(items=items, total_count=total_count)

    async def get_multi_paginated_for_deleted(self, *args, **kwargs) -> SearchOutput:
        """Same as get_multi_paginated but over soft-deleted records (e.g. locked accounts)."""
        kwargs['_is_deleted'] = True
        return await self.get_multi_paginated(*args, **kwargs)

    async def get_multi_paginated_labtest(self, *args, campus_guid: str = None, **kwargs) -> SearchOutput:
        """
        Same as get_multi_paginated, restricted to one of two hardcoded campus
        GUIDs (lab-test listing only ever filters by one of these two
        specific campuses in the original code - preserved as-is rather than
        guessed at, since this is pre-existing hospital-specific behavior).
        """
        if campus_guid in ('0b414402-d929-4c14-9bb6-07f148aac96a', '71bd79e0-d832-4c47-ae29-8c53f38ae6d2'):
            kwargs['_campus_guid_filter'] = campus_guid
        return await self.get_multi_paginated(*args, **kwargs)
