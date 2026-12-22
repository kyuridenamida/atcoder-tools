import os
import re
import time
import warnings
from http.cookiejar import LWPCookieJar
from typing import List, Optional, Union
from http.cookiejar import Cookie

import requests
from bs4 import BeautifulSoup

from atcodertools.client.models.contest import Contest
from atcodertools.client.models.problem import Problem
from atcodertools.client.models.problem_content import ProblemContent, InputFormatDetectionError, SampleDetectionError
from atcodertools.client.models.submission import Submission
from atcodertools.common.language import Language
from atcodertools.common.logging import logger
from atcodertools.fileutils.artifacts_cache import get_cache_file_path


class LoginError(Exception):
    pass


class PageNotFoundError(Exception):
    pass


class CaptchaError(Exception):
    pass


default_cookie_path = get_cache_file_path('cookie.txt')


def save_cookie(session: requests.Session, cookie_path: Optional[str] = None):
    cookie_path = cookie_path or default_cookie_path
    os.makedirs(os.path.dirname(cookie_path), exist_ok=True)
    session.cookies.save()
    logger.info("Saved session into {}".format(os.path.abspath(cookie_path)))
    os.chmod(cookie_path, 0o600)


def load_cookie_to(session: requests.Session, cookie_path: Optional[str] = None):
    cookie_path = cookie_path or default_cookie_path
    session.cookies = LWPCookieJar(cookie_path)
    if os.path.exists(cookie_path):
        session.cookies.load()
        logger.info(
            "Loaded session from {}".format(os.path.abspath(cookie_path)))
        return True
    return False


# AtCoder's REVEL_SESSION cookie is valid for 180 days. Warn the user this many days before
# the cached one expires so that they can replace it before login suddenly stops working.
SESSION_EXPIRY_WARNING_DAYS = 30
_SECONDS_PER_DAY = 24 * 60 * 60


def get_session_expiry(cookies) -> Optional[int]:
    """Return the expiry (UNIX time) of the REVEL_SESSION cookie in `cookies`, or None if unknown.

    If there are several of them, the earliest one is returned so that the warning is not missed."""
    expiries = [cookie.expires for cookie in cookies
                if cookie.name == 'REVEL_SESSION' and cookie.expires is not None]
    return min(expiries) if expiries else None


def make_session_expiry_warning(expires: Optional[int], cookie_path: str,
                                now: Optional[float] = None) -> Optional[str]:
    """Return a warning message if the session expires within SESSION_EXPIRY_WARNING_DAYS, else None."""
    if expires is None:
        return None
    if now is None:
        now = time.time()
    remaining_seconds = expires - now
    if remaining_seconds > SESSION_EXPIRY_WARNING_DAYS * _SECONDS_PER_DAY:
        return None
    remaining_days = max(0, int(remaining_seconds // _SECONDS_PER_DAY))
    expiry_str = time.strftime('%Y-%m-%d %H:%M %z', time.localtime(expires))
    path = os.path.abspath(cookie_path)
    return (
        "The cached AtCoder session (REVEL_SESSION cookie) will expire in {days} day(s), at {expiry}. "
        "To renew it, log in to AtCoder in your browser, delete {path}, "
        "and run the command again to enter a new REVEL_SESSION cookie.\n"
        "保存されているAtCoderのセッション(REVEL_SESSIONクッキー)はあと{days}日({expiry})で期限切れになります。"
        "更新するには、ブラウザでAtCoderにログインし、{path} を削除してからコマンドを再実行し、"
        "新しいREVEL_SESSIONクッキーを入力してください。"
    ).format(days=remaining_days, expiry=expiry_str, path=path)


class Singleton(type):
    _instances = {}

    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            cls._instances[cls] = super(
                Singleton, cls).__call__(*args, **kwargs)
        return cls._instances[cls]


def show_cookie_instructions():
    """Show instructions for obtaining REVEL_SESSION cookie"""
    print("\n[English]")
    print("=== How to get AtCoder REVEL_SESSION cookie ===")
    print("1. Log in to AtCoder using your browser")
    print("   https://atcoder.jp/login")
    print()
    print("2. Open Developer Tools by pressing F12")
    print()
    print("3. Follow these steps to get the REVEL_SESSION cookie:")
    print("   - Click the 'Application' tab (or 'Storage' tab in Firefox)")
    print("   - Select 'Cookies' → 'https://atcoder.jp' from the left sidebar")
    print("   - Find 'REVEL_SESSION' and copy its 'Value'")
    print()
    print("4. Paste the REVEL_SESSION value below")
    print("=" * 48)
    print()
    print("[日本語/Japanese]")
    print("=== AtCoder REVEL_SESSION クッキーの取得方法 ===")
    print("1. ブラウザでAtCoderにログインしてください")
    print("   https://atcoder.jp/login")
    print()
    print("2. F12キーを押して開発者ツールを開いてください")
    print()
    print("3. 以下の手順でREVEL_SESSIONクッキーを取得してください:")
    print("   - 「Application」タブ（Firefoxの場合は「Storage」タブ）をクリック")
    print("   - 左側から「Cookies」→「https://atcoder.jp」を選択")
    print("   - 「REVEL_SESSION」の「Value」列の値をコピー")
    print()
    print("4. 下記にREVEL_SESSIONの値を貼り付けてください")
    print("=" * 48)


def default_cookie_supplier() -> Cookie:
    """Get REVEL_SESSION cookie from user input and return Cookie object"""
    show_cookie_instructions()
    cookie_value = input('\nREVEL_SESSION cookie value: ').strip()
    return Cookie(
        version=0,
        name='REVEL_SESSION',
        value=cookie_value,
        port=None,
        port_specified=False,
        domain='atcoder.jp',
        domain_specified=True,
        domain_initial_dot=False,
        path='/',
        path_specified=True,
        secure=True,
        expires=None,
        discard=True,
        comment=None,
        comment_url=None,
        rest={},
        rfc2109=False
    )


class AtCoderClient(metaclass=Singleton):

    def __init__(self):
        self._session = requests.Session()

    def check_logging_in(self):
        private_url = "https://atcoder.jp/home"
        resp = self._request(private_url)
        # consider logged in if settings link exists (only shown when logged in)
        return 'href="/settings"' in resp.text

    def login(self,
              cookie_supplier=None,
              use_local_session_cache=True,
              save_session_cache=True):

        if use_local_session_cache:
            session_cache_exists = load_cookie_to(self._session)
            if session_cache_exists:
                # Read the expiry before any request: AtCoder's response replaces the cookie in
                # memory with a renewed one, but the cache file keeps the old expiry.
                cached_session_expiry = get_session_expiry(
                    self._session.cookies)
                if self.check_logging_in():
                    logger.info(
                        "Successfully Logged in using the previous session cache.")
                    logger.info(
                        "If you'd like to invalidate the cache, delete {}.".format(default_cookie_path))
                    expiry_warning = make_session_expiry_warning(
                        cached_session_expiry, default_cookie_path)
                    if expiry_warning is not None:
                        logger.warning(expiry_warning)
                    return
                else:
                    logger.warn(
                        "Failed to login with the session cache. The session cache is invalid, or has been expired. Trying to login without cache.")

        if cookie_supplier is None:
            cookie_supplier = default_cookie_supplier

        cookie = cookie_supplier()
        self._session.cookies.set_cookie(cookie)

        # Verify the cookie is valid
        if not self.check_logging_in():
            raise LoginError(
                "Login attempt failed. REVEL_SESSION cookie could be invalid or expired.")
        else:
            logger.info("Successfully logged in using REVEL_SESSION cookie.")

        if use_local_session_cache and save_session_cache:
            save_cookie(self._session)

    def download_problem_list(self, contest: Contest) -> List[Problem]:
        resp = self._request(contest.get_problem_list_url())
        soup = BeautifulSoup(resp.text, "html.parser")
        if resp.status_code == 404:
            raise PageNotFoundError
        res = []
        for tag in soup.find('table').select('tr')[1::]:
            tag = tag.find("a")
            alphabet = tag.text
            problem_id = tag.get("href").split("/")[-1]
            res.append(Problem(contest, alphabet, problem_id))
        return res

    def download_problem_content(self, problem: Problem) -> ProblemContent:
        resp = self._request(problem.get_url())

        try:
            return ProblemContent.from_html(resp.text)
        except (InputFormatDetectionError, SampleDetectionError) as e:
            raise e

    def download_all_contests(self) -> List[Contest]:
        # アーカイブのページャから最終ページ番号を読み取り、全ページを
        # 決定的に走査する。従来の「前ページと同一なら終了」という判定は
        # 応答の揺らぎで早期終了することがあった。
        # コンテストへのリンクはアーカイブの table 内のみから抽出する。
        url_re = re.compile(r'"/contests/([A-Za-z0-9\'~+\-_]+)"')
        contest_ids = set()

        def scan_page(page_num: int) -> int:
            # 連続リクエストは 429 (Too Many Requests) を返すことがある。
            for attempt in range(5):
                resp = self._request(
                    "https://atcoder.jp/contests/archive?page={}&lang=ja".format(page_num))
                if resp.status_code == 429:
                    retry_after = resp.headers.get("Retry-After", "")
                    seconds = int(retry_after) if retry_after.isdigit() \
                        else 2 ** attempt
                    time.sleep(seconds)
                    continue
                soup = BeautifulSoup(resp.text, "html.parser")
                table = soup.find("table")
                if table is None:
                    raise PageNotFoundError(
                        "contest archive page {} has no table".format(
                            page_num))
                page_ids = set(url_re.findall(str(table)))
                page_ids.discard("archive")
                contest_ids.update(page_ids)
                page_numbers = [int(tag.text) for tag
                                in soup.select("ul.pagination a")
                                if tag.text.strip().isdigit()]
                return max(page_numbers) if page_numbers else page_num
            raise PageNotFoundError(
                "contest archive page {} kept returning 429".format(page_num))

        last_page = scan_page(1)
        for page_num in range(2, last_page + 1):
            scan_page(page_num)
        return [Contest(contest_id) for contest_id in sorted(contest_ids)]

    def submit_source_code(self, contest: Contest, problem: Problem, lang: Union[str, Language],
                           source: str) -> Submission:
        if isinstance(lang, str):
            warnings.warn(
                "Parameter lang as a str object is deprecated. "
                "Please use 'atcodertools.common.language.Language' object instead",
                UserWarning)
            lang_option_pattern = lang
        else:
            lang_option_pattern = lang.submission_lang_pattern

        resp = self._request(contest.get_submit_url())

        if "https://challenges.cloudflare.com" in resp.text:
            raise CaptchaError(
                "CAPTCHA detected. Cannot submit automatically. Please submit manually through the web interface.")

        soup = BeautifulSoup(resp.text, "html.parser")
        session_id = soup.find("input", attrs={"type": "hidden"}).get("value")
        task_select_area = soup.find(
            'select', attrs={"id": "select-task"})
        task_number = task_select_area.find(
            "option", text=re.compile('{} -'.format(problem.get_alphabet()))).get("value")
        language_select_area = soup.find(
            'select', attrs={"data-placeholder": "-"})
        language_number = language_select_area.find(
            "option", text=lang_option_pattern).get("value")
        postdata = {
            "csrf_token": session_id,
            "data.TaskScreenName": task_number,
            "data.LanguageId": language_number,
            "sourceCode": source
        }
        resp = self._request(
            contest.get_submit_url(),
            data=postdata,
            method='POST')

        return Submission.make_submissions_from(resp.text)[0]

    def download_submission_list(self, contest: Contest) -> List[Submission]:
        submissions = []
        page_num = 1
        while True:
            resp = self._request(contest.get_my_submissions_url(page_num))
            new_submissions = Submission.make_submissions_from(resp.text)
            if len(new_submissions) == 0:
                break
            submissions += new_submissions
            page_num += 1
        return submissions

    def _request(self, url: str, method='GET', **kwargs):
        if method == 'GET':
            response = self._session.get(url, **kwargs)
        elif method == 'POST':
            response = self._session.post(url, **kwargs)
        else:
            raise NotImplementedError
        response.encoding = response.apparent_encoding
        return response
