"""Create HL7 acknowledgement messages wrapped in MLLP framing."""

from hl7_tea import Message
from hl7_tea.mllp import END_BLOCK, START_BLOCK


class MLLPAcknowledgement:
    """Create MLLP acknowledgement messages."""

    def __init__(self, data: str = None, ack_type: str = "AA"):
        self.msg = Message(data)
        self.event_trigger = None
        self.acknowledgement_code = ack_type
        self.control_id = self.msg.get_field_one('MSH-10')
        self.ack_message = self.create_ack_from_message(self.msg, ack_type)

    @staticmethod
    def create_ack_from_message(msg: Message, ack_type: str = "AA") -> str:
        """Creates a framed acknowledgement for an HL7 message.
        Note that this method automatically swaps the sending and
        receiving applications and facilities
        from the original message to create the acknowledgement message.
        """
        if ack_type not in ("AA", "AE", "AR", "CA", "CE", "CR"):
            raise ValueError("Invalid acknowledgement type.")

        control_id = msg.get_field_one('MSH-10')
        if not control_id:
            raise ValueError('MSH-10 is required for acknowledgements.')

        sep = msg.encoding_chars.field_separator
        encoding = msg.get_field_one('MSH-2')
        sending_app = msg.get_field_one('MSH-3') or ''
        sending_fac = msg.get_field_one('MSH-4') or ''
        receiving_app = msg.get_field_one('MSH-5') or ''
        receiving_fac = msg.get_field_one('MSH-6') or ''
        msg_time = msg.get_field_one('MSH-7') or ''
        processing_id = msg.get_field_one('MSH-11') or ''
        version_id = msg.get_field_one('MSH-12') or ''

        return (f"{START_BLOCK}MSH{sep}{encoding}{sep}{receiving_app}{sep}{receiving_fac}"
                f"{sep}{sending_app}{sep}{sending_fac}{sep}{msg_time}{sep}{sep}ACK"
                f"{sep}{control_id}{sep}{processing_id}{sep}{version_id}\r"
                f"MSA{sep}{ack_type}{sep}{control_id}{END_BLOCK}")
