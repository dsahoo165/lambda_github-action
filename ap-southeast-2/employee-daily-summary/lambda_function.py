import os
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import boto3

s3 = boto3.client("s3")
sns = boto3.client("sns")
ist = ZoneInfo("Asia/Kolkata")


def lambda_handler(event, context):
    scheduled_time = event.get("scheduled_time")
    if scheduled_time:
        end = datetime.fromisoformat(
            scheduled_time.replace("Z", "+00:00")
        ).astimezone(ist)
    else:
        end = datetime.now(ist)

    start = end - timedelta(days=1)
    processed = 0

    paginator = s3.get_paginator("list_objects_v2")
    for page in paginator.paginate(
        Bucket=os.environ["SUMMARY_BUCKET"],
        Prefix="processed/",
    ):
        for result in page.get("Contents", []):
            if result["Key"].endswith(".json") and (
                start <= result["LastModified"] < end
            ):
                processed += 1

    message = (
        f"Reporting window: {start:%d %b %Y %H:%M} to "
        f"{end:%d %b %Y %H:%M} IST\n"
        f"Processed CSV files: {processed}"
    )
    print(f"Total Count: {processed}")
    # response = sns.publish(
    #     TopicArn=os.environ["SNS_TOPIC_ARN"],
    #     Subject="Daily employee CSV processing summary",
    #     Message=message,
    # )
    # print(f"SNS message ID: {response['MessageId']}\n{message}")
    return {"processed": processed}