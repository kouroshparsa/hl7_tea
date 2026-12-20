"""
This module can be used to send MLLP messages to a TCP port
"""
import socket
import logging
from hl7_tea import Message
from hl7_tea.mllp import END_BLOCK, START_BLOCK
from hl7_tea.mllp.framing import MllpFrameReader, DEFAULT_MAX_MESSAGE_SIZE

logger = logging.getLogger(__name__)


class AcknowledgementError(ValueError):
    """An MLLP acknowledgement is missing, invalid, or reports an error."""


def send_message(msg: str, host: str, port: int, should_ack: bool=False, timeout: int=5,
                 ssl_context=None, max_message_size: int=DEFAULT_MAX_MESSAGE_SIZE) -> str:
    """
    @timeout: is in seconds
    returns the acknowledgement response if should_ack is set to True
    """
    with socket.create_connection((host, port), timeout=timeout) as connection:
        if ssl_context is not None:
            with ssl_context.wrap_socket(connection, server_hostname=host) as secure_connection:
                return _send(secure_connection, msg, should_ack, max_message_size)
        return _send(connection, msg, should_ack, max_message_size)


def _send(connection, msg, should_ack, max_message_size):
    connection.sendall(f"{START_BLOCK}{msg}{END_BLOCK}".encode())
    logger.info("Sent the message")
    if not should_ack:
        return None
    payload = MllpFrameReader(connection, max_message_size).read_frame()
    if payload is None:
        raise AcknowledgementError('Connection closed without an acknowledgement.')
    ack = payload.decode()
    try:
        acknowledgement = Message(ack, must_validate=True)
    except ValueError as exc:
        raise AcknowledgementError('Invalid acknowledgement message.') from exc
    code = acknowledgement.get_field_one('MSA-1')
    control_id = acknowledgement.get_field_one('MSA-2')
    if code not in ('AA', 'CA'):
        raise AcknowledgementError(f'Acknowledgement rejected or has an invalid code: {code!r}')
    if not control_id:
        raise AcknowledgementError('Acknowledgement is missing MSA-2.')
    expected_id = Message(msg).get_field_one('MSH-10')
    if expected_id and control_id != expected_id:
        raise AcknowledgementError('Acknowledgement control ID does not match the message.')
    return f'{START_BLOCK}{ack}{END_BLOCK}'
