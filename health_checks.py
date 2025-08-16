import logging
import subprocess
from abc import abstractmethod
from typing import List, Protocol

from custom_types import CheckResult, Config, ServiceType

logger = logging.getLogger(__name__)


class HealthCheck(Protocol):
    MAX_LOGS_LINES = 20

    @abstractmethod
    def check(self, service_name: str) -> CheckResult:
        pass

    def _run_command(self, command: List[str]) -> CheckResult:
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=30)
            return result.returncode == 0, result.stdout.strip()
        except subprocess.TimeoutExpired:
            logger.error(f"Command timed out: {' '.join(command)}")
            return False, "Command timed out"
        except Exception as e:
            logger.error(f"Error running command {' '.join(command)}: {e}")
            return False, str(e)


class DockerHealthCheck(HealthCheck):
    def check(self, service_name: str) -> CheckResult:
        return_code, stdout = self._run_command(
            [
                "docker",
                "ps",
                "--filter",
                f"name={service_name}",
                "--format",
                "{{.Names}}",
            ]
        )

        if return_code != 0 or stdout.strip() == "":
            logs = self.get_logs(service_name)
            return (
                False,
                f"Docker container '{service_name}' is not running\n\n ** Logs ** \n{logs}",
            )

        success, output = self._run_command(
            ["docker", "inspect", "--format", "{{.State.Health.Status}}", service_name]
        )

        if success and output:
            if output == "healthy":
                return True, f"Docker container '{service_name}' is healthy"
            elif output == "unhealthy":
                return False, f"Docker container '{service_name}' is unhealthy"
            elif output == "starting":
                return True, f"Docker container '{service_name}' is starting"
            else:
                return True, f"Docker container '{service_name}' is running"
        else:
            return (
                False,
                f"Failed to get health status for Docker container '{service_name}'",
            )

    def get_logs(self, container_name: str) -> str:
        _, logs = self._run_command(
            ["docker", "logs", "--tail", str(self.MAX_LOGS_LINES), container_name]
        )

        return logs or "Failed to get logs"


class SystemdHealthCheck(HealthCheck):
    def check(self, service_name: str) -> CheckResult:
        is_active, _ = self._run_command(
            ["systemctl", "is-active", "--quiet", service_name]
        )

        if is_active:
            return True, f"Systemd service '{service_name}' is active"
        else:
            _, status = self._run_command(
                ["systemctl", "status", service_name, "--no-pager", "-l"]
            )
            logs = self.get_logs(service_name)
            return False, f"{status}\n\n ** Logs ** \n{logs}"

    def get_logs(self, service_name: str) -> str:
        _, logs = self._run_command(
            [
                "journalctl",
                "-u",
                service_name,
                "--no-pager",
                "-n",
                str(self.MAX_LOGS_LINES),
            ]
        )

        return logs or "Failed to get logs"


class HealthCheckFactory:
    def __init__(self, config: Config):
        self.config = config

    def get_health_check(self, service_type: ServiceType) -> HealthCheck:
        if service_type == ServiceType.DOCKER:
            return DockerHealthCheck()
        elif service_type == ServiceType.SYSTEMD:
            return SystemdHealthCheck()
