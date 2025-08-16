#!/usr/bin/env python3
import json
import logging
import smtplib
import sys
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from typing import List

from custom_types import (
    CheckResult,
    Service,
    Config,
    ServicesState,
    ServiceType,
)
from email_builder import EmailBuilder
from health_checks import HealthCheckFactory

# env vars
config_path = Path(__file__).parent / "health-check-config.json"

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ServicesHealthWatchdog:
    def __init__(self):
        self.config = self._load_config()
        self.health_check_factory = HealthCheckFactory(self.config)
        self.recipients = self.config.recipients
        self.email_builder = EmailBuilder()

    def run(self) -> None:
        results = self._check_all_services()
        unhealthy_services = self.get_unhealthy_services(results)

        if unhealthy_services:
            logger.warning(f"Total unhealthy services: {len(unhealthy_services)}")
            self.send_notification(unhealthy_services)

    def _check_all_services(self) -> List[ServicesState]:
        results = []

        for service in self.config.services:
            result = self._check_service(service)
            results.append(
                ServicesState(service=service, healthy=result[0], message=result[1])
            )

            if result[0]:
                logger.info(f"Service {service.name} is healthy: {result[1]}")
            else:
                logger.error(
                    f"Service {service.name} is unhealthy: {result[1][:30]}..."
                )

        return results

    def _check_service(self, service: Service) -> CheckResult:
        service_type = ServiceType(service.type)
        service_name = service.name

        if not service_type or not service_name:
            return False, "Invalid service configuration: missing type or name"

        logger.info(f"Checking {service_type} service: {service_name}")

        health_check = self.health_check_factory.get_health_check(service_type)
        return health_check.check(service_name)

    def get_unhealthy_services(
        self, results: List[ServicesState]
    ) -> List[ServicesState]:
        return [result for result in results if not result.healthy]

    def send_notification(self, unhealthy_services: List[ServicesState]):
        subject = f"Error Alert: {', '.join([state.service.name for state in unhealthy_services])}"
        email_body = self.email_builder.build_email(unhealthy_services)
        self._send_email(self.recipients, subject, email_body)

    def _send_email(self, recipients: List[str], subject: str, body: str):
        try:
            with smtplib.SMTP(self.config.mail_host, self.config.mail_port) as server:
                server.starttls()
                server.login(self.config.mail_user, self.config.mail_password)

                for recipient in recipients:
                    msg = MIMEMultipart()
                    msg["From"] = self.config.mail_default_from_email
                    msg["To"] = recipient
                    msg["Subject"] = subject

                    msg.attach(MIMEText(body, "plain"))
                    server.sendmail(
                        self.config.mail_default_from_email, recipient, msg.as_string()
                    )

                    logger.info(f"Notification sent successfully to {recipient}")
        except Exception as e:
            logger.error(f"Failed to send email notification: {e}")

    def _load_config(self) -> Config:
        try:
            with open(config_path, "r") as f:
                config = json.load(f)
                return Config(
                    services=[Service(**service) for service in config["services"]],
                    recipients=config["recipients"],
                    mail_host=config["mail_server"]["host"],
                    mail_port=config["mail_server"]["port"],
                    mail_user=config["mail_server"]["user"],
                    mail_password=config["mail_server"]["password"],
                    mail_use_tls=config["mail_server"]["use_tls"],
                    mail_default_from_email=config["mail_server"]["default_from_email"],
                )
        except FileNotFoundError:
            logger.error(f"Configuration file {config_path} not found")
            sys.exit(1)
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in configuration file: {e}")
            sys.exit(1)


def main():
    logger.info("Starting service health check...")
    watchdog = ServicesHealthWatchdog()
    watchdog.run()


if __name__ == "__main__":
    main()
