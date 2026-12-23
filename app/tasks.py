from app.celery_app import celery_app
from app.devices import collect
from app.inventory import INVENTORY
from app.schemas import Command
from app.storage import save_output


@celery_app.task(name="network.collect_command")
def collect_command(job_id: str, device_name: str, command_value: str) -> dict:
    # Revalidate at execution time so workers cannot run arbitrary commands/targets.
    device = INVENTORY[device_name]
    command = Command(command_value)
    output = collect(device, command)
    path = save_output(job_id, device_name, command.name.lower(), output)
    return {"device": device_name, "status": "completed", "file": path}
