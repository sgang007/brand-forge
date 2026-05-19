#!/usr/bin/env bash
set -euo pipefail

ENVIRONMENT_NAME="${ENVIRONMENT_NAME:-dev}"
AWS_REGION="${AWS_REGION:-ap-south-1}"
STACK_NAME="${STACK_NAME:-brand-forge-${ENVIRONMENT_NAME}}"
FRONTEND_BUCKET_NAME="${FRONTEND_BUCKET_NAME:-brand-forge-${ENVIRONMENT_NAME}-frontend}"
ASSET_BUCKET_NAME="${ASSET_BUCKET_NAME:-brand-forge-${ENVIRONMENT_NAME}-assets}"

aws cloudformation deploy \
  --region "${AWS_REGION}" \
  --stack-name "${STACK_NAME}" \
  --template-file "infra/aws/brand-forge-cloudformation.yml" \
  --capabilities CAPABILITY_NAMED_IAM \
  --parameter-overrides \
    EnvironmentName="${ENVIRONMENT_NAME}" \
    FrontendBucketName="${FRONTEND_BUCKET_NAME}" \
    AssetBucketName="${ASSET_BUCKET_NAME}"

aws s3 sync frontend/public "s3://${FRONTEND_BUCKET_NAME}" \
  --region "${AWS_REGION}" \
  --delete

echo "Deployed ${STACK_NAME} in ${AWS_REGION}."

