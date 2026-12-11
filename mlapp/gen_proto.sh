#!/usr/bin/env bash
# proto/ml_service.proto → ml_api/, web/ml_client/ 에 Python gRPC 코드 생성
set -euo pipefail
cd "$(dirname "$0")"
gen() {
  uv run --quiet --no-project --with grpcio-tools==1.86.0 python -m grpc_tools.protoc \
    -I proto --python_out="$1" --grpc_python_out="$1" proto/ml_service.proto
}
gen ml_api
gen web/ml_client
# web 쪽은 패키지(ml_client) 안에 두므로 생성 코드의 절대 import 를 상대 import 로 바꾼다
sed -i 's/^import ml_service_pb2 as/from . import ml_service_pb2 as/' web/ml_client/ml_service_pb2_grpc.py
echo "generated: ml_api/ml_service_pb2*.py, web/ml_client/ml_service_pb2*.py"
