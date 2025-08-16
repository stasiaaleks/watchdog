from dataclasses import dataclass
from enum import Enum
from typing import List, Tuple


class ServiceType(Enum):
    DOCKER = "docker"
    SYSTEMD = "systemd"


Healthy = bool
Message = str
CheckResult = Tuple[Healthy, Message]


@dataclass
class Service:
    name: str
    type: ServiceType
    description: str


@dataclass
class Config:
    services: List[Service]
    recipients: List[str]
    mail_host: str
    mail_port: int
    mail_user: str
    mail_password: str
    mail_use_tls: bool
    mail_default_from_email: str

@dataclass
class ServicesState:
    service: Service
    healthy: bool
    message: str
