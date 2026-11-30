# Serverless SaaS API

A small multi-user API on AWS, built with Terraform. Users sign in with Amazon Cognito, and the API only serves each user their own items.

## Architecture

- Amazon Cognito user pool: sign-up and sign-in, issues ID tokens (JWTs)
- Amazon API Gateway (HTTP API): checks the token on every request with a JWT authorizer
- AWS Lambda (Python 3.12): the application code; reads the caller's identity from the verified token and stamps it on their items
- Amazon DynamoDB: item storage, on-demand billing

Live endpoint: https://w9c5dlgrik.execute-api.us-east-2.amazonaws.com

## How auth works

1. A user signs in to the Cognito user pool and receives an ID token.
2. The client sends the token in the Authorization header.
3. API Gateway verifies the token against the pool before the request reaches the code.
4. The Lambda reads the user's sub (their permanent ID in the pool) from the verified claims. Items are stored with that sub as owner, and a read only succeeds when the owner matches. One user cannot read another user's item, even by guessing its ID.

## Repository layout

- terraform/ : all infrastructure as code (backend.tf, main.tf, auth.tf, variables.tf, outputs.tf)
- src/app.py : the Lambda handler

## Try it

Sign in from the AWS CLI to get a token, then call the API with it. A request with no token, or a bad token, gets a 401.

## What broke, and how I fixed it

1. Day 1: creating the Terraform state bucket in us-east-1 was denied by an organization policy (service control policy). The account's unrestricted home region is us-east-2, so the whole project moved there.
2. Day 2: terraform init failed with "No valid credential sources found" because the S3 backend does not inherit the provider's profile. Fixed by setting the profile in the backend block, and switching state locking to the S3 lockfile.
3. Day 2: the first POST from PowerShell returned a 500 because PowerShell strips quote marks from arguments to native programs, mangling the JSON body. Fixed with curl.exe --% and escaped quotes.
4. Day 3 design note: the DynamoDB table key did not change. Ownership is an attribute on each item, checked in the Lambda against the token's sub. The two public test items from Day 2 have no owner, so the locked API now returns "item not found" for them to everyone, which is the correct behavior.

## Roadmap

- GitHub Actions CI/CD: plan on pull request, apply on merge (Day 4)
- Small portfolio page on S3 + CloudFront
- Refresh tokens and password reset polish
