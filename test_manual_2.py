import struct
import serial
import time
from google.protobuf import text_format
from meshtastic import (
    mesh_pb2,
    portnums_pb2
)

# --- Helper Function for Encoding Message ---
def encode_meshtastic_text_final(text_message: str, destination_id: int = 0xFFFFFFFF) -> bytes:
    # ... (same as before) ...
    data_payload = mesh_pb2.Data()
    data_payload.payload = text_message.encode('utf-8')
    data_payload.portnum = portnums_pb2.TEXT_MESSAGE_APP
    mesh_packet = mesh_pb2.MeshPacket()
    mesh_packet.decoded.CopyFrom(data_payload)
    mesh_packet.to = destination_id
    to_radio = mesh_pb2.ToRadio()
    to_radio.packet.CopyFrom(mesh_packet) 
    serialized_payload = to_radio.SerializeToString()
    payload_length = len(serialized_payload)
    header = struct.pack('>H', 0x94C3)
    length = struct.pack('>H', payload_length)
    encoded_message = header + length + serialized_payload
    return encoded_message

# --- Helper Function for Simple Trigger ---
def get_simple_trigger_bytes() -> bytes:
    """Generates a simple Data message with default portnum as a trigger."""
    data_payload = mesh_pb2.Data()
    data_payload.portnum = 0 # Default portnum

    mesh_packet = mesh_pb2.MeshPacket()
    mesh_packet.decoded.CopyFrom(data_payload)

    to_radio = mesh_pb2.ToRadio()
    to_radio.packet.CopyFrom(mesh_packet)
    
    serialized_payload = to_radio.SerializeToString()
    payload_length = len(serialized_payload)

    header = struct.pack('>H', 0x94C3)
    length = struct.pack('>H', payload_length)
    trigger_bytes = header + length + serialized_payload
    return trigger_bytes


# --- Serial Transmission Logic ---
SERIAL_PORT = '/dev/ttyACM1'
BAUD_RATE = 115200

# Generate messages
bytes_to_send = encode_meshtastic_text_final("Hello from manual script (with simple trigger)!")
trigger_bytes = get_simple_trigger_bytes()

try:
    print(f"Connecting to {SERIAL_PORT} at {BAUD_RATE} baud...")
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
    time.sleep(2) 

    if ser.isOpen():
        print("Serial port opened successfully. Sending trigger first...")
        
        # 1. Send Simple Trigger
        ser.write(trigger_bytes)
        ser.flush()
        print("Trigger sent. Waiting briefly...")
        time.sleep(0.5)
        
        # 2. Send the actual message
        print(f"Sending message: {len(bytes_to_send)} bytes...")
        ser.write(bytes_to_send)
        ser.flush() 
        
        print("Message sent over serial. Check other node.")
        time.sleep(1) 

except serial.SerialException as e:
    print(f"Error: Could not open serial port {SERIAL_PORT}. {e}")
finally:
    if 'ser' in locals() and ser.isOpen():
        ser.close()
        print("Serial port closed.")


