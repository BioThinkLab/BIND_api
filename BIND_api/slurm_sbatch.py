import subprocess
import os
from .constant import RESULT_HOME, DATA_HOME, BIND_SCRIPT_HOME


seperator = os.sep


def sbatch_NA_Statistic(uuid, group_name=None):
    command = [
        "sbatch",
        f"--job-name={uuid}",
        f"--output={RESULT_HOME}{seperator}{uuid}{seperator}NAStatistic.out",
        f"--error={RESULT_HOME}{seperator}{uuid}{seperator}NAStatistic.err",
        f"{BIND_SCRIPT_HOME}{seperator}NAStatisticScript.sh",
        uuid,
        group_name if group_name else '',
    ]

    result = subprocess.run(command, capture_output=True, text=True)

    if result.returncode == 0:
        return True
    else:
        return False
