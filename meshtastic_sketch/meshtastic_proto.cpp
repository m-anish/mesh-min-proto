#include "meshtastic_proto.h"
#include <Arduino.h>
#include <string.h>

extern "C" {

static size_t write_varint_u32(uint32_t value, uint8_t* out, size_t cap) {
  size_t i = 0;
  while (1) {
    if (i >= cap) return 0;
    uint8_t byte = (uint8_t)(value & 0x7F);
    value >>= 7;
    if (value) {
      out[i++] = (uint8_t)(byte | 0x80);
    } else {
      out[i++] = byte;
      break;
    }
  }
  return i;
}

size_t meshtastic_encode_text_data(const uint8_t* payload, size_t payload_len,
                                   uint8_t* out, size_t cap) {
  size_t w = 0;
  if (cap - w < 2) return 0; out[w++] = 0x08; out[w++] = 0x01; // portnum=1
  if (cap - w < 1) return 0; out[w++] = 0x12;                   // payload tag
  {
    size_t wrote = write_varint_u32((uint32_t)payload_len, out + w, cap - w);
    if (!wrote) return 0; w += wrote;
  }
  if (payload_len) {
    if (cap - w < payload_len) return 0;
    memcpy(out + w, payload, payload_len);
    w += payload_len;
  }
  return w;
}

size_t meshtastic_encode_meshpacket(uint32_t to_id,
                                    const uint8_t* data_msg, size_t data_len,
                                    uint8_t* out, size_t cap) {
  size_t w = 0;
  if (cap - w < 1) return 0; out[w++] = 0x15; // field 2 fixed32
  if (cap - w < 4) return 0;
  out[w++] = (uint8_t)(to_id & 0xFF);
  out[w++] = (uint8_t)((to_id >> 8) & 0xFF);
  out[w++] = (uint8_t)((to_id >> 16) & 0xFF);
  out[w++] = (uint8_t)((to_id >> 24) & 0xFF);
  if (cap - w < 1) return 0; out[w++] = 0x22; // field 4 decoded
  {
    size_t wrote = write_varint_u32((uint32_t)data_len, out + w, cap - w);
    if (!wrote) return 0; w += wrote;
  }
  if (cap - w < data_len) return 0;
  memcpy(out + w, data_msg, data_len);
  w += data_len;
  return w;
}

size_t meshtastic_encode_toradio(const uint8_t* mesh_pkt, size_t pkt_len,
                                 uint8_t* out, size_t cap) {
  size_t w = 0;
  if (cap - w < 1) return 0; out[w++] = 0x0A; // field 1 packet
  {
    size_t wrote = write_varint_u32((uint32_t)pkt_len, out + w, cap - w);
    if (!wrote) return 0; w += wrote;
  }
  if (cap - w < pkt_len) return 0;
  memcpy(out + w, mesh_pkt, pkt_len);
  w += pkt_len;
  return w;
}

size_t meshtastic_frame_proto(const uint8_t* payload, size_t payload_len,
                              uint8_t* out, size_t cap) {
  if (cap < 4 + payload_len) return 0;
  size_t w = 0;
  out[w++] = 0x94; out[w++] = 0xC3;
  out[w++] = (uint8_t)((payload_len >> 8) & 0xFF);
  out[w++] = (uint8_t)(payload_len & 0xFF);
  memcpy(out + w, payload, payload_len);
  w += payload_len;
  return w;
}

size_t meshtastic_build_framed_text(const uint8_t* text, size_t text_len,
                                    uint32_t to_id,
                                    uint8_t* out, size_t cap) {
  // Original buffer sizes for ATtiny814 memory constraints
  uint8_t data_msg[128];
  uint8_t mesh_pkt[192];
  uint8_t toradio[256];

  size_t dlen = meshtastic_encode_text_data(text, text_len, data_msg, sizeof(data_msg));
  if (!dlen) return 0;
  size_t plen = meshtastic_encode_meshpacket(to_id, data_msg, dlen, mesh_pkt, sizeof(mesh_pkt));
  if (!plen) return 0;
  size_t tlen = meshtastic_encode_toradio(mesh_pkt, plen, toradio, sizeof(toradio));
  if (!tlen) return 0;
  return meshtastic_frame_proto(toradio, tlen, out, cap);
}

void send_message(const char* text, uint32_t to_id) {
  if (!text) return;
  
  uint8_t framed[260];
  size_t fr_len = meshtastic_build_framed_text(
    reinterpret_cast<const uint8_t*>(text),
    strlen(text),
    to_id,
    framed,
    sizeof(framed)
  );
  
  if (fr_len > 0) {
    Serial.write(framed, fr_len);
    Serial.flush();
  }
}

} // extern "C"
