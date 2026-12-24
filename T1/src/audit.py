"""Audit logging (mitigation against users denying their actions).

Never pass passwords or tokens to audit().
"""
import json
import logging

from flask import request

logger = logging.getLogger("audit")
logger.setLevel(logging.INFO)
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(asctime)s AUDIT %(message)s"))
    logger.addHandler(handler)


def audit(action: str, **details) -> None:
    """Write one line. JSON escaping stops user input forging extra log lines."""
    logger.info(json.dumps({"action": action, "ip": request.remote_addr, **details}))
