# MAIN PYTHON FILE FOR RSX SCIENCE

# Contains all the main science peripherals and modules for CAN communication
# 2026/26 edition

# MAIN PYTHON FILE FOR RSX SCIENCE

# Contains all the main science peripherals and modules for CAN communication
# 2026/26 edition

import copy

import can
import copy
# import rclpy
# from rclpy.node import Node
# from std_msgs.msg import String

from ares_can_lib.rsx_python.can_utilities import *
from ares_can_lib.rsx_python.multipacket import *
multipacket_manager = MultipacketManager()
assign_available_slot = multipacket_manager.assign_available_slot
combine_multipacket_data = multipacket_manager.combine_multipacket_data
import numpy as np
from science.msg import SCP

# import rclpy
# from rclpy.node import Node
# from std_msgs.msg import String
from ares_can_lib.rsx_python.can_utilities import *

# Types of modules
SCI_MODULE_NONE = 0  # No type
SCI_MODULE_RPI = 1  # Raspberry Pi 5
SCI_MODULE_GENERAL = 2  # Arduino Nano
SCI_MODULE_OPTICS = 3  # Arduino Nano
SCI_MODULE_DRILL = 4  # Arduino Nano
SCI_MODULE_MOTOR = 5  # Arduino Nano
SCI_MODULE_MULTISPECTRAL = 6  # Arduino Nano
SCI_MODULE_SORTER = 7  # Arduino Nano

# Types of Peripherals
SCI_PERIPHERAL_NONE = 0
SCI_PERIPHERAL_ALL = 1
SCI_PERIPHERAL_UVLED = 2
SCI_PERIPHERAL_BLUELED = 3
SCI_PERIPHERAL_SERVO = 4
SCI_PERIPHERAL_LINEAR_ACTUATOR = 5
SCI_PERIPHERAL_ULTRASONIC = 6
SCI_PERIPHERAL_ELECTROMAGNET = 7
SCI_PERIPHERAL_SPARK_MOTOR = 8
SCI_PERIPHERAL_MULTISPECTRAL = 9

# Types of errors
SCI_NO_ERROR = 0  # No Error
SCI_ERROR_GENERIC = 1  # General Error Msg
SCI_ERROR_PP = 2

class ScienceCanPacket:
    priority: int = 0
    # multipacket_id: Identifies whether CAN msg is part of a larger multi-packet piece of data,
    # or if its a standalone. 0 if normal CAN msg, ID of the big data packet if otherwise
    multipacket_id: int = 0
    sender: int = 0
    receiver: int = 0
    peripheral: int = 0
    extra: int = 0
    dlc: int = 0
    data: list[bytes]

    def __init__(self):
        # for i in range(8):
        self.data = [None, None, None, None, None, None, None, None]

    # Prints the raw values of everything in the Science Can Packet (SCP)
    def print_pkt(self, immediate=True):
        print("============================")
        print("RSX Science CAN Packet Data!")
        print("----------------------------")
        print(f"Priority: {self.priority}")
        print(f"Is_Part_of_Multipacket: {bool(self.multipacket_id)}")
        print(f"Sender_Module: {self.sender}")
        print(f"Receiver_Module: {self.receiver}")
        print(f"Peripheral: {self.peripheral}")
        print(f"Extra_Bits: {self.extra}")
        print(f"Data_Lenth: {self.dlc}")
        print("----------------------------")
        print(f"Data_Content: {self.data}")
        print("============================")

        # Prints the values of data in the Science Can Packet (SCP) as uint16

    def print_processed_pkt(self, immediate=True):
        filtered_data = remove_items(self.data, None)
        filtered_data = convert_to_uint16(filtered_data)
        print("======================================")
        print("Processed RSX Science CAN Packet Data!")
        print("--------------------------------------")
        print(f"Is_Part_of_Multipacket: {bool(self.multipacket_id)}")
        print(f"Sender_Module: {self.sender}")
        print(f"Receiver_Module: {self.receiver}")
        print(f"Peripheral: {self.peripheral}")
        print(f"Extra_Bits: {self.extra}")
        print(f"Data_Lenth: {self.dlc}")
        print("----------------------------")
        print(f"Data_Content: {np.uint16(filtered_data)}")
        print("============================")

    # Returns receiver of the SCP
    def fetch_receiver(self):
        return self.receiver

    # Returns sender of the SCP
    def fetch_sender(self):
        return self.sender

    # Returns peripheral of the SCP
    def fetch_peripheral(self):
        return self.peripheral

    def fetch_multipacket_id(self):
        return self.multipacket_id

    def celebrate(self):
        print("YAYYYY! WE DID IT! THIS IS AWESOME!!!")


# Buffer lists for incoming and outgoing CAN messages
RX_BUFFER = []
TX_BUFFER = []
MULTIPACKET_BUFFER = []  # Appends to RX_BUFFER once ENTIRE large dataset has been received

for i in range(MAX_MULTIPACKETS):
    MULTIPACKET_BUFFER.append([])
    for j in range(SPEC_PACKET_SIZE):
        placeholder_scp = ScienceCanPacket()
        MULTIPACKET_BUFFER[i].append(placeholder_scp)



def assemble_SCP_from_frame(can_frame: can.Message):
    rsx_sci_pkt = ScienceCanPacket()
    # Fill the RSX_Sci packet with information from the CAN frame address
    can_id = can_frame.arbitration_id
    rsx_sci_pkt.extra = can_id & 0xFFF
    can_id = can_id >> 12
    rsx_sci_pkt.peripheral = can_id & 0xF
    can_id = can_id >> 4
    rsx_sci_pkt.receiver = can_id & 0xF
    can_id = can_id >> 4
    rsx_sci_pkt.sender = can_id & 0xF
    can_id = can_id >> 4
    rsx_sci_pkt.multipacket_id = can_id & 0xF
    can_id = can_id >> 4
    rsx_sci_pkt.priority = can_id & 0x1

    # Assign the length
    rsx_sci_pkt.dlc = can_frame.dlc

    # Fill the RSX_Sci packet with data received
    for i in range(can_frame.dlc):
        rsx_sci_pkt.data[i] = can_frame.data[i]

    return rsx_sci_pkt


def assemble_frame_from_SCP(rsx_sci_pkt: ScienceCanPacket):

    can_frame = can.Message()
    # Initialize can_id for new frame to send
    can_id = 0

    # Populate can_id with info from RSX_Sci packet
    can_id |= rsx_sci_pkt.priority & 0x1
    can_id = can_id << 4
    can_id |= rsx_sci_pkt.multipacket_id & 0xF
    can_id = can_id << 4
    can_id |= rsx_sci_pkt.sender & 0xF
    can_id = can_id << 4
    can_id |= rsx_sci_pkt.receiver & 0xF
    can_id = can_id << 4
    can_id |= rsx_sci_pkt.peripheral & 0xF
    can_id = can_id << 12
    can_id |= rsx_sci_pkt.extra & 0xFFF

    can_frame.arbitration_id = can_id

    can_frame.dlc = rsx_sci_pkt.dlc

    can_frame.is_extended_id = True

    can_frame.data = rsx_sci_pkt.data

    return can_frame


def process_rx(can_bus):
    for i in range(32):
        can_msg = can_bus.recv(0.01)
        if can_msg != None:
            new_scp = assemble_SCP_from_frame(can_msg)
            if new_scp.receiver == SCI_MODULE_RPI:
                if new_scp.multipacket_id == 0:
                    RX_BUFFER.append(new_scp)
                else:
                    # 
                    completed_packet = multipacket_manager.manage(new_scp)
                    # if multipacket is complete, append to RX_BUFFER. if not, do nothing and wait for more packets to arrive
                    if completed_packet is not None: 
                        RX_BUFFER.append(completed_packet)
        else:
            break
    return i


def process_tx(can_bus):
    for msg in TX_BUFFER:
        frame_msg = assemble_frame_from_SCP(msg)
        try:
            can_bus.send(msg=frame_msg, timeout=0.1)
        except TimeoutError:
            print("ERROR: MESSAGE DID NOT SEND PROPERLY")
        TX_BUFFER.remove(msg)


# Reads from ROS topic data, fills and returns an SCP with information to be sent
def process_ROS_topic(ros_topic):

    # Initialize an instance of an empty SCP
    rsx_scp = ScienceCanPacket()

    """
    Current expected layout of ros_msg (subject to change):
    priority: 0
    receiver: final receiving module in CAN
    peripheral: final associated peripheral message is being sent to
    extra: any extra info sent from ground station
    dlc: length of data, equivalent to dlc in CAN
    data: actual contents of message being sent, equivalent to CAN data
    """

    # Fill with info from ros_topic
    rsx_scp.priority = ros_topic.priority

    if ros_topic.receiver == SCI_MODULE_MULTISPECTRAL:
        rsx_scp.multipacket_id = multipacket_manager.assign_available_slot() # Assign next available multipacket ID to request
    else:
        rsx_scp.multipacket_id = 0

    rsx_scp.sender = SCI_MODULE_RPI  # Sender will always be RPi, it sends every ros_msg to CAN network
    rsx_scp.receiver = ros_topic.receiver
    rsx_scp.peripheral = ros_topic.peripheral
    rsx_scp.extra = ros_topic.extra
    rsx_scp.dlc = ros_topic.dlc
    rsx_scp.data = ros_topic.data

    return rsx_scp


# Reads from SCP object, fills and returns ROS Topic with information to be sent
def send_ROS_topic(packet):

    # Initialize an instance of an empty SCP ROS Topic
    msg = SCP()

    # Process to send for multipacket data
    if type(packet) == list:
        # Fill info with [0]
        msg.priority = packet[0].priority
        msg.multipacket_id = packet[0].multipacket_id
        msg.sender = packet[0].sender
        msg.receiver = packet[0].receiver
        msg.peripheral = packet[0].peripheral
        msg.extra = packet[0].extra
        msg.dlc = packet[0].dlc
        # Combines all data from multipacket 
        msg.data = multipacket_manager.combine_multipacket_data(packet)

        # If the packet is not a full 8 bytes, the remaining slots in 'data' array
        # will be filled with None, resulting in an error when outputting.
    else:
        # Process to send regular SCP message 
        msg.priority = packet.priority
        msg.multipacket_id = packet.multipacket_id
        msg.sender = packet.sender 
        msg.receiver = packet.receiver
        msg.peripheral = packet.peripheral
        msg.extra = packet.extra
        msg.dlc = packet.dlc
        msg.data = packet.data
    return msg


# Sanity function that returns a sample SCP from a string format ROS topic
def ROS_STR_to_CAN_sanity(ros_str):
    # Initialize an instance of an empty SCP
    rsx_scp = ScienceCanPacket()

    # Fill SCP with sample info from ros_topic
    rsx_scp.priority = 0
    rsx_scp.multipacket_id = 0  # Single packet by default
    rsx_scp.sender = SCI_MODULE_RPI  # Sender will always be RPi, it sends every ros_msg to CAN network
    rsx_scp.receiver = SCI_MODULE_DRILL
    rsx_scp.peripheral = SCI_PERIPHERAL_SERVO
    rsx_scp.extra = 0b000100010001
    rsx_scp.dlc = len(ros_str)
    rsx_scp.data = ros_str

    return rsx_scp


# Helper function to remove all unwanted values from data for filtration purposes
def remove_items(test_list, item):
    # remove the item for all its occurrences
    c = test_list.count(item)
    for i in range(c):
        test_list.remove(item)
    return test_list


def convert_to_uint16(data):
    arr = np.array(data, dtype=np.uint8)
    reinterpreted = arr.view(np.uint16)
    return reinterpreted
