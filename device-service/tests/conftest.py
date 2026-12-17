from pathlib import Path
import sys

import pytest
from grpc_tools import protoc


@pytest.fixture(scope="session", autouse=True)
def generate_protocol_modules(tmp_path_factory):
    repository_root = Path(__file__).resolve().parents[2]
    proto_file = repository_root / "proto" / "device.proto"
    output_dir = tmp_path_factory.mktemp("generated-proto")

    result = protoc.main(
        [
            "grpc_tools.protoc",
            f"-I{proto_file.parent}",
            f"--python_out={output_dir}",
            f"--grpc_python_out={output_dir}",
            str(proto_file),
        ]
    )
    if result != 0:
        raise RuntimeError(f"Protocol Buffer generation failed with code {result}")

    sys.path.insert(0, str(output_dir))
    yield
    sys.path.remove(str(output_dir))
    sys.modules.pop("device_pb2", None)
    sys.modules.pop("device_pb2_grpc", None)
