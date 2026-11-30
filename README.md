# Serverless SaaS API
https://l.meta.ai/?u=https%3A%2F%2Fgithub.com%2Fdanielopio%2Fserverless-saas-api%2Factions%2Fworkflows%2Fterraform.yml%2Fbadge.svg&h=AUD5i5PgfOmfoXWq6C1D8PeJz-Dl3ew08NkBA7ASj9-GTfG8YhOF2Fx-o8RBFbe11fKO7RPrYrO6bqaB2nHEB1QGVc_QbtT2oiIf9g_O0yV4aDHQFAqjUAA small multi-user API on AWS, built with Terraform. Users sign in with Amazon Cognito, and the API only serves each user their own items.

Architecture
Amazon Cognito user pool: sign-up and sign-in, issues ID tokens (JWTs)
Amazon API Gateway (HTTP API): checks the token on every request with a JWT authorizer
AWS Lambda (Python 3.12): the application code; reads the caller's identity from the verified token and stamps it on their items
Amazon DynamoDB: item storage, on-demand billing
```
Client with a Cognito ID token (JWT)
|
v
API Gateway HTTP API, JWT authorizer checks the token
|
v
Lambda (Python 3.12), reads the caller's sub from the token
|
v
DynamoDB, items stored with the caller's sub as owner
```

Sign-up and sign-in happen in the Cognito user pool. Deploys run from GitHub Actions over OIDC. No AWS keys are stored. The portfolio page is a static file on S3, served by CloudFront.

Live endpoint: https://w9c5dlgrik.execute-api.us-east-2.amazonaws.com

Portfolio page: https://d2tqd0ztcnap0y.cloudfront.net

How auth works
A user signs in to the Cognito user pool and receives an ID token. The client sends the token in the Authorization header. API Gateway verifies the token against the pool before the request reaches the code. The Lambda reads the user's sub (their permanent ID in the pool) from the verified claims. Items are stored with that sub as owner, and a read only succeeds when the owner matches. One user cannot read another user's item, even by guessing its ID.

CI/CD
Every change ships through GitHub Actions (.github/workflows/terraform.yml):

Open a pull request: the pipeline runs terraform fmt check, validate, and plan. Nothing is applied.
Merge to main: the pipeline runs the same checks, then terraform apply.
After apply, a smoke test calls the API with no token and requires a 401. If that fails, the run fails.
GitHub authenticates to AWS with OIDC, assuming a deploy role created by Terraform (terraform/cicd.tf). There are no AWS access keys stored in GitHub or anywhere else; each run gets short-lived credentials, and the role only accepts tokens from this repository.

Repository layout
```
terraform/ : all infrastructure as code (backend.tf, main.tf, auth.tf, cicd.tf, variables.tf, outputs.tf)
src/app.py : the Lambda handler
.github/workflows/terraform.yml : the CI/CD pipeline
```

Try it
Sign in from the AWS CLI to get a token, then call the API with it. A request with no token, or a bad token, gets a 401.

Trade-offs I made on purpose
HTTP API instead of REST API: cheaper and simpler. REST API adds API keys, usage plans and WAF integration, none of which this project needs.
DynamoDB on-demand instead of provisioned capacity: nothing to size or manage, and the cost follows actual use.
One Lambda function for both routes: a small API stays easy to deploy and read. A growing SaaS would split functions by area.
Ownership as an item attribute, checked in the Lambda, instead of a table per user or a key redesign: the Day 2 table shape survived, and isolation is enforced where the verified identity is.
A smoke test in the pipeline instead of a full test suite, for now: one real call that must return 401 proves the deployed API is up and locked. A fuller suite is on the roadmap.
Rough monthly cost
Everything here is pay-per-use, and nothing runs around the clock:

API Gateway HTTP API: $1 per million requests
Lambda: $0.20 per million requests, plus pennies of compute
DynamoDB on-demand: pennies at this scale
Cognito: the free tier covers this user pool
S3 and CloudFront for the portfolio page: pennies
Total: under $1 a month at portfolio traffic.

What broke, and how I fixed it
Day 1: creating the Terraform state bucket in us-east-1 was denied by an organization policy (service control policy). The account's unrestricted home region is us-east-2, so the whole project moved there.
Day 2: terraform init failed with "No valid credential sources found" because the S3 backend does not inherit the provider's profile. Fixed by setting the profile in the backend block, and switching state locking to the S3 lockfile. (Day 4 removed the profile from the files again, because GitHub's runners have no laptop profile; the laptop now supplies it through the AWS_PROFILE setting.)
Day 2: the first POST from PowerShell returned a 500 because PowerShell strips quote marks from arguments to native programs, mangling the JSON body. Fixed with curl.exe --% and escaped quotes.
Day 3 design note: the DynamoDB table key did not change. Ownership is an attribute on each item, checked in the Lambda against the token's sub. The two public test items from Day 2 have no owner, so the locked API now returns "item not found" for them to everyone, which is the correct behavior.
Day 4: the first pipeline run failed at AWS sign-in: "Not authorized to perform sts:AssumeRoleWithWebIdentity". The deploy role's trust policy expected the GitHub token's subject as repo:owner/repo, but GitHub now issues the subject with immutable ID numbers (repo:owner@id/repo@id:ref:...). A temporary debug step printed the token's claims, the real subject was visible, and the trust policy now matches the ID form, which is also safer because an ID cannot be reused after a rename.
Day 4: the format check then failed on cicd.tf, which a scripted edit had rewritten in Windows style. Fixed with terraform fmt. The pipeline now enforces formatting on every run, so this class of failure surfaces before merge instead of after.
Roadmap
Refresh tokens and password reset polish
A fuller automated test suite for the Lambda (today the pipeline runs one smoke test)
