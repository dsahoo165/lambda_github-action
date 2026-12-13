import csv
import json
import logging
import os
from datetime import datetime, timezone
from io import TextIOWrapper
from urllib import response
from urllib.parse import unquote_plus

import boto3

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

s3 = boto3.client("s3")
sns = boto3.client("sns")
dynamodb = boto3.client("dynamodb")
secrets_manager = boto3.client("secretsmanager")

PROCESSED_PREFIX = os.environ.get("PROCESSED_PREFIX", "processed/")



def notify_upload_success(object_key, rows_processed):
    response = sns.publish(
        TopicArn=os.environ["SNS_TOPIC_ARN"],
        Subject="Employee CSV processed",
        Message=(
            f"Successfully processed {object_key}.\n"
            f"Rows processed: {rows_processed}"
        ),
    )
    logger.info("SNS accepted notification | message_id=%s", response["MessageId"])


def process_csv(bucket, object_key):
    print(f"S3 read starting: s3://{bucket}/{object_key}", flush=True)
    response = s3.get_object(Bucket=bucket, Key=object_key)

    # print(f"S3 read starting: s3://{bucket}/{object_key}", flush=True)
    # try:
    #     response["Body"].read(1)
    # finally:
    #     response["Body"].close()
    # print(f"S3 read succeeded: s3://{bucket}/{object_key}", flush=True)

    with TextIOWrapper(response["Body"], encoding="utf-8-sig", newline="") as csv_file:
        reader = csv.DictReader(csv_file)
        headers = reader.fieldnames or []
        rows_processed = sum(1 for _ in reader)

    result = {
        "source_bucket": bucket,
        "source_key": object_key,
        "processed_at": datetime.now(timezone.utc).isoformat(),
        "rows_processed": rows_processed,
        "columns": headers,
    }

    result_key = f"{PROCESSED_PREFIX}{object_key}.json"

    s3.put_object(
        Bucket=bucket,
        Key=result_key,
        Body=json.dumps(result, indent=2).encode("utf-8"),
        ContentType="application/json",
    )

    logger.info(
        "Result saved | bucket=%s | key=%s | rows_processed=%s",
        bucket,
        result_key,
        rows_processed,
    )
    ##############
    print("Secrets Manager read starting", flush=True)
    secret_response = secrets_manager.get_secret_value(SecretId=os.environ["DEMO_SECRET_ARN"])
    print("SecretString: ", secret_response.get("SecretString")) 
    print("SecretBinary: ", secret_response.get("SecretBinary"))
    
    print("Secrets Manager read succeeded", flush=True)
    ###############

    object_id = f"s3://{bucket}/{object_key}"
    dynamodb.put_item(
        TableName="upload-processing-history",
        Item={
            "object_id": {"S": object_id},
            "status": {"S": "PROCESSED"},
        },
    )
    print(f"DynamoDB write succeeded: {object_id}", flush=True)

    #Commented out the notification to avoid sending SNS messages during testing
    #notify_upload_success(object_key, rows_processed)


def process_s3_event(s3_event):
    if s3_event.get("Event") == "s3:TestEvent":
        logger.info("Received S3 test notification")
        return

    for record in s3_event["Records"]:
        bucket = record["s3"]["bucket"]["name"]
        object_key = unquote_plus(record["s3"]["object"]["key"])

        logger.info("Upload received | bucket=%s | key=%s", bucket, object_key)
        process_csv(bucket, object_key)


def lambda_handler(event, context):
    failures = []

    for message in event.get("Records", []):
        message_id = message["messageId"]

        try:
            s3_event = json.loads(message["body"])
            process_s3_event(s3_event)
        except Exception:
            logger.exception("Processing failed | message_id=%s", message_id)
            failures.append({"itemIdentifier": message_id})

    return {"batchItemFailures": failures}