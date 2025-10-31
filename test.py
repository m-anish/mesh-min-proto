import meshtastic
import meshtastic.serial_interface
from pubsub import pub  # Correct import for the pypubsub library
import time

# Define the serial port path. 
SERIAL_PORT = '/dev/ttyACM1' 

def onReceive(packet, interface):
    "A function to call when a message is received"
    print(f"Received: {packet}")

# Changed default topic value to a simple string or pub.AUTO_TOPIC
# The subscription below handles the actual connection event
def onConnection(interface, topic=pub.AUTO_TOPIC): 
    "A function to call when the device connects"
    print("Connected to the device.")

def onDisconnected(interface, topic=pub.AUTO_TOPIC):
    "A function to call when the device disconnects"
    print("Disconnected from the device.")

try:
    # Create a SerialInterface instance
    interface = meshtastic.serial_interface.SerialInterface(devPath=SERIAL_PORT)

    # Subscribe to events using the specific string topics
    pub.subscribe(onReceive, "meshtastic.receive.text")
    pub.subscribe(onConnection, "meshtastic.connection.established") 
    pub.subscribe(onDisconnected, "meshtastic.connection.lost")

    # Wait for a moment to ensure connection and callbacks fire
    time.sleep(2) 
    
    # Send a text message to the mesh (broadcast by default)
    print("Sending message 'Hello Mesh!'...")
    interface.sendText("Hello Mesh! 123")
    print("Message sent.")

    # Keep the script running briefly to receive any immediate responses or events
    time.sleep(5)

except Exception as e:
    print(f"An error occurred: {e}")

finally:
    # Close the interface connection
    if interface:
        interface.close()
        print("Interface closed.")

