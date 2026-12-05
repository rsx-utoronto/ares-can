#pragma once
#include "science_can.h"

namespace Science{
namespace MPM {

    void init(); // Initializes the Multi-Packet Manager (MPM) system.
    void fillTxBuffer(CANBuffer &tx_buffer); //Fills the transmission buffer with CAN messages.

}
}
