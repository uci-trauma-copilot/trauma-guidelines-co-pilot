"""Call the model with a timeout and one retry."""

import logging
from collections.abc import Callable


# The SDK's default read timeout is 600 seconds, so a stuck call looks like a hung page.
# The timeout has to be passed on each call. Portkey's request_timeout only sets connect.
MODEL_TIMEOUT_SECONDS = 30

logger = logging.getLogger("trauma_copilot.model_call")


def create_with_retry(client, on_retry: Callable[[], None] | None = None, **args):
    """Call the model, and call it once more if the first try fails or times out."""
    try:
        return client.chat.completions.create(timeout=MODEL_TIMEOUT_SECONDS, **args)
    except Exception as exc:
        logger.warning("Model call failed with %s, retrying", type(exc).__name__)
    if on_retry is not None:
        on_retry()
    return client.chat.completions.create(timeout=MODEL_TIMEOUT_SECONDS, **args)
