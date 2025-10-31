#ifndef MESHTASTIC_PROTO_H
#define MESHTASTIC_PROTO_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

// Encode Data message: portnum=1 (TEXT_MESSAGE_APP), payload=raw bytes
size_t meshtastic_encode_text_data(const uint8_t* payload, size_t payload_len,
                                   uint8_t* out, size_t cap);

// Encode MeshPacket with field 2 (to: fixed32) and field 4 (decoded: Data)
size_t meshtastic_encode_meshpacket(uint32_t to_id,
                                    const uint8_t* data_msg, size_t data_len,
                                    uint8_t* out, size_t cap);

// Encode ToRadio with field 1 (packet: MeshPacket)
size_t meshtastic_encode_toradio(const uint8_t* mesh_pkt, size_t pkt_len,
                                 uint8_t* out, size_t cap);

// Frame with 0x94C3 (big-endian) + length (big-endian) + payload
size_t meshtastic_frame_proto(const uint8_t* payload, size_t payload_len,
                              uint8_t* out, size_t cap);

// Convenience: build framed bytes from text payload and destination id
size_t meshtastic_build_framed_text(const uint8_t* text, size_t text_len,
                                    uint32_t to_id,
                                    uint8_t* out, size_t cap);

// Helper function to send a text message to a destination
void send_message(const char* text, uint32_t to_id = 0xFFFFFFFFUL);

#ifdef __cplusplus
}
#endif

#endif // MESHTASTIC_PROTO_H
