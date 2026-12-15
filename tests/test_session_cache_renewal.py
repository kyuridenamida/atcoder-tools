import os
import shutil
import stat
import tempfile
import time
import unittest
from http.cookiejar import Cookie, LWPCookieJar
from unittest import mock

import requests

from atcodertools.client import atcoder
from atcodertools.client.atcoder import AtCoderClient, save_cookie

DAY = 24 * 60 * 60


class FakeResponse:

    def __init__(self, text):
        self.text = text


LOGGED_IN = FakeResponse('<a href="/settings">settings</a>')


def make_cookie(expires):
    return Cookie(
        version=0, name='REVEL_SESSION', value='value-{}'.format(expires), port=None,
        port_specified=False, domain='atcoder.jp', domain_specified=True,
        domain_initial_dot=False, path='/', path_specified=True, secure=True,
        expires=expires, discard=False, comment=None, comment_url=None, rest={},
        rfc2109=False)


def read_expiry(cookie_path):
    jar = LWPCookieJar(cookie_path)
    jar.load()
    return [cookie.expires for cookie in jar if cookie.name == 'REVEL_SESSION']


class TestSessionCacheRenewal(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.cookie_path = os.path.join(self.temp_dir, 'cookie.txt')
        self.client = AtCoderClient()
        self.prev_session = self.client._session
        self.client._session = requests.Session()
        self.cached_expires = int(time.time()) + 10 * DAY
        self.renewed_expires = int(time.time()) + 180 * DAY
        jar = LWPCookieJar(self.cookie_path)
        jar.set_cookie(make_cookie(self.cached_expires))
        jar.save()

    def tearDown(self):
        self.client._session = self.prev_session
        shutil.rmtree(self.temp_dir)

    def _login_with_cache(self, renew=None, **kwargs):
        def default_renew(cookies):
            # AtCoder renews REVEL_SESSION in every response.
            cookies.set_cookie(make_cookie(self.renewed_expires))

        def fake_request(url, method='GET', **_):
            (renew or default_renew)(self.client._session.cookies)
            return LOGGED_IN

        with mock.patch.object(self.client, '_request', fake_request), \
                mock.patch.object(atcoder, 'default_cookie_path', self.cookie_path), \
                mock.patch.object(atcoder.logger, 'warning') as warning:
            self.client.login(cookie_supplier=lambda: self.fail(
                "The cache should be used"), **kwargs)
        return warning

    def test_login_with_cache_saves_renewed_cookie(self):
        self._login_with_cache()
        self.assertEqual([self.renewed_expires],
                         read_expiry(self.cookie_path))

    def test_login_with_cache_does_not_save_with_save_no_session_cache(self):
        self._login_with_cache(save_session_cache=False)
        self.assertEqual([self.cached_expires], read_expiry(self.cookie_path))

    def test_login_with_cache_keeps_cache_if_response_removes_cookie(self):
        self._login_with_cache(renew=lambda cookies: cookies.clear())
        self.assertEqual([self.cached_expires], read_expiry(self.cookie_path))

    def test_login_with_cache_keeps_cache_if_renewed_cookie_is_blank(self):
        def renew(cookies):
            cookie = make_cookie(self.renewed_expires)
            cookie.value = ''
            cookies.set_cookie(cookie)

        self._login_with_cache(renew=renew)
        self.assertEqual([self.cached_expires], read_expiry(self.cookie_path))

    def test_login_with_cache_keeps_cache_if_renewed_cookie_has_no_expiry(self):
        self._login_with_cache(
            renew=lambda cookies: cookies.set_cookie(make_cookie(None)))
        self.assertEqual([self.cached_expires], read_expiry(self.cookie_path))

    def test_login_with_cache_keeps_cache_if_renewed_cookie_is_discarded(self):
        def renew(cookies):
            cookie = make_cookie(self.renewed_expires)
            cookie.discard = True
            cookies.set_cookie(cookie)

        self._login_with_cache(renew=renew)
        self.assertEqual([self.cached_expires], read_expiry(self.cookie_path))

    def test_login_with_cache_succeeds_even_if_saving_fails(self):
        with mock.patch.object(atcoder, 'save_cookie', side_effect=OSError("read-only")):
            warning = self._login_with_cache()
        warning.assert_called_once()
        self.assertIn("read-only", warning.call_args[0][0])
        self.assertEqual([self.cached_expires], read_expiry(self.cookie_path))


class TestSaveCookie(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.cookie_path = os.path.join(self.temp_dir, 'cache', 'cookie.txt')
        self.session = requests.Session()
        self.session.cookies = LWPCookieJar()
        self.expires = int(time.time()) + DAY
        self.session.cookies.set_cookie(make_cookie(self.expires))

    def tearDown(self):
        shutil.rmtree(self.temp_dir)

    def test_save_cookie(self):
        save_cookie(self.session, self.cookie_path)
        self.assertEqual([self.expires], read_expiry(self.cookie_path))
        self.assertEqual(['cookie.txt'], os.listdir(
            os.path.dirname(self.cookie_path)))
        if os.name != 'nt':
            self.assertEqual(0o600, stat.S_IMODE(
                os.stat(self.cookie_path).st_mode))

    def test_save_cookie_keeps_previous_cache_on_failure(self):
        os.makedirs(os.path.dirname(self.cookie_path))
        with open(self.cookie_path, 'w') as f:
            f.write("previous")

        def save_partially(filename):
            with open(filename, 'w') as f:
                f.write("partial")
            raise OSError("disk full")

        with mock.patch.object(self.session.cookies, 'save', side_effect=save_partially):
            with self.assertRaises(OSError):
                save_cookie(self.session, self.cookie_path)
        with open(self.cookie_path) as f:
            self.assertEqual("previous", f.read())
        self.assertEqual(['cookie.txt'], os.listdir(
            os.path.dirname(self.cookie_path)))

    def test_save_cookie_defaults_to_jar_filename(self):
        jar_path = os.path.join(self.temp_dir, 'jar.txt')
        self.session.cookies.filename = jar_path
        save_cookie(self.session)
        self.assertEqual([self.expires], read_expiry(jar_path))


if __name__ == "__main__":
    unittest.main()
