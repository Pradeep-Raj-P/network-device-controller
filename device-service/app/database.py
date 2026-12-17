from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
from typing import Optional


class StaleConfigurationError(ValueError):
    pass


class DeviceDatabase:
    _CONFIGURATION_FIELDS = {
        "device_name",
        "device_type",
        "mac_address",
        "ssid",
        "vlan_id",
        "location",
    }

    def __init__(
        self,
        path: str,
        device_id: str,
        device_name: str,
        device_type: str,
        management_ip: str,
        mac_address: Optional[str] = None,
    ):
        self.path = Path(path)
        self.device_id = device_id
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize(
            device_name=device_name,
            device_type=device_type,
            management_ip=management_ip,
            mac_address=mac_address,
        )

    def _initialize(
        self,
        device_name: str,
        device_type: str,
        management_ip: str,
        mac_address: Optional[str],
    ) -> None:
        with self._connection() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS device_identity (
                    device_id TEXT PRIMARY KEY,
                    management_ip TEXT NOT NULL UNIQUE,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS applied_configuration (
                    device_id TEXT PRIMARY KEY
                        REFERENCES device_identity(device_id) ON DELETE CASCADE,
                    device_name TEXT NOT NULL,
                    device_type TEXT NOT NULL,
                    mac_address TEXT,
                    ssid TEXT,
                    vlan_id INTEGER
                        CHECK (vlan_id IS NULL OR vlan_id BETWEEN 1 AND 4094),
                    location TEXT,
                    config_version INTEGER NOT NULL DEFAULT 0,
                    updated_at TEXT NOT NULL
                );
                """
            )

            existing_identity = connection.execute(
                "SELECT device_id, management_ip FROM device_identity"
            ).fetchone()
            if existing_identity:
                if (
                    existing_identity["device_id"] != self.device_id
                    or existing_identity["management_ip"] != management_ip
                ):
                    raise ValueError(
                        "Persisted device identity does not match container configuration"
                    )
            else:
                connection.execute(
                    """
                    INSERT INTO device_identity (device_id, management_ip, created_at)
                    VALUES (?, ?, ?)
                    """,
                    (self.device_id, management_ip, self._now()),
                )

            connection.execute(
                """
                INSERT OR IGNORE INTO applied_configuration (
                    device_id, device_name, device_type, mac_address,
                    config_version, updated_at
                ) VALUES (?, ?, ?, ?, 0, ?)
                """,
                (
                    self.device_id,
                    device_name,
                    device_type,
                    mac_address,
                    self._now(),
                ),
            )

    def get_device_info(self) -> dict:
        with self._connection() as connection:
            row = connection.execute(
                """
                SELECT identity.device_id, identity.management_ip,
                       config.device_name, config.device_type, config.mac_address
                FROM device_identity AS identity
                JOIN applied_configuration AS config USING (device_id)
                WHERE identity.device_id = ?
                """,
                (self.device_id,),
            ).fetchone()
            return dict(row)

    def get_configuration(self) -> dict:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT * FROM applied_configuration WHERE device_id = ?",
                (self.device_id,),
            ).fetchone()
            return dict(row)

    def apply_configuration(self, config_version: int, changes: dict) -> dict:
        unknown_fields = set(changes) - self._CONFIGURATION_FIELDS
        if unknown_fields:
            raise ValueError("Unsupported configuration field")
        if not changes:
            raise ValueError("At least one configuration field must be provided")
        if config_version < 1:
            raise ValueError("Configuration version must be positive")
        if changes.get("device_name") is None and "device_name" in changes:
            raise ValueError("Device name cannot be cleared")
        if changes.get("device_type") is None and "device_type" in changes:
            raise ValueError("Device type cannot be cleared")
        vlan_id = changes.get("vlan_id")
        if vlan_id is not None and not 1 <= vlan_id <= 4094:
            raise ValueError("VLAN ID must be between 1 and 4094")

        with self._connection() as connection:
            current = connection.execute(
                "SELECT * FROM applied_configuration WHERE device_id = ?",
                (self.device_id,),
            ).fetchone()
            current_version = current["config_version"]

            if config_version < current_version:
                raise StaleConfigurationError(
                    "Configuration version is older than the applied version"
                )
            if config_version == current_version:
                if any(current[field] != value for field, value in changes.items()):
                    raise StaleConfigurationError(
                        "Configuration version was already used for different values"
                    )
                return dict(current)

            assignments = ", ".join(f"{field} = ?" for field in changes)
            values = list(changes.values())
            values.extend((config_version, self._now(), self.device_id))
            connection.execute(
                f"""
                UPDATE applied_configuration
                SET {assignments}, config_version = ?, updated_at = ?
                WHERE device_id = ?
                """,
                values,
            )
            updated = connection.execute(
                "SELECT * FROM applied_configuration WHERE device_id = ?",
                (self.device_id,),
            ).fetchone()
            return dict(updated)

    @contextmanager
    def _connection(self):
        with closing(sqlite3.connect(self.path, timeout=5)) as connection:
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys=ON")
            with connection:
                yield connection

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()