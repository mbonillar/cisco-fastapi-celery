from enum import StrEnum

from pydantic import BaseModel, Field, field_validator


class Command(StrEnum):
    INTERFACE_STATUS = "show interface status"
    RUNNING_CONFIG = "show running-config"
    IP_INTERFACE_BRIEF = "show ip interface brief"
    OSPF_NEIGHBOR = "show ip ospf neighbor"


class JobRequest(BaseModel):
    command: Command
    devices: list[str] = Field(min_length=1, max_length=1000)

    @field_validator("devices")
    @classmethod
    def no_duplicates(cls, values: list[str]) -> list[str]:
        if len(values) != len(set(values)):
            raise ValueError("devices must be unique")
        return values
