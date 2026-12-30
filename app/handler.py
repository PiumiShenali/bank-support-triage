"""AWS Lambda entry point."""

import json
import os

from clients import AwsClients
from triage import triage

_clients = None


def lambda_handler(event, context):
    global _clients
    if _clients is None:
        _clients = AwsClients(
            os.environ["ENDPOINT_NAME"], os.environ["BEDROCK_MODEL_ID"],
            os.environ["GUARDRAIL_ID"], os.environ["GUARDRAIL_VERSION"],
            os.environ.get("FAULT_INJECTION", "none"))
    try:
        result = triage(event, _clients, float(os.environ["MINIMUM_SCORE"]))
    except ValueError as error:
        return {"status": "rejected", "error": str(error)}
    # The log holds decisions only. Customer text never reaches CloudWatch.
    print(json.dumps({
        "requestId": context.aws_request_id, "status": result["status"], "queue": result["queue"],
        "modelVersion": result["prediction"]["modelVersion"], "safety": result["safety"],
        "issues": result["issues"]}))
    return result
