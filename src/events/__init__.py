from src.events.event_handler import db_action_listener
from src.models import *

db_action_listener(StaffTermModel)
db_action_listener(StaffModel)
db_action_listener(UserModel)
db_action_listener(RoleModel)
db_action_listener(CollegeModel)
