#include "science_can.h"
#include "devices/can_config.h"
#include "multipacket.h"

namespace Science {

void print_can_message(const ScienceCANMessage &message) {
  Serial.print("Prio: ");
  Serial.print(message.priority_);
  Serial.print(", MID: ");
  Serial.print(message.multipacket_id_);
  Serial.print(", Sender: ");
  Serial.print(message.sender_);
  Serial.print(", Receiver: ");
  Serial.print(message.receiver_);
  Serial.print(", Peripheral: ");
  Serial.print(message.peripheral_);
  Serial.print(", Extra: ");
  Serial.print(message.extra_);
  Serial.print(", DLC: ");
  Serial.print(message.dlc_);
  Serial.print(", Data: ");
  Serial.print(message.data_[0]);
  for (uint8_t i = 1; i < message.dlc_; ++i) {
    Serial.print(", ");
    Serial.print(message.data_[i]);
  }
  Serial.println();
}

CANBuffer rx_buffer;
CANBuffer tx_buffer;

MCP2515 mcp2515(CS_PIN);

void can_setup() {
  SPI.begin();
  mcp2515.reset();
  Serial.println("MCP2515 init OK YAY! :)");
  MPM::init();
}

void parse_can_message(const can_frame &frame, ScienceCANMessage *message) {
  uint32_t can_id = frame.can_id;
  message->extra_ = can_id & 0xFFF;
  can_id >>= 12;
  message->peripheral_ = can_id & 0xF;
  can_id >>= 4;
  message->receiver_ = can_id & 0xF;
  can_id >>= 4;
  message->sender_ = can_id & 0xF;
  can_id >>= 4;
  message->multipacket_id_ = can_id & 0xF;
  can_id >>= 4;
  message->priority_ = can_id & 0x1;
  message->dlc_ = frame.can_dlc;

#pragma loop unroll 8
  for (int i = 0; i < 8; ++i) {
    message->data_[i] = frame.data[i];
  }
}

void to_can_frame(const ScienceCANMessage *message, can_frame *frame) {
  uint32_t can_id = 0b1000;
  can_id |= message->priority_ & 0x1;
  can_id <<= 4;
  can_id |= message->multipacket_id_ & 0xF;
  can_id <<= 4;
  can_id |= message->sender_ & 0xF;
  can_id <<= 4;
  can_id |= message->receiver_ & 0xF;
  can_id <<= 4;
  can_id |= message->peripheral_ & 0xF;
  can_id <<= 12;
  can_id |= message->extra_ & 0xFFF;

  frame->can_id = can_id;
  frame->can_dlc = message->dlc_;

#pragma loop unroll 8
  for (int i = 0; i < 8; ++i) {
    frame->data[i] = message->data_[i];
  }
}

int process_can() {
  process_tx();
  return process_rx();
}

// POTATERS ARE YUMMY

int process_rx() {

  int recv = 0;
  struct can_frame rx_can_frame;

  for (int i = 0; i < MAX_RX; ++i) {
    MCP2515::ERROR res = mcp2515.readMessage(&rx_can_frame);
    if (res == MCP2515::ERROR_NOMSG || res == MCP2515::ERROR_FAIL) {
      break;
    }
    Serial.println("Received");
#if defined(DEBUG_MPM)
    Serial.println("PROCESS RX");
#endif

#if defined(PRINT_ALL_CAN)
    Serial.print("ID: ");
    Serial.print(rx_can_frame.can_id, HEX);
    Serial.print(", Data: ");
    for (int i = 0; i < rx_can_frame.can_dlc; i++) {
      Serial.print(rx_can_frame.data[i]);
      Serial.print(", ");
    }
    Serial.println();
#endif

    ScienceCANMessage buf;

    parse_can_message(rx_can_frame, &buf);
    if (buf.receiver_ == CAN_MODULE) {
#if defined(PRINT_FILTERED_CAN)
      print_can_message(buf);
      Serial.println("End CAN Message.");
#endif
      rx_buffer.push(buf);
      recv++;
    }
  }
  return recv;
}

int process_tx() {
  MPM::fillTxBuffer(tx_buffer);

  int cnt = 0;
  while (!tx_buffer.empty()) {
    const ScienceCANMessage buf = tx_buffer.last();
    struct can_frame tx_frame;
    to_can_frame(&buf, &tx_frame);
    if (~mcp2515.sendMessage(&tx_frame)) {
      const ScienceCANMessage tx = tx_buffer.pop();
      print_can_message(tx);
      cnt++;
    } else {
      break; // Full, try again once later
    }
  }

  return cnt;
}

}; // namespace Science
