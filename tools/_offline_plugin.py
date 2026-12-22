"""pytest plugin loaded by tools/test_all.py: tests may not reach the network.

2026-12-21: during a full run three tests reached out to outside services (a research index and two free AI hosts).
A test that depends on the network passes or fails with the weather. With this plugin any connection that does not
stay on this machine fails at once with a plain message, here and in CI alike, so both give the same answer.
"""
import os, socket

_LOCAL = ('127.', 'localhost', '::1', '0.0.0.0')
_real_connect = socket.socket.connect
_real_connect_ex = socket.socket.connect_ex
_real_getaddrinfo = socket.getaddrinfo


def _local(host):
    return isinstance(host, (bytes, bytearray)) or host is None or str(host).startswith(_LOCAL) or str(host) == ''


def _host(address):
    return address[0] if isinstance(address, tuple) and address else address


def _blocked(host):
    return OSError('tests run offline (tools/test_all.py): blocked a connection to %s' % (host,))


def _connect(self, address):
    if self.family == getattr(socket, 'AF_UNIX', object()) or _local(_host(address)): return _real_connect(self, address)
    raise _blocked(_host(address))


def _connect_ex(self, address):
    if self.family == getattr(socket, 'AF_UNIX', object()) or _local(_host(address)): return _real_connect_ex(self, address)
    raise _blocked(_host(address))


def _getaddrinfo(host, *a, **k):
    if _local(host): return _real_getaddrinfo(host, *a, **k)
    raise socket.gaierror('tests run offline (tools/test_all.py): blocked a lookup of %s' % (host,))


if os.environ.get('STUDIO_TESTS_OFFLINE') == '1':
    socket.socket.connect = _connect
    socket.socket.connect_ex = _connect_ex
    socket.getaddrinfo = _getaddrinfo
    for k in ('HTTP_PROXY', 'HTTPS_PROXY', 'http_proxy', 'https_proxy', 'ALL_PROXY', 'all_proxy'):
        os.environ.pop(k, None)   # a proxy on this machine would otherwise carry the call out anyway
