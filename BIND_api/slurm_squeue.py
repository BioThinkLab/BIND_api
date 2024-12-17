import subprocess
import os
from .constant import BIND_SCRIPT_HOME

seperator = os.sep


def squeue_by_job_name(uuid):
    command = [
        f"{BIND_SCRIPT_HOME}{seperator}SqueueByName.sh",
        uuid.replace('-', '_')
    ]

    result = subprocess.run(command, capture_output=True, text=True)

    if result.returncode == 0:
        return result.stdout.strip()
    else:
        return False
