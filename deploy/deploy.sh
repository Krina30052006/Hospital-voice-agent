#!/usr/bin/env bash
set -euo pipefail

PROJECT_ID="${GCP_PROJECT_ID:?Set GCP_PROJECT_ID}"
REGION="${GCP_REGION:-asia-south1}"

echo "Deploying backend to Cloud Run..."
gcloud run deploy hospital-backend \
  --source ./backend \
  --project "$PROJECT_ID" \
  --region "$REGION" \
  --allow-unauthenticated \
  --set-secrets="MONGODB_URI=MONGODB_URI:latest,AGENT_API_KEY=AGENT_API_KEY:latest,DASHBOARD_PASSWORD=DASHBOARD_PASSWORD:latest"

echo "Deploying frontend to Cloud Run..."
gcloud run deploy hospital-frontend \
  --source ./frontend \
  --project "$PROJECT_ID" \
  --region "$REGION" \
  --allow-unauthenticated \
  --set-secrets="DASHBOARD_PASSWORD=DASHBOARD_PASSWORD:latest"

echo "Deploying agent worker (always-on, min-instances=1, no-cpu-throttling)..."
gcloud run deploy hospital-agent \
  --source ./agent \
  --project "$PROJECT_ID" \
  --region "$REGION" \
  --min-instances=1 \
  --no-cpu-throttling \
  --set-secrets="AGENT_API_KEY=AGENT_API_KEY:latest,LIVEKIT_API_KEY=LIVEKIT_API_KEY:latest,LIVEKIT_API_SECRET=LIVEKIT_API_SECRET:latest"
