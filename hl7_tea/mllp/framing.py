"""Read complete MLLP frames from a byte stream."""

from hl7_tea.mllp import END_BLOCK as END_BLOCK_TEXT
from hl7_tea.mllp import START_BLOCK as START_BLOCK_TEXT

START_BLOCK = START_BLOCK_TEXT.encode('ascii')
END_BLOCK = END_BLOCK_TEXT.encode('ascii')
DEFAULT_MAX_MESSAGE_SIZE = 10 * 1024 * 1024


class MllpFrameReader:
    """Buffer fragmented or coalesced MLLP frames."""

    def __init__(self, sock, max_message_size=DEFAULT_MAX_MESSAGE_SIZE):
        if max_message_size < 1:
            raise ValueError('max_message_size must be greater than zero.')
        self.sock = sock
        self.max_message_size = max_message_size
        self.buffer = bytearray()

    def read_frame(self):
        """Return frame payload bytes, or None on a clean end of stream."""
        while True:
            if self.buffer and self.buffer[:1] != START_BLOCK:
                raise ValueError('MLLP frame does not start with the start block.')
            end = self.buffer.find(END_BLOCK, 1)
            if end >= 0:
                if end - 1 > self.max_message_size:
                    raise ValueError('MLLP message exceeds the configured size limit.')
                payload = bytes(self.buffer[1:end])
                del self.buffer[:end + len(END_BLOCK)]
                return payload
            if len(self.buffer) > self.max_message_size + len(START_BLOCK) + 1:
                raise ValueError('MLLP message exceeds the configured size limit.')
            chunk = self.sock.recv(4096)
            if not chunk:
                if self.buffer:
                    raise ConnectionError('Connection closed before the MLLP frame was complete.')
                return None
            self.buffer.extend(chunk)
