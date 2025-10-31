#!/usr/bin/env python3
"""
Minimal Meshtastic TEXTMSG encoder/decoder (manual protobuf) for Python 3.

TEXT payload format:
  - Field #1, wire type length-delimited (key = 0x0A)
  - Varint(len)
  - UTF-8 bytes

Examples:
  # Encode
  python3 encode_textmsg.py encode "Hello Mesh!"
  echo -n "Hello" | python3 encode_textmsg.py encode -

  # Decode from hex
  python3 encode_textmsg.py decode --hex "0A 05 48 65 6C 6C 6F"

  # Decode from file with raw bytes
  python3 encode_textmsg.py decode --in payload.bin

This tool generates/parses only the application payload. Meshtastic serial PROTO mode expects
`ToRadio`/`FromRadio` protobuf messages and framing at a higher layer. Use this payload as the
`payload` field for portnum TEXT_MESSAGE_APP in a `ToRadio` message.
"""
import argparse
import sys
from typing import Iterable

TEXT_FIELD_KEY = 0x0A  # field 1, wire-type length-delimited


def _encode_varint_u32(value: int) -> bytes:
    if value < 0:
        raise ValueError("varint only supports non-negative integers")
    out = bytearray()
    while True:
        b = value & 0x7F
        value >>= 7
        if value:
            out.append(b | 0x80)
        else:
            out.append(b)
            break
    return bytes(out)


def encode_textmsg(s: str) -> bytes:
    data = s.encode("utf-8")
    out = bytearray()
    out.append(TEXT_FIELD_KEY)
    out += _encode_varint_u32(len(data))
    out += data
    return bytes(out)


def to_hex(bs: Iterable[int]) -> str:
    return " ".join(f"{b:02X}" for b in bs)

def _read_stdin_text() -> str:
    return sys.stdin.read()


def _parse_hex(s: str) -> bytes:
    # Accept space-separated or contiguous hex, case-insensitive
    s = s.strip().replace(" ", "").replace("0x", "").replace("0X", "")
    if len(s) % 2 != 0:
        raise ValueError("hex length must be even")
    try:
        return bytes.fromhex(s)
    except ValueError:
        # Try more tolerant split if spaces were present strangely
        parts = [p for p in s.replace("\n", " ").replace("\t", " ").split(" ") if p]
        if parts:
            return bytes(int(p, 16) for p in parts)
        raise


def decode_textmsg(payload: bytes) -> str:
    # Expect: 0x0A, varint len, bytes
    if not payload:
        raise ValueError("empty payload")
    if payload[0] != TEXT_FIELD_KEY:
        raise ValueError(f"unexpected key 0x{payload[0]:02X}, expected 0x{TEXT_FIELD_KEY:02X}")
    i = 1
    # Read varint length
    shift = 0
    length = 0
    while True:
        if i >= len(payload):
            raise ValueError("truncated varint length")
        b = payload[i]
        i += 1
        length |= (b & 0x7F) << shift
        if (b & 0x80) == 0:
            break
        shift += 7
        if shift > 28:
            raise ValueError("varint too long")
    if i + length > len(payload):
        raise ValueError("declared length exceeds payload size")
    data = payload[i:i+length]
    return data.decode("utf-8")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Encode/Decode Meshtastic TEXTMSG payload")
    sub = p.add_subparsers(dest="cmd", required=True)

    # Encode subcommand
    pe = sub.add_parser("encode", help="Encode text to TEXTMSG payload")
    pe.add_argument("message", help="Message string or '-' to read from stdin")
    ge = pe.add_mutually_exclusive_group()
    ge.add_argument("--hex", dest="as_hex", action="store_true", help="Print hex bytes (default)")
    ge.add_argument("--raw", dest="as_raw", action="store_true", help="Print raw bytes to stdout")
    pe.add_argument("--out", dest="out_file", help="Write raw bytes to file")

    # Decode subcommand
    pd = sub.add_parser("decode", help="Decode TEXTMSG payload to text")
    src = pd.add_mutually_exclusive_group(required=True)
    src.add_argument("--hex", dest="hex_in", help="Hex string bytes to decode")
    src.add_argument("--in", dest="in_file", help="Read raw bytes from file")
    src.add_argument("--stdin", dest="from_stdin", action="store_true", help="Read raw bytes from stdin")

    args = p.parse_args(argv)

    if args.cmd == "encode":
        if args.message == "-":
            msg = _read_stdin_text()
        else:
            msg = args.message
        payload = encode_textmsg(msg)

        if args.out_file:
            with open(args.out_file, "wb") as f:
                f.write(payload)
            print(to_hex(payload))
            return 0
        if args.as_raw:
            sys.stdout.buffer.write(payload)
            return 0
        print(to_hex(payload))
        return 0

    elif args.cmd == "decode":
        if args.hex_in:
            payload = _parse_hex(args.hex_in)
        elif args.in_file:
            with open(args.in_file, "rb") as f:
                payload = f.read()
        elif args.from_stdin:
            payload = sys.stdin.buffer.read()
        else:
            p.error("No input for decode")
            return 2
        try:
            text = decode_textmsg(payload)
        except Exception as e:
            print(f"Decode error: {e}", file=sys.stderr)
            return 1
        print(text)
        return 0

    else:
        p.error("unknown command")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
