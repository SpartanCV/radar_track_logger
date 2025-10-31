""" Can Bus Message """
import json
from abc import ABC, abstractmethod
from enum import Enum
from typing import Any, Dict, List, Tuple, Union
import time
import numpy as np
from bitstring import BitArray
from can import Message
from overrides import overrides


class MessagePGNs(Enum):
    MSG1 = 65280  # 0xFF00
    MSG2 = 65281  # 0xFF01
    MSG3v1 = 65282  # 0xFF02
    MSG3 = 65283  # 0xFF03


class MessageType(Enum):
    ZEGS = 0
    STATUS = 1
    TRACKS_V1 = 2
    TRACKS_V2 = 3
    UNKNOWN = 4  # Should always be the last one


@staticmethod
def message_type_to_int(msg_type: MessageType) -> int:
    if msg_type == MessageType.ZEGS:
        return 1
    elif msg_type == MessageType.STATUS:
        return 2
    elif msg_type == MessageType.TRACKS_V1:
        return 3
    elif msg_type == MessageType.TRACKS_V2:
        return 3
    else:
        return 4


@staticmethod
def int_to_message_type(msg_type: int) -> MessageType:
    if msg_type == 1:
        return MessageType.ZEGS
    elif msg_type == 2:
        return MessageType.STATUS
    elif msg_type == 3:
        return MessageType.TRACKS_V2
    else:
        return MessageType.UNKNOWN


@staticmethod
def data_to_bitarray(data: bytes) -> BitArray:
    tmp_int = int.from_bytes(data, byteorder="little", signed=False)
    return BitArray(bin=format(tmp_int, "0>64b"))


class CanMessageBase(ABC):
    def __init__(self, msg: Message | None):
        """
        Initializes a Message object.

        Args:
            msg (Message | None): The can.Message to be parsed.

        Returns:
            bool: True if the child class can parse the message. False if empty constructor.
        """
        if msg is None:
            return
        self.bits = data_to_bitarray(msg.data)
        self.raw_data = msg
        # TODO: Make sure subclasses have it
        # self.timestamp = msg.timestamp
        self.timestamp = time.time()

        return True

    def to_dict(self) -> Dict[str, Any]:
        """
        Convert the message object to a dictionary.
        vars() is an automated way to get all the attributes of a class.

        Returns:
            A dictionary representation of the message object.
        """
        data = vars(self).copy()
        # Remove the "bits" and "raw_data" attribute, can't serialize BitArray and can.Message types
        if "bits" in data:
            data.pop("bits")
        if "raw_data" in data:
            data.pop("raw_data")
        return data

    @abstractmethod
    def from_dict(cls, data):
        """
        Creates an instance of the class from a dictionary.
        Use the following code to create the instance:
            instance = cls()
            instance.__dict__.update(data)
        Then call additional methods as necessary to compute derived attributes.

        Args:
            data (dict): The dictionary containing the data for the instance.

        Returns:
            The created instance of the class.
        """
        pass

    def to_json(self) -> str:
        return json.dumps(self.to_dict())

    @abstractmethod
    def from_json(self, json_str: str) -> None:
        """
        Converts a JSON string representation of the message into the corresponding object.
        Must be implemented by each subclass as a @classmethod.
        By default, uses:
            data = json.loads(json_string)
            return cls.from_dict(data)

        Args:
            json_str (str): The JSON string representation of the message.

        Returns:
            None
        """
        pass

    def __str__(self) -> str:
        ret = ""
        d = self.to_dict()
        for k, v in d.items():
            ret += f"{k}: {v}\n"
        return ret

    @abstractmethod
    def __eq__(self, __value: object) -> bool:
        pass


# Zeg = Zone/Segment
class ZegMessage(CanMessageBase):
    def __init__(
        self,
        msg: Message = None,
        id: int = -1,
        status: int = -1,
        type: int = -1,
        seg_cnt: int = 3,
        zone_cnt: int = 5,
        seg1: int = -1,
        seg2: int = -1,
        seg3: int = -1,
        trigger_status: int = -1,
        counter: int = -1,
        checksum: int = -1,
    ) -> None:
        if msg is not None:
            super().__init__(msg)
            # Parse bits to CAN Message 1 variables
            self.sensor_id: int = self.bits[56:64].uint  # bit start 0, len 8
            self.sensor_status: int = self.bits[52:56].uint  # bit start 8, len 4
            self.sensor_type: int = self.bits[48:52].uint  # bit start 12, len 4
            self.desired_seg_cnt: int = self.bits[44:48].uint  # bit start 16, len 4
            self.desired_zone_cnt: int = self.bits[40:44].uint  # bit start 20, len 4
            self.seg1: int = self.bits[32:40].uint  # bit start 24, len 8
            self.seg2: int = self.bits[24:32].uint  # bit start 32, len 8
            self.seg3: int = self.bits[16:24].uint  # bit start 40, len 8
            self.trigger_input_status: int = self.bits[
                12:16
            ].uint  # bit start 48, len 4
            self.sensor_counter: int = self.bits[8:12].uint  # bit start 52, len 4
            self.sensor_checksum: int = self.bits[0:8].uint  # bit start 56, len 8
        else:
            # Set variables from constructor
            self.sensor_id = id
            self.sensor_status = status
            self.sensor_type = type
            self.desired_seg_cnt = seg_cnt
            self.desired_zone_cnt = zone_cnt
            self.seg1 = seg1
            self.seg2 = seg2
            self.seg3 = seg3
            self.trigger_input_status = trigger_status
            self.sensor_counter = counter
            self.sensor_checksum = checksum

        self.hit_array: np.ndarray = None
        self.create_hit_array()

    def create_hit_array(self) -> None:
        # Create numpy array to store values for each zone/zegment
        self.hit_array = np.zeros(
            (self.desired_zone_cnt, self.desired_seg_cnt), dtype=int
        )
        # Parse seg values
        segs = []
        if self.desired_seg_cnt == 3:
            segs = [self.seg1, self.seg2, self.seg3]
        elif self.desired_seg_cnt == 2:
            segs = [self.seg1, self.seg3]
        elif self.desired_seg_cnt == 1:
            segs = [self.seg2]
        else:
            print(f"Invalid segment count: {self.desired_seg_cnt}")
            return

        # Parse seg values into hit array
        for i, seg in enumerate(segs):
            for j in range(self.desired_zone_cnt):
                # i is the column in hit array
                # j is the row in hit array
                if seg & (1 << (j + 1)):
                    # if j + 1 bit is 1, then this zone is hit
                    self.hit_array[j, i] = 1

    @overrides
    def to_dict(self) -> Dict[str, Any]:
        # Use copy() method because we don't want to modify the original dictionary
        data = super().to_dict().copy()
        # Remove hit_array key from dictionary because this value is derived from other values
        data.pop("hit_array")
        return data

    @classmethod
    def from_dict(cls, data):
        instance = cls()
        instance.__dict__.update(data)
        # # Compute hit_array after setting other attributes
        instance.create_hit_array()
        return instance

    @classmethod
    def from_json(cls, json_string):
        data = json.loads(json_string)
        return cls.from_dict(data)

    @overrides
    def __eq__(self, __value: object) -> bool:
        if not isinstance(__value, ZegMessage):
            return False
        return (
            self.sensor_id == __value.sensor_id
            and self.sensor_status == __value.sensor_status
            and self.sensor_type == __value.sensor_type
            and self.desired_seg_cnt == __value.desired_seg_cnt
            and self.desired_zone_cnt == __value.desired_zone_cnt
            and self.seg1 == __value.seg1
            and self.seg2 == __value.seg2
            and self.seg3 == __value.seg3
            and self.trigger_input_status == __value.trigger_input_status
            and self.sensor_counter == __value.sensor_counter
            and self.sensor_checksum == __value.sensor_checksum
            and (self.hit_array == __value.hit_array).all()
        )


class StatusMessage(CanMessageBase):
    def __init__(
        self,
        msg: Message = None,
        area_length: int = -1,
        area_width: int = -1,
        unit: int = -1,
        counter: int = -1,
        checksum: int = -1,
    ) -> None:
        if msg is not None:
            super().__init__(msg)
            self.detection_area_length = self.bits[56:64].uint  # bit start 0, len 8
            self.detection_area_width = self.bits[48:56].uint  # bit start 8, len 8
            # 0 = meters, 1 = feet
            self.measurement_unit = self.bits[46:48].uint  # bit start 16, len 2
            # Bits 18 - 51 currently unused/reserved
            self.counter = self.bits[12:16].uint  # bit start 52, len 4
            self.checksum = self.bits[0:8].uint  # bit start 56, len 8
        else:
            self.detection_area_length = area_length
            self.detection_area_width = area_width
            self.measurement_unit = unit
            self.counter = counter
            self.checksum = checksum

    @classmethod
    def from_dict(cls, data):
        instance = cls()
        instance.__dict__.update(data)
        # No derived variables, so nothing else to do
        return instance

    @classmethod
    def from_json(cls, json_string):
        data = json.loads(json_string)
        return cls.from_dict(data)

    @overrides
    def __eq__(self, __value: object) -> bool:
        if not isinstance(__value, StatusMessage):
            return False
        return (
            self.detection_area_length == __value.detection_area_length
            and self.detection_area_width == __value.detection_area_width
            and self.measurement_unit == __value.measurement_unit
            and self.counter == __value.counter
            and self.checksum == __value.checksum
        )


class TrackMessageV1(CanMessageBase):
    def __init__(
        self,
        msg: Message = None,
        track_id: int = -1,
        x: float = 0.0,
        y: float = 0.0,
        doppler: float = 0.0,
        angle: int = -1,
        rcs: int = -1,
        reliability: int = -1,
    ) -> None:
        if msg is not None:
            super().__init__(msg)
            self.track_id = self.bits[-6:].uint
            self.X = round(self.bits[-18:-6].int * 0.01, 2)
            self.Y = round(self.bits[-30:-18].uint * 0.01, 2)
            self.doppler = round(self.bits[-41:-30].int * 0.01, 2)
            self.angle = self.bits[-49:-41].int
            self.rcs = self.bits[-56:-49].uint
            self.reliability = self.bits[-63:-56].uint
        else:
            self.track_id = track_id
            self.X = x
            self.Y = y
            self.doppler = doppler
            self.angle = angle
            self.rcs = rcs
            self.reliability = reliability

    @classmethod
    def from_dict(cls, data):
        instance = cls()
        instance.__dict__.update(data)
        # No derived variables, so nothing else to do
        return instance

    @classmethod
    def from_json(cls, json_string):
        data = json.loads(json_string)
        return cls.from_dict(data)

    @overrides
    def __eq__(self, __value: object) -> bool:
        if not isinstance(__value, TrackMessageV1):
            return False
        return (
            self.track_id == __value.track_id
            and self.X == __value.X
            and self.Y == __value.Y
            and self.doppler == __value.doppler
            and self.angle == __value.angle
            and self.rcs == __value.rcs
            and self.reliability == __value.reliability
        )


class TrackMessageV2Types(Enum):
    HEADER = 0
    PAYLOAD = 1
    TAIL = 2


class TrackMessageV2(CanMessageBase):
    """
    Class implementation for the Hoplo CAN Message 3 version 2 (Tracks).

    Attributes:
        header (TrackMessageV2.Header): The header of the track message.
        payloads (List[TrackMessageV2.Payload]): The payloads of the track message.
        tail (TrackMessageV2.Tail): The tail of the track message.
        complete (bool): Indicates whether the track message is complete or not (contains header, payload(s), and tail)
    """
    class Header(CanMessageBase):
        MAGIC_NUMBER = 0x00485253

        def __init__(
            self,
            msg: Message = None,
            seq_no: int = -1,
            magic_no: int = 0x00485253,
            msb: int = -1,
            sb: int = -1,
            num_tracks: int = -1,
        ) -> None:
            if msg is not None:
                super().__init__(msg)
                # Little-Endian Parsing
                self.seq_no = self.bits[56:64].uint  # bit start 0, len 8
                self.magic_no = self.bits[24:56].uint  # bit start 8, len 32
                self.data_size_msb = self.bits[16:24].uint  # bit start 40, len 8
                self.data_size_sb = self.bits[8:16].uint  # bit start 48, len 8
                self.num_tracks = self.bits[0:8].uint  # bit start 56, len 8
            else:
                self.seq_no = seq_no
                self.magic_no = magic_no
                self.data_size_msb = msb
                self.data_size_sb = sb
                self.num_tracks = num_tracks

        @classmethod
        def from_dict(cls, data):
            instance = cls()
            instance.__dict__.update(data)
            # No derived variables, so nothing else to do
            return instance

        @classmethod
        def from_json(cls, json_string):
            data = json.loads(json_string)
            return cls.from_dict(data)

        @overrides
        def __eq__(self, __value: object) -> bool:
            if not isinstance(__value, TrackMessageV2.Header):
                return False
            return (
                self.seq_no == __value.seq_no
                and self.magic_no == __value.magic_no
                and self.data_size_msb == __value.data_size_msb
                and self.data_size_sb == __value.data_size_sb
                and self.num_tracks == __value.num_tracks
            )

    class Payload(CanMessageBase):
        def __init__(
            self,
            msg: Message = None,
            seq_no: int = -1,
            track_id: int = -1,
            x: float = 0.0,
            y: float = 0.0,
            vel: float = 0.0,
            angle: int = -1,
            rcs: int = -1,
        ) -> None:
            if msg is not None:
                super().__init__(msg)
                self.seq_no = self.bits[56:64].uint  # bit start 0, len 8
                self.track_id = self.bits[50:56].uint  # bit start 8, len 6
                self.x = round(
                    self.bits[38:50].int * 0.01, 2
                )  # bit start 14, len 12, scale .01
                self.y = round(
                    self.bits[26:38].uint * 0.01, 2
                )  # bit start 26, len 12, scale .01
                self.vel = round(
                    self.bits[15:26].int * 0.01, 2
                )  # bit start 38, len 11, scale .01
                self.angle = self.bits[7:15].int  # bit start 49, len 8
                self.rcs = self.bits[0:7].uint  # bit start 57, len 7
            else:
                self.seq_no = seq_no
                self.track_id = track_id
                self.x = x
                self.y = y
                self.vel = vel
                self.angle = angle
                self.rcs = rcs

        @classmethod
        def from_dict(cls, data):
            instance = cls()
            instance.__dict__.update(data)
            # No derived variables, so nothing else to do
            return instance

        @classmethod
        def from_json(cls, json_string):
            data = json.loads(json_string)
            return cls.from_dict(data)

        @overrides
        def __eq__(self, __value: object) -> bool:
            if not isinstance(__value, TrackMessageV2.Payload):
                return False
            return (
                self.seq_no == __value.seq_no
                and self.track_id == __value.track_id
                and self.x == __value.x
                and self.y == __value.y
                and self.vel == __value.vel
                and self.angle == __value.angle
                and self.rcs == __value.rcs
            )

    class Tail(CanMessageBase):
        MAGIC_NUMBER = 0x0B0A0908

        def __init__(
            self,
            msg: Message = None,
            seq_no: int = -1,
            magic_no: int = 0x0B0A0908,
            reserved: int = -1,
            counter: int = -1,
            checksum: int = -1,
        ) -> None:
            if msg is not None:
                super().__init__(msg)
                self.seq_num = self.bits[56:64].uint  # bit start 0, len 8
                self.magic_num = self.bits[24:56].uint  # bit start 8, len 32
                self.reserved = self.bits[8:24].uint  # bit start 40, len 16
                self.counter = self.bits[4:8].uint  # bit start 56, len 4
                self.checksum = self.bits[0:4].uint  # bit start 60, len 4
            else:
                self.seq_num = seq_no
                self.magic_num = magic_no
                self.reserved = reserved
                self.counter = counter
                self.checksum = checksum

        @classmethod
        def from_dict(cls, data):
            instance = cls()
            instance.__dict__.update(data)
            # No derived variables, so nothing else to do
            return instance

        @classmethod
        def from_json(cls, json_string):
            data = json.loads(json_string)
            return cls.from_dict(data)

        @overrides
        def __eq__(self, __value: object) -> bool:
            if not isinstance(__value, TrackMessageV2.Tail):
                return False
            return (
                self.seq_num == __value.seq_num
                and self.magic_num == __value.magic_num
                and self.reserved == __value.reserved
                and self.counter == __value.counter
                and self.checksum == __value.checksum
            )

    def __init__(self) -> None:
        self.header: TrackMessageV2.Header = None
        self.payloads: List[TrackMessageV2.Payload] = []
        self.tail: TrackMessageV2.Tail = None
        self.complete: bool = False

    @staticmethod
    def get_type(data: Message) -> TrackMessageV2Types:
        bit_array = data_to_bitarray(data.data)
        # Get bits for magic number to determine if header or tail
        magic_num = bit_array[24:56].uint
        if magic_num == TrackMessageV2.Header.MAGIC_NUMBER:
            return TrackMessageV2Types.HEADER
        elif magic_num == TrackMessageV2.Tail.MAGIC_NUMBER:
            return TrackMessageV2Types.TAIL
        else:
            return TrackMessageV2Types.PAYLOAD

    @overrides
    def to_dict(self) -> Dict[str, Any]:
        return {
            "header": self.header.to_dict(),
            "payloads": [p.to_dict() for p in self.payloads],
            "tail": self.tail.to_dict(),
        }

    @classmethod
    def from_dict(cls, data):
        instance = cls()
        instance.header = TrackMessageV2.Header.from_dict(data["header"])
        instance.payloads = [
            TrackMessageV2.Payload.from_dict(p) for p in data["payloads"]
        ]
        instance.tail = TrackMessageV2.Tail.from_dict(data["tail"])
        instance.check_if_complete()
        return instance

    @classmethod
    def from_json(cls, json_string):
        data = json.loads(json_string)
        return cls.from_dict(data)

    @overrides
    def __eq__(self, __value: object) -> bool:
        if not isinstance(__value, TrackMessageV2):
            return False
        payloads_equal = len(self.payloads) == len(__value.payloads) and all(
            self.payloads[i] == __value.payloads[i] for i in range(len(self.payloads))
        )

        return (
            self.header == __value.header
            and payloads_equal
            and self.tail == __value.tail
            and self.complete == __value.complete
        )

    def add_msg(self, msg: Message) -> bool:
        # Message.data is of type CanData, which can be multiple things,
        # check which type and convert to int
        if not (isinstance(msg.data, bytes) or isinstance(msg.data, bytearray)):
            print(f"Can Bus msg must be of type bytes/bytearray, got {type(msg.data)}")
            return False

        ttype = self.get_type(msg)
        if ttype == TrackMessageV2Types.HEADER:
            # Clear everything if we got a new header
            if self.tail is not None:
                print("Got new header, but tail was not none, clearing everything")
            self.header = TrackMessageV2.Header(msg)
            self.payloads.clear()
            self.tail = None
        elif ttype == TrackMessageV2Types.PAYLOAD:
            payload = TrackMessageV2.Payload(msg)
            self.payloads.append(payload)
        elif ttype == TrackMessageV2Types.TAIL:
            self.tail = TrackMessageV2.Tail(msg)
            # Check if we're done
            self.check_if_complete()
        return True

    def check_if_complete(self) -> bool:
        if self.header is not None and self.tail is not None:
            if len(self.payloads) == self.header.num_tracks:
                if self.tail.seq_num == self.header.num_tracks + 2:
                    self.complete = True
        return self.complete


class CanBusMessage:
    def __init__(self):
        self.timestamp: float = -1
        self.arbitration_id: int = -1
        self.can_id: int = -1
        self.content: Union[
            ZegMessage, StatusMessage, TrackMessageV1, TrackMessageV2
        ] = None
        self.type: MessageType = MessageType.UNKNOWN

    def __str__(self) -> str:
        ret = ""
        d = self.to_dict()
        for k, v in d.items():
            ret += f"{k}: {v}\n"
        return ret

    def to_dict(self):
        # TODO: Use the vars() method to automatically get all the attributes of the class
        return {
            "CAN-ID": hex(self.arbitration_id),
            "Msg-Type": message_type_to_int(self.type),
            "Timestamp": self.timestamp,
            "Data": self.content.to_json(),
        }

    def from_dict(self, d: Dict):
        self.arbitration_id = int(d["CAN-ID"], 16)
        self.type = int_to_message_type(int(d["Msg-Type"]))
        if self.type == MessageType.ZEGS:
            self.content = ZegMessage.from_json(d["Data"])
        elif self.type == MessageType.STATUS:
            self.content = StatusMessage.from_json(d["Data"])
        elif self.type == MessageType.TRACKS_V1:
            self.content = TrackMessageV1.from_json(d["Data"])
        elif self.type == MessageType.TRACKS_V2:
            self.content = TrackMessageV2.from_json(d["Data"])
        else:
            self.content = None

        self.can_id = self.get_can_id(self.arbitration_id)[1]

    def to_json(self) -> str:
        return json.dumps(self.to_dict())

    def from_json(self, json_str: str) -> None:
        data = json.loads(json_str)
        self.from_dict(data)

    @staticmethod
    def get_can_id(msg: Union[Message, int]) -> Tuple[bool, int]:
        """
        Get the sensor ID from a python-can message or an integer representing the abritration ID.

        Args:
            msg (Union[Message, int]): The CAN bus message or the arbitration ID.

        Returns:
            Tuple[bool, int]: A tuple containing a boolean indicating if the sensor ID is within the valid range,
            and the sensor ID itself.
        """
        int_id = msg if isinstance(msg, int) else msg.arbitration_id
        # return True, int_id
        byte_id = int_id & 0xFF
        min_id = 0x80
        max_id = min_id + 23
        if byte_id >= min_id and byte_id <= max_id:
            return True, byte_id
        else:
            # Out of range, could be coming from something else on the bus like PEAK Viewer
            return False, -1

    @staticmethod
    def get_message_type(msg: Union[Message, int]):
        int_id = msg if isinstance(msg, int) else msg.arbitration_id
        byte = (int_id >> 8) & 0xFF  # Get the second to last byte
        if byte == 0:
            return MessageType.ZEGS
        elif byte == 1:
            return MessageType.STATUS
        elif byte == 2:
            return MessageType.TRACKS_V1
        elif byte == 3:
            return MessageType.TRACKS_V2
        else:
            return MessageType.UNKNOWN

    # Add python-can message and convert to our class message
    # returns True if successful and be utilized
    # returns False if needs more messages added (for TrackMessageV2)
    def add_msg(self, msg: Message) -> bool:
        self.type = self.get_message_type(msg)
        self.timestamp = msg.timestamp
        self.arbitration_id = msg.arbitration_id

        valid, can_id = self.get_can_id(msg)
        if not valid:
            return False
        self.can_id = can_id

        if self.type == MessageType.ZEGS:
            # Regular ZEG message, don't need anything else
            self.content = ZegMessage(msg)
            return True
        if self.type == MessageType.STATUS:
            # Status message, don't need anything else
            self.content = StatusMessage(msg)
            return True
        elif self.type == MessageType.TRACKS_V1:
            # Old Track message, shouldn't need anything else
            self.content = TrackMessageV1(msg)
            return True
        elif self.type == MessageType.TRACKS_V2:
            # New Track Message
            if self.content is None:
                self.content = TrackMessageV2()
            self.content.add_msg(msg)
            return self.content.complete
        else:
            # reset type
            self.type = MessageType.UNKNOWN
            return False