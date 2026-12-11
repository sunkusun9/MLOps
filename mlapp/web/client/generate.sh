#!/usr/bin/env bash
# web 서버의 OpenAPI 스펙 → TypeScript(axios) 클라이언트 (RcmdMovie 가 file:../client/ts 로 사용)
# 사용: web 서버 실행 후 ./generate.sh [http://localhost:5001]
set -euo pipefail
cd "$(dirname "$0")"
URL="${1:-http://localhost:5001}"
curl -sf "$URL/openapi.json" -o openapi.json
rm -rf ts
npx --yes @openapitools/openapi-generator-cli@2 generate \
  -i openapi.json -g typescript-axios -o ./ts \
  --additional-properties=supportsES6=true,withSeparateModelsAndApi=true,modelPropertyNaming=original,apiPackage=api,modelPackage=model,npmName=standalone_api_ts,npmVersion=1.0.0
(cd ts && npm install --silent && npm run build --silent)
echo "generated: client/ts"
