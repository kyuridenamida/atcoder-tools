import os
import shutil
import tempfile
import time
import unittest
from http.cookiejar import Cookie, LWPCookieJar
from unittest import mock

import requests

from atcodertools.client import atcoder
from atcodertools.client.atcoder import (AtCoderClient, SESSION_EXPIRY_WARNING_DAYS,
                                         get_session_expiry, make_session_expiry_warning)

DAY = 24 * 60 * 60
NOW = 1_800_000_000


class FakeResponse:

    def __init__(self, text):
        self.text = text


LOGGED_IN = FakeResponse('<a href="/settings">settings</a>')


def make_cookie(name='REVEL_SESSION', expires=None):
    return Cookie(
        version=0, name=name, value='dummy', port=None, port_specified=False,
        domain='atcoder.jp', domain_specified=True, domain_initial_dot=False,
        path='/', path_specified=True, secure=True, expires=expires,
        discard=expires is None, comment=None, comment_url=None, rest={},
        rfc2109=False)


class TestGetSessionExpiry(unittest.TestCase):

    def test_returns_expiry_of_revel_session(self):
        jar = LWPCookieJar()
        jar.set_cookie(make_cookie(name='REVEL_FLASH'))
        jar.set_cookie(make_cookie(expires=NOW + DAY))
        self.assertEqual(NOW + DAY, get_session_expiry(jar))

    def test_returns_earliest_expiry_of_multiple_revel_sessions(self):
        jar = LWPCookieJar()
        later = make_cookie(expires=NOW + 100 * DAY)
        later.path = '/contests'
        jar.set_cookie(later)
        jar.set_cookie(make_cookie(expires=NOW + DAY))
        self.assertEqual(NOW + DAY, get_session_expiry(jar))

    def test_returns_none_without_expiry(self):
        jar = LWPCookieJar()
        jar.set_cookie(make_cookie(expires=None))
        self.assertIsNone(get_session_expiry(jar))

    def test_returns_none_without_revel_session(self):
        self.assertIsNone(get_session_expiry(LWPCookieJar()))


class TestMakeSessionExpiryWarning(unittest.TestCase):

    def test_no_warning_when_expiry_is_unknown(self):
        self.assertIsNone(make_session_expiry_warning(
            None, 'cookie.txt', now=NOW))

    def test_no_warning_when_expiry_is_far(self):
        expires = NOW + SESSION_EXPIRY_WARNING_DAYS * DAY + 1
        self.assertIsNone(make_session_expiry_warning(
            expires, 'cookie.txt', now=NOW))

    def test_warns_at_threshold(self):
        expires = NOW + SESSION_EXPIRY_WARNING_DAYS * DAY
        message = make_session_expiry_warning(expires, 'cookie.txt', now=NOW)
        self.assertIn("expire in {} day(s)".format(
            SESSION_EXPIRY_WARNING_DAYS), message)

    def test_warning_contains_remaining_days_expiry_and_path(self):
        expires = NOW + 10 * DAY + 60
        message = make_session_expiry_warning(expires, 'cookie.txt', now=NOW)
        self.assertIn("expire in 10 day(s)", message)
        self.assertIn("あと10日", message)
        self.assertIn(time.strftime(
            '%Y-%m-%d %H:%M %z', time.localtime(expires)), message)
        self.assertIn(os.path.abspath('cookie.txt'), message)

    def test_remaining_days_does_not_go_negative(self):
        message = make_session_expiry_warning(NOW - DAY, 'cookie.txt', now=NOW)
        self.assertIn("expire in 0 day(s)", message)


class TestLoginWarnsSessionExpiry(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.cookie_path = os.path.join(self.temp_dir, 'cookie.txt')
        self.client = AtCoderClient()
        self.prev_session = self.client._session
        self.client._session = requests.Session()

    def tearDown(self):
        self.client._session = self.prev_session
        shutil.rmtree(self.temp_dir)

    def _save_cached_cookie(self, expires):
        jar = LWPCookieJar(self.cookie_path)
        jar.set_cookie(make_cookie(expires=expires))
        jar.save()

    def _login_with_cache(self, renewed_expires=None):
        def fake_request(url, method='GET', **kwargs):
            # AtCoder renews the cookie in every response. The warning must be based on the
            # cached cookie, not on the renewed one.
            if renewed_expires is not None:
                self.client._session.cookies.set_cookie(
                    make_cookie(expires=renewed_expires))
            return LOGGED_IN

        with mock.patch.object(self.client, '_request', fake_request), \
                mock.patch.object(atcoder, 'default_cookie_path', self.cookie_path), \
                mock.patch.object(atcoder.logger, 'warning') as warning:
            self.client.login(cookie_supplier=lambda: self.fail(
                "The cache should be used"))
        return warning

    def test_warns_when_cached_session_expires_soon(self):
        self._save_cached_cookie(int(time.time()) + 10 * DAY)
        warning = self._login_with_cache(
            renewed_expires=int(time.time()) + 180 * DAY)
        warning.assert_called_once()
        message = warning.call_args[0][0]
        self.assertIn("REVEL_SESSION", message)
        self.assertIn(os.path.abspath(self.cookie_path), message)

    def test_does_not_warn_when_cached_session_is_valid_for_long(self):
        self._save_cached_cookie(int(time.time()) + 100 * DAY)
        warning = self._login_with_cache()
        warning.assert_not_called()


if __name__ == "__main__":
    unittest.main()
