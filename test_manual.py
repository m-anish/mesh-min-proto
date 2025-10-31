import struct
import serial
import time
from meshtastic import (
    mesh_pb2,     # Contains the main protobuf definitions
    portnums_pb2  # Contains port numbers (TEXT_MESSAGE_APP, etc.)
)
from google.protobuf import text_format

# --- Helper Function for Encoding ---

def encode_meshtastic_text_final(text_message: str, destination_id: int = 0xFFFFFFFF) -> bytes:
    """
    Encodes a text message into the raw bytes format for Meshtastic serial PROTO mode.
    """
    data_payload = mesh_pb2.Data()
    data_payload.payload = text_message.encode('utf-8') 
    data_payload.portnum = portnums_pb2.TEXT_MESSAGE_APP

    mesh_packet = mesh_pb2.MeshPacket()
    mesh_packet.decoded.CopyFrom(data_payload)
    mesh_packet.to = destination_id

    to_radio = mesh_pb2.ToRadio()
    to_radio.packet.CopyFrom(mesh_packet) 

    # print("--- Generated Protobuf Message Details ---")
    # print(text_format.MessageToString(to_radio))
    # print("------------------------------------------")

    serialized_payload = to_radio.SerializeToString()
    payload_length = len(serialized_payload)

    # Add the Meshtastic serial protocol framing (0x94C3 + length)
    header = struct.pack('>H', 0x94C3)
    length = struct.pack('>H', payload_length)

    encoded_message = header + length + serialized_payload

    return encoded_message

# --- Serial Transmission Logic ---

SERIAL_PORT = '/dev/ttyACM1'
BAUD_RATE = 115200

try:
    # Open the serial port
    # Note: baud rate might need to be 921600 if configured on the device
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1) 
    print(f"Serial port {SERIAL_PORT} opened successfully at {BAUD_RATE} baud.")
    time.sleep(2) # Give the port a moment to initialize

    # Generate the encoded message bytes
    message_text = "Hello over serial!"
    encoded_bytes = encode_meshtastic_text_final(message_text)

    print(f"Sending message: '{message_text}'")
    print(f"Raw Bytes to Send ({len(encoded_bytes)} bytes): {encoded_bytes.hex()}")

    # Send the raw bytes over the serial port
    ser.write(encoded_bytes)
    print("Message sent.")

    # Optional: Read response (the device might echo back or send an ACK message)
    time.sleep(1) 
    while ser.in_waiting:
        response = ser.read(ser.in_waiting)
        print(f"Received serial response: {response.hex()}")

except serial.SerialException as e:
    print(f"Error opening or communicating with serial port {SERIAL_PORT}: {e}")
except Exception as e:
    print(f"An unexpected error occurred: {e}")

finally:
    # Close the serial port
    if 'ser' in locals() and ser.is_open:
        ser.close()
        print("Serial port closed.")

