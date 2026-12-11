# Python 개발 환경

## 구성

- venv: `~/python312` (Python 3.12). 의존성 명세: 루트 `requirements.txt` (`pip install -r requirements.txt`)
- GPU: RTX 4070 Laptop, WSL2. **WSL 에 시스템 CUDA 를 설치하지 않는다.**
  - 드라이버 `libcuda.so`: Windows NVIDIA 드라이버가 `/usr/lib/wsl/lib/` 로 제공
  - CUDA 런타임(cudart, cuDNN, cuBLAS, cuSOLVER …): `tensorflow[and-cuda]` 가 설치하는 `nvidia-*-cu12` pip 패키지 (`site-packages/nvidia/*/lib`)
  - GPU 가 없는 PC 에서도 `tensorflow[and-cuda]` 는 설치되고 CPU 로 동작한다 (CUDA 패키지 수 GB 를 받는 비용만 있다)
- 주요 버전 (2026-12-12): tensorflow 2.22.0, mlflow 3.18.1, protobuf 7.37.0, grpcio 1.86.0, fastapi 0.167.0, SQLAlchemy 2.1.10

## 발견 사항 (교안 반영 후보)

### 1. TF 2.21.0 은 pip CUDA 구성에서 GPU 를 인식하지 못한다

- 증상: `tf.config.list_physical_devices('GPU')` → `[]`, 로그 `Cannot dlopen some GPU libraries`.
  `TF_CPP_VMODULE=dso_loader=2` 로 보면 `Could not load dynamic library 'libcusolver.so.11'`. 다른 CUDA 라이브러리는 로드된다.
- 원인: pip TF 는 `site-packages/nvidia/*/lib` 를 바이너리의 RUNPATH 로 찾는다.
  2.21.0 의 `libtensorflow_framework.so.2` RUNPATH 에 `nvidia/cusolver` 가 없다 (`libtensorflow_cc.so.2` 에는 있지만, dlopen 하는 dso_loader 는 framework 쪽이고 RUNPATH 는 그 객체에만 적용된다).
  `and-cuda` extra 는 `nvidia-cusolver-cu12` 를 설치하므로 파일은 있다 → TF 패키징 버그.
- 해결: **TF 2.22.0 으로 업그레이드.** 2.22.0 RUNPATH 에는 `nvidia/cusolver` 가 있고 GPU 를 인식한다.
  `LD_LIBRARY_PATH` 에 `nvidia/cusolver/lib`·`nvidia/nvjitlink/lib` 를 넣어도 동작하지만 미봉책이라 쓰지 않는다.
- 진단 순서: `TF_CPP_VMODULE=dso_loader=2` 로 실패한 `.so` 확인 → `readelf -d .../tensorflow/libtensorflow_framework.so.2 | grep RUNPATH`

### 2. requirements 설치 시 함께 오르는 버전

- `protobuf>=6.31` 은 상한이 없어 7.x 로 오른다. TF 2.21/2.22 허용 범위(`<8`) 안이고, 생성된 `ml_service_pb2.py`(gencode 7.35.1) import 정상. `pip check` 충돌 없음.
