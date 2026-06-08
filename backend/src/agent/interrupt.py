"""
Fixed copilotkit_interrupt wrapper for ag-ui-langgraph 0.0.22 + copilotkit 0.1.74.

The upstream copilotkit_interrupt() assumes the resume value is a list of messages
(old CopilotKit protocol). With useInterrupt v2, the resume is the raw value passed
to resolve() — typically a dict like { "action": "confirmed" }.

This wrapper calls interrupt() directly and handles both protocols.
"""

from __future__ import annotations

import json
import uuid
from typing import Any, Dict, Optional, Tuple

from langchain_core.messages import AIMessage
from langgraph.types import interrupt


def copilotkit_interrupt(
    message: Optional[str] = None,
    action: Optional[str] = None,
    args: Optional[Dict[str, Any]] = None,
) -> Tuple[Any, Any]:
    """Interrupt the graph and return (answer, raw_response).

    Compatible with both:
    - Old protocol: resume is a list of messages → answer = last.content
    - v2 protocol: resume is the raw resolve() value → answer = value directly
    """
    if message is None and action is None:
        raise ValueError("Either message or action must be provided")

    if message is not None:
        interrupt_values = message
    else:
        interrupt_values = {"action": action, "args": args or {}}

    response = interrupt(
        {"__copilotkit_interrupt_value__": interrupt_values}
    )

    # v2 protocol: response is the raw resolve() value (dict or string)
    if isinstance(response, dict):
        return response, response

    # Old protocol: response is a list of messages
    if isinstance(response, list) and len(response) > 0:
        last = response[-1]
        if hasattr(last, "content"):
            return last.content, response
        return str(last), response

    # String response
    if isinstance(response, str):
        return response, response

    return response, response
