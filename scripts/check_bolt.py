"""Check that a Relate Bolt server on 127.0.0.1 agrees to major version 5."""

from __future__ import annotations

import argparse
import socket
import sys

# Bolt magic, then version proposals 5.4, 5.0, 4.4 and 4.0 (§12.3).
HANDSHAKE = bytes((
    0x60, 0x60, 0xB0, 0x17,
    0x00, 0x00, 0x04, 0x05,
    0x00, 0x00, 0x00, 0x05,
    0x00, 0x00, 0x04, 0x04,
    0x00, 0x00, 0x00, 0x04,
))


def _read_handshake(port: int) -> bytes:
    """Send the 20 proposal bytes to 127.0.0.1 and return the 4-byte answer."""
    with socket.create_connection(("127.0.0.1", port), timeout=5) as sock:
        sock.sendall(HANDSHAKE)
        parts: list[bytes] = []
        remaining = 4
        while remaining:
            chunk = sock.recv(remaining)
            if not chunk:
                break
            parts.append(chunk)
            remaining -= len(chunk)
        return b"".join(parts)


def main(argv: list[str] | None = None) -> int:
    """Print ``Bolt ok: version 5.<minor>`` when the 4th response byte is 5.

    Any other major version, a short read, or a connection error exits 1.
    """
    parser = argparse.ArgumentParser(
        description="Check a Relate Bolt handshake on 127.0.0.1."
    )
    parser.add_argument("--port", type=int, default=7687)
    args = parser.parse_args(argv)
    try:
        response = _read_handshake(args.port)
    except OSError as exc:
        print("Bolt handshake failed: %s" % exc, file=sys.stderr)
        return 1
    # The 4th byte is the major version; the 3rd byte is the minor (§12.3).
    if len(response) != 4 or response[3] != 5:
        print("Bolt handshake failed", file=sys.stderr)
        return 1
    print("Bolt ok: version 5.%d" % response[2])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
