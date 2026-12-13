# Lambda employee API

The GitHub Actions workflow deploys each Lambda package under
`ap-southeast-2/` to an existing AWS Lambda function with the same name:

- `employee-api`
- `employee-basics`
- `employee-daily-summary`
- `s3-event-processor`
- `upload-api-authorizer`

Each function is packaged from its own folder. The workflow updates function
code only; it does not create or configure AWS resources.

**The API routes have no authentication.** Anyone with the endpoint can read
and create employee records and request upload URLs. Do not put sensitive or
real employee data in this deployment until authentication is added.

## GitHub Actions deployment

Before the first push to `main`, make sure all five Lambda functions already
exist in `ap-southeast-2`, each with the appropriate handler, environment
variables, execution role, and triggers. Those settings are not changed by
this workflow.

Add these repository **Actions secrets** under **Settings → Secrets and
variables → Actions**:

- `AWS_ACCESS_KEY_ID`
- `AWS_SECRET_ACCESS_KEY`

Use a dedicated IAM deployment identity rather than root credentials. It only
needs permission to update code for these five functions in `ap-southeast-2`.
Never commit AWS credentials to the repository.

Pushing to `main` or manually starting **Deploy Lambda** from the Actions tab
deploys all five functions in parallel. No external Python dependencies are
currently required; `boto3` is included in the AWS Lambda Python runtime.
