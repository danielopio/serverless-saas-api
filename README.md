# Serverless SaaS API

A serverless REST API on AWS, built and deployed entirely with Terraform.

**Live endpoint:** https://w9c5dlgrik.execute-api.us-east-2.amazonaws.com

## Architecture

API Gateway (HTTP API) -> Lambda (Python 3.12) -> DynamoDB (on-demand)

- POST /items creates an item: send {"name": "..."}, get the item back with a generated id
- GET /items?id=<id> fetches one item; an unknown id returns {"error": "item not found"}
- The Lambda IAM role can only PutItem and GetItem on this one table, plus write CloudWatch logs
- Terraform state is remote: S3 backend with S3 native lockfile locking, region us-east-2

## Layout

- terraform/ - all infrastructure (backend.tf, variables.tf, main.tf, outputs.tf)
- src/app.py - the Lambda handler (table name comes from the TABLE_NAME environment variable)

## Try it

Create an item:
curl -X POST "https://w9c5dlgrik.execute-api.us-east-2.amazonaws.com/items" -H "Content-Type: application/json" -d "{\"name\": \"first item\"}"

Fetch it back:
curl "https://w9c5dlgrik.execute-api.us-east-2.amazonaws.com/items?id=<id>"

## What broke, and how I fixed it

1. **S3 bucket creation in us-east-1 was denied by an organization SCP** (AdvancedModeRegionRestrictionSecurityControlPolicy, found with aws organizations describe-policy). The build moved to us-east-2, the account's unrestricted home region.
2. **terraform init failed with "No valid credential sources found."** The S3 backend does not inherit the AWS provider's profile setting. Added profile = "dev" to the backend block, and replaced the deprecated DynamoDB lock-table setting with S3 native locking (use_lockfile = true).
3. **The first curl POST returned 500 "Internal Server Error."** PowerShell 5.1 strips quote marks from arguments passed to native programs, so the JSON body arrived mangled and the handler's JSON parse failed. Fixed with curl.exe's stop-parsing flag (--%) and escaped quotes. The same request from a bash terminal worked first try, which is how I knew the API was not at fault.

## Roadmap

- Cognito sign-up and login, with the routes locked behind authentication
- GitHub Actions CI/CD: OIDC credentials, plan on pull request, apply on merge
