import struct
import serial
import time
import argparse

def encode_meshtastic_text_manual(text_message: str, destination_id: int = 0xFFFFFFFF) -> bytes:
    """
    Manually encodes a text message into the raw bytes format for Meshtastic 
    serial PROTO mode without using the meshtastic or protobuf libraries.
    """
    
    # 1. Encode the text message payload (ASCII/UTF-8 bytes)
    payload_bytes = text_message.encode('utf-8')
    payload_length = len(payload_bytes)

    # 2. Manually construct the Protobuf 'Data' message part
    # Field 1: portnum (TEXT_MESSAGE_APP = 1). Tag is 0x08 (Field 1, type Varint)
    # Field 2: payload (the text bytes). Tag is 0x12 (Field 2, type Length-delimited)
    data_message = b'\x08\x01' + struct.pack('B', 0x12) + struct.pack('B', payload_length) + payload_bytes

    # 3. Manually construct the Protobuf 'MeshPacket' part
    # Field 2: to (destination_id). Tag is 0x15 (Field 2, type Fixed32 - Note: this tag is a guess/derived from your hex dump)
    # The 'to' ID 0xFFFFFFFF (4294967295) is 4 bytes (Fixed32)
    # Field 4: decoded (the Data message). Tag is 0x22 (Field 4, type Length-delimited)
    data_message_length = len(data_message)
    # Note: the destination ID format might be varint or fixed32. Your hex was 15ffffffff (5 bytes), suggesting Fixed32 tag 0x15.
    
    # Use struct.pack('<I', destination_id) for little-endian packing of the uint32
    # The value FFFFFFFF is already in the bytes 15 ff ff ff ff in your original hex
    # Let's use the exact bytes from your example for simplicity: 15ffffffff

    mesh_packet_message = b'\x15\xff\xff\xff\xff' + struct.pack('B', 0x22) + struct.pack('B', data_message_length) + data_message

    # 4. Manually construct the Protobuf 'ToRadio' part
    # Field 1: packet (the MeshPacket). Tag is 0x0a (Field 1, type Length-delimited)
    mesh_packet_length = len(mesh_packet_message)
    to_radio_message = struct.pack('B', 0x0a) + struct.pack('B', mesh_packet_length) + mesh_packet_message

    # 5. Add the Meshtastic serial protocol framing (0x94C3 + length)
    payload_length_total = len(to_radio_message)
    header = struct.pack('>H', 0x94C3) # Big-endian header
    length = struct.pack('>H', payload_length_total) # Big-endian length

    encoded_message = header + length + to_radio_message
    return encoded_message

# --- Command Line Interface (CLI) and Serial Send Logic ---

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Manually encode and send a Meshtastic message over serial.")
    parser.add_argument('--port', type=str, default='/dev/ttyUSB0', help='Serial port (e.g., /dev/ttyUSB0 or COM4)')
    parser.add_argument('--baud', type=int, default=38400, help='Baud rate')
    parser.add_argument('--msg', type=str, default="hello", help='Message to send')
    args = parser.parse_args()

    try:
        # Open the serial port
        ser = serial.Serial(args.port, args.baud, timeout=1) 
        time.sleep(2) 
        
        # Encode the message
        bytes_to_send = encode_meshtastic_text_manual(args.msg)
        
        print(f"Connecting to {args.port} at {args.baud} baud.")
        print(f"Sending message: '{args.msg}'")
        print(f"Raw Bytes to Send ({len(bytes_to_send)} bytes): {bytes_to_send.hex()}")

        # Send the raw bytes
        ser.write(bytes_to_send)
        ser.flush() 
        print("Message sent.")

    except serial.SerialException as e:
        print(f"Error opening or communicating with serial port {args.port}: {e}")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
    finally:
        if 'ser' in locals() and ser.is_open:
            ser.close()
            print("Serial port closed.")


