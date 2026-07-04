import asyncio
from typing import List

from jinja2 import Environment, FileSystemLoader
from mailtrap import Address
from pydantic import BaseModel, EmailStr
import mailtrap as mt

from src.setup.setting import settings

MAIL_SETTINGS = settings.MAIL_SETTINGS

env = Environment(loader=FileSystemLoader("src/templates/mail"))


class MailType(BaseModel):
    email: EmailStr
    name: str


class EmailService:
    def __init__(self):
        self.template_env = env

    async def send_email(self, to_emails: List[MailType], subject: str, context: dict):
        """Runs the email sending process asynchronously in the background."""
        asyncio.create_task(self._send_email_task(to_emails, subject, "send-mail.html", context))

    async def _send_email_task(self, to_emails: List[MailType], subject: str, template_name: str, context: dict):
        mail_from_address = MAIL_SETTINGS["MAIL_FROM_ADDRESS"]

        template = self.template_env.get_template(template_name)
        email_content = template.render(context)

        recipients = [Address(email=rec.email, name=rec.name) for rec in to_emails]

        mail = mt.Mail(
            sender=mt.Address(email=mail_from_address, name="MUST-SERVICES"),
            to=recipients,
            subject=subject,
            html=email_content,
            category="Integration Test",
        )

        client = mt.MailtrapClient(token=MAIL_SETTINGS["MAIL_PASSWORD"])
        await asyncio.to_thread(client.send, mail)
