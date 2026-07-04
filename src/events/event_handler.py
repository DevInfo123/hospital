import asyncio
from importlib import import_module

from sqlalchemy import event, inspect, select
from sqlalchemy.exc import NoResultFound
from sqlalchemy.orm.attributes import get_history

from src.setup.database import async_session_scope


async def track_changes(target, model_class):
    """Track changes for a model instance before it gets updated."""
    changes = []

    ignore_fields = ['updated_at']
    for column in target.__mapper__.c:
        if column.name in target.__dict__ and column.name not in ignore_fields:
            history = get_history(target, column.name)
            old_value = history.deleted[0] if history.deleted else None
            new_value = getattr(target, column.name)
            values = {
                'old': old_value,
                'new': new_value,
            }
            if old_value != new_value and old_value is not None:
                if '_id' in column.name:
                    value = await get_related_default_key(model_class.__name__, column.name, values)
                    if value:
                        values = value
                changes.append({
                    'field': convert_field_name(column.name),
                    'guid': getattr(target, 'guid', None),
                    'value': values
                })

    if changes:
        user_name = ""
        if target.updated_by:
            from src.modules.users.services import UserBase
            user_name = await UserBase.get_username(id_value=target.updated_by)
        data = {
            'model': model_class.__name__,
            'data': changes,
            'user': user_name
        }
        print(f"Changed Data for: {data}")
    return None


def db_action_listener(model_class):
    """Register the before_update/before_insert event listeners for any model class."""

    @event.listens_for(model_class, 'before_update')
    def receive_before_update(mapper, connection, target):
        asyncio.ensure_future(async_receive_before_update(target, model_class))

    @event.listens_for(model_class, 'before_insert')
    def receive_before_insert(mapper, connection, target):
        asyncio.ensure_future(targeted_new_entry(target, model_class))


async def async_receive_before_update(target, model_class):
    await track_changes(target, model_class)


async def get_related_default_key(model_name: str, field_name: str, field_value):
    async with async_session_scope() as session:
        try:
            module_name = "src.models"
            models_module = import_module(module_name)
            model_class = getattr(models_module, model_name, None)
            if not model_class:
                print(f"Model '{model_name}' not found in module '{module_name}'.")
                return None

            model_inspector = inspect(model_class)
            if field_name not in [col.key for col in model_inspector.columns]:
                print(f"Field '{field_name}' not found in model '{model_name}'.")
                return None

            related_model = None
            relationships = model_inspector.relationships
            for rel in relationships:
                if rel.key == field_name[:-3]:
                    related_model = rel.mapper.class_
                    break

            if not related_model:
                print(f"No related model found for field '{field_name}' in model '{model_name}'.")
                return None

            if isinstance(field_value, dict):
                results = {}
                for key, value in field_value.items():
                    stmt = select(getattr(related_model, related_model.default_key)).where(related_model.id == value)
                    result = await session.execute(stmt)
                    default_key_value = result.scalar()
                    if default_key_value is None:
                        raise ValueError(f"'default_key' not found or is null in the related table for id = {value}.")
                    results[key] = default_key_value
                return results

            stmt = select(getattr(related_model, related_model.default_key)).where(related_model.id == field_value)
            result = await session.execute(stmt)
            default_key_value = result.scalar()

            if default_key_value is None:
                raise ValueError(f"'default_key' not found or is null in the related table for id = {field_value}.")

            return default_key_value

        except NoResultFound:
            print(f"No record found in related table for id = {field_value}.")
            return None
        except Exception as e:
            print("error: ", str(e))
            return None


async def targeted_new_entry(target, model_class):
    new_values = []
    for column in target.__mapper__.c:
        if column.name not in ['updated_at', 'created_by', 'updated_by', 'is_deleted', 'deleted_by', 'created_at', 'guid']:
            value = getattr(target, column.name)

            if '_id' in column.name:
                check_value = await get_related_default_key(model_class.__name__, column.name, value)
                if check_value:
                    value = check_value

            new_values.append({'field_name': convert_field_name(column.name), 'value': value})
    from src.modules.users.services import UserBase
    user_name = ""
    if target.created_by:
        user_name = await UserBase.get_username(id_value=target.created_by)

    data = {
        'model': model_class.__name__,
        'guid': getattr(target, 'guid', None),
        'data': new_values,
        'user': user_name
    }
    print(f"Inserted Data: {data}")


def convert_field_name(field_name: str) -> str:
    if field_name.endswith('_id'):
        field_name = field_name[:-3]

    formatted_field_name = ' '.join(word.capitalize() for word in field_name.split('_'))

    return formatted_field_name
