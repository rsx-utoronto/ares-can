# 11-21-2026 
# this is a new file for handling multipacket operations
# transferred science_can.py multipacket functions to a new file called multipacket.py
# science_can will now use the multipacket manager class to handle multipacket operations

import copy

# Multipacket constants
AVAILABLE_MULT_PKT_SLOTS = list(range(1, 16))
MAX_MULTIPACKETS = 17
SPEC_PACKET_SIZE = 72
END_PACKET_CODE = 4095

class MultipacketManager:

    def __init__(self):
        
        # Slots available for new multipacket messages
        self.available_slots = list(AVAILABLE_MULT_PKT_SLOTS)

        # Stores packets belonging to each multipacket message
        # Format: {multipacket_id: {packet_index: packet}}
        self.buffers = {}

    # Assign an available multipacket ID
    def assign_available_slot(self):

        if not self.available_slots:
            raise RuntimeError("No available multipacket slots")

        slot = self.available_slots.pop(0)

        # Initialize storage for this multipacket
        self.buffers[slot] = {} #this will append to RX_BUFFER once the multipacket is complete

        return slot

    # Free a multipacket ID
    def free_available_slot(self, slot):

        if slot in self.buffers:
            del self.buffers[slot]

        if slot not in self.available_slots:
            self.available_slots.append(slot)

    # Receive and manage an incoming multipacket
    def manage(self, scp_msg):    
        cpy = copy.deepcopy(scp_msg)
        mid = cpy.multipacket_id
        index = cpy.extra
        print("EXTRA: ", cpy.extra)
        print("MID: ", cpy.multipacket_id)

        # This one adds {} to the multipacket ID if it doesn't exist yet
        # Would result in a KeyError if the multipacket ID is not initialized
        # self.buffers.setdefault(mid, {})

        # Check if this is the final packet
        if index == END_PACKET_CODE:

            # Retrieve packets in their original order
            completed_packets = [
                self.buffers[mid][i]
                for i in sorted(self.buffers[mid])
            ]

            # Free the slot
            self.free_available_slot(mid)

            # Return completed multipacket
            return completed_packets

        # Validate packet index for bug testing purposes (commented out for now)
        # if not 0 <= index < SPEC_PACKET_SIZE:
        #    raise ValueError(f"Invalid multipacket index: {index}")

        # Store packet at its corresponding index
        self.buffers[mid][index] = cpy

        # No complete multipacket yet
        return None

    # Combine data from all packets
    def combine_multipacket_data(self, scp_list):

        combined_data = []

        for scp in scp_list:
            combined_data.extend(scp.data[:scp.dlc])

        hex_chunks = [
            combined_data[i:i+2]
            for i in range(0, len(combined_data), 2)
        ]

        final_res = []

        for chunk in hex_chunks:
            if len(chunk) == 2:
                final_res.append(self.little_end_convert(chunk))

        return final_res

    # Convert a hex pair using little-endian convention
    def little_end_convert(self, hex_pair):

        return (hex_pair[1] << 8) | hex_pair[0]

    # Debugging function
    def print_mpkt(self, scp_list):

        for scp in scp_list:
            print(f"Index: {scp.extra} || Data: {scp.data}")

        print("----------------------------------------")
