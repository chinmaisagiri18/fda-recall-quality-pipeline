# AWS setup (bronze layer)

Cost: free tier. One Lambda run a week, a few MB in S3.

## One-time

1. Install the [AWS CLI](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html) and [SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html), then `aws configure`.
2. From the repo root:

```bash
make package-lambda                     # copies ingestion/ + its one dependency into build/lambda
cd infra/aws
sam deploy --guided \
  --stack-name fda-recalls \
  --parameter-overrides BucketName=<your-unique-bucket-name> \
  --capabilities CAPABILITY_NAMED_IAM
```

3. Run it once by hand instead of waiting for Friday:

```bash
aws lambda invoke --function-name <IngestFunctionName output> out.json && cat out.json
```

The first run has no watermark, so it pulls from 2004 onward. It can take several minutes; the timeout is 10 minutes. If it times out, run the backfill locally instead (`python -m ingestion.local_load --backfill`) and upload `data/raw/*.ndjson` to the bucket under `openfda/drug_enforcement/load_date=<today>/`.

4. Note the `SnowflakeReadRoleArn` output for the Snowflake storage integration.

## What runs weekly

- EventBridge fires the Lambda on Fridays 12:00 UTC.
- The Lambda reads the watermark (newest report_date already landed) from SSM, re-reads 14 days before it, also re-pulls every recall still marked Ongoing, and writes one NDJSON file plus a manifest with the row count.
- A CloudWatch alarm fires if the function errors.

## Tear down

```bash
aws s3 rm s3://<bucket> --recursive && sam delete --stack-name fda-recalls
```
