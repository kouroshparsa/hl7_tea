"""
This is an MLLP listener
"""
import socket
import threading
import logging
import traceback
from hl7_tea import Message

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

START_BLOCK = '\x0b'
END_BLOCK = '\x1c\x0d'


class MllpListener:
    """ This is a class for listening to a TP port to rectrive MLLP HL7v2 messages """
    def __init__(self):
        self.ack_type = 'AA'

    def handle_data(self, data: Message):
        """ This is an empty handler that users can overwride to handle incoming messages """

    def create_acknowledgement(self, data: str):
        """ Creates and returns a string acknowledgement message """
        msg = Message(data)
        sending_app = msg.get_field_one('MSH-3')
        sending_fac = msg.get_field_one('MSH-4')
        receiving_app = msg.get_field_one('MSH-5')
        receiving_fac = msg.get_field_one('MSH-6')
        msg_time = msg.get_field_one('MSH-7')
        control_id = msg.get_field_one('MSH-10')
        processing_id = msg.get_field_one('MSH-11')
        version_id = msg.get_field_one('MSH-12')
        ack = f"{START_BLOCK}MSH|^~\\&|{sending_app}|{sending_fac}|{receiving_app}|{receiving_fac}|{msg_time}||ACK|{control_id}|{processing_id}|{version_id}\rMSA|{self.ack_type}|{control_id}{END_BLOCK}"
        return ack


    def send_ack(self, client_socket, data: str):
        """ sends acknowledgement to the socket """
        ack_message = self.create_acknowledgement(data)
        client_socket.sendall(ack_message.encode())


    def __handle_client(self, client_socket, ack: bool=True):
        """
        Handle incoming client connections.
        """
        try:
            data = client_socket.recv(1024)
            data = data.decode('utf-8').strip()
            logger.info("Received data: %s", data)
            if isinstance(data, bytes):
                data = data.decode('utf-8')

            if data:
                if data.startswith(START_BLOCK) and data.endswith(END_BLOCK):
                    data = data[len(START_BLOCK):-len(END_BLOCK)]

                logger.info("Received message: %s", data.split()[0])

                if ack:
                    logger.info("Sending ACK")
                    self.send_ack(client_socket, data)
                    logger.info("Sent ACK")

                self.handle_data(Message(data))

        except Exception as e:
            logger.error("Error handling client: %s", e)
            traceback.print_exc()
        finally:
            client_socket.close()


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
