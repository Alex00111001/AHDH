"""Recognize credential markers at AHDH data boundaries."""

import re


_PRIVATE_KEY_HEADER = r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----"
CREDENTIAL_MARKERS = re.compile(
    _PRIVATE_KEY_HEADER + 
    r"|(?<![A-Za-z0-9_-])(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}"
    r"|sk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{32,})(?![A-Za-z0-9_-])"
    r"|(?i:\bauthorization[ \t]*:[ \t]*bearer[ \t]+)[A-Za-z0-9._~+/-]{24,}"
)


_PRIVATE_KEY_BLOCK = re.compile(
    _PRIVATE_KEY_HEADER + r".*?(?:-----END (?:[A-Z0-9]+ )*PRIVATE KEY-----|\Z)", re.DOTALL
)


def redact_credentials(text):
    text = _PRIVATE_KEY_BLOCK.sub("[credencial omitida]", text)
    return CREDENTIAL_MARKERS.sub("[credencial omitida]", text)
