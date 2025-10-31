# Arduino Meshtastic TEXTMSG Encoder Demo

This sketch demonstrates a minimal Protobuf encoder for a Meshtastic Text message
payload. It encodes a single string field (#1), wire type length-delimited.

Files:
- `meshtastic_sketch.ino` – demo sketch that encodes a message and prints bytes.
- `textmsg_helper.h` / `textmsg_helper.c` – C helper implementing the encoder.

## Build Notes (ATTiny / megaTinyCore)
- The helper is written in C for compatibility with tiny MCUs (e.g., ATtiny814 using megaTinyCore).
- The demo uses `Serial` for output at 38400 baud. Configure serial per your board (e.g., using
  USART pins or your preferred logging method).
- No external libraries are required. Encoding is manual, minimal Protobuf wire format.

## Message Format
- Field key: `0x0A` (field number 1, wire type length-delimited)
- Then a varint-encoded length, followed by UTF-8 bytes of the message.

Example for message `"Hello"`:
- Key: `0A`
- Length: `05`
- Bytes: `48 65 6C 6C 6F`
- Encoded: `0A 05 48 65 6C 6C 6F`

## Quick Start
1) Open in Arduino IDE / arduino-cli.
2) Select your board and port.
3) Upload and open serial monitor at 38400 baud.
4) You should see the encoded byte length and a hex dump of the payload.
