#include "multipacket.h"
#include "devices/can_config.h"

#define MAX(x, y) ((x) > (y) ? (x) : (y))
#define MIN(x, y) ((x) < (y) ? (x) : (y))

namespace Science {
namespace MPM {

    constexpr int kMaxMultiPacket = 15;
    constexpr int kFrameIndexBits = 12;
    constexpr int kMaxLength = (1 << (kFrameIndexBits + 1));
    constexpr int kOneShotLength = 8; // 8 Bytes
    constexpr int kMaxStoredPacket = 1;

    BufferInfo sample_extraction_buffer;

    struct ResourceState {
    // Data
    uint8_t *base_;
    uint8_t *pos_;
    uint16_t len_;

    // CAN
    module_t other_; // Sender / Receiver
    peripherals_t peripheral_;

    // Table
    bool available_;
    uint8_t mapped_index_;
    };

    volatile bool run_mpm = false;
    volatile module_t recv;
    struct ResourceTable {
    public:
    ResourceTable() {
        begin_ = &arr_[0];
        end_ = &arr_[kMaxStoredPacket];
    }

    ResourceState *alloc(uint8_t *base, const uint16_t len,
                        const int frame_index) {

        int cnt = 0;
        while (arr_[cnt].available_ == 1 && cnt < kMaxStoredPacket) {
        cnt++;
        }
        ResourceState *resource = &arr_[cnt];
        resource->available_ = 0;
        resource->base_ = base;
        resource->pos_ = base;
        resource->len_ = len;
        resource->other_ = MPM::recv;
    #if defined(DEBUG_MPM)
        Serial.println("ALLOCED");
    #endif
        return resource;
    }

    int free(const int frame_index) {
        int cnt = 0;
        while (begin_[cnt].mapped_index_ != frame_index && cnt < kMaxStoredPacket) {
        cnt++;
        }
        ResourceState *resource = &arr_[cnt];

        resource->base_ = nullptr;
        resource->len_ = 0;
        resource->pos_ = nullptr;
        resource->other_ = kModuleNone;
        resource->peripheral_ = kPeripheralNone;
        resource->available_ = 1;
        resource->mapped_index_ = 0;
        return 0;
    }

    ResourceState *get(const int frame_index) {

        int counter = 0;
        while (arr_[counter].mapped_index_ != frame_index &&
            counter < kMaxStoredPacket) {
        counter++;
        }
        return &arr_[counter];
    }

    // Called by Sender
    ScienceCANMessage getNextCAN(const int frame_index) {
        ResourceState *resource = get(frame_index);
        ScienceCANMessage message;

        const int sent_progress = reinterpret_cast<int>(resource->pos_) -
                                reinterpret_cast<int>(resource->base_);
        const int remaining = resource->len_ - sent_progress;

    #if defined(DEBUG_MPM)
        Serial.print(sent_progress);
        Serial.print("/");
        Serial.print(resource->len_);
        Serial.print(":\t");
        // print_can_message(message);
    #endif
        message.priority_ = 1;
        message.multipacket_id_ = frame_index;
        message.sender_ = CAN_MODULE;
        message.receiver_ = resource->other_;
        message.peripheral_ = resource->peripheral_;
        message.dlc_ = MIN(remaining, kOneShotLength);
        if (remaining) {
        message.extra_ = sent_progress / 8;
        for (int i = 0; i < message.dlc_; ++i) {
            message.data_[i] = resource->pos_[i];
        }
        resource->pos_ += message.dlc_;
        } else {
        message.extra_ = -1; // Send END signal
        free(frame_index);
        Serial.println("Making Sample Extraction Buffer Available");
        Science::MPM::sample_extraction_buffer.available = true;
        run_mpm = false;
        Serial.println(run_mpm);
        }

    #if defined(DEBUG_MPM)
        // Serial.print(sent_progress);
        // Serial.print("/");
        // Serial.print(resource->len_);
        // Serial.print(":\t");
        // print_can_message(message);
    #endif

        return message;
    }

    void setNextCAN(ScienceCANMessage message) {
        const int frame_index = message.multipacket_id_;
        ResourceState *resource = get(frame_index);
        uint8_t *ptr = resource->base_ + message.extra_ * 2;
        for (int i = 0; i < message.dlc_; ++i) {
        *ptr++ = message.data_[i];
        }
    }

    void init() {
        for (int i = 0; i < kMaxStoredPacket; ++i) {
        arr_[i].available_ = 1;
        }
    }

    int GetAvailableSlots() {
        int available_slots = 0;
        for (int i = 0; i < kMaxStoredPacket; ++i) {
        if (arr_[i].available_) {
            ++available_slots;
        }
        }
        return available_slots;
    }

    private:
    ResourceState arr_[kMaxStoredPacket];
    ResourceState *begin_;
    ResourceState *end_;
    };

    static ResourceTable send_table;

    volatile bool queue_send = false;
    volatile int frame = -1;

    void init() {send_table.init();}    

    // Fills the transmission buffer with CAN messages.
    void fillTxBuffer(CANBuffer &tx_buffer) {
        if (MPM::queue_send) {
            if (MPM::sample_extraction_buffer.available) {
            Science::MPM::sample_extraction_buffer.available = false;
        #if defined(DEBUG_MPM)
            Serial.println("Resource available with request.");
        #endif
            MPM::queue_send = false;
            MPM::send_table.alloc(MPM::sample_extraction_buffer.base_,
                                    MPM::sample_extraction_buffer.len_, MPM::frame);
            MPM::run_mpm = true;
        #if defined(DEBUG_MPM)
            Serial.println("Allocated tracker for MCP library.");
        #endif
            }
            Serial.print(MPM::send_table.GetAvailableSlots());
            Serial.println(" Slots available in MCP");
        }
        if (MPM::run_mpm) {
            while (!tx_buffer.full()) {
            const ScienceCANMessage c = MPM::send_table.getNextCAN(MPM::frame);
            tx_buffer.push(c);
            if (c.extra_ == 65535) {
                Serial.println("ENDING FRAME");
                break;
            }
            }
        }
    } // fillTxBuffer
} // namespace MPM
} // namespace Science

