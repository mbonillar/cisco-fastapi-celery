"""Swap mock collection for Netmiko without changing the API or Celery task."""
import time

from app.config import get_settings
from app.inventory import Device
from app.schemas import Command


def collect(device: Device, command: Command) -> str:
    settings = get_settings()
    if settings.device_mode == "mock":
        time.sleep(settings.simulated_delay_seconds)
        return (
            f"{device.name}# {command.value}\n"
            f"! SIMULATED OUTPUT - NO DEVICE WAS CONTACTED\n"
            f"Device: {device.name} ({device.device_type})\n"
            f"Command: {command.value}\n"
            f"Status: OK\n"
        )

    if not settings.device_username or not settings.device_password:
        raise RuntimeError("SSH credentials not configured in environment")

    from netmiko import ConnectHandler

    with ConnectHandler(
        device_type=device.device_type,
        host=device.host,
        username=settings.device_username,
        password=settings.device_password,
        conn_timeout=10,
        auth_timeout=10,
        banner_timeout=10,
    ) as connection:
        return connection.send_command(command.value, read_timeout=60)
