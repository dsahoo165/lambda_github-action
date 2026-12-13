# Lambda employee API

This repository deploys the code in `lambda_function.py` to an existing AWS
Lambda function named `dk-lambda-github-action`. The GitHub Actions workflow
updates the function package only; it does not create or configure AWS
resources.

**The API routes have no authentication.** Anyone with the endpoint can read
and create employee records and request upload URLs. Do not put sensitive or
real employee data in this deployment until authentication is added.

## GitHub Actions deployment

Before the first push to `main`, make sure the Lambda function already exists
in the AWS region you will deploy to, with handler
`lambda_function.lambda_handler`. It also needs the `BUCKET_NAME` and
`UPLOAD_BUCKET` environment variables, S3 permissions for employee records
and uploads, and the API Gateway routes configured to invoke it.

Add these repository **Actions secrets** under **Settings → Secrets and
variables → Actions**:

- `AWS_ACCESS_KEY_ID`
- `AWS_SECRET_ACCESS_KEY`
- `AWS_REGION` (for example, `us-east-1`)

Use a dedicated IAM deployment identity rather than root credentials. It only
needs permission to update code for `dk-lambda-github-action`. Never commit
AWS credentials to the repository.

Pushing to `main` or manually starting **Deploy Lambda** from the Actions tab
packages `lambda_function.py` and uploads it to the existing function. No
Node.js dependencies are needed; `boto3` is included in the AWS Lambda Python
runtime.
