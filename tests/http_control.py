#!/usr/bin/env python3
"""One direct HEAD to the owned bench repository, not a media verdict."""
import http.client
import json
import socket
import ssl
import time

HOST = 'github.com'
PATH = '/niakw/NiakVIO-TestBench'


def main():
    start = time.monotonic()
    result = {'scope': 'owned_repository_control', 'url': 'https://' + HOST + PATH,
              'method': 'HEAD', 'status': None, 'transportTested': False,
              'playbackTested': False, 'publicationAuthority': False}
    connection = http.client.HTTPSConnection(HOST, timeout=5)
    try:
        connection.request('HEAD', PATH)
        with connection.getresponse() as response:
            result.update(state='http_response', status=response.status,
                          contentType=response.getheader('Content-Type'), transportTested=True)
    except socket.gaierror:
        result['state'] = 'dns_unavailable'
    except ssl.SSLError:
        result['state'] = 'tls_error'
    except TimeoutError:
        result['state'] = 'timeout'
    except (OSError, http.client.HTTPException):
        result['state'] = 'transport_error'
    finally:
        connection.close()
    result['elapsedMs'] = round((time.monotonic() - start) * 1000)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
