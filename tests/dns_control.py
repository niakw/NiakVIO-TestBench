#!/usr/bin/env python3
"""Bounded infrastructure DNS observations, never a playback or routing decision."""
import ipaddress
import json
import socket
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

HOST = 'github.com'
LIMIT = 65536
ROBOT = 'https://dnsrobot.net/api/v2/dns'
DIRECT = {'google': 'https://dns.google/resolve',
          'cloudflare': 'https://cloudflare-dns.com/dns-query'}


def result(state, records=(), **details):
    return {'state': state, 'addresses': sorted(set(records)), **details}


def normalize(values, version):
    ips = [ipaddress.ip_address(v) for v in values]
    if any(ip.version != version or not ip.is_global for ip in ips):
        raise ValueError('unexpected address')
    return sorted({str(ip) for ip in ips})


def parse_dns(body, source, resolver, kind):
    version, number = (4, 1) if kind == 'A' else (6, 28)
    try:
        if source == 'dnsrobot':
            query = body['query']
            if (query['name'].rstrip('.').lower(), query['type'], query['resolver']) != (HOST, kind, resolver):
                raise ValueError('query mismatch')
            if body.get('incomplete') or body['rcode'] is None:
                return result('incomplete')
            code = body['rcode']
            records = body['records']
            if not isinstance(records, list):
                raise ValueError('invalid records')
            chosen = [r for r in records if r['type'] == kind]
            values = [r['value'] for r in chosen]
            ttls = [r['ttl'] for r in chosen]
        else:
            q = body['Question']
            if len(q) != 1 or q[0]['name'].rstrip('.').lower() != HOST or q[0]['type'] != number:
                raise ValueError('query mismatch')
            if body.get('TC'):
                return result('incomplete')
            code = {0: 'NOERROR', 3: 'NXDOMAIN', 2: 'SERVFAIL', 5: 'REFUSED'}.get(body['Status'], 'OTHER')
            chosen = [r for r in body.get('Answer', []) if r['type'] == number]
            values = [r['data'] for r in chosen]
            ttls = [r['TTL'] for r in chosen]
        if any(type(t) is not int or t < 0 for t in ttls):
            raise ValueError('invalid ttl')
        if code == 'NXDOMAIN' and not values:
            return result('nxdomain')
        if code != 'NOERROR':
            return result('dns_error')
        ips = normalize(values, version)
        return result('resolved' if ips else 'nodata', ips, ttl=min(ttls) if ttls else None)
    except (KeyError, TypeError, ValueError, AttributeError):
        return result('invalid_response')


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def external(source, resolver, kind):
    params = {'name': HOST, 'type': kind}
    if source == 'dnsrobot':
        params['resolver'] = resolver
        base = ROBOT
    else:
        base = DIRECT[resolver]
    req = urllib.request.Request(base + '?' + urllib.parse.urlencode(params),
                                 headers={'Accept': 'application/dns-json' if source == 'direct' else 'application/json'})
    try:
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=5) as response:
            raw = response.read(LIMIT + 1)
        if len(raw) > LIMIT:
            return result('invalid_response')
        return parse_dns(json.loads(raw), source, resolver, kind)
    except urllib.error.HTTPError as error:
        return result('rate_limited' if error.code == 429 else 'http_error', httpStatus=error.code)
    except (OSError, TimeoutError, urllib.error.URLError):
        return result('unavailable')
    except (ValueError, UnicodeError):
        return result('invalid_response')


def system(kind):
    # Separate process bounds the libc resolver, including its retry policy.
    script = 'import socket,json,sys; print(json.dumps([x[4][0] for x in socket.getaddrinfo(sys.argv[1],None,int(sys.argv[2]),socket.SOCK_STREAM)]))'
    family = socket.AF_INET if kind == 'A' else socket.AF_INET6
    try:
        p = subprocess.run([sys.executable, '-c', script, HOST, str(family)],
                           capture_output=True, timeout=5, check=True)
        ips = normalize(json.loads(p.stdout), 4 if kind == 'A' else 6)
        return result('resolved' if ips else 'nodata', ips)
    except (subprocess.SubprocessError, OSError):
        return result('unavailable')
    except (ValueError, TypeError):
        return result('invalid_response')


def compare(local, observations):
    states = [x['state'] for x in observations.values()]
    positive = [x['addresses'] for x in observations.values() if x['state'] == 'resolved']
    if local['state'] != 'resolved' and positive:
        verdict = 'system_external_difference'
    elif local['state'] == 'resolved' and positive:
        verdict = 'resolved_address_sets_differ' if any(set(x) != set(local['addresses']) for x in positive) else 'resolved_address_sets_match'
    elif local['state'] == 'resolved':
        verdict = 'system_only_resolved'
    elif states and all(s == 'nxdomain' for s in states):
        verdict = 'external_nxdomain_observed'
    else:
        verdict = 'inconclusive'
    return {'verdict': verdict, 'externalResolved': len(positive),
            'externalObservations': len(states), 'complete': all(s in {'resolved', 'nodata', 'nxdomain'} for s in states),
            'transportTested': False, 'playbackTested': False, 'publicationAuthority': False}


def main():
    output = {'scope': 'fixed_infrastructure_control', 'host': HOST, 'records': {}}
    for kind in ('A', 'AAAA'):
        local = system(kind)
        # DNSRobot returned 403 from the runner. Preserve the adapter and the
        # distinction in evidence, but do not repeat refused calls automatically.
        observations = {f'dnsrobot_{resolver}': result('skipped_prior_http_403')
                        for resolver in DIRECT}
        observations.update({f'direct_{resolver}': external('direct', resolver, kind)
                             for resolver in DIRECT})
        output['records'][kind] = {'system': local, 'external': observations, **compare(local, observations)}
    print(json.dumps(output, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
