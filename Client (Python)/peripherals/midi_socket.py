"""The unit's MIDI sockets as a local TCP port: the raw 6850 bytes, both ways, one client.

A virtual MIDI cable for programs that can use it, such as the SDS6 MIDI terminal
(Test/MIDI_TERMINAL, --emulator). This PC only: there is no authentication.
"""
import socket
from threading import Thread

DEFAULT_PORT = 4712


class MidiSocket:
    def __init__(self, on_input, port=DEFAULT_PORT):
        self._on_input = on_input               # callback(bytes): into the 6850 receiver
        self._client = None
        self._server = socket.create_server(('127.0.0.1', port))
        self.port = self._server.getsockname()[1]
        Thread(target=self._run, name='MIDI socket', daemon=True).start()

    def _run(self):
        while True:
            try:
                client, _ = self._server.accept()
            except OSError:
                return                          # closed
            client.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            client.settimeout(None)
            self._client = client
            try:
                while data := client.recv(4096):
                    self._on_input(data)
            except OSError:
                pass
            self._client = None
            client.close()

    def send(self, b):
        """One byte from the 6850; dropped when nothing is connected, like an open socket."""
        client = self._client
        if client:
            try:
                client.sendall(bytes((b,)))
            except OSError:
                self._client = None

    def close(self):
        self._server.close()
        if self._client:
            self._client.close()
