#!/usr/bin/env python3
"""
Query AI assistants for second/third opinions.

Usage:
    python query_ai.py gemini "Your question here"
    python query_ai.py codex "Your question here"
    python query_ai.py both "Your question here"

Options:
    --timeout SECONDS    Set timeout for API calls (default: 120, max: 300)
    --retries COUNT      Number of retries for transient failures (default: 2)

Environment Variables:
    SECOND_OPINION_TIMEOUT  Default timeout in seconds
    SECOND_OPINION_RETRIES  Default retry count
"""

import subprocess
import sys
import tempfile
import os
import signal
import time
import argparse
from typing import Tuple, Optional
from enum import Enum


class ErrorType(Enum):
    """Categorized error types for better handling."""
    CLI_NOT_FOUND = "cli_not_found"
    TIMEOUT = "timeout"
    PERMISSION_DENIED = "permission_denied"
    NETWORK_ERROR = "network_error"
    RATE_LIMITED = "rate_limited"
    INVALID_RESPONSE = "invalid_response"
    INTERRUPTED = "interrupted"
    UNKNOWN = "unknown"


class QueryError(Exception):
    """Custom exception for query errors with type categorization."""
    def __init__(self, message: str, error_type: ErrorType, retryable: bool = False):
        super().__init__(message)
        self.error_type = error_type
        self.retryable = retryable


# Default configuration
DEFAULT_TIMEOUT = 120
MAX_TIMEOUT = 300
DEFAULT_RETRIES = 2
MAX_RETRIES = 5

# Track if we've been interrupted
_interrupted = False


def signal_handler(signum, frame):
    """Handle interrupt signals gracefully."""
    global _interrupted
    _interrupted = True
    print("\n[Interrupted] Cancelling query...")
    sys.exit(130)


def get_config() -> Tuple[int, int]:
    """Get timeout and retry configuration from environment or defaults."""
    timeout = int(os.environ.get("SECOND_OPINION_TIMEOUT", DEFAULT_TIMEOUT))
    retries = int(os.environ.get("SECOND_OPINION_RETRIES", DEFAULT_RETRIES))

    # Enforce limits
    timeout = max(10, min(timeout, MAX_TIMEOUT))
    retries = max(0, min(retries, MAX_RETRIES))

    return timeout, retries


def classify_error(error: Exception, stderr: str = "") -> Tuple[ErrorType, bool]:
    """Classify an error and determine if it's retryable."""
    error_str = str(error).lower()
    stderr_lower = stderr.lower()

    if isinstance(error, FileNotFoundError):
        return ErrorType.CLI_NOT_FOUND, False

    if isinstance(error, subprocess.TimeoutExpired):
        return ErrorType.TIMEOUT, True

    if isinstance(error, PermissionError):
        return ErrorType.PERMISSION_DENIED, False

    if isinstance(error, KeyboardInterrupt):
        return ErrorType.INTERRUPTED, False

    # Check stderr for specific error patterns
    if any(x in stderr_lower for x in ["rate limit", "quota", "too many requests", "429"]):
        return ErrorType.RATE_LIMITED, True

    if any(x in stderr_lower for x in ["network", "connection", "timeout", "refused", "unreachable"]):
        return ErrorType.NETWORK_ERROR, True

    if any(x in stderr_lower for x in ["permission denied", "unauthorized", "forbidden", "401", "403"]):
        return ErrorType.PERMISSION_DENIED, False

    return ErrorType.UNKNOWN, False


def format_error_message(error_type: ErrorType, cli_name: str, details: str = "") -> str:
    """Format a user-friendly error message based on error type."""
    messages = {
        ErrorType.CLI_NOT_FOUND: {
            "gemini": "Gemini CLI not found. Install from: https://github.com/google-gemini/gemini-cli",
            "codex": "Codex CLI not found. Install from: https://github.com/openai/codex"
        },
        ErrorType.TIMEOUT: f"{cli_name} query timed out. Try increasing --timeout or simplifying your query.",
        ErrorType.PERMISSION_DENIED: f"{cli_name} permission denied. Check your API credentials and permissions.",
        ErrorType.NETWORK_ERROR: f"{cli_name} network error. Check your internet connection.",
        ErrorType.RATE_LIMITED: f"{cli_name} rate limited. Wait a moment before trying again.",
        ErrorType.INVALID_RESPONSE: f"{cli_name} returned an invalid response.",
        ErrorType.INTERRUPTED: "Query was interrupted by user.",
        ErrorType.UNKNOWN: f"{cli_name} encountered an unexpected error."
    }

    if error_type == ErrorType.CLI_NOT_FOUND:
        msg = messages[error_type].get(cli_name.lower(), f"{cli_name} CLI not found.")
    else:
        msg = messages.get(error_type, messages[ErrorType.UNKNOWN])

    if details:
        msg += f"\nDetails: {details}"

    return f"Error: {msg}"


def retry_with_backoff(func, max_retries: int, timeout: int, *args, **kwargs) -> str:
    """Execute a function with exponential backoff retry logic."""
    last_error = None

    for attempt in range(max_retries + 1):
        if _interrupted:
            raise QueryError("Query interrupted", ErrorType.INTERRUPTED, False)

        try:
            return func(*args, timeout=timeout, **kwargs)
        except QueryError as e:
            last_error = e
            if not e.retryable or attempt >= max_retries:
                raise

            # Exponential backoff: 1s, 2s, 4s, ...
            wait_time = 2 ** attempt
            print(f"[Retry {attempt + 1}/{max_retries}] Waiting {wait_time}s before retry...")
            time.sleep(wait_time)

    raise last_error


def query_gemini(prompt: str, timeout: int = DEFAULT_TIMEOUT) -> str:
    """Query Gemini CLI and return the response."""
    try:
        result = subprocess.run(
            ["gemini", "-o", "text", prompt],
            capture_output=True,
            text=True,
            timeout=timeout
        )

        if result.returncode != 0:
            error_type, retryable = classify_error(Exception(result.stderr), result.stderr)
            raise QueryError(
                format_error_message(error_type, "Gemini", result.stderr.strip()),
                error_type,
                retryable
            )

        response = result.stdout.strip()
        if not response:
            raise QueryError(
                format_error_message(ErrorType.INVALID_RESPONSE, "Gemini"),
                ErrorType.INVALID_RESPONSE,
                False
            )

        return response

    except subprocess.TimeoutExpired:
        raise QueryError(
            format_error_message(ErrorType.TIMEOUT, "Gemini"),
            ErrorType.TIMEOUT,
            True
        )
    except FileNotFoundError:
        raise QueryError(
            format_error_message(ErrorType.CLI_NOT_FOUND, "Gemini"),
            ErrorType.CLI_NOT_FOUND,
            False
        )
    except QueryError:
        raise
    except Exception as e:
        error_type, retryable = classify_error(e)
        raise QueryError(
            format_error_message(error_type, "Gemini", str(e)),
            error_type,
            retryable
        )


def query_codex(prompt: str, timeout: int = DEFAULT_TIMEOUT) -> str:
    """Query Codex CLI and return the response."""
    temp_path = None
    try:
        # Use a temp file for the response
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            temp_path = f.name

        result = subprocess.run(
            [
                "codex", "exec",
                "--dangerously-bypass-approvals-and-sandbox",
                "-o", temp_path,
                prompt
            ],
            capture_output=True,
            text=True,
            timeout=timeout
        )

        # Read the response
        response = ""
        if os.path.exists(temp_path):
            with open(temp_path, 'r') as f:
                response = f.read().strip()

        if not response:
            response = result.stdout.strip()

        if result.returncode != 0 and not response:
            error_type, retryable = classify_error(Exception(result.stderr), result.stderr)
            raise QueryError(
                format_error_message(error_type, "Codex", result.stderr.strip()),
                error_type,
                retryable
            )

        if not response:
            raise QueryError(
                format_error_message(ErrorType.INVALID_RESPONSE, "Codex"),
                ErrorType.INVALID_RESPONSE,
                False
            )

        return response

    except subprocess.TimeoutExpired:
        raise QueryError(
            format_error_message(ErrorType.TIMEOUT, "Codex"),
            ErrorType.TIMEOUT,
            True
        )
    except FileNotFoundError:
        raise QueryError(
            format_error_message(ErrorType.CLI_NOT_FOUND, "Codex"),
            ErrorType.CLI_NOT_FOUND,
            False
        )
    except QueryError:
        raise
    except Exception as e:
        error_type, retryable = classify_error(e)
        raise QueryError(
            format_error_message(error_type, "Codex", str(e)),
            error_type,
            retryable
        )
    finally:
        # Clean up temp file
        if temp_path and os.path.exists(temp_path):
            try:
                os.unlink(temp_path)
            except OSError:
                pass


def run_query(target: str, prompt: str, timeout: int, retries: int) -> int:
    """Run the query for the specified target(s). Returns exit code."""
    exit_code = 0

    if target in ("gemini", "both"):
        print("=== SECOND OPINION (Gemini) ===\n")
        try:
            response = retry_with_backoff(query_gemini, retries, timeout, prompt)
            print(response)
        except QueryError as e:
            print(str(e))
            exit_code = 1

        if target == "both":
            print("\n" + "=" * 50 + "\n")

    if target in ("codex", "both"):
        print("=== THIRD OPINION (Codex) ===\n")
        try:
            response = retry_with_backoff(query_codex, retries, timeout, prompt)
            print(response)
        except QueryError as e:
            print(str(e))
            exit_code = 1

    return exit_code


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    default_timeout, default_retries = get_config()

    parser = argparse.ArgumentParser(
        description="Query AI assistants for second/third opinions.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    python query_ai.py gemini "Review this code for bugs"
    python query_ai.py codex "Explain this algorithm" --timeout 180
    python query_ai.py both "Compare REST vs GraphQL" --retries 3

Environment Variables:
    SECOND_OPINION_TIMEOUT  Default timeout in seconds (current: {})
    SECOND_OPINION_RETRIES  Default retry count (current: {})
        """.format(default_timeout, default_retries)
    )

    parser.add_argument(
        "target",
        choices=["gemini", "codex", "both"],
        help="Which AI to query: gemini (second opinion), codex (third opinion), or both"
    )

    parser.add_argument(
        "prompt",
        help="The question or prompt to send to the AI"
    )

    parser.add_argument(
        "--timeout",
        type=int,
        default=default_timeout,
        metavar="SECONDS",
        help=f"Timeout for API calls in seconds (default: {default_timeout}, max: {MAX_TIMEOUT})"
    )

    parser.add_argument(
        "--retries",
        type=int,
        default=default_retries,
        metavar="COUNT",
        help=f"Number of retries for transient failures (default: {default_retries}, max: {MAX_RETRIES})"
    )

    return parser.parse_args()


def main():
    # Set up signal handlers for graceful interruption
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    args = parse_args()

    # Enforce limits
    timeout = max(10, min(args.timeout, MAX_TIMEOUT))
    retries = max(0, min(args.retries, MAX_RETRIES))

    if timeout != args.timeout:
        print(f"[Warning] Timeout clamped to {timeout}s (min: 10, max: {MAX_TIMEOUT})")
    if retries != args.retries:
        print(f"[Warning] Retries clamped to {retries} (min: 0, max: {MAX_RETRIES})")

    exit_code = run_query(args.target, args.prompt, timeout, retries)
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
