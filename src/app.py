import json
import os
import uuid

from datetime import datetime, timezone

import boto3

dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(os.environ["TABLE_NAME"])


def handler(event, context):
    method = event.get("requestContext", {}).get("http", {}).get("method", "")
    claims = (
        event.get("requestContext", {})
        .get("authorizer", {})
        .get("jwt", {})
        .get("claims", {})
    )
    sub = claims.get("sub")
    if not sub:
        return response(401, {"error": "unauthorized"})

    if method == "POST":
        body = json.loads(event.get("body") or "{}")
        name = body.get("name")
        if not name:
            return response(400, {"error": "name is required"})
        item = {"id": str(uuid.uuid4()), "name": name, "owner": sub, "createdAt": datetime.now(timezone.utc).isoformat()}
        table.put_item(Item=item)
        return response(201, {"id": item["id"], "name": name, "createdAt": item["createdAt"]})

    if method == "GET":
        item_id = (event.get("queryStringParameters") or {}).get("id")
        if not item_id:
            return response(400, {"error": "id query parameter is required"})
        result = table.get_item(Key={"id": item_id})
        item = result.get("Item")
        if not item or item.get("owner") != sub:
            return response(404, {"error": "item not found"})
        return response(200, {"id": item["id"], "name": item["name"], "createdAt": item.get("createdAt")})

    return response(405, {"error": "method not allowed"})


def response(status, body):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body),
    }

