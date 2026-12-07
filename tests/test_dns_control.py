import unittest
from unittest.mock import patch
import urllib.error
import dns_control as d


def robot(code='NOERROR', values=('8.8.8.8',), **extra):
    return {'query': {'name': d.HOST, 'type': 'A', 'resolver': 'google'},
            'rcode': code, 'records': [{'type': 'A', 'value': v, 'ttl': 60} for v in values], **extra}


def direct(status=0, values=('8.8.8.8',), **extra):
    return {'Question': [{'name': d.HOST + '.', 'type': 1}], 'Status': status,
            'Answer': [{'type': 1, 'data': v, 'TTL': 60} for v in values], **extra}


class DNSControl(unittest.TestCase):
    def test_robot_states(self):
        for body, expected in [(robot(), 'resolved'), (robot(values=()), 'nodata'),
                               (robot('NXDOMAIN', ()), 'nxdomain'), (robot('SERVFAIL', ()), 'dns_error'),
                               (robot(None, ()), 'incomplete'), (robot(incomplete=True), 'incomplete'),
                               (robot(values=('127.0.0.1',)), 'invalid_response'), ({}, 'invalid_response')]:
            with self.subTest(expected=expected):
                self.assertEqual(d.parse_dns(body, 'dnsrobot', 'google', 'A')['state'], expected)

    def test_direct_states(self):
        for body, expected in [(direct(), 'resolved'), (direct(values=()), 'nodata'),
                               (direct(3, ()), 'nxdomain'), (direct(2, ()), 'dns_error'),
                               (direct(TC=True), 'incomplete'), (direct(values=('::1',)), 'invalid_response'),
                               ({}, 'invalid_response')]:
            with self.subTest(expected=expected):
                self.assertEqual(d.parse_dns(body, 'direct', 'google', 'A')['state'], expected)

    def test_query_mismatch(self):
        self.assertEqual(d.parse_dns(robot(), 'dnsrobot', 'cloudflare', 'A')['state'], 'invalid_response')
        self.assertEqual(d.parse_dns(direct(), 'direct', 'google', 'AAAA')['state'], 'invalid_response')

    def test_ipv6(self):
        body = {'query': {'name': d.HOST, 'type': 'AAAA', 'resolver': 'google'}, 'rcode': 'NOERROR',
                'records': [{'type': 'AAAA', 'value': '2606:4700:4700::1111', 'ttl': 30}]}
        self.assertEqual(d.parse_dns(body, 'dnsrobot', 'google', 'AAAA'), d.result('resolved', ['2606:4700:4700::1111'], ttl=30))

    def test_http_failure(self):
        for code, state in [(429, 'rate_limited'), (503, 'http_error'), (302, 'http_error')]:
            with self.subTest(code=code), patch('dns_control.urllib.request.build_opener') as opener:
                opener.return_value.open.side_effect = urllib.error.HTTPError('', code, '', {}, None)
                self.assertEqual(d.external('dnsrobot', 'google', 'A')['state'], state)
        with patch('dns_control.urllib.request.build_opener') as opener:
            opener.return_value.open.side_effect = TimeoutError()
            self.assertEqual(d.external('dnsrobot', 'google', 'A')['state'], 'unavailable')

    def test_compare(self):
        positive = d.result('resolved', ['8.8.8.8'])
        unavailable = d.result('unavailable')
        negative = d.result('nxdomain')
        other = d.result('resolved', ['1.1.1.1'])
        for local, ext, expected in [(unavailable, [positive], 'system_external_difference'),
                                     (positive, [positive], 'resolved_address_sets_match'),
                                     (positive, [other], 'resolved_address_sets_differ'),
                                     (positive, [unavailable], 'system_only_resolved'),
                                     (unavailable, [negative, negative], 'external_nxdomain_observed'),
                                     (unavailable, [negative, unavailable], 'inconclusive'),
                                     (unavailable, [unavailable], 'inconclusive')]:
            with self.subTest(expected=expected):
                actual = d.compare(local, dict(enumerate(ext)))
                self.assertEqual(actual['verdict'], expected)
                self.assertFalse(actual['publicationAuthority'])
                self.assertFalse(actual['playbackTested'])

    def test_prior_refusal_not_retried(self):
        import contextlib
        import io
        import json
        with patch('dns_control.system', return_value=d.result('unavailable')), \
             patch('dns_control.external', return_value=d.result('unavailable')) as call, \
             contextlib.redirect_stdout(io.StringIO()) as output:
            d.main()
        self.assertEqual(call.call_count, 4)
        self.assertTrue(all(c.args[0] == 'direct' for c in call.call_args_list))
        for record in json.loads(output.getvalue())['records'].values():
            self.assertEqual(record['external']['dnsrobot_google']['state'], 'skipped_prior_http_403')
            self.assertFalse(record['complete'])

    def test_fixed_target(self):
        with patch('dns_control.urllib.request.build_opener') as opener:
            opener.return_value.open.side_effect = TimeoutError()
            d.external('dnsrobot', 'cloudflare', 'AAAA')
            req = opener.return_value.open.call_args.args[0]
            self.assertEqual(req.full_url, 'https://dnsrobot.net/api/v2/dns?name=github.com&type=AAAA&resolver=cloudflare')


if __name__ == '__main__':
    unittest.main(verbosity=2)
