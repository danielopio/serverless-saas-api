# Serverless SaaS API
github.com

badge.svg

A small multi-user API on AWS, built with Terraform. Users sign in with Amazon Cognito, and the API only serves each user their own items.

Architecture
Amazon Cognito user pool: sign-up and sign-in, issues ID tokens (JWTs)
Amazon API Gateway (HTTP API): checks the token on every request with a JWT authorizer
AWS Lambda (Python 3.12): the application code; reads the caller's identity from the verified token and stamps it on their items
Amazon DynamoDB: item storage, on-demand billing
Live endpoint: https://w9c5dlgrik.execute-api.us-east-2.amazonaws.com

How auth works
A user signs in to the Cognito user pool and receives an ID token.
The client sends the token in the Authorization header.
API Gateway verifies the token against the pool before the request reaches the code.
The Lambda reads the user's sub (their permanent ID in the pool) from the verified claims. Items are stored with that sub as owner, and a read only succeeds when the owner matches. One user cannot read another user's item, even by guessing its ID.
CI/CD
Every change ships through GitHub Actions (.github/workflows/terraform.yml):

Open a pull request: the pipeline runs terraform fmt check, validate, and plan. Nothing is applied.
Merge to main: the pipeline runs the same checks, then terraform apply.
After apply, a smoke test calls the API with no token and requires a 401. If that fails, the run fails.
GitHub authenticates to AWS with OIDC, assuming a deploy role created by Terraform (terraform/cicd.tf). There are no AWS access keys stored in GitHub or anywhere else; each run gets short-lived credentials, and the role only accepts tokens from this repository.

Repository layout
terraform/ : all infrastructure as code (backend.tf, main.tf, auth.tf, cicd.tf, variables.tf, outputs.tf)
src/app.py : the Lambda handler
.github/workflows/terraform.yml : the CI/CD pipeline
Try it
Sign in from the AWS CLI to get a token, then call the API with it. A request with no token, or a bad token, gets a 401.

What broke, and how I fixed it
Day 1: creating the Terraform state bucket in us-east-1 was denied by an organization policy (service control policy). The account's unrestricted home region is us-east-2, so the whole project moved there.
Day 2: terraform init failed with "No valid credential sources found" because the S3 backend does not inherit the provider's profile. Fixed by setting the profile in the backend block, and switching state locking to the S3 lockfile. (Day 4 removed the profile from the files again, because GitHub's runners have no laptop profile; the laptop now supplies it through the AWS_PROFILE setting.)
Day 2: the first POST from PowerShell returned a 500 because PowerShell strips quote marks from arguments to native programs, mangling the JSON body. Fixed with curl.exe --% and escaped quotes.
Day 3 design note: the DynamoDB table key did not change. Ownership is an attribute on each item, checked in the Lambda against the token's sub. The two public test items from Day 2 have no owner, so the locked API now returns "item not found" for them to everyone, which is the correct behavior.
Day 4: the first pipeline run failed at AWS sign-in: "Not authorized to perform sts:AssumeRoleWithWebIdentity". The deploy role's trust policy expected the GitHub token's subject as repo:owner/repo, but GitHub now issues the subject with immutable ID numbers (repo:owner@id/repo@id:ref:...). A temporary debug step printed the token's claims, the real subject was visible, and the trust policy now matches the ID form, which is also safer because an ID cannot be reused after a rename.
Day 4: the format check then failed on cicd.tf, which a scripted edit had rewritten in Windows style. Fixed with terraform fmt. The pipeline now enforces formatting on every run, so this class of failure surfaces before merge instead of after.
Roadmap
Small portfolio page on S3 + CloudFront (Week 1 close-out)
Refresh tokens and password reset polish
A fuller automated test suite for the Lambda (today the pipeline runs one smoke test)
