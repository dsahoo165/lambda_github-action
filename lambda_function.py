import json
import boto3
import os
import re

from botocore.exceptions import ClientError
from uuid import uuid4

# Initialize S3 client
s3 = boto3.client("s3")

# Read environment variable
BUCKET_NAME = os.environ["BUCKET_NAME"]


def lambda_handler(event, context):

    route = event.get("routeKey")

    print("Route:", route)
    print("Request ID:", context.aws_request_id)

    # ==========================================
    # 1. GET /health
    # ==========================================

    if route == "GET /health":

        return response(200, {
            "status": "healthy",
            "message": "Employee API is running. Github repo: https://github.com/aws-samples/lambda-employee-api"
        })

    # ==========================================
    # 2. POST /employees
    # ==========================================

    elif route == "POST /employees":

        try:
            body = json.loads(event.get("body") or "{}")

        except json.JSONDecodeError:
            return response(400, {
                "message": "Invalid JSON"
            })

        required = ["id", "name", "department"]

        if not isinstance(body, dict) or not all(
            isinstance(body.get(field), str)
            and body[field].strip()
            for field in required
        ):
            return response(400, {
                "message": "id, name and department are required"
            })

        if not re.fullmatch(r"[0-9]{1,16}", body["id"]):
            return response(400, {
                "message": "Invalid employee ID"
            })

        key = f"employees/{body['id']}.json"

        try:
            s3.put_object(
                Bucket=BUCKET_NAME,
                Key=key,
                Body=json.dumps(body).encode("utf-8"),
                ContentType="application/json",
                IfNoneMatch="*"
            )

            print("Employee saved:", key)

            return response(201, {
                "message": "Employee created successfully",
                "employee": body
            })

        except ClientError as error:

            error_code = error.response["Error"]["Code"]

            if error_code == "PreconditionFailed":
                return response(409, {
                    "message": "Employee already exists"
                })

            print("S3 error:", error_code)

            return response(500, {
                "message": "Failed to save employee"
            })

    # ==========================================
    # 3. GET /employees
    # ==========================================

    elif route == "GET /employees":

        try:
            employees = []

            paginator = s3.get_paginator("list_objects_v2")

            pages = paginator.paginate(
                Bucket=BUCKET_NAME,
                Prefix="employees/"
            )

            for page in pages:

                for obj in page.get("Contents", []):

                    key = obj["Key"]

                    if not key.endswith(".json"):
                        continue

                    result = s3.get_object(
                        Bucket=BUCKET_NAME,
                        Key=key
                    )

                    employee = json.loads(
                        result["Body"].read()
                    )

                    employees.append(employee)

            print("Employee count:", len(employees))

            return response(200, {
                "count": len(employees),
                "employees": employees
            })

        except ClientError as error:

            print("S3 error:", error.response["Error"]["Code"])

            return response(500, {
                "message": "Failed to retrieve employees"
            })

    # ==========================================
    # 4. GET /employees/{id}
    # ==========================================

    elif route == "GET /employees/{id}":

        employee_id = (
            event.get("pathParameters") or {}
        ).get("id")

        if not employee_id or not re.fullmatch(
            r"[0-9]{1,16}", employee_id
        ):
            return response(400, {
                "message": "Invalid employee ID"
            })

        key = f"employees/{employee_id}.json"

        try:
            # Check whether employee exists
            objects = s3.list_objects_v2(
                Bucket=BUCKET_NAME,
                Prefix=key,
                MaxKeys=1
            )

            if not any(
                obj["Key"] == key
                for obj in objects.get("Contents", [])
            ):
                return response(404, {
                    "message": "Employee not found"
                })

            # Retrieve employee record
            result = s3.get_object(
                Bucket=BUCKET_NAME,
                Key=key
            )

            employee = json.loads(
                result["Body"].read()
            )

            print("Employee retrieved:", key)

            return response(200, employee)

        except ClientError as error:

            error_code = error.response["Error"]["Code"]

            if error_code == "NoSuchKey":
                return response(404, {
                    "message": "Employee not found"
                })

            print("S3 error:", error_code)

            return response(500, {
                "message": "Failed to retrieve employee"
            })

    # ==========================================
    # 5. POST /upload-url
    # ==========================================

    elif route == "POST /upload-url":

        try:
            body = json.loads(event.get("body") or "{}")

        except json.JSONDecodeError:
            return response(400, {
                "message": "Invalid JSON"
            })

        filename = body.get("filename") if isinstance(body, dict) else None

        if not isinstance(filename, str) or not re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", filename
        ):
            return response(400, {
                "message": "Send a filename such as demo.txt."
            })

        key = f"uploads/{uuid4().hex}/{filename}"
        content_type = "text/csv" if filename.lower().endswith(".csv") else "text/plain"
        expires_in = 300

        try:
            upload_url = s3.generate_presigned_url(
                "put_object",
                Params={
                    "Bucket": os.environ["UPLOAD_BUCKET"],
                    "Key": key,
                    "ContentType": content_type,
                },
                ExpiresIn=expires_in,
                HttpMethod="PUT",
            )

            return response(200, {
                "uploadUrl": upload_url,
                "key": key,
                "contentType": content_type,
                "expiresIn": expires_in
            })

        except ClientError as error:
            print("S3 error:", error.response["Error"]["Code"])

            return response(500, {
                "message": "Failed to generate upload URL"
            })

    # ==========================================
    # 6. Unknown route
    # ==========================================

    else:

        return response(404, {
            "message": "Route not found"
        })


# ==========================================
# Common HTTP response function
# ==========================================

def response(status_code, body):

    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json"
        },
        "body": json.dumps(body)
    }