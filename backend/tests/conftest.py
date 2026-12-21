from asyncio import run
from types import SimpleNamespace

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.connection import Base, enable_sqlite_foreign_keys
from app.main import app


class FakeDeviceClient:
    def __init__(self):
        self.error = None
        self.apply_error = None
        self.configuration_error = None
        self.device_id = None
        self.reported_management_ip = None
        self.last_management_ip = None
        self.device_name = "Test AP"
        self.device_type = "Wireless Access Point"
        self.mac_address = "AA:BB:CC:DD:EE:01"
        self.applied_config_version = 0
        self.applied_device_metadata = {
            "device_name": self.device_name,
            "device_type": self.device_type,
            "mac_address": self.mac_address,
        }
        self.applied_configuration = {
            "ssid": None,
            "vlan_id": None,
            "location": None,
        }

    def get_device_info(self, management_ip):
        self.last_management_ip = management_ip
        if self.error:
            raise self.error
        return SimpleNamespace(
            device_id=self.device_id or f"test-{management_ip}",
            device_name=self.device_name,
            device_type=self.device_type,
            management_ip=self.reported_management_ip or management_ip,
            mac_address=self.mac_address,
        )

    def apply_configuration(self, management_ip, config_version, configuration):
        if self.apply_error:
            raise self.apply_error
        self.last_management_ip = management_ip
        self.applied_config_version = config_version
        self.applied_device_metadata = {
            field: configuration[field]
            for field in ("device_name", "device_type", "mac_address")
        }
        self.applied_configuration = {
            field: configuration[field]
            for field in ("ssid", "vlan_id", "location")
        }
        return SimpleNamespace(config_version=config_version)

    def get_configuration(self, management_ip):
        if self.configuration_error:
            raise self.configuration_error
        self.last_management_ip = management_ip
        return FakeConfigurationResponse(
            config_version=self.applied_config_version,
            **self.applied_device_metadata,
            **self.applied_configuration,
        )


class FakeConfigurationResponse:
    def __init__(
        self,
        config_version,
        device_name,
        device_type,
        mac_address,
        ssid,
        vlan_id,
        location,
    ):
        self.config_version = config_version
        self.device_name = device_name
        self.device_type = device_type
        self.mac_address = mac_address
        self.ssid = ssid
        self.vlan_id = vlan_id
        self.location = location
        self.updated_at = "2026-01-01T00:00:00+00:00"

    def HasField(self, field):
        return getattr(self, field) is not None


class SyncASGIClient:
    def __init__(self, asgi_app):
        self._app = asgi_app

    def request(self, method, url, **kwargs):
        async def send_request():
            transport = ASGITransport(app=self._app)
            async with AsyncClient(
                transport=transport,
                base_url="http://testserver",
            ) as client:
                return await client.request(method, url, **kwargs)

        return run(send_request())

    def get(self, url, **kwargs):
        return self.request("GET", url, **kwargs)

    def post(self, url, **kwargs):
        return self.request("POST", url, **kwargs)

    def put(self, url, **kwargs):
        return self.request("PUT", url, **kwargs)

    def delete(self, url, **kwargs):
        return self.request("DELETE", url, **kwargs)


@pytest.fixture
def session_factory():
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    enable_sqlite_foreign_keys(test_engine)
    Base.metadata.create_all(bind=test_engine)
    factory = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=test_engine,
    )

    yield factory

    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()


@pytest.fixture
def db_session(session_factory):
    with session_factory() as session:
        yield session


@pytest.fixture
def client(session_factory):
    from app.api.devices import get_device_client
    from app.api.config import get_device_client as get_config_device_client
    from app.database.connection import get_db

    fake_device_client = FakeDeviceClient()

    def override_get_db():
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_device_client] = lambda: fake_device_client
    app.dependency_overrides[get_config_device_client] = lambda: fake_device_client
    try:
        test_client = SyncASGIClient(app)
        test_client.fake_device_client = fake_device_client
        yield test_client
    finally:
        app.dependency_overrides.pop(get_db, None)
        app.dependency_overrides.pop(get_device_client, None)
        app.dependency_overrides.pop(get_config_device_client, None)
