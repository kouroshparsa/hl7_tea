"""
This module can be used to send MLLP messages to a TCP port
"""
import socket
import logging

START_BLOCK = '\x0b'
END_BLOCK = '\x1c\x0d'

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s: %(message)s')
logger = logging.getLogger(__name__)


def send_message(msg: str, host: str, port: int, should_ack: bool=False, timeout: int=5) -> str:
    """
    @timeout: is in seconds
    returns the acknowledgement response if should_ack is set to True
    """
    ack = None
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.connect((host, port))
        s.settimeout(timeout)
        framed_message = f"{START_BLOCK}{msg}{END_BLOCK}"

        s.sendall(framed_message.encode())
        logger.info("Sent the message")
        if should_ack:
            ack = s.recv(4096).decode()
    return ack

