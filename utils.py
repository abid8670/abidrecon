"""Input validation and safe process/network helpers."""

import ipaddress
import re
import socket
import subprocess

DOMAIN_RE = re.compile(
    r"^(?=.{1,253}$)(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,63}$"
)
SAFE_CHARS_RE = re.compile(r"^[a-z0-9.\-]+$")


def validate_target(value):
    """Accept only a bare domain or IP address.

    URLs, paths, shell metacharacters and whitespace are rejected so no user
    input can ever be interpreted as a command.
    """
    target = (value or "").strip().lower().rstrip(".")
    if not target:
        raise ValueError("Target is empty — enter a domain or IP address.")
    if len(target) > 253:
        raise ValueError("Target is too long.")
    if not SAFE_CHARS_RE.fullmatch(target):
        raise ValueError("Only a bare domain or IP is allowed (no URL, path or shell characters).")
    try:
        ipaddress.ip_address(target)
        return target
    except ValueError:
        pass
    if DOMAIN_RE.fullmatch(target):
        return target
    raise ValueError("Enter a valid domain (example.com) or IP address.")


def is_ip(target):
    try:
        ipaddress.ip_address(target)
        return True
    except ValueError:
        return False


def http_url(target, scheme="https"):
    return f"{scheme}://{target}"


def run_command(args, timeout):
    """Run a fixed argument list with shell=False.

    Returns (returncode, stdout, stderr, binary_missing).
    """
    argv = [str(a) for a in args]
    try:
        completed = subprocess.run(
            argv,
            shell=False,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=timeout,
        )
        return completed.returncode, completed.stdout, completed.stderr, False
    except FileNotFoundError:
        return None, "", f"binary not found: {argv[0]}", True
    except subprocess.TimeoutExpired:
        return None, "", f"command timed out after {timeout}s", False
    except OSError as exc:
        return None, "", f"command failed: {exc}", False


def whois_query(server, query, timeout=10):
    """Raw port-43 WHOIS query — works without installing a whois binary."""
    with socket.create_connection((server, 43), timeout=timeout) as sock:
        sock.settimeout(timeout)
        sock.sendall((query + "\r\n").encode("ascii"))
        chunks = []
        while True:
            part = sock.recv(4096)
            if not part:
                break
            chunks.append(part)
    return b"".join(chunks).decode("utf-8", errors="replace")


def truncate(text, limit=30000):
    text = text or ""
    return text if len(text) <= limit else text[:limit] + "\n... [truncated]"
