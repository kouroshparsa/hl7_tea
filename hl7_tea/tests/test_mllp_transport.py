"""Tests for MLLP framing, acknowledgement handling, and TLS configuration."""

import socket
import threading
import unittest
from unittest.mock import Mock, patch

from hl7_tea.mllp.framing import MllpFrameReader
from hl7_tea.mllp.listener import MllpListener
from hl7_tea.mllp.sender import AcknowledgementError, send_message


MESSAGE = 'MSH|^~\\&|APP|FAC|||202403270202||ADT^A03|123|P|2.4\rPID|1||'
ACK = 'MSH|^~\\&|APP|FAC|||202403270202||ACK|123|P|2.4\rMSA|AA|123'


def frame(payload):
    return b'\x0b' + payload.encode() + b'\x1c\r'


class CapturingListener(MllpListener):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.messages = []

    def handle_data(self, data):
        self.messages.append(data)


class TestMllpTransport(unittest.TestCase):
    def test_fragmented_large_message_and_private_logging(self):
        client, server = socket.socketpair()
        client.settimeout(3)
        listener = CapturingListener()
        worker = threading.Thread(target=listener._MllpListener__handle_client, args=(server,))
        patient_data = 'PATIENT_SECRET' * 200
        with client, self.assertLogs('hl7_tea.mllp.listener', level='DEBUG') as logs:
            worker.start()
            payload = frame(MESSAGE + patient_data)
            for index in range(0, len(payload), 173):
                client.sendall(payload[index:index + 173])
            ack = MllpFrameReader(client).read_frame()
            self.assertIn(b'MSA|AA|123', ack)
            client.shutdown(socket.SHUT_WR)
            worker.join(3)
        self.assertFalse(worker.is_alive())
        self.assertEqual(patient_data, listener.messages[0].get_field_one('PID-3'))
        self.assertNotIn(patient_data, '\n'.join(logs.output))

    def test_multiple_frames_and_truncated_frame(self):
        client, server = socket.socketpair()
        with client, server:
            client.sendall(frame('one') + frame('two'))
            client.shutdown(socket.SHUT_WR)
            reader = MllpFrameReader(server)
            self.assertEqual(b'one', reader.read_frame())
            self.assertEqual(b'two', reader.read_frame())
            self.assertIsNone(reader.read_frame())
        client, server = socket.socketpair()
        with client, server:
            client.sendall(b'\x0bpartial\x1c')
            client.shutdown(socket.SHUT_WR)
            with self.assertRaises(ConnectionError):
                MllpFrameReader(server).read_frame()

    def test_frame_size_limit(self):
        client, server = socket.socketpair()
        with client, server:
            client.sendall(frame('12345'))
            with self.assertRaises(ValueError):
                MllpFrameReader(server, max_message_size=4).read_frame()

    def test_split_end_marker_and_invalid_start(self):
        sock = Mock()
        sock.recv.side_effect = [b'\x0babc\x1c', b'\r']
        self.assertEqual(b'abc', MllpFrameReader(sock, 3).read_frame())
        sock.recv.side_effect = [b'not a frame']
        with self.assertRaises(ValueError):
            MllpFrameReader(sock).read_frame()

    def test_listener_handles_multiple_frames(self):
        client, server = socket.socketpair()
        client.settimeout(3)
        listener = CapturingListener()
        worker = threading.Thread(target=listener._MllpListener__handle_client, args=(server,))
        with client:
            worker.start()
            client.sendall(frame(MESSAGE + 'one') + frame(MESSAGE + 'two'))
            reader = MllpFrameReader(client)
            self.assertIn(b'MSA|AA|123', reader.read_frame())
            self.assertIn(b'MSA|AA|123', reader.read_frame())
            client.shutdown(socket.SHUT_WR)
            worker.join(3)
        self.assertFalse(worker.is_alive())
        self.assertEqual(['one', 'two'],
                         [message.get_field_one('PID-3') for message in listener.messages])

    def test_sender_receives_fragmented_ack_and_rejects_errors(self):
        for reply, error in ((ACK, None), (ACK.replace('MSA|AA', 'MSA|AE'), AcknowledgementError),
                             (ACK.replace('MSA|AA|123', 'MSA|AA|456'), AcknowledgementError),
                             ('MSH|^~\\&|APP', AcknowledgementError)):
            with self.subTest(reply=reply):
                client, server = socket.socketpair()
                client.settimeout(3)

                def peer():
                    with server:
                        MllpFrameReader(server).read_frame()
                        response = frame(reply)
                        for index in range(0, len(response), 7):
                            server.sendall(response[index:index + 7])

                worker = threading.Thread(target=peer)
                worker.start()
                with patch('hl7_tea.mllp.sender.socket.create_connection', return_value=client):
                    if error:
                        with self.assertRaises(error):
                            send_message(MESSAGE + 'id', 'example.test', 1234, should_ack=True)
                    else:
                        self.assertEqual(frame(ACK).decode(),
                                         send_message(MESSAGE + 'id', 'example.test', 1234, True))
                worker.join(3)
                self.assertFalse(worker.is_alive())

    def test_sender_and_listener_use_supplied_tls_contexts(self):
        client, server = socket.socketpair()
        client.settimeout(3)
        server_context = Mock()
        server_context.wrap_socket.side_effect = lambda sock, **kwargs: sock
        client_context = Mock()
        client_context.wrap_socket.side_effect = lambda sock, **kwargs: sock
        listener = CapturingListener(ssl_context=server_context)
        worker = threading.Thread(target=listener._MllpListener__handle_client, args=(server,))
        worker.start()
        with patch('hl7_tea.mllp.sender.socket.create_connection', return_value=client):
            send_message(MESSAGE + 'id', 'example.test', 1234, True, ssl_context=client_context)
        worker.join(3)
        self.assertFalse(worker.is_alive())
        client_context.wrap_socket.assert_called_once_with(client, server_hostname='example.test')
        server_context.wrap_socket.assert_called_once_with(server, server_side=True)

    def test_handler_failure_returns_error_ack(self):
        client, server = socket.socketpair()
        client.settimeout(3)
        listener = CapturingListener()
        listener.handle_data = Mock(side_effect=ValueError('processing failed'))
        worker = threading.Thread(target=listener._MllpListener__handle_client, args=(server,))
        with client, self.assertLogs('hl7_tea.mllp.listener', level='ERROR') as logs, \
                patch('hl7_tea.mllp.listener.traceback.print_exc') as print_traceback:
            worker.start()
            client.sendall(frame(MESSAGE + 'id'))
            self.assertIn(b'MSA|AE|123', MllpFrameReader(client).read_frame())
            worker.join(3)
        self.assertFalse(worker.is_alive())
        self.assertIn('processing failed', '\n'.join(logs.output))
        print_traceback.assert_called_once()
