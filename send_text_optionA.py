#!/usr/bin/env python3
"""
Option A: Send a Meshtastic Text message over serial (PROTO mode) using official protobufs.

Dependencies (see requirements.txt):
  - meshtastic
  - protobuf
  - pyserial

This script builds a ToRadio message with a MeshPacket containing a TEXT_MESSAGE_APP payload
(encoded as a single-string field #1), SLIP-frames it, and writes to the serial port.

Usage:
  python3 send_text_optionA.py --port /dev/ttyUSB0 --baud 38400 --text "Hello Mesh!" --channel 0

Note: The node must have serial in PROTO mode.
"""
import argparse
import sys
import serial

# Import protobuf classes from Meshtastic packages (support multiple layouts)
mesh_pb2 = None
portnums_pb2 = None
import_error: Exception | None = None
try:
    import meshtastic.mesh_pb2 as mesh_pb2  # modern layout when protobufs included
    import meshtastic.portnums_pb2 as portnums_pb2
except Exception as e1:
    import_error = e1
    try:
        import meshtastic_protobufs.mesh_pb2 as mesh_pb2  # alternate PyPI package
        import meshtastic_protobufs.portnums_pb2 as portnums_pb2
        import_error = None
    except Exception as e2:
        import_error = e2
        try:
            import meshtastic.protobufs.mesh_pb2 as mesh_pb2  # nested protobufs module (plural)
            import meshtastic.protobufs.portnums_pb2 as portnums_pb2
            import_error = None
        except Exception as e3:
            import_error = e3
            try:
                import meshtastic.protobuf.mesh_pb2 as mesh_pb2  # nested protobuf module (singular)
                import meshtastic.protobuf.portnums_pb2 as portnums_pb2
                import_error = None
            except Exception as e4:
                import_error = e4

if mesh_pb2 is None or portnums_pb2 is None:
    msg = (
        "Could not import Meshtastic protobufs. Install one of:\n"
        "  pip install meshtastic  # if it bundles protobufs\n"
        "  pip install meshtastic_protobufs  # protobufs-only package\n"
        "(Also ensure no conflicting old installs are shadowing modules.)"
    )
    print(msg, file=sys.stderr)
    if import_error:
        print(f"Last import error: {import_error}", file=sys.stderr)
    raise SystemExit(1)

TEXT_FIELD_KEY = 0x0A  # field 1, length-delimited (for the app Text payload)


def encode_text_payload(text: str) -> bytes:
    data = text.encode('utf-8')
    # key + varint(len) + bytes
    out = bytearray()
    out.append(TEXT_FIELD_KEY)
    # varint len
    val = len(data)
    while True:
        b = val & 0x7F
        val >>= 7
        if val:
            out.append(b | 0x80)
        else:
            out.append(b)
            break
    out += data
    return bytes(out)


SLIP_END = 0xC0
SLIP_ESC = 0xDB
SLIP_ESC_END = 0xDC
SLIP_ESC_ESC = 0xDD


def slip_encode(payload: bytes) -> bytes:
    out = bytearray()
    out.append(SLIP_END)
    for b in payload:
        if b == SLIP_END:
            out.append(SLIP_ESC)
            out.append(SLIP_ESC_END)
        elif b == SLIP_ESC:
            out.append(SLIP_ESC)
            out.append(SLIP_ESC_ESC)
        else:
            out.append(b)
    out.append(SLIP_END)
    return bytes(out)


def build_toradio_packet(text: str, channel: int) -> bytes:
    # Build MeshPacket using official protobuf classes
    pkt = mesh_pb2.MeshPacket()
    pkt.channel = channel
    pkt.decoded.portnum = portnums_pb2.TEXT_MESSAGE_APP
    pkt.decoded.payload = encode_text_payload(text)

    to_radio = mesh_pb2.ToRadio()
    to_radio.packet.CopyFrom(pkt)

    return to_radio.SerializeToString()


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Send Meshtastic text over serial (PROTO mode) using official protobufs")
    p.add_argument("--port", required=True, help="Serial port (e.g., /dev/ttyUSB0)")
    p.add_argument("--baud", type=int, default=38400, help="Baud rate (default: 38400)")
    p.add_argument("--text", required=True, help="Text message to send")
    p.add_argument("--channel", type=int, default=0, help="Channel index (default: 0)")
    p.add_argument("--dry-run", action="store_true", help="Print hex frame instead of sending")
    args = p.parse_args(argv)

    payload = build_toradio_packet(args.text, args.channel)
    frame = slip_encode(payload)

    if args.dry_run:
        print(" ".join(f"{b:02X}" for b in frame))
        return 0

    with serial.Serial(args.port, args.baud, timeout=1) as ser:
        ser.write(frame)
        ser.flush()
    print("Sent.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
