"""
This module test HL7v2 parsing features
"""
import socket
import threading
import unittest
from unittest.mock import Mock, patch
from hl7_tea.mllp.listener import MllpListener

TEST_MSG = """MSH|^~\\&|ADM|RCH|||202403270202||ADT^A03|4425797|P|2.4||||NE
EVN|A03|202403270202|||UNKNOWN^RUN^MIDNT^^^^^^^^^^U|20240326
PID|1||RC123^^^^MR^RCH~9872360649^^^^HCN^RCH~123^^^^PI^RCH~E456^^^^EMR^RCH~66292A7E8541^^^^PT^RCH||MICROTEST^CRIT^ONE^^^^L~OPENHOUSE^CRIT^ONE^^^^A||19690414|F|||123 MAIN ST^^Seattle^WA^12345^CAN||(896)321-4545^PRN^CELL||ENG|||RC1234/24|3452353232
PV1|1|O|RC.ERZ1|||ER-ERIN1^ERERINZ1-1^IRM|LABTESTG1^Labtest^Generic Doc1^Doc2^^^MD^^^^^^XX|||||||||||RCR||CL|||||||||||||||||||RCH||DIS|||202309081450|202403260001|
GT1|ABC||Doe^Jane
ZFH|CVC||F||test1@gmail.com
ZFH|CVC||F||test2@gmail.com|hi^there"""

def frame(payload):
    return b'\x0b' + payload.encode() + b'\x1c\r'


class TestMllpListener(unittest.TestCase):
    """ validates mllp listener functions """

    def setUp(self):
        self.listener = MllpListener()
        self.handled = []
        self.listener.handle_data = self.handled.append

    def handle_client(self, payload, ack=True):
        """ Sends one framed payload to the listener and returns all bytes it replied with """
        client, server = socket.socketpair()
        client.settimeout(3)
        worker = threading.Thread(target=self.listener._MllpListener__handle_client,
                                  args=(server, ack))
        with client, patch('hl7_tea.mllp.listener.traceback.print_exc'), \
                self.assertLogs('hl7_tea.mllp.listener', level='DEBUG'):
            worker.start()
            client.sendall(frame(payload))
            client.shutdown(socket.SHUT_WR)
            reply = b''
            while chunk := client.recv(4096):
                reply += chunk
            worker.join(3)
        self.assertFalse(worker.is_alive())
        return reply

    def test_send_ack_swaps_sender_and_receiver(self):
        sock = Mock()
        self.listener.send_ack(sock, TEST_MSG)
        sock.sendall.assert_called_once_with(
            b'\x0bMSH|^~\\&|||ADM|RCH|202403270202||ACK|4425797|P|2.4\r'
            b'MSA|AA|4425797\x1c\r')

    def test_send_ack_with_custom_encoding(self):
        sock = Mock()
        self.listener.send_ack(sock, 'MSH#%!?@#APP#FAC###202403270202##ADT%A03#123#P#2.4')
        sock.sendall.assert_called_once_with(
            b'\x0bMSH#%!?@###APP#FAC#202403270202##ACK#123#P#2.4\rMSA#AA#123\x1c\r')

    def test_send_ack_with_each_valid_code(self):
        for code in ('AA', 'AE', 'AR', 'CA', 'CE', 'CR'):
            with self.subTest(code=code):
                sock = Mock()
                self.listener.send_ack(sock, TEST_MSG, code)
                self.assertTrue(sock.sendall.call_args.args[0].endswith(
                    f'\rMSA|{code}|4425797\x1c\r'.encode()))

    def test_send_ack_rejects_invalid_code(self):
        sock = Mock()
        with self.assertRaisesRegex(ValueError, 'Invalid acknowledgement type'):
            self.listener.send_ack(sock, TEST_MSG, 'XX')
        sock.sendall.assert_not_called()

    def test_send_ack_requires_control_id(self):
        sock = Mock()
        with self.assertRaisesRegex(ValueError, 'MSH-10 is required'):
            self.listener.send_ack(sock, 'MSH|^~\\&|APP|FAC|||202403270202||ADT^A03||P|2.4')
        sock.sendall.assert_not_called()

    def test_handle_client_acknowledges_handled_message(self):
        reply = self.handle_client(TEST_MSG)
        self.assertIn(b'\rMSA|AA|4425797\x1c\r', reply)
        self.assertEqual(['4425797'], [msg.get_message_id() for msg in self.handled])

    def test_handle_client_without_ack_sends_nothing(self):
        reply = self.handle_client('MSH|^~\\&|APP|FAC|||202403270202||ADT^A03||P|2.4', ack=False)
        self.assertEqual(b'', reply)
        self.assertEqual(1, len(self.handled))

    def test_handle_client_rejects_missing_control_id_before_handling(self):
        reply = self.handle_client('MSH|^~\\&|APP|FAC|||202403270202||ADT^A03||P|2.4')
        self.assertEqual(b'', reply)
        self.assertEqual([], self.handled)

    def test_handle_client_rejects_invalid_message(self):
        reply = self.handle_client('PID|1||123')
        self.assertEqual(b'', reply)
        self.assertEqual([], self.handled)



if __name__ == "__main__":
    unittest.main()
