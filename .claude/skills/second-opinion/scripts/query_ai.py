#!/usr/bin/env python3
"""
Query AI assistants for second/third opinions.

Usage:
    python query_ai.py gemini "Your question here"
    python query_ai.py codex "Your question here"
    python query_ai.py both "Your question here"
"""

import subprocess
import sys
import tempfile
import os

def query_gemini(prompt: str) -> str:
    """Query Gemini CLI and return the response."""
    try:
        result = subprocess.run(
            ["gemini", "-o", "text", prompt],
            capture_output=True,
            text=True,
            timeout=120
        )
        if result.returncode != 0:
            return f"Error querying Gemini: {result.stderr}"
        return result.stdout.strip()
    except subprocess.TimeoutExpired:
        return "Error: Gemini query timed out after 120 seconds"
    except FileNotFoundError:
        return "Error: Gemini CLI not found. Install from: https://github.com/google-gemini/gemini-cli"
    except Exception as e:
        return f"Error querying Gemini: {str(e)}"

def query_codex(prompt: str) -> str:
    """Query Codex CLI and return the response."""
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
            timeout=120
        )

        # Read the response
        if os.path.exists(temp_path):
            with open(temp_path, 'r') as f:
                response = f.read().strip()
            os.unlink(temp_path)
            return response if response else result.stdout.strip()

        if result.returncode != 0:
            return f"Error querying Codex: {result.stderr}"
        return result.stdout.strip()
    except subprocess.TimeoutExpired:
        return "Error: Codex query timed out after 120 seconds"
    except FileNotFoundError:
        return "Error: Codex CLI not found. Install from: https://github.com/openai/codex"
    except Exception as e:
        return f"Error querying Codex: {str(e)}"

def main():
    if len(sys.argv) < 3:
        print("Usage: python query_ai.py <gemini|codex|both> \"Your question\"")
        sys.exit(1)

    target = sys.argv[1].lower()
    prompt = sys.argv[2]

    if target == "gemini":
        print("=== SECOND OPINION (Gemini) ===\n")
        response = query_gemini(prompt)
        print(response)

    elif target == "codex":
        print("=== THIRD OPINION (Codex) ===\n")
        response = query_codex(prompt)
        print(response)

    elif target == "both":
        print("=== SECOND OPINION (Gemini) ===\n")
        gemini_response = query_gemini(prompt)
        print(gemini_response)

        print("\n" + "="*50 + "\n")

        print("=== THIRD OPINION (Codex) ===\n")
        codex_response = query_codex(prompt)
        print(codex_response)

    else:
        print(f"Unknown target: {target}")
        print("Use: gemini, codex, or both")
        sys.exit(1)

if __name__ == "__main__":
    main()
