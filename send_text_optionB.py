#!/usr/bin/env python3
"""
Option B: Send a Meshtastic Text message over serial (PROTO mode) with manual protobuf encoding.

No protobuf codegen used. We encode the minimal subset of:
  ToRadio { packet: MeshPacket { channel, decoded: Data { portnum, payload } } }
Where:
  - ToRadio.packet field number = 1 (length-delimited)
  - MeshPacket.channel field number = 3 (varint)
  - MeshPacket.decoded field number = 4 (length-delimited)
  - Data.portnum field number = 1 (varint)
  - Data.payload field number = 2 (length-delimited)
  - PortNum.TEXT_MESSAGE_APP = 1

The Data.payload is itself the Text app payload we already define:
  0x0A + varint(len) + UTF-8 bytes

We then SLIP-frame the ToRadio bytes and optionally send over a serial port.

Usage:
  # Just build and show the SLIP frame hex (no serial required)
  python3 send_text_optionB.py --text "Hello" --channel 0 --dry-run

  # Send over serial (requires pyserial)
  python3 send_text_optionB.py --port /dev/ttyUSB0 --baud 38400 --text "Hello" --channel 0
"""
import argparse
import sys
from typing import Iterable, Optional

# Wire types
WT_VARINT = 0
WT_LEN = 2

# Field numbers per official Meshtastic schema
TORADIO_PACKET_FNUM = 1
MESHPACKET_CHANNEL_FNUM = 3
MESHPACKET_DECODED_FNUM = 4
DATA_PORTNUM_FNUM = 1
DATA_PAYLOAD_FNUM = 2

# PortNums (from portnums.proto)
PORTNUM_TEXT_MESSAGE_APP = 1

# Text app payload first byte (field 1, length-delimited)
TEXT_FIELD_KEY = 0x0A

SLIP_END = 0xC0
SLIP_ESC = 0xDB
SLIP_ESC_END = 0xDC
SLIP_ESC_ESC = 0xDD


def _varint_u32(value: int) -> bytes:
    if value < 0:
        raise ValueError("varint expects non-negative")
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


def _key(field_num: int, wire_type: int) -> bytes:
    return bytes([(field_num << 3) | (wire_type & 0x7)])


def encode_text_payload(text: str) -> bytes:
    data = text.encode('utf-8')
    out = bytearray()
    out.append(TEXT_FIELD_KEY)  # field 1, WT_LEN
    out += _varint_u32(len(data))
    out += data
    return bytes(out)


def encode_data_submsg(portnum: int, app_payload: bytes) -> bytes:
    out = bytearray()
    # Data.portnum = 1 (varint)
    out += _key(DATA_PORTNUM_FNUM, WT_VARINT)
    out += _varint_u32(portnum)
    # Data.payload = 2 (length-delimited)
    out += _key(DATA_PAYLOAD_FNUM, WT_LEN)
    out += _varint_u32(len(app_payload))
    out += app_payload
    return bytes(out)


def encode_meshpacket(channel_index: int, data_submsg: bytes) -> bytes:
    out = bytearray()
    # MeshPacket.channel = 3 (varint)
    out += _key(MESHPACKET_CHANNEL_FNUM, WT_VARINT)
    out += _varint_u32(channel_index)
    # MeshPacket.decoded = 4 (length-delimited)
    out += _key(MESHPACKET_DECODED_FNUM, WT_LEN)
    out += _varint_u32(len(data_submsg))
    out += data_submsg
    return bytes(out)


def encode_toradio_with_packet(meshpacket_bytes: bytes) -> bytes:
    out = bytearray()
    # ToRadio.packet = 1 (length-delimited)
    out += _key(TORADIO_PACKET_FNUM, WT_LEN)
    out += _varint_u32(len(meshpacket_bytes))
    out += meshpacket_bytes
    return bytes(out)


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


def to_hex(bs: Iterable[int]) -> str:
    return " ".join(f"{b:02X}" for b in bs)


def main(argv: Optional[list] = None) -> int:
    p = argparse.ArgumentParser(description="Send Meshtastic text via manual protobuf + SLIP")
    p.add_argument("--text", required=True, help="Text message to send")
    p.add_argument("--channel", type=int, default=0, help="Channel index (default 0)")
    p.add_argument("--port", help="Serial port (e.g., /dev/ttyUSB0). If omitted, only prints frame hex")
    p.add_argument("--baud", type=int, default=38400, help="Baud rate (default 38400)")
    p.add_argument("--dry-run", action="store_true", help="Print frame hex instead of sending")
    args = p.parse_args(argv)

    # Build Text app payload
    app_payload = encode_text_payload(args.text)
    # Build Data (decoded) submessage
    data_submsg = encode_data_submsg(PORTNUM_TEXT_MESSAGE_APP, app_payload)
    # Build MeshPacket
    meshpacket = encode_meshpacket(args.channel, data_submsg)
    # Build ToRadio
    toradio = encode_toradio_with_packet(meshpacket)
    # SLIP frame
    frame = slip_encode(toradio)

    if args.dry_run or not args.port:
        print(to_hex(frame))
        return 0

    try:
        import serial  # type: ignore
    except Exception as e:
        print("pyserial is required to send over serial. Install with: pip install pyserial", file=sys.stderr)
        print(to_hex(frame))
        return 1

    with serial.Serial(args.port, args.baud, timeout=1) as ser:
        ser.write(frame)
        ser.flush()
    print("Sent.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
