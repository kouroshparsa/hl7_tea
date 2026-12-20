"""
This is an MLLP listener
"""
import socket
import threading
import logging
import traceback
from hl7_tea import Message
from hl7_tea.mllp.acknowledgement import MLLPAcknowledgement
from hl7_tea.mllp.framing import MllpFrameReader, DEFAULT_MAX_MESSAGE_SIZE

logger = logging.getLogger(__name__)


class MllpListener:
    """ This is a class for listening to a TP port to rectrive MLLP HL7v2 messages """
    def __init__(self, ssl_context=None, timeout: int=30,
                 max_message_size: int=DEFAULT_MAX_MESSAGE_SIZE):

        self.ssl_context = ssl_context
        self.timeout = timeout
        self.max_message_size = max_message_size

    def handle_data(self, data: Message):
        """ This is an empty handler that users can overwride to handle incoming messages """

    def send_ack(self, client_socket, data: str, ack_type: str='AA'):
        """ sends acknowledgement to the socket """
        ack = MLLPAcknowledgement(data, ack_type)
        client_socket.sendall(ack.ack_message.encode())


    def __handle_client(self, client_socket, ack: bool=True):
        """
        Handle incoming client connections.
        """
        try:
            client_socket.settimeout(self.timeout)
            if self.ssl_context is not None:
                client_socket = self.ssl_context.wrap_socket(client_socket, server_side=True)
            reader = MllpFrameReader(client_socket, self.max_message_size)
            while True:
                payload = reader.read_frame()
                if payload is None:
                    break
                data = payload.decode('utf-8')
                msg = Message(data, must_validate=True)
                if ack and not msg.get_field_one('MSH-10'):
                    raise ValueError('MSH-10 is required for acknowledgements.')
                logger.debug("Received data.")
                logger.debug(f"Received message ID={msg.get_message_id()}")
                try:
                    self.handle_data(msg)
                except Exception as exc:
                    self._log_client_error(exc)
                    if ack:
                        self.send_ack(client_socket, data, 'AE')
                    break
                if ack:
                    self.send_ack(client_socket, data)
        except Exception as exc:
            self._log_client_error(exc)
        finally:
            client_socket.close()

    def _log_client_error(self, exc):
        logger.error("Error handling client: %s", exc)
        traceback.print_exc()


    def start(self, port: int, ack: bool=True):
        """
        Start the TCP listener.
        """
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.bind(('0.0.0.0', port))
        server.listen(5) #  5 is the number of unaccepted connections that the system will
        # allow before refusing new connections.
        logger.info("Listening on %s", port)

        while True:
            client_socket, addr = server.accept()
            logger.info("Connection from %s", addr)
            client_handler = threading.Thread(target=self.__handle_client,
                                              args=(client_socket, ack))
            client_handler.start()
