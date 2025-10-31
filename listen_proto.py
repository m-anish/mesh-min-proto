#!/usr/bin/env python3
"""
Listen for Meshtastic FromRadio frames over serial (PROTO mode), un-SLIP them,
decode using official protobufs if available, and print a compact JSON plus raw hex.

Usage:
  python3 listen_proto.py --port /dev/ttyUSB1 --baud 38400

Options:
  --hex           Also print SLIP frame hex
  --raw           Print raw protobuf payload hex (inside SLIP) before decoding
  --no-decode     Do not decode with protobufs, only show hex of frames

Notes:
- Requires the node to be in PROTO serial mode.
- Tries multiple protobuf module layouts: meshtastic.mesh_pb2, meshtastic_protobufs.mesh_pb2,
  meshtastic.protobufs.mesh_pb2, meshtastic.protobuf.mesh_pb2
"""
import argparse
import sys
import binascii
from typing import Iterable, Optional

try:
    import serial  # type: ignore
except Exception:
    print("pyserial is required. Install with: pip install pyserial", file=sys.stderr)
    raise

# Try multiple protobuf import layouts
mesh_pb2 = None
portnums_pb2 = None
last_err: Exception | None = None
try:
    import meshtastic.mesh_pb2 as mesh_pb2
    import meshtastic.portnums_pb2 as portnums_pb2
except Exception as e1:
    last_err = e1
    try:
        import meshtastic_protobufs.mesh_pb2 as mesh_pb2
        import meshtastic_protobufs.portnums_pb2 as portnums_pb2
        last_err = None
    except Exception as e2:
        last_err = e2
        try:
            import meshtastic.protobufs.mesh_pb2 as mesh_pb2
            import meshtastic.protobufs.portnums_pb2 as portnums_pb2
            last_err = None
        except Exception as e3:
            last_err = e3
            try:
                import meshtastic.protobuf.mesh_pb2 as mesh_pb2
                import meshtastic.protobuf.portnums_pb2 as portnums_pb2
                last_err = None
            except Exception as e4:
                last_err = e4

SLIP_END = 0xC0
SLIP_ESC = 0xDB
SLIP_ESC_END = 0xDC
SLIP_ESC_ESC = 0xDD


def to_hex(bs: Iterable[int]) -> str:
    return " ".join(f"{b:02X}" for b in bs)


def slip_stream_frames(port) -> Iterable[bytes]:
    """Generator that reads from serial and yields complete SLIP frames (payload only)."""
    buf = bytearray()
    esc = False
    while True:
        chunk = port.read(512)
        if not chunk:
            continue
        for b in chunk:
            if b == SLIP_END:
                if buf:
                    # end of frame
                    yield bytes(buf)
                    buf.clear()
                    esc = False
                else:
                    # ignore leading ENDs
                    continue
            elif b == SLIP_ESC:
                esc = True
            else:
                if esc:
                    if b == SLIP_ESC_END:
                        buf.append(SLIP_END)
                    elif b == SLIP_ESC_ESC:
                        buf.append(SLIP_ESC)
                    else:
                        # Invalid escape, append both
                        buf.append(SLIP_ESC)
                        buf.append(b)
                    esc = False
                else:
                    buf.append(b)


def decode_fromradio(payload: bytes) -> Optional[dict]:
    if mesh_pb2 is None:
        return None
    msg = mesh_pb2.FromRadio()
    try:
        msg.ParseFromString(payload)
    except Exception:
        return None

    info: dict = {}
    # Extract a few useful fields if present
    if msg.WhichOneof('payload_variant') == 'packet':
        pkt = msg.packet
        # 'from' is a Python keyword, so generated code may expose it as 'from_' or still as 'from'.
        info['from'] = getattr(pkt, 'from', getattr(pkt, 'from_', 0))
        info['to'] = pkt.to
        info['channel'] = pkt.channel
        if pkt.WhichOneof('payload_variant') == 'decoded':
            data = pkt.decoded
            info['portnum'] = int(data.portnum)
            info['payload_len'] = len(data.payload)
            # If text message, try to parse minimal text payload (field 1)
            if portnums_pb2 and data.portnum == portnums_pb2.TEXT_MESSAGE_APP:
                text = _try_parse_text_payload(data.payload)
                if text is not None:
                    info['text'] = text
    elif msg.WhichOneof('payload_variant') == 'logRecord':
        lr = msg.logRecord
        info['log'] = {'level': int(lr.level), 'tag': lr.tag, 'message': lr.message}
    elif msg.WhichOneof('payload_variant') == 'nodeInfo':
        info['nodeInfo'] = True
    return info


def _try_parse_text_payload(bs: bytes) -> Optional[str]:
    if not bs or bs[0] != 0x0A:
        return None
    i = 1
    shift = 0
    length = 0
    while True:
        if i >= len(bs):
            return None
        b = bs[i]
        i += 1
        length |= (b & 0x7F) << shift
        if (b & 0x80) == 0:
            break
        shift += 7
        if shift > 28:
            return None
    if i + length > len(bs):
        return None
    try:
        return bs[i:i+length].decode('utf-8')
    except Exception:
        return None


def main(argv: Optional[list] = None) -> int:
    ap = argparse.ArgumentParser(description='Listen for Meshtastic PROTO serial frames and decode FromRadio')
    ap.add_argument('--port', required=True, help='Serial port (e.g., /dev/ttyUSB1)')
    ap.add_argument('--baud', type=int, default=38400, help='Baud rate (default 38400)')
    ap.add_argument('--hex', action='store_true', help='Also print SLIP frame hex')
    ap.add_argument('--raw', action='store_true', help='Print raw protobuf payload hex before decoding')
    ap.add_argument('--no-decode', action='store_true', help='Only print hex, do not decode protobuf')
    args = ap.parse_args(argv)

    with serial.Serial(args.port, args.baud, timeout=1) as ser:
        print('Listening on', args.port, 'baud', args.baud)
        if mesh_pb2 is None and not args.no_decode:
            print('Warning: protobufs unavailable, will only print hex. Install meshtastic or meshtastic_protobufs.', file=sys.stderr)
        for frame in slip_stream_frames(ser):
            if args.hex:
                print('SLIP frame:', to_hex(frame))
            if args.no_decode:
                continue
            if args.raw:
                print('FromRadio (raw):', to_hex(frame))
            info = decode_fromradio(frame)
            if info is None:
                print('{"decoded": null}')
            else:
                # Simple JSON-ish output without importing json to keep deps minimal
                # Escape strings naively
                def esc(s: str) -> str:
                    return s.replace('"', '\\"')
                parts = []
                for k, v in info.items():
                    if isinstance(v, str):
                        parts.append(f'"{k}": "{esc(v)}"')
                    else:
                        parts.append(f'"{k}": {v}')
                print('{' + ', '.join(parts) + '}')


if __name__ == '__main__':
    raise SystemExit(main())
