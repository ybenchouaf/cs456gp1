"""Exercise ordinary Secure Notes workflows on the pinned, disposable loopback instance."""

from getpass import getpass
import http.cookiejar
from http.cookies import SimpleCookie
import os
import re
import ssl
import time
import urllib.parse
import urllib.request

BASE = 'https://127.0.0.1:8000'
# The documented local Flask development server generates a fresh self-signed certificate.
context = ssl._create_unverified_context()


class CookieObservation(urllib.request.BaseHandler):
    handler_order = 400

    def __init__(self):
        self.headers = []

    def https_response(self, req, resp):
        self.headers.extend(resp.headers.get_all("Set-Cookie") or [])
        return resp


def client():
    recorder = CookieObservation()
    return urllib.request.build_opener(
        urllib.request.ProxyHandler({}),
        urllib.request.HTTPSHandler(context=context),
        urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()),
        recorder,
    ), recorder


def request(opener, url_path, fields=None):
    data = None if fields is None else urllib.parse.urlencode(fields).encode()
    with opener.open(BASE + url_path, data=data, timeout=3) as response:
        assert response.status == 200
        assert response.headers.get('Cache-Control') == 'no-store'
        return urllib.parse.urlsplit(response.url).path, response.read().decode()


def token(page):
    return re.search(r'name="csrf_token"\s+value="([a-f0-9]{64})"', page).group(1)


def main():
    standard, recorder = client()
    for i in range(30):
        try:
            path, page = request(standard, '/')
            break
        except OSError:
            if i == 29:
                raise
            time.sleep(.2)
    assert path == '/login' and 'Secure Notes' in page
    print('PASS HTTPS readiness and unauthenticated home redirect to the login page')

    user_password = os.environ.get('G48_DEMO_USER_PASSWORD') or getpass('Local G48 user1 demo password: ')
    path, page = request(standard, '/login', {'username': 'user1', 'password': user_password})
    assert path == '/' and 'Welcome, user1!' in page
    print('PASS standard account login returns the expected home page')
    login_cookie = SimpleCookie(recorder.headers[-1])['session_id']
    assert re.fullmatch(r'[a-f0-9]{64}', login_cookie.value)
    assert login_cookie['secure'] and login_cookie['httponly'] and login_cookie['samesite'] == 'Strict'
    print('PASS passive sign-in cookie inspection: 64 hex characters; Secure, HttpOnly, SameSite=Strict')

    path, page = request(standard, '/note/user1')
    assert path == '/note/user1' and "This is user1&#39;s private note." in page
    path, page = request(standard, '/note/user1/edit')
    assert path == '/note/user1/edit'
    path, page = request(standard, '/note/user1/edit', {
        'csrf_token': token(page), 'note': 'G48 local smoke check'})
    assert path == '/note/user1' and 'G48 local smoke check' in page
    print('PASS standard account views and saves its own note')

    path, page = request(standard, '/')
    path, page = request(standard, '/logout', {'csrf_token': token(page)})
    assert path == '/login'
    path, page = request(standard, '/')
    assert path == '/login'
    logout_cookie = SimpleCookie(recorder.headers[-1])['session_id']
    assert logout_cookie.value == '' and logout_cookie['max-age'] == '0'
    print('PASS ordinary logout expires the browser cookie (Max-Age=0) and redirects to login')

    admin, _ = client()
    admin_password = os.environ.get('G48_DEMO_ADMIN_PASSWORD') or getpass('Local G48 admin demo password: ')
    path, page = request(admin, '/login', {'username': 'admin', 'password': admin_password})
    assert path == '/' and 'Welcome, admin!' in page
    path, page = request(admin, '/admin')
    assert path == '/admin' and 'Registered Users' in page and all(name in page for name in ('user1', 'user2', 'admin'))
    print('PASS administrator logs in and opens the registered users dashboard')


if __name__ == "__main__":
    main()
