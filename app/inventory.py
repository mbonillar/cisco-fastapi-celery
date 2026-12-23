"""Lab inventory: API accepts device names, NOT arbitrary IP addresses."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Device:
    name: str
    host: str
    device_type: str


# Replace these documentation IPs with reachable devices only when ready for SSH.
INVENTORY = {
    f"switch{i:02d}": Device(
        name=f"switch{i:02d}",
        host=f"192.0.2.{i}",
        device_type="cisco_ios" if i <= 6 else "cisco_nxos",
    )
    for i in range(1, 13)
}
