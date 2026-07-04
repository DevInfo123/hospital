import asyncio
import io
import os
from typing import List, Optional

import ldap
from ldif import LDIFParser
from ldap3 import Server, Connection, ALL, SUBTREE
from ldap3.core.exceptions import LDAPException

from src.helpers.others import verify_password, is_valid_username
from src.setup.setting import settings


class LDAPManager:
    def __init__(self):
        self.server = Server(settings.LDAP_SERVER, get_info=ALL, connect_timeout=5)
        self.conn = None
        self.base_directory = os.path.dirname(os.path.abspath(__file__))

    def connect(self):
        try:
            self.conn = Connection(
                self.server,
                user=settings.LDAP_USER_DN,
                password=settings.LDAP_USER_PASSWORD,
                auto_bind=True,
                receive_timeout=10
            )
        except LDAPException as e:
            print(f"Failed to connect to LDAP server: {e}")
            self.conn = None

    def unbind(self):
        if self.conn and self.conn.bound:
            self.conn.unbind()

    def add_user(self, user_input):
        if not self.conn or not self.conn.bound:
            self.connect()
            if not self.conn:
                print("Failed to connect and bind to LDAP.")
                return False

        if user_input.user_type == "staff":
            ou = "staff"
        elif user_input.user_type == "student":
            ou = "students"
        else:
            print("Invalid user type. Use 'staff' or 'student'.")
            return False

        user_status = 'active' if user_input.is_active else 'inactive'
        user_dn = f"cn={user_input.guid},ou={ou},{settings.LDAP_BASE_DN}"

        attributes = {
            'objectClass': ['top', 'person', 'organizationalPerson', 'inetOrgPerson'],
            'cn': user_input.guid,
            'uid': user_input.username,
            'sn': user_status,
            'givenName': f"{user_input.first_name} {user_input.last_name}",
            'mail': user_input.email,
            'userPassword': user_input.password,
            'telephoneNumber': user_input.phone_number,
            'description': user_input.user_type,
        }

        try:
            self.conn.add(dn=user_dn, attributes=attributes)
            if self.conn.result['description'] == 'success':
                return True
            else:
                print(f"Failed to add user: {self.conn.result}")
                return False
        except LDAPException as e:
            print(f"LDAP error while adding user: {e}")
            return False
        finally:
            self.unbind()

    def login_user(self, username_input: str, password_input: str, log: str = ""):
        """Authenticate user by username and password"""
        if not is_valid_username(username_input):
            print(f"{username_input} is Invalid username format.")
            return None

        if not self.conn or not self.conn.bound:
            self.connect()
            if not self.conn:
                print("Failed to connect and bind to LDAP.")
                return None

        search_filter = f"(uid={username_input})"
        attributes = ['uid', 'cn', 'sn', 'givenName', 'mail', 'telephoneNumber', 'description', 'userPassword']

        self.conn.search('ou=staff,dc=localserver,dc=ldap', search_filter, SUBTREE, attributes=attributes)
        print(f"{username_input} {log}")
        if self.conn.entries:
            stored_password_hash = self.conn.entries[0].userPassword.value
            print(f"{username_input} found, validating password...")
            self.unbind()
            if verify_password(password_input, stored_password_hash):
                return {
                    "guid": self.conn.entries[0].cn.value,
                    "username": self.conn.entries[0].uid.value,
                    "full_name": self.conn.entries[0].givenName.value,
                    "email": self.conn.entries[0].mail.value,
                    "status": True if self.conn.entries[0].sn.value == 'active' else False,
                    "phone_number": self.conn.entries[0].telephoneNumber.value,
                    "user_type": self.conn.entries[0].description.value,
                }
            else:
                return None
        else:
            self.conn.unbind()
            return None

    def validate_ldap_username(self, email: str):
        if not self.conn or not self.conn.bound:
            self.connect()
            if not self.conn:
                print("Failed to connect and bind to LDAP.")
                return None

        search_filter = f"(mail={email})"
        attributes = ['uid', 'cn', 'sn', 'givenName', 'mail']
        self.conn.search('ou=staff,dc=localserver,dc=ldap', search_filter, SUBTREE, attributes=attributes)
        if self.conn.entries:
            self.unbind()
            return {
                "guid": self.conn.entries[0].cn.value,
                "username": self.conn.entries[0].uid.value,
                "full_name": self.conn.entries[0].givenName.value,
                "email": self.conn.entries[0].mail.value,
                "status": True if self.conn.entries[0].sn.value == 'active' else False,
            }
        else:
            self.conn.unbind()
            return None

    def push_ldif_file(self, ldif_file_name: str):
        """Push the LDIF file from the base directory to LDAP."""
        ldif_file_path = os.path.join(self.base_directory, ldif_file_name)

        if not os.path.exists(ldif_file_path):
            print(f"LDIF file {ldif_file_name} not found in the base directory.")
            return

        try:
            with open(ldif_file_path, 'r') as file:
                ldif_data = file.read()
                print(f"Read LDIF file: {ldif_file_name}")
                self.add_ldif_entries(ldif_data)
        except Exception as e:
            print(f"Error reading LDIF file {ldif_file_name}: {e}")

    def add_ldif_entries(self, ldif_data: str):
        try:
            if not ldif_data.strip():
                print("LDIF data is empty.")
                return

            ldif_file = io.StringIO(ldif_data)
            parser = LDIFParser(ldif_file)
            entries = list(parser.parse())

            if not entries:
                print("No entries found in the LDIF file.")
                return

            for dn, entry in entries:
                print(f"Processing DN: {dn}")
                if 'objectClass' not in entry:
                    print(f"Skipping {dn} due to missing 'objectClass'.")
                    continue
                if not self.conn.add(dn, entry['objectClass'], attributes=entry):
                    print(f"Failed to add entry: {self.conn.result}")
                else:
                    print(f"Successfully added: {dn}")
        except Exception as e:
            print(f"Error adding LDIF entries to LDAP: {e}")

    def update_user_fields(self, user_input, fields: dict):
        """Update specified fields for a user in the LDAP directory."""
        if not self.conn or not self.conn.bound:
            self.connect()
            if not self.conn:
                print("Failed to connect and bind to LDAP.")
                return False

        if user_input.user_type == "staff":
            ou = "staff"
        elif user_input.user_type == "student":
            ou = "students"
        else:
            print("Invalid user type. Use 'staff' or 'student'.")
            return False

        user_dn = f"cn={user_input.guid},ou={ou},{settings.LDAP_BASE_DN}"

        try:
            modifications = {key: [(ldap.MOD_REPLACE, value)] for key, value in fields.items()}
            self.conn.modify(dn=user_dn, changes=modifications)
            if self.conn.result['description'] == 'success':
                print(f"Successfully updated fields for {user_dn}: {fields}")
                return True
            else:
                print(f"Failed to update fields for {user_dn}: {self.conn.result}")
                return False
        except LDAPException as e:
            print(f"LDAP error while updating fields for {user_dn}: {e}")
            return False
        finally:
            self.unbind()


async def sync_user_to_ldap(user_guid: str, request_type: str = 'add', update_fields: Optional[dict] = None):
    """
    Push a user add/update to the LDAP directory.

    Formerly the `ldap-routing-key` RabbitMQ self-loop (muas published to
    itself purely to run the blocking ldap3 I/O off the request/response
    path). Now called directly - wrap the call in `asyncio.create_task(...)`
    at the call site to keep that same fire-and-forget timing; the actual
    ldap3 calls run in a thread here so they never block the event loop.
    """
    from src.modules.users.services import UserBase
    user_data = await UserBase.get(user_guid)
    if not user_data:
        return

    ldap_manager = LDAPManager()
    if request_type == 'add':
        await asyncio.to_thread(ldap_manager.add_user, user_data)
    elif request_type == 'update':
        if update_fields is None:
            user_status = 'active' if user_data.is_active else 'inactive'
            update_fields = {
                'sn': user_status,
                'givenName': f"{user_data.first_name} {user_data.middle_name} {user_data.last_name}",
                'mail': user_data.email,
                'telephoneNumber': user_data.phone_number
            }
        await asyncio.to_thread(ldap_manager.update_user_fields, user_data, update_fields)
