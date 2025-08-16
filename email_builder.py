import logging
from datetime import datetime
from string import Template
from typing import List

from custom_types import ServicesState

logger = logging.getLogger(__name__)


class EmailBuilder:
    TEMPLATE_FILE = "email_plain_text.txt"

    def build_email(self, unhealthy_services: List[ServicesState]) -> str:
        with open(self.TEMPLATE_FILE) as f:
            template = Template(f.read())

        services_list = []
        for state in unhealthy_services:
            services_list.append(
                f"\n- Service: {state.service.name} | {state.service.description} \n"
                f"\n ↓ Details ↓ \n{state.message}\n"
            )

        services_text = "\n".join(services_list)

        return template.substitute(
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            unhealthy_count=len(unhealthy_services),
            unhealthy_services=services_text.strip(),
        )
