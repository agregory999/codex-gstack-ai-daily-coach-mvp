"""Configuration helpers for admin API settings."""

from __future__ import annotations

import os


class Settings:
    """Runtime settings loaded from environment variables."""

    def __init__(self) -> None:
        """Load settings with safe defaults for local development."""

        self.admin_token = os.getenv("ADMIN_TOKEN", "change-me")
        self.data_root = os.getenv("DATA_ROOT", "data")
        self.oci_upload_enabled = os.getenv("OCI_UPLOAD_ENABLED", "false").lower() == "true"
        self.oci_profile = os.getenv("OCI_PROFILE", "ANDGRE-5678")
        self.oci_namespace = os.getenv("OCI_NAMESPACE", "idxhxzdpc23m")
        self.oci_bucket = os.getenv("OCI_BUCKET", "hackathon-ai-daily-lesson")
        self.oci_region = os.getenv("OCI_REGION", "us-ashburn-1")
        self.oci_published_prefix = os.getenv("OCI_PUBLISHED_PREFIX", "published")
        self.par_base_url = os.getenv(
            "PAR_BASE_URL",
            "https://objectstorage.us-ashburn-1.oraclecloud.com/p/4rJkpq2r2cbVBdks_LX6gL-qp3CWaYSSmSzdmtGPRQ15L63WHvLpf2PSwGn3sW-c/n/idxhxzdpc23m/b/hackathon-ai-daily-lesson/o/",
        )


def get_settings() -> Settings:
    """Create settings instance.

    Returns:
        Runtime settings object.
    """

    return Settings()
