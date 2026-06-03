"""OCI Object Storage publishing helpers using OCI CLI profile auth."""

from __future__ import annotations

import subprocess
from pathlib import Path


def upload_file_with_oci_cli(
    *,
    profile: str,
    namespace: str,
    bucket: str,
    object_name: str,
    file_path: Path,
) -> None:
    """Upload one file to OCI Object Storage using OCI CLI.

    Args:
        profile: OCI CLI config profile name.
        namespace: OCI namespace name.
        bucket: Object Storage bucket name.
        object_name: Object key to write in bucket.
        file_path: Local file path to upload.

    Raises:
        RuntimeError: If OCI CLI upload fails.
    """

    command = [
        "oci",
        "os",
        "object",
        "put",
        "--profile",
        profile,
        "--namespace-name",
        namespace,
        "--bucket-name",
        bucket,
        "--name",
        object_name,
        "--file",
        str(file_path),
        "--force",
    ]
    result = subprocess.run(command, check=False, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(
            f"OCI upload failed for {object_name}: {result.stderr.strip() or result.stdout.strip()}"
        )
