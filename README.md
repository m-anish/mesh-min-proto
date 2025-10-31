# Mesh-Min Proto Scaffold

This repo contains a minimal setup to encode a Meshtastic Text message payload (protobuf)
from both Arduino C (for tiny MCUs like ATtiny814 with megaTinyCore) and Python 3.

- `arduino_sketch/` – Arduino demo and C helper that encodes a text message into a protobuf payload.
- `encode_textmsg.py` – Python 3 script to encode/decode the minimal Text app payload on x86 machines.
- `send_text_optionA.py` – Python 3: uses official Meshtastic protobufs to build `ToRadio` + SLIP and send over serial.
- `send_text_optionB.py` – Python 3: manual protobuf encoder for `ToRadio` + SLIP (no protobuf dependency).

## Meshtastic Text Payload Format (assumed)
We encode a minimal application payload consisting of a single string field (#1), wire type
length-delimited. Protobuf wire format:

- Key: `0x0A` (field number 1, wire type 2)
- Varint: length of the UTF-8 string
- Bytes: the UTF-8 string

Example for `"Hello"`:
```
0A 05 48 65 6C 6C 6F
```

Note: This is just the application payload. Meshtastic transport headers (e.g., portnum for
TEXT_MESSAGE_APP) are not included here and should be handled by the transport/stack.

## Arduino (C helper)
See `arduino_sketch/`:
- `textmsg_helper.h` / `textmsg_helper.c` implement a small manual protobuf encoder.
- `meshtastic_sketch.ino` shows how to use it and prints hex to Serial.

## Python Usage
```
python3 encode_textmsg.py "Hello Mesh!"
# Output: 0A 0B 48 65 6C 6C 6F 20 4D 65 73 68 21

# From stdin
echo -n "Hello" | python3 encode_textmsg.py -

# Write raw bytes to a file
python3 encode_textmsg.py "Test" --out payload.bin
```

You can use the Python output to send bytes via a serial/terminal emulator to verify your
receiver recognizes the payload.

## Option A: Send via official Meshtastic protobufs (PROTO serial mode)

Requirements:
- Python packages: `meshtastic`, `protobuf`, `pyserial` (see `requirements.txt`)
- Meshtastic node with Serial set to PROTO mode

Usage:
```
python3 send_text_optionA.py --port /dev/ttyUSB0 --baud 38400 --text "Hello Mesh!" --channel 0
# Dry-run (print SLIP frame hex):
python3 send_text_optionA.py --port /dev/ttyUSB0 --baud 38400 --text "Hello" --channel 0 --dry-run
```

This builds a `ToRadio` containing a `MeshPacket` with `portnum = TEXT_MESSAGE_APP` and
payload = minimal Text app protobuf (`0x0A + varint(len) + bytes`), then SLIP-frames it.

## Option B: Send via manual protobuf + SLIP (no protobuf dependency)

Requirements:
- Python 3 (no extra deps to build frames). For serial sending, `pyserial` is needed.

Usage:
```
# Print SLIP frame hex only
python3 send_text_optionB.py --text "Hello" --channel 0 --dry-run

# Send over serial
python3 send_text_optionB.py --port /dev/ttyUSB0 --baud 38400 --text "Hello" --channel 0
```

This manually encodes `ToRadio{ packet: MeshPacket{ channel=3, decoded: Data{ portnum=TEXT_MESSAGE_APP (1), payload=... } } }`
and SLIP-frames it. Field numbers are embedded from the official Meshtastic protobufs.

## Arduino notes (ATtiny814, megaTinyCore)

- `arduino_sketch/meshtastic_sketch.ino` uses Serial at 38400 baud and sends an encoded message every 10 seconds.
- `textmsg_helper.c/.h` implement the minimal Text app payload encoder in C.
