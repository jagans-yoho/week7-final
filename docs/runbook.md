# Production Deployment Runbook — Week 7 AI API

## 1. Prerequisites
- AWS Account with IAM user/role restricted by `docs/iam_s3_policy.json` (single S3 bucket access).
- Private S3 bucket (`yoho-week7-private-docs-jagan`) with Block All Public Access enabled.
- EC2 instance (`t3.small`, Ubuntu 22.04 LTS, 20 GB gp3 EBS).
- EC2 Security Group Inbound Rules:
  - `TCP 22 (SSH)` -> Source: `My IP` only
  - `TCP 8000 (API)` -> Source: `0.0.0.0/0` (or ALB)
  - Ports `5432` (Postgres), `6379` (Redis), and `6333` (Qdrant) remain **closed** externally.

## 2. Server Setup & Deploy Commands (Git Push to Live URL)
```bash
sudo apt-get update && sudo apt-get install -y docker.io docker-compose-v2 git
sudo usermod -aG docker ubuntu && newgrp docker

git clone [https://github.com/Jaganmuthuvel/week7_assessment.git](https://github.com/Jaganmuthuvel/week7_assessment.git)
cd week7_assessment
cp .env.example .env   

docker compose up -d --build
docker compose ps