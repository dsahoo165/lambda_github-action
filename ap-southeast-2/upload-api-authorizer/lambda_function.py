import hmac
import os


def lambda_handler(event, context):
    headers = event.get("headers") or {}
    authorization = headers.get("authorization", "")
    scheme, _, token = authorization.partition(" ")
    expected_token = os.environ["DEMO_API_TOKEN"]

    return {
        "isAuthorized": (
            scheme.lower() == "bearer"
            and bool(token)
            and hmac.compare_digest(
                token.encode("utf-8"),
                expected_token.encode("utf-8"),
            )
        )
    }