import subprocess
import os
from .constant import RESULT_HOME, DATA_HOME, BIND_SCRIPT_HOME


seperator = os.sep


def sbatch_NA_Statistic(uuid, group_name=None):
    command = [
        "sbatch",
        f"--job-name={uuid.replace('-', '_')}",
        f"--output={RESULT_HOME}{seperator}{uuid}{seperator}Pipeline.out",
        f"--error={RESULT_HOME}{seperator}{uuid}{seperator}Pipeline.err",
        f"{BIND_SCRIPT_HOME}{seperator}NAStatisticScript.sh",
        uuid,
        group_name if group_name else '',
    ]

    result = subprocess.run(command, capture_output=True, text=True)

    if result.returncode == 0:
        return True
    else:
        return False


def sbatch_NA_Statistic_Classification(uuid, k, th, group_name=None, grp=None):
    command = [
        "sbatch",
        f"--job-name={uuid.replace('-', '_')}",
        f"--output={RESULT_HOME}{seperator}{uuid}{seperator}Pipeline.out",
        f"--error={RESULT_HOME}{seperator}{uuid}{seperator}Pipeline.err",
        f"{BIND_SCRIPT_HOME}{seperator}NAStatisticClassification.sh",
        uuid,
        k,
        th,
        group_name if group_name else '',
        grp if grp else '',
    ]

    result = subprocess.run(command, capture_output=True, text=True)

    if result.returncode == 0:
        return True
    else:
        return False


def sbatch_NA_PPI(uuid, k, th, reward, penalty, group_name=None, grp=None):
    command = [
        "sbatch",
        f"--job-name={uuid.replace('-', '_')}",
        f"--output={RESULT_HOME}{seperator}{uuid}{seperator}Pipeline.out",
        f"--error={RESULT_HOME}{seperator}{uuid}{seperator}Pipeline.err",
        f"{BIND_SCRIPT_HOME}{seperator}NAPPI.sh",
        uuid,
        k,
        th,
        reward,
        penalty,
        group_name if group_name else '',
        grp if grp else '',
    ]

    result = subprocess.run(command, capture_output=True, text=True)

    if result.returncode == 0:
        return True
    else:
        return False
