# FOREX SNIPER V7 RECALIBRE - FINAL
# + 5 patches resilience OANDA
# + Fix OANDA_URL vide (crash 'No host supplied')
# + Fix early-exit OANDA unreachable au démarrage
# + Fix shutdown 12:05 robuste
# + Fix dashboard raisons vides (buy_reason/sell_reason)
# + Fix logs muets pendant le scan
# + FIX : Détails techniques dans le diagnostic des rejets

import v20
import pandas as pd
import pytz
from datetime import datetime, timedelta
import time, csv, os, json, base64, requests, re, traceback, signal, math
from dotenv import load_dotenv
load_dotenv()
API_KEY = os.getenv('OANDA_API_KEY')
ACCOUNT_ID = os.getenv('OANDA_ACCOUNT_ID')
OANDA_URL = 'api-fxpractice.oanda.com'  # Fixed demo host, never read from environment
TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
TELEGRAM_CHAT_ID = os.getenv('TELEGRAM_CHAT_ID')
FINNHUB_API_KEY = os.getenv('FINNHUB_API_KEY')
GH_PAT = os.getenv('GH_PAT')
ALPHA_VANTAGE_API_KEY = os.getenv('ALPHA_VANTAGE_API_KEY')
PAIRS = ['EUR_USD', 'GBP_USD']
RISK_PULLBACK = 0.50
RISK_BREAKOUT = 0.35
RISK_PINBAR = 0.55
RISK_INSIDE_BAR = 0.45
RISK_SUPPORT_RESISTANCE = 0.5
RISK_MOMENTUM_CONTINU = 0.4
RISK_ENGULFING = 0.6
RISK_ORB = 0.5
RISK_TREND_BREAKOUT = 0.3
RISK_COUNTER_TREND_BREAKOUT = 0.25
RISK_DOUBLE_TOP = 0.35
RISK_DOUBLE_BOTTOM = 0.35
DAILY_LOSS_LIMIT_PERCENT = 2.0
TRADING_HOURS_START = 7
TRADING_HOURS_END = 12
BOT_SHUTDOWN_HOUR = 17
BOT_SHUTDOWN_MINUTE = 5
SHUTDOWN_1205_HOUR = 12
SHUTDOWN_1205_MINUTE = 5
RELAY_TAKEOVER_HOUR = 12
RELAY_TAKEOVER_MINUTE = 31
Forced_CLOSE_START_HOUR = 16
Forced_CLOSE_START_MINUTE = 55
Forced_CLOSE_END_MINUTE = 57
SHUTDOWN_1705_HOUR = 17
SHUTDOWN_1705_MINUTE = 5
TIMEZONE = 'America/Toronto'
MAX_TRADES_PER_DAY = 3
MAX_COUNTER_TREND_PER_DAY = 1
MIN_MINUTES_BETWEEN_TRADES = 15
ATR_PERIOD = 14
ADX_PERIOD = 10
EXECUTION_GRANULARITY = 'H1'
REGIME_GRANULARITY = 'H1'
EXECUTION_CANDLES = 300
REGIME_CANDLES = 300
BREAKOUT_LOOKBACK = 12
BREAKOUT_BUFFER_ATR = 0.1
MIN_SL_PIPS = 8
MAX_SL_PIPS = 45
MIN_SL_PIPS_PINBAR = 8
MAX_SL_PIPS_PINBAR = 30
MAX_SL_PIPS_BREAKOUT = 38
MAX_SL_PIPS_ENGULFING = 45
MAX_SL_PIPS_ORB = 45
MAX_SL_PIPS_DEFAULT = 35
NEWS_BLOCK_PRE_MINUTES = 7
NEWS_BLOCK_POST_MINUTES = 10
NEWS_RELEVANT_CURRENCIES = ['EUR', 'GBP', 'USD']
NEWS_IMPACT_ORDER = ['HIGH', 'MEDIUM', 'LOW']
NEWS_IMPACT_FACTORS = {'HIGH': 0.25, 'MEDIUM': 0.5, 'LOW': 0.75}
NEWS_CURRENCY_PAIRS = {'EUR': ['EUR_USD'], 'GBP': ['GBP_USD'], 'USD': ['EUR_USD', 'GBP_USD']}
NEWS_SESSION_END_HOUR = 16
NEWS_SESSION_END_MINUTE = 55
NEWS_STARTUP_TITLE = 'Today Upcoming Forex news'
_NEWS_EUR_OTHER_COUNTRIES = ['spanish', 'italian', 'belgian', 'dutch', 'portuguese', 'austrian', 'irish', 'greek', 'finnish']
SETUP_SCORE_THRESHOLDS = {'ORB': 60, 'Support': 58, 'Resistance': 58, 'Pin Bar': 55, 'Engulfing': 60, 'Inside Bar': 60, 'Breakout': 62, 'Trend Breakout': 62, 'Counter Trend Breakout': 68, 'Double Top': 65, 'Double Bottom': 65, 'Pullback': 60, 'Momentum': 65}
SETUP_PRIORITY = ['ORB', 'Support', 'Resistance', 'Pin Bar', 'Engulfing', 'Inside Bar', 'Breakout', 'Trend Breakout', 'Counter Trend Breakout', 'Double Top', 'Double Bottom', 'Pullback', 'Momentum']
SETUP_PRIORITY_INDEX = {}
for _idx, _name in enumerate(SETUP_PRIORITY):
    SETUP_PRIORITY_INDEX[_name] = _idx
ORB_MIN_PIPS = 10
ORB_MAX_PIPS = 38
ORB_STOP_BUFFER_PIPS = 1.0  # Stop is placed beyond the opposite ORB boundary.
PINBAR_MIN_WICK_RATIO = 2.5
PINBAR_MAX_BODY_RATIO = 0.35
PINBAR_MIN_RANGE_ATR = 0.6
ENGULFING_MIN_BODY_RATIO = 0.5
ENGULFING_MIN_RANGE_ATR = 0.8
INSIDE_MOTHER_MIN_RANGE_ATR = 0.8
INSIDE_MAX_BODY_RATIO = 0.5
INSIDE_MAX_RANGE_RATIO = 0.7
INSIDE_BREAKOUT_WINDOW = 3
SR_LOOKBACK = 50
SR_MIN_TOUCHES = 1
SR_MIN_GAP_BARS = 3
SR_TOLERANCE_PIPS = 2.0
RSI_GENERAL_MIN = 25.0
RSI_GENERAL_MAX = 75.0
H1_EXCEPTION_ADX_MIN = 25.0
MOMENTUM_MIN_BODY_RATIO = 0.45
MOMENTUM_ADX_MIN = 22
TREND_BREAKOUT_LOOKBACK = 20
TREND_BREAKOUT_ADX_MIN = 28
TREND_BREAKOUT_MIN_BODY_RATIO = 0.45
COUNTER_TREND_LOOKBACK = 20
COUNTER_TREND_ADX_MIN = 20
COUNTER_TREND_MIN_BODY_RATIO = 0.45
PULLBACK_MAX_DIST_EMA_ATR = 0.3
DOUBLE_PATTERN_LOOKBACK = 40
DOUBLE_PATTERN_MIN_SEPARATION_BARS = 5
DOUBLE_PATTERN_TOLERANCE_PIPS = 2.0
DOUBLE_PATTERN_TOLERANCE_ATR = 0.15
DOUBLE_PATTERN_MIN_HEIGHT_ATR = 0.8
DOUBLE_PATTERN_MIN_BODY_RATIO = 0.40
DOUBLE_PATTERN_BREAK_BUFFER_ATR = 0.05
DOUBLE_PATTERN_SL_BUFFER_PIPS = 2.0
DOUBLE_PATTERN_MIN_RR = 1.3
DOUBLE_PATTERN_MAX_RR = 2.5
DOUBLE_PATTERN_MAX_SECOND_AGE_BARS = 15
NEWS_DOWNSIZE_CONFIG = {
    'EUR': {
        'HIGH': [
            {'label': 'ECB Rate Decision / Press Conference', 'keywords': ['main refinancing rate', 'deposit facility rate', 'ecb interest rate decision', 'ecb rate decision', 'ecb press conference', 'monetary policy statement'], 'exclude': []},
            {'label': 'Eurozone / Germany CPI', 'keywords': ['cpi'], 'exclude': ['french'] + _NEWS_EUR_OTHER_COUNTRIES},
            {'label': 'Eurozone / Germany GDP', 'keywords': ['gdp'], 'exclude': ['price index', 'deflator', 'french'] + _NEWS_EUR_OTHER_COUNTRIES},
        ],
        'MEDIUM': [
            {'label': 'Eurozone / Germany / France Manufacturing / Services PMI', 'keywords': ['manufacturing pmi', 'services pmi'], 'exclude': _NEWS_EUR_OTHER_COUNTRIES},
            {'label': 'Eurozone PPI', 'keywords': ['ppi'], 'exclude': ['german', 'french'] + _NEWS_EUR_OTHER_COUNTRIES},
            {'label': 'Eurozone Unemployment Rate', 'keywords': ['unemployment rate'], 'exclude': ['german', 'french'] + _NEWS_EUR_OTHER_COUNTRIES},
            {'label': 'ECB President Lagarde / ECB Member Speech', 'keywords': ['lagarde', 'ecb president', 'ecb vice president', 'ecb executive board', 'ecb governing council', 'ecb board member', 'ecb member'], 'exclude': []},
        ],
        'LOW': [
            {'label': 'Eurozone Retail Sales', 'keywords': ['retail sales'], 'exclude': ['german', 'french'] + _NEWS_EUR_OTHER_COUNTRIES},
            {'label': 'Germany Industrial Production', 'keywords': ['german industrial production'], 'exclude': []},
        ],
    },
    'GBP': {
        'HIGH': [
            {'label': 'BoE Rate Decision / MPC Minutes / Votes', 'keywords': ['bank rate', 'mpc', 'monetary policy summary', 'monetary policy report', 'boe press conference'], 'exclude': ['speaks', 'member', 'testifies', 'hearings']},
            {'label': 'UK CPI / Core CPI', 'keywords': ['cpi'], 'exclude': []},
            {'label': 'UK GDP', 'keywords': ['gdp'], 'exclude': ['price index', 'deflator', 'per capita']},
            {'label': 'UK Employment (Unemployment / Wages / Claimant Count)', 'keywords': ['claimant count', 'average earnings', 'unemployment rate', 'employment change'], 'exclude': []},
        ],
        'MEDIUM': [
            {'label': 'UK Manufacturing / Services PMI', 'keywords': ['manufacturing pmi', 'services pmi'], 'exclude': []},
            {'label': 'UK Retail Sales', 'keywords': ['retail sales'], 'exclude': []},
            {'label': 'BoE Governor Bailey / MPC Member Speech', 'keywords': ['bailey', 'mpc member', 'boe gov', 'boe deputy', 'boe member'], 'exclude': []},
        ],
        'LOW': [
            {'label': 'UK PPI', 'keywords': ['ppi'], 'exclude': []},
            {'label': 'UK Industrial / Manufacturing Production', 'keywords': ['industrial production', 'manufacturing production'], 'exclude': []},
        ],
    },
    'USD': {
        'HIGH': [
            {'label': 'FOMC Rate Decision / Powell Press Conference', 'keywords': ['federal funds rate', 'fomc statement', 'fomc press conference', 'fomc economic projections'], 'exclude': []},
            {'label': 'NFP / Unemployment Rate / Average Hourly Earnings', 'keywords': ['non-farm employment change', 'non-farm payrolls', 'nonfarm payrolls', 'nfp', 'unemployment rate', 'average hourly earnings'], 'exclude': ['adp']},
            {'label': 'US CPI / Core CPI', 'keywords': ['cpi'], 'exclude': []},
            {'label': 'US PCE', 'keywords': ['pce'], 'exclude': []},
            {'label': 'US GDP', 'keywords': ['gdp'], 'exclude': ['price index', 'deflator']},
            {'label': 'ISM Manufacturing / Services PMI', 'keywords': ['ism manufacturing', 'ism services', 'ism non-manufacturing'], 'exclude': []},
        ],
        'MEDIUM': [
            {'label': 'ADP Employment', 'keywords': ['adp'], 'exclude': []},
            {'label': 'JOLTS Job Openings', 'keywords': ['jolts'], 'exclude': []},
            {'label': 'US Retail Sales', 'keywords': ['retail sales'], 'exclude': []},
            {'label': 'US PPI', 'keywords': ['ppi'], 'exclude': []},
            {'label': 'Weekly Unemployment Claims', 'keywords': ['unemployment claims', 'jobless claims'], 'exclude': []},
            {'label': 'US Manufacturing / Services PMI', 'keywords': ['manufacturing pmi', 'services pmi'], 'exclude': []},
            {'label': 'Fed Chair Powell / Fed Member Speech', 'keywords': ['powell', 'fomc member', 'fed chair', 'fed gov', 'fed vice chair'], 'exclude': []},
        ],
        'LOW': [
            {'label': 'US Consumer Confidence (CB / Michigan)', 'keywords': ['consumer confidence', 'consumer sentiment'], 'exclude': []},
            {'label': 'US Durable Goods Orders', 'keywords': ['durable goods'], 'exclude': []},
        ],
    },
}
USE_MACD_FILTER = True
MACD_FAST = 5
MACD_SLOW = 13
MACD_SIGNAL = 9
MACD_TOLERANCE = 0.0001
USE_VOLUME_FILTER = False
TP1_R_MULT = 0.75
TP_PARTIAL_RATIO = 0.33
TRAILING_SL_MULT = 1.0
EARLY_SECURE_R = 0.70
EARLY_SECURE_BE_OFFSET_PIPS = 2.0
EARLY_WIDEN_R = 1.0
EARLY_WIDEN_ATR_MULT = 1.0
TRAILING_ATR_MULT = 1.0
TRAILING_MIN_PIPS = 12.0
TRAILING_MAX_PIPS = 14.0
STAGNATION_MINUTES = 60
TP2_WIDEN_TRIGGER = 0.9
TP2_WIDEN_FACTOR = 1.5
TP2_WIDEN_SETUPS = {'Momentum', 'Breakout', 'ORB', 'Trend Breakout'}
TP2_LOCK_TRIGGER_PIPS = 8.0
TIME_LOCK_WINDOW_START_H = 11
TIME_LOCK_WINDOW_START_M = 5
TIME_LOCK_WINDOW_END_H = 12
TIME_LOCK_WINDOW_END_M = 30
TIME_LOCK_MIN_TRADE_AGE_MIN = 75
TIME_LOCK_PEAK_MIN_FRACTION = 0.6
TIME_LOCK_PEAK_MAX_FRACTION = 0.85
TIME_LOCK_RETRACE_MIN = 0.3
TIME_LOCK_CLOSE_PCT = 0.67
TIME_LOCK_SL_OFFSET_PIPS = 2.0
REGIME_ADVERSE_MIN_SIGNALS = 3
REGIME_ADVERSE_MIN_PEAK_FRACTION = 0.4
REGIME_ADVERSE_CLOSE_PCT = 0.67
REGIME_ADVERSE_SL_OFFSET_PIPS = 2.0
REGIME_CONFIRM_BARS = 2
CHECKPOINT_AFTER_MINUTES = 60
ORB_CUTOFF_HOUR = 11
TIME_LOCK_LATE_WINDOW_END_H = 13
TIME_LOCK_LATE_WINDOW_END_M = 30
SLIPPAGE_ATR_FACTOR = 0.4
SLIPPAGE_MIN_PIPS = 2.0
NEWS_CLOSE_BEFORE_MINUTES = 5
NEWS_CHECK_FUTURE_HOURS = 24
BE_TOLERANCE_PIPS = 0.5
PAIR_CONFIG = {'EUR_USD': {'MAX_SPREAD_PIPS': 2.5, 'ADX_THRESHOLD': 16, 'ATR_MULTIPLIER': 2.0}, 'GBP_USD': {'MAX_SPREAD_PIPS': 3.0, 'ADX_THRESHOLD': 13, 'ATR_MULTIPLIER': 2.0}}
SETUP_RR = {'pullback': 1.5, 'engulfing': 1.8, 'pinbar': 2.0, 'insidebar': 2.0, 'sr': 2.0, 'momentum': 2.2, 'orb': 2.5, 'breakout': 2.5, 'trendbreakout': 3.0, 'countertrendbreakout': 2.0, 'doubletop': 2.0, 'doublebottom': 2.0}
SETUP_MAX_SL_PIPS = {'Pin Bar': 30, 'Breakout': 38, 'Engulfing': 45, 'ORB': 45, 'Inside Bar': 35, 'Support': 35, 'Resistance': 35, 'Momentum': 35, 'Trend Breakout': 35, 'Counter Trend Breakout': 35, 'Double Top': 35, 'Double Bottom': 35, 'Pullback': 35}
GITHUB_PUSH_MIN_INTERVAL = 60
CANDLE_CACHE_TTL_SECONDS = 120
GITHUB_MAX_PUSH_ATTEMPTS = 3
LIVE_LOG_FILE = 'live_log.md'
LIVE_LOG_MAX_LINES = 400
_live_log_buffer = []
_last_live_push = None
LIVE_LOG_PUSH_INTERVAL = 60

# OANDA v20 uses poll_timeout for ordinary REST requests (not `timeout`).
# The SDK passes this value directly to requests.Session.request(timeout=...).
OANDA_POLL_TIMEOUT_SECONDS = 8
try:
    ctx = v20.Context(
        OANDA_URL,
        token=API_KEY,
        poll_timeout=OANDA_POLL_TIMEOUT_SECONDS
    )
except TypeError:
    # Compatibility path for older SDK builds that expose the setter instead.
    ctx = v20.Context(OANDA_URL, token=API_KEY)
    _poll_timeout_setter = getattr(ctx, 'set_poll_timeout', None)
    if callable(_poll_timeout_setter):
        _poll_timeout_setter(OANDA_POLL_TIMEOUT_SECONDS)
    elif hasattr(ctx, 'poll_timeout'):
        ctx.poll_timeout = OANDA_POLL_TIMEOUT_SECONDS
    else:
        raise RuntimeError(
            'Installed OANDA v20 SDK cannot configure poll_timeout; refusing to run with an unknown HTTP timeout'
        )

_effective_poll_timeout = getattr(ctx, 'poll_timeout', None)
try:
    _timeout_verified = _effective_poll_timeout is not None and float(_effective_poll_timeout) == float(OANDA_POLL_TIMEOUT_SECONDS)
except (TypeError, ValueError):
    _timeout_verified = False
if not _timeout_verified:
    print(f'⚠ OANDA SDK does not expose the configured poll_timeout for verification (expected {OANDA_POLL_TIMEOUT_SECONDS}s, observed {_effective_poll_timeout!r}); constructor/setter configuration remains in effect.')
else:
    print(f'✅ OANDA v20 REST poll_timeout verified: {_effective_poll_timeout}s')

trades_today = 0
last_trade_date = None
last_close_time = None
news_cache = {'time': None, 'events': []}
tz = pytz.timezone(TIMEZONE)
active_trade = None
news_sentiment_filter = {}
orb_range = {'high': None, 'low': None, 'recorded': False, 'date': None}
spread_history = {pair: [] for pair in PAIRS}
SPREAD_WINDOW = 5
closed_trades_today = []
rejected_signals = []
late_shutdown_required = False
Forced_close_happened = False
trade_opened_during_window_today = False
daily_start_balance = None
_current_blocked_pairs = []
_current_active_pairs = []
_current_news_event = None
_current_news_pause_events = []
CLOSED_TRADES_FILE = 'closed_trades.json'
REJECTED_FILE = 'rejected_signals.json'
PAUSE_FILE = 'pause_state.json'
STATUS_FILE = 'status.json'
BOT_STATUS = 'running'
_last_status_data = None
_last_status_push_time = None
_last_rejected_data = None
_last_rejected_push_time = None
_last_closed_trades_data = None
_candle_cache = {}
_last_news_block_message_sent = False
_last_news_pause_event = None
_news_pause_notifications_sent = set()
_news_pause_lift_notifications_sent = set()
_last_reminder_minute = None
_critical_alert_sent = False
_regime_adverse_streak = 0
_news_kept_logged = set()
_last_news_block_event_key = None

_oanda_consecutive_failures = 0
_last_oanda_order_alert_at = {}
_execution_uncertain = False
_oanda_api_down_until = None
OANDA_CIRCUIT_BREAKER_THRESHOLD = 3
OANDA_CIRCUIT_BREAKER_COOLDOWN_SECONDS = 300

def _oanda_is_down():
    global _oanda_api_down_until
    if _oanda_api_down_until is None:
        return False
    if datetime.now(tz).timestamp() >= _oanda_api_down_until:
        _oanda_api_down_until = None
        print('✅ OANDA circuit breaker CLOSED — resuming calls')
        try:
            live_log('✅ OANDA circuit breaker reset — calls resumed', force=True)
        except Exception:
            pass
        return False
    return True

def _oanda_mark_failure():
    global _oanda_consecutive_failures, _oanda_api_down_until
    _oanda_consecutive_failures += 1
    if _oanda_consecutive_failures >= OANDA_CIRCUIT_BREAKER_THRESHOLD:
        _oanda_api_down_until = datetime.now(tz).timestamp() + OANDA_CIRCUIT_BREAKER_COOLDOWN_SECONDS
        msg = f'🛑 OANDA unreachable — circuit breaker ON for {OANDA_CIRCUIT_BREAKER_COOLDOWN_SECONDS // 60} min ({_oanda_consecutive_failures} consecutive failures)'
        print(msg)
        try:
            live_log(msg, force=True)
            send_telegram_message(f'🛑 <b>OANDA unreachable</b>\nBot paused for {OANDA_CIRCUIT_BREAKER_COOLDOWN_SECONDS // 60} min.\nConsecutive failures: {_oanda_consecutive_failures}')
        except Exception:
            pass

def _oanda_mark_success():
    global _oanda_consecutive_failures, _oanda_api_down_until
    if _oanda_consecutive_failures > 0:
        print(f'✅ OANDA recovered after {_oanda_consecutive_failures} failure(s)')
    _oanda_consecutive_failures = 0
    _oanda_api_down_until = None

def _oanda_headers():
    return {'Authorization': f'Bearer {API_KEY}', 'Content-Type': 'application/json'}

def _oanda_http_retry(method, url, json_body=None, max_attempts=3):
    if _oanda_is_down():
        raise Exception('OANDA circuit breaker OPEN — skipping raw HTTP call')
    last_err = None
    for i in range(max_attempts):
        try:
            r = requests.request(method, url, headers=_oanda_headers(), json=json_body, timeout=8)
            if r.status_code in (200, 201, 400, 404):
                _oanda_mark_success()
                return r
            if r.status_code == 401:
                _oanda_mark_failure()
                print('🚨 OANDA HTTP 401 — authentication rejected; retry aborted.')
                return r
            if r.status_code == 429:
                retry_after = r.headers.get('Retry-After')
                try:
                    delay = max(1.0, min(float(retry_after), 60.0)) if retry_after else 3.0 * (i + 1)
                except (TypeError, ValueError):
                    delay = 3.0 * (i + 1)
                print(f'⚠ OANDA HTTP 429 — rate limited; waiting {delay:.1f}s (Retry-After={retry_after!r}).')
                if i < max_attempts - 1:
                    time.sleep(delay)
                continue
            print(f'⚠ HTTP {r.status_code}: {r.text[:200]}')
        except Exception as e:
            last_err = e
            print(f'HTTP attempt {i + 1}/{max_attempts} failed: {e}')
        if i < max_attempts - 1:
            time.sleep(3 * (i + 1))
    _oanda_mark_failure()
    return None

def _oanda_update_trade_order(trade_id, payload, label='trade order update'):
    """Return True only when OANDA confirms the trade-order modification."""
    url = f'https://{OANDA_URL}/v3/accounts/{ACCOUNT_ID}/trades/{trade_id}/orders'
    resp = _oanda_http_retry('PUT', url, payload)
    if resp is None or getattr(resp, 'status_code', None) != 200:
        status = getattr(resp, 'status_code', None) if resp is not None else 'no response'
        body = getattr(resp, 'text', '')[:500] if resp is not None else ''
        print(f'❌ OANDA {label} not confirmed (HTTP {status}): {body}')
        return False
    return True




def _oanda_create_trailing_stop_order(trade_id, distance, label='ATR Trailing Stop Loss'):
    """Create a genuine server-side OANDA TRAILING_STOP_LOSS order on an open trade."""
    try:
        distance = float(distance)
        if not (distance > 0 and math.isfinite(distance)):
            raise ValueError(f'Invalid trailing distance: {distance}')
        url = f'https://{OANDA_URL}/v3/accounts/{ACCOUNT_ID}/orders'
        payload = {
            'order': {
                'type': 'TRAILING_STOP_LOSS',
                'tradeID': str(trade_id),
                'distance': f'{distance:.5f}',
                'timeInForce': 'GTC'
            }
        }
        resp = _oanda_http_retry('POST', url, payload)
        status = getattr(resp, 'status_code', None) if resp is not None else None
        if status not in (200, 201):
            body = getattr(resp, 'text', '')[:700] if resp is not None else 'No response'
            print(f'❌ OANDA {label} creation not confirmed (HTTP {status}): {body}')
            return (False, None)
        try:
            data = resp.json() or {}
        except Exception:
            data = {}
        create_tx = data.get('orderCreateTransaction') or {}
        order_id = create_tx.get('id') if isinstance(create_tx, dict) else None
        if not order_id:
            print(f'❌ OANDA {label}: HTTP {status} but no orderCreateTransaction.id; response={getattr(resp, "text", "")[:700]}')
            return (False, None)
        return (True, str(order_id))
    except Exception as e:
        print(f'❌ OANDA {label} creation failed: {type(e).__name__}: {e}')
        return (False, None)


def _get_existing_trailing_stop(trade_json):
    """Return an existing pending OANDA trailing-stop order, if present."""
    if not isinstance(trade_json, dict):
        return None
    order = trade_json.get('trailingStopLossOrder')
    if not isinstance(order, dict):
        return None
    if str(order.get('state', '')).upper() != 'PENDING':
        return None
    return order

def _extract_attr(obj, key, default=None):
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)

def _github_put_with_retry(url, headers, content_b64, message, max_attempts=GITHUB_MAX_PUSH_ATTEMPTS):
    for attempt in range(max_attempts):
        try:
            resp = requests.get(url, headers=headers, timeout=10)
            sha = resp.json().get('sha') if resp.status_code == 200 else None
            payload = {'message': message, 'content': content_b64, 'branch': 'main'}
            if sha:
                payload['sha'] = sha
            put_resp = requests.put(url, headers=headers, json=payload, timeout=10)
            if put_resp.status_code in (200, 201):
                return put_resp.status_code
            if put_resp.status_code == 409 and attempt < max_attempts - 1:
                time.sleep(2)
                continue
            return put_resp.status_code
        except Exception as e:
            print(f'Error GitHub PUT {attempt + 1}: {e}')
            if attempt < max_attempts - 1:
                time.sleep(2)
                continue
            return None
    return None

def push_file_to_github(local_path, remote_path):
    if not GH_PAT:
        return False
    try:
        with open(local_path, 'r') as f:
            content = base64.b64encode(f.read().encode()).decode()
        url = f"https://api.github.com/repos/{os.getenv('GITHUB_REPOSITORY')}/contents/{remote_path}"
        headers = {'Authorization': f'token {GH_PAT}', 'Accept': 'application/vnd.github.v3+json', 'Cache-Control': 'no-cache'}
        status = _github_put_with_retry(url, headers, content, f'Update {remote_path}')
        print(f'Push {remote_path} succeeded' if status in (200, 201) else f'Push {remote_path} failed: {status}')
        return status in (200, 201)
    except Exception as e:
        print(f'Error pushing {remote_path}: {e}')
        return False

def live_log(msg, force=False):
    global _last_live_push
    ts = datetime.now(tz).strftime('%H:%M:%S')
    line = f'- `{ts}` {msg}'
    print(line)
    _live_log_buffer.append(line)
    if len(_live_log_buffer) > LIVE_LOG_MAX_LINES:
        _live_log_buffer.pop(0)
    now = datetime.now(tz)
    if not force and _last_live_push is not None and ((now - _last_live_push).total_seconds() < LIVE_LOG_PUSH_INTERVAL):
        return
    if not GH_PAT:
        return
    try:
        header = f"# Live Log - Forex Sniper\n\nSession of {now.strftime('%Y-%m-%d')} - Updated {now.strftime('%H:%M:%S')} ET - Bot: {BOT_STATUS}\n\n"
        if active_trade:
            header += f"**Active trade:** {active_trade.get('pair')} {active_trade.get('direction')} @ {active_trade.get('entry_price')} - Phase {active_trade.get('phase', 0)} - Peak {active_trade.get('peak_profit_pips', 0):.1f}p\n\n"
        body = header + '\n'.join(_live_log_buffer) + '\n'
        with open(LIVE_LOG_FILE, 'w') as f:
            f.write(body)
        url = f"https://api.github.com/repos/{os.getenv('GITHUB_REPOSITORY')}/contents/{LIVE_LOG_FILE}"
        headers = {'Authorization': f'token {GH_PAT}', 'Accept': 'application/vnd.github.v3+json', 'Cache-Control': 'no-cache'}
        status = _github_put_with_retry(url, headers, base64.b64encode(body.encode()).decode(), 'Live log update')
        if status in (200, 201):
            _last_live_push = now
    except Exception as e:
        print(f'live_log push failed: {e}')

def fetch_position_pnl_from_oanda(instrument):
    try:
        resp = retry_api_call(ctx.position.get, ACCOUNT_ID, instrument)
        body = getattr(resp, 'body', None)
        if body is None:
            return None
        pos = _extract_attr(body, 'position', None)
        if pos is None:
            return None
        pl_raw = _extract_attr(pos, 'unrealizedPL', None)
        if pl_raw is not None:
            try:
                return float(pl_raw)
            except Exception:
                pass
        total = 0.0
        for side_name in ('long', 'short'):
            side = _extract_attr(pos, side_name, None)
            if side is None:
                continue
            side_pl = _extract_attr(side, 'unrealizedPL', None)
            if side_pl is not None:
                try:
                    total += float(side_pl)
                except Exception:
                    pass
        return total if total != 0.0 else None
    except Exception as e:
        print(f'fetch_position_pnl failed: {e}')
        return None

def fetch_trade_raw(trade_id):
    url = f'https://{OANDA_URL}/v3/accounts/{ACCOUNT_ID}/trades/{trade_id}'
    r = _oanda_http_retry('GET', url)
    if r is None or r.status_code != 200:
        return None
    try:
        return r.json().get('trade')
    except Exception as e:
        print(f'Could not parse trade JSON: {e}')
        return None

def extract_sl_from_trade_json(trade_json):
    if not trade_json:
        return (None, None)
    trailing = trade_json.get('trailingStopLossOrder')
    if trailing:
        tsv = trailing.get('trailingStopValue')
        if tsv is not None:
            try:
                return (float(tsv), 'trailing_stop_value')
            except Exception:
                pass
        pr = trailing.get('price')
        if pr is not None:
            try:
                return (float(pr), 'trailing_price')
            except Exception:
                pass
    sl = trade_json.get('stopLossOrder')
    if sl:
        pr = sl.get('price')
        if pr is not None:
            try:
                return (float(pr), 'fixed_sl')
            except Exception:
                pass
    return (None, None)

def fetch_closing_fills(trade_id):
    """Return closing info for a fully closed OANDA trade.

    The transactions list endpoint returns page URLs, not transactions,
    so it can never confirm a close. Read the trade itself instead:
    state CLOSED plus averageClosePrice / closeTime / realizedPL are
    authoritative. One synthetic fill covering all initial units at the
    weighted average close price preserves the existing close maths
    (weighted exit, total price-based P&L, R multiple).
    """
    fills = []
    try:
        resp = retry_api_call(ctx.trade.get, ACCOUNT_ID, str(trade_id))
    except Exception as e:
        print(f'fetch_closing_fills: {e}')
        return fills
    trade_obj = _extract_attr(resp.body, 'trade', None)
    if trade_obj is None:
        return fills
    state = str(_extract_attr(trade_obj, 'state', '') or '')
    if state != 'CLOSED':
        return fills
    try:
        initial_units = abs(int(float(_extract_attr(trade_obj, 'initialUnits', 0) or 0)))
        close_price = float(_extract_attr(trade_obj, 'averageClosePrice', 0) or 0)
    except Exception:
        return fills
    if initial_units <= 0 or close_price <= 0:
        return fills
    close_time = str(_extract_attr(trade_obj, 'closeTime', '') or '')
    reason = 'MARKET_ORDER'
    order_reasons = [
        ('trailingStopLossOrder', 'TRAILING_STOP_LOSS_ORDER'),
        ('stopLossOrder', 'STOP_LOSS_ORDER'),
        ('takeProfitOrder', 'TAKE_PROFIT_ORDER'),
    ]
    for order_field, order_reason in order_reasons:
        attached_order = _extract_attr(trade_obj, order_field, None)
        if attached_order is None:
            continue
        order_state = str(_extract_attr(attached_order, 'state', '') or '')
        if order_state == 'FILLED':
            reason = order_reason
            break
    fills.append({
        'units': initial_units,
        'price': close_price,
        'time': close_time,
        'reason': reason,
        'transaction_id': '',
    })
    return fills

def fetch_oanda_trade_live_metrics(trade_id):
    """Fetch authoritative live P&L and remaining units for one OANDA trade.

    OANDA's trade.unrealizedPL is expressed in the account's home currency and
    already reflects partial closes. Never replace a failed lookup with zero.
    """
    try:
        resp = retry_api_call(ctx.trade.get, ACCOUNT_ID, str(trade_id))
        trade_obj = _extract_attr(resp.body, 'trade', None)
        if trade_obj is None:
            return None
        pnl_raw = _extract_attr(trade_obj, 'unrealizedPL', None)
        units_raw = _extract_attr(trade_obj, 'currentUnits', None)
        if pnl_raw is None or units_raw is None:
            return None
        return {
            'unrealized_pl': float(pnl_raw),
            'current_units': abs(int(float(units_raw))),
        }
    except Exception as e:
        print(f'OANDA live trade metrics failed for {trade_id}: {e}')
        return None

def get_oanda_unrealized_pl_cad(trade_id):
    """Legacy compatibility wrapper for Telegram/close paths expecting a float."""
    metrics = fetch_oanda_trade_live_metrics(trade_id)
    return metrics['unrealized_pl'] if metrics is not None else 0.0

def get_oanda_realized_pl_cad(trade_id):
    """Total realized P&L of the trade, in account currency (CAD).

    Read trade.realizedPL directly; the transactions list endpoint
    returns page URLs, not transactions.
    """
    try:
        resp = retry_api_call(ctx.trade.get, ACCOUNT_ID, str(trade_id))
    except Exception as e:
        print(f'OANDA realizedPL failed: {e}')
        return None
    trade_obj = _extract_attr(resp.body, 'trade', None)
    if trade_obj is None:
        return None
    realized_raw = _extract_attr(trade_obj, 'realizedPL', None)
    if realized_raw is None:
        return None
    try:
        return float(realized_raw)
    except Exception:
        return None

def get_pause_until():
    if os.path.exists(PAUSE_FILE):
        with open(PAUSE_FILE, 'r') as f:
            return json.load(f).get('pause_until', 0)
    return 0

def set_pause_until(timestamp):
    with open(PAUSE_FILE, 'w') as f:
        json.dump({'pause_until': timestamp}, f)
    push_file_to_github(PAUSE_FILE, PAUSE_FILE)

def _news_localize(dt):
    if dt is None:
        return datetime.now(tz)
    if dt.tzinfo is None:
        return tz.localize(dt)
    return dt.astimezone(tz)

def _news_keyword_matches(title_lower, keyword):
    pattern = r'(?<![a-z0-9])' + re.escape(keyword.lower()) + r'(?![a-z0-9])'
    if re.search(pattern, title_lower):
        return True
    return False

def classify_news_event(currency, raw_title):
    currency = str(currency or '').upper()
    if currency not in NEWS_DOWNSIZE_CONFIG:
        return None
    title_lower = str(raw_title or '').lower()
    if not title_lower:
        return None
    for impact in NEWS_IMPACT_ORDER:
        for entry in NEWS_DOWNSIZE_CONFIG[currency].get(impact, []):
            excluded = False
            for ex_kw in entry.get('exclude', []):
                if _news_keyword_matches(title_lower, ex_kw):
                    excluded = True
                    break
            if excluded:
                continue
            for kw in entry['keywords']:
                if _news_keyword_matches(title_lower, kw):
                    return (impact, entry['label'])
    return None

def get_affected_pairs(event_currency):
    if isinstance(event_currency, dict):
        event_currency = event_currency.get('currency')
    currency = str(event_currency or '').upper()
    pairs_for_currency = NEWS_CURRENCY_PAIRS.get(currency, [])
    return [p for p in PAIRS if p in pairs_for_currency]

def _deduplicate_news_events(events, tolerance_minutes=3):
    """Merge duplicate calendar entries returned by different providers.

    Providers can report the same economic release with slightly different
    scheduled timestamps (for example 08:15 versus 08:16). Treat entries as
    the same release when currency and normalized event label match and their
    times are within the tolerance. The earliest reported time is retained so
    every downstream consumer uses one consistent event and pause window.
    """
    ordered = sorted(events or [], key=lambda item: item['time'])
    deduplicated = []
    for event in ordered:
        event_currency = str(event.get('currency', '')).upper().strip()
        event_label = re.sub(r'\s+', ' ', str(event.get('title', '')).strip().lower())
        duplicate = None
        for existing in reversed(deduplicated):
            if existing['time'].date() != event['time'].date():
                break
            if (str(existing.get('currency', '')).upper().strip() == event_currency
                    and re.sub(r'\s+', ' ', str(existing.get('title', '')).strip().lower()) == event_label
                    and abs((event['time'] - existing['time']).total_seconds()) <= tolerance_minutes * 60):
                duplicate = existing
                break
        if duplicate is None:
            deduplicated.append(dict(event))
        else:
            # Keep the earliest time and retain all affected pairs. The event
            # is represented only once in cache, startup notices and pause logic.
            if event['time'] < duplicate['time']:
                duplicate['time'] = event['time']
            duplicate['pairs'] = sorted(set(duplicate.get('pairs', [])) | set(event.get('pairs', [])))
            if len(str(event.get('raw_title', ''))) > len(str(duplicate.get('raw_title', ''))):
                duplicate['raw_title'] = event.get('raw_title')
    return sorted(deduplicated, key=lambda item: item['time'])


def _filter_news_events_for_current_session(events, reference_now=None):
    """Keep only EUR/GBP/USD events dated today and scheduled 07:00-16:55 ET.

    This is the single source-of-truth filter for the news cache. Applying it
    here ensures pause logic, entry downsizing, Telegram notices and dashboard
    status all consume exactly the same eligible event set.
    """
    reference_now = _news_localize(reference_now)
    session_start = reference_now.replace(
        hour=TRADING_HOURS_START, minute=0, second=0, microsecond=0
    )
    session_end = reference_now.replace(
        hour=NEWS_SESSION_END_HOUR, minute=NEWS_SESSION_END_MINUTE,
        second=59, microsecond=999999
    )
    allowed = []
    for event in events or []:
        try:
            currency = str(event.get('currency', '')).upper().strip()
            if currency not in NEWS_RELEVANT_CURRENCIES:
                continue
            event_time = _news_localize(event.get('time'))
            if event_time.date() != reference_now.date():
                continue
            if not (session_start <= event_time <= session_end):
                continue
            pairs = get_affected_pairs(currency)
            if not pairs:
                continue
            clean_event = dict(event)
            clean_event['time'] = event_time
            clean_event['currency'] = currency
            clean_event['pairs'] = pairs
            allowed.append(clean_event)
        except Exception:
            continue
    return sorted(allowed, key=lambda item: item['time'])

def get_high_impact_news():
    global news_cache
    now = datetime.now(tz)
    if news_cache['time'] and (now - news_cache['time']).total_seconds() < 3600:
        # Revalidate on every read (including across midnight) so an old cache
        # can never leak out-of-session or previous-session events downstream.
        news_cache['events'] = _filter_news_events_for_current_session(news_cache['events'], now)
        return news_cache['events']
    raw_events = []
    any_source_ok = False
    try:
        resp = requests.get('https://nfs.faireconomy.media/ff_calendar_thisweek.json', headers={'User-Agent': 'Mozilla/5.0'}, timeout=10)
        if resp.status_code == 200:
            any_source_ok = True
            for item in resp.json():
                try:
                    dt_utc = datetime.fromisoformat(item['date'].replace('Z', '+00:00'))
                    raw_events.append({'time': dt_utc.astimezone(tz), 'title': item['title'], 'currency': str(item.get('country', '')).upper()})
                except Exception:
                    continue
    except Exception as e:
        print(f'faireconomy error: {e}')
    if ALPHA_VANTAGE_API_KEY:
        try:
            resp = requests.get(f'https://www.alphavantage.co/query?function=CALENDAR_EVENT&apikey={ALPHA_VANTAGE_API_KEY}', timeout=10)
            if resp.status_code == 200:
                any_source_ok = True
                for item in resp.json().get('data', []):
                    try:
                        item_currency = None
                        for c in NEWS_RELEVANT_CURRENCIES:
                            if c in str(item.get('currency', '')).upper():
                                item_currency = c
                                break
                        if item_currency is None:
                            continue
                        raw_events.append({'time': datetime.fromisoformat(item['date']).astimezone(tz), 'title': item['event_type'], 'currency': item_currency})
                    except Exception:
                        continue
        except Exception as e:
            print(f'Alpha Vantage error: {e}')
    try:
        resp = requests.get(f'https://{OANDA_URL}/labs/v1/calendar', headers={'Authorization': f'Bearer {API_KEY}', 'Content-Type': 'application/json'}, params={'instrument': 'EUR_USD,GBP_USD', 'period': 86400}, timeout=10)
        if resp.status_code == 200:
            any_source_ok = True
            for item in resp.json().get('events', []):
                try:
                    raw_events.append({'time': datetime.fromtimestamp(int(item['timestamp']) / 1000, tz), 'title': item['title'], 'currency': str(item.get('currency', '')).upper()})
                except Exception:
                    continue
    except Exception as e:
        print(f'OANDA ForexLabs error: {e}')
    if (not any_source_ok) and news_cache['events']:
        # Retain only previously cached events still valid for today's session.
        news_cache['events'] = _filter_news_events_for_current_session(news_cache['events'], now)
        news_cache['time'] = now - timedelta(seconds=3300)
        print('All news sources failed - keeping previous in-session news events only.')
        return news_cache['events']
    classified_events = []
    for raw in raw_events:
        currency = str(raw.get('currency', '')).upper().strip()
        if currency not in NEWS_RELEVANT_CURRENCIES:
            continue
        event_time = _news_localize(raw.get('time'))
        # Reject out-of-session and non-current-session events BEFORE they are
        # inserted into the in-memory cache.
        if event_time.date() != now.date():
            continue
        session_start = now.replace(hour=TRADING_HOURS_START, minute=0, second=0, microsecond=0)
        session_end = now.replace(hour=NEWS_SESSION_END_HOUR, minute=NEWS_SESSION_END_MINUTE, second=59, microsecond=999999)
        if not (session_start <= event_time <= session_end):
            continue
        classified = classify_news_event(currency, raw['title'])
        if classified is None:
            continue
        (impact, label) = classified
        classified_events.append({'time': event_time, 'title': label, 'raw_title': raw['title'], 'currency': currency, 'impact': impact, 'factor': NEWS_IMPACT_FACTORS[impact], 'pairs': get_affected_pairs(currency)})
    # Deduplicate across calendar providers before caching. All consumers
    # (startup Telegram, news pauses, downsizing and dashboard) share this list.
    deduplicated_events = _deduplicate_news_events(classified_events, tolerance_minutes=3)
    final_events = _filter_news_events_for_current_session(deduplicated_events, now)
    news_cache = {'time': now, 'events': final_events}
    print(f'News calendar: {len(final_events)} relevant EUR/GBP/USD events.')
    return final_events

def get_next_high_impact_news(now):
    events = get_high_impact_news()
    fut = [e for e in events if e['time'] > now]
    return min(fut, key=lambda x: x['time']) if fut else None

def get_news_events_for_pair(pair, current_time=None):
    current_time = _news_localize(current_time)
    result = []
    for event in get_high_impact_news():
        if event['time'].date() != current_time.date():
            continue
        if pair in event['pairs']:
            result.append(event)
    return result

def is_news_no_trade_window(pair, current_time):
    current_time = _news_localize(current_time)
    for event in get_high_impact_news():
        if pair not in event['pairs']:
            continue
        window_start = event['time'] - timedelta(minutes=NEWS_BLOCK_PRE_MINUTES)
        window_end = event['time'] + timedelta(minutes=NEWS_BLOCK_POST_MINUTES)
        if window_start <= current_time <= window_end:
            return True
    return False

def get_news_event_in_window_for_pair(pair, current_time):
    current_time = _news_localize(current_time)
    found = []
    for event in get_high_impact_news():
        if pair not in event['pairs']:
            continue
        window_start = event['time'] - timedelta(minutes=NEWS_BLOCK_PRE_MINUTES)
        window_end = event['time'] + timedelta(minutes=NEWS_BLOCK_POST_MINUTES)
        if window_start <= current_time <= window_end:
            found.append(event)
    if not found:
        return None
    return min(found, key=lambda e: e['time'])

def get_news_position_size_info(pair, current_time):
    current_time = _news_localize(current_time)
    info = {'factor': 1.0, 'impact': None, 'currency': None, 'event': None, 'reason': 'Position size normal - No relevant news', 'note': ''}
    pair_events = get_news_events_for_pair(pair, current_time)
    # Downsizing applies only to relevant events scheduled within 07:00-12:00 ET.
    # Later events still trigger their own news pause, but cannot reduce morning trade size.
    trading_end = current_time.replace(
        hour=TRADING_HOURS_END, minute=0, second=0, microsecond=0
    )
    pair_events = [event for event in pair_events if event['time'] <= trading_end]
    if not pair_events:
        return info
    if is_news_no_trade_window(pair, current_time):
        info['reason'] = 'Trade skipped - Inside news no-trade window'
        return info
    session_start = current_time.replace(hour=TRADING_HOURS_START, minute=0, second=0, microsecond=0)
    if current_time < session_start:
        info['reason'] = f'Position size normal - Before {TRADING_HOURS_START:02d}:00 trading window start'
        return info
    applicable = []
    for event in pair_events:
        cutoff = event['time'] - timedelta(minutes=NEWS_BLOCK_PRE_MINUTES)
        if current_time < cutoff:
            applicable.append(event)
    if not applicable:
        info['reason'] = 'Position size normal - Trade opened after news pause window'
        return info
    strongest = min(applicable, key=lambda e: (e['factor'], e['time']))
    pct = int(round(strongest['factor'] * 100))
    info['factor'] = strongest['factor']
    info['impact'] = strongest['impact']
    info['currency'] = strongest['currency']
    info['event'] = strongest
    info['reason'] = f"Position size downsized to {pct}% due to {strongest['impact']} impact {strongest['currency']} news - trade opened before news pause"
    info['note'] = f"{pct}% downsized - {strongest['impact'].title()} Impact News during session today"
    return info

def get_news_position_size_factor(pair, current_time):
    return get_news_position_size_info(pair, current_time)['factor']

def get_startup_news_status():
    now = datetime.now(tz)
    session_start = now.replace(hour=TRADING_HOURS_START, minute=0, second=0, microsecond=0)
    session_end = now.replace(hour=NEWS_SESSION_END_HOUR, minute=NEWS_SESSION_END_MINUTE, second=0, microsecond=0)
    result = []
    for event in get_high_impact_news():
        if event['time'].date() != now.date():
            continue
        if event['time'] <= now:
            continue
        if event['time'] < session_start or event['time'] > session_end:
            continue
        if not event['pairs']:
            continue
        no_trade_start = event['time'] - timedelta(minutes=NEWS_BLOCK_PRE_MINUTES)
        no_trade_end = event['time'] + timedelta(minutes=NEWS_BLOCK_POST_MINUTES)
        result.append({'title': event['title'], 'time': event['time'], 'time_str': event['time'].strftime('%H:%M'), 'date_str': event['time'].strftime('%a %d %b'), 'currency': event['currency'], 'impact': event['impact'], 'factor': event['factor'], 'pct': int(round(event['factor'] * 100)), 'pairs': list(event['pairs']), 'pairs_str': ' and '.join(event['pairs']), 'no_trade_start': no_trade_start, 'no_trade_end': no_trade_end, 'cutoff_str': no_trade_start.strftime('%H:%M')})
    return result

def build_startup_news_section(news_status):
    lines = []
    lines.append('📰 <b>Today Upcoming Forex news:</b>')
    for index, item in enumerate(news_status):
        if index > 0:
            lines.append('')
        lines.append(f"• {item['title']} at {item['time_str']} ({item['date_str']})")
        if item['time'].hour < TRADING_HOURS_END or (
            item['time'].hour == TRADING_HOURS_END and item['time'].minute == 0
        ):
            lines.append(f"<i>{item['pct']}% size ({item['impact']} impact) rule may apply to {item['pairs_str']} trades opened before {item['cutoff_str']} today.</i>")
        else:
            lines.append("<i>News pause only. No position-size downsizing: event is outside the 07:00-12:00 trading window.</i>")
    return '\n'.join(lines)

def get_status_next_news_event(now):
    eligible_events = get_high_impact_news()
    event = _current_news_event
    if event is not None:
        # Do not publish a stale event if the session/date has rolled over.
        event_key = (event.get('time'), event.get('currency'), event.get('title'))
        eligible_keys = {(e.get('time'), e.get('currency'), e.get('title')) for e in eligible_events}
        if event_key not in eligible_keys:
            event = None
    if event is None:
        upcoming = [e for e in eligible_events if e['time'] > now]
        if upcoming:
            event = min(upcoming, key=lambda e: e['time'])
    if event is None:
        return None
    return {'title': event['title'], 'time': event['time'].strftime('%H:%M'), 'impact': event['impact'].title(), 'currency': event['currency'], 'pairs': list(event['pairs'])}

def log_news_trade_kept_running(now):
    if active_trade is None:
        return
    pair = active_trade['pair']
    trade_key = str(active_trade.get('trade_id'))
    for event in get_high_impact_news():
        if pair in event['pairs']:
            continue
        window_start = event['time'] - timedelta(minutes=NEWS_BLOCK_PRE_MINUTES)
        window_end = event['time'] + timedelta(minutes=NEWS_BLOCK_POST_MINUTES)
        if window_start <= now <= window_end:
            log_key = (trade_key, event['time'].isoformat(), event['currency'])
            if log_key in _news_kept_logged:
                continue
            _news_kept_logged.add(log_key)
            live_log(f"Trade kept running - News currency not involved in this pair ({pair} trade, {event['currency']} news: {event['title']} at {event['time'].strftime('%H:%M')})", force=True)
            send_telegram_message(f"▶️ <b>Trade kept running</b> - {pair} trade, {event['currency']} news: {event['title']} at {event['time'].strftime('%H:%M')} - currency not involved.")

def check_and_block_news(now):
    global _current_blocked_pairs, _current_active_pairs, _current_news_event, _current_news_pause_events
    in_window = []
    for event in get_high_impact_news():
        window_start = event['time'] - timedelta(minutes=NEWS_BLOCK_PRE_MINUTES)
        window_end = event['time'] + timedelta(minutes=NEWS_BLOCK_POST_MINUTES)
        if window_start <= now <= window_end:
            in_window.append(event)

    if in_window:
        blocked_set = set()
        active_pause_events = []
        for event in in_window:
            event_pairs = [p for p in PAIRS if p in event.get('pairs', [])]
            blocked_set.update(event_pairs)
            active_pause_events.append({
                'title': event['title'],
                'time': event['time'],
                'currency': event['currency'],
                'impact': event['impact'],
                'pairs': event_pairs,
                'pause_until': event['time'] + timedelta(minutes=NEWS_BLOCK_POST_MINUTES)
            })

        blocked_pairs = [p for p in PAIRS if p in blocked_set]
        primary_event = min(in_window, key=lambda e: e['time'])
        pause_end_ts = max(item['pause_until'].timestamp() for item in active_pause_events)
        if get_pause_until() < pause_end_ts:
            set_pause_until(pause_end_ts)

        _current_blocked_pairs = blocked_pairs
        _current_active_pairs = [p for p in PAIRS if p not in blocked_pairs]
        _current_news_event = primary_event
        _current_news_pause_events = active_pause_events
        return (True, primary_event, primary_event['time'] - now, blocked_pairs)

    if get_pause_until() > 0:
        # The active event list is authoritative. Clear any stale persisted
        # timestamp as soon as no news pause window is active.
        set_pause_until(0)

    _current_blocked_pairs = []
    _current_active_pairs = list(PAIRS)
    _current_news_event = None
    _current_news_pause_events = []
    return (False, None, None, [])


def send_news_pause_lifecycle_notifications(now):
    """Send one Telegram message when each news pause starts and one when it ends."""
    now = _news_localize(now)
    for event in get_high_impact_news():
        event_time = _news_localize(event.get('time'))
        pause_start = event_time - timedelta(minutes=NEWS_BLOCK_PRE_MINUTES)
        pause_end = event_time + timedelta(minutes=NEWS_BLOCK_POST_MINUTES)
        event_key = (
            event_time.isoformat(),
            str(event.get('currency', '')).upper(),
            str(event.get('title', ''))
        )
        pairs = [pair for pair in PAIRS if pair in event.get('pairs', [])]
        pairs_text = ', '.join(pairs) if pairs else 'None'

        # Start notification: once, as soon as the event's pause window is active.
        if pause_start <= now <= pause_end and event_key not in _news_pause_notifications_sent:
            _news_pause_notifications_sent.add(event_key)
            other_pairs = [pair for pair in PAIRS if pair not in pairs]
            if other_pairs:
                availability_text = 'Other pair(s) remain tradable.'
            else:
                availability_text = 'No other pair(s) remain tradable.'
            start_message = (
                f"⏸ News pause - {event['title']} at {event_time.strftime('%H:%M')}\n"
                f"Blocked pairs: {pairs_text}. {availability_text}"
            )
            send_telegram_message(start_message)
            live_log(
                f"News pause started - {event['title']} at {event_time.strftime('%H:%M')}; "
                f"blocked {pairs_text}; until {pause_end.strftime('%H:%M')}",
                force=True
            )

        # Lift notification: once per event, after its own pause window ends.
        if (now > pause_end
                and event_key in _news_pause_notifications_sent
                and event_key not in _news_pause_lift_notifications_sent):
            _news_pause_lift_notifications_sent.add(event_key)
            resume_message = (
                f"✅ News pause lifted - {event['title']} at {pause_end.strftime('%H:%M')}\n"
                f"Trading resumed for {pairs_text}."
            )
            send_telegram_message(resume_message)
            live_log(
                f"News pause lifted - {event['title']} at {pause_end.strftime('%H:%M')}; "
                f"trading resumed for {pairs_text}",
                force=True
            )


def cleanup_if_new_day(data, today_str, label):
    if data.get('last_cleanup') != today_str:
        print(f'New day - resetting {label}.')
        data = {'trades': [] if 'trades' in data else [], 'signals': [] if 'signals' in data else [], 'last_cleanup': today_str}
        return (True, data)
    return (False, data)

def load_closed_trades_from_file():
    global closed_trades_today
    today_str = datetime.now(tz).strftime('%Y-%m-%d')
    if os.path.exists(CLOSED_TRADES_FILE):
        try:
            with open(CLOSED_TRADES_FILE, 'r') as f:
                data = json.load(f)
            (reset, data) = cleanup_if_new_day(data, today_str, 'closed_trades.json')
            if reset:
                closed_trades_today = []
            else:
                closed_trades_today = data.get('trades', [])
            with open(CLOSED_TRADES_FILE, 'w') as f:
                json.dump(data, f, indent=2)
            if reset:
                push_file_to_github(CLOSED_TRADES_FILE, CLOSED_TRADES_FILE)
        except Exception as e:
            print(f'Error loading closed trades: {e}')
            closed_trades_today = []
    else:
        closed_trades_today = []

def _atomic_write_json(path, data):
    """Write JSON atomically so a crash cannot leave a truncated state file."""
    tmp_path = f"{path}.tmp"
    with open(tmp_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, default=str)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp_path, path)

def save_closed_trades_to_file():
    global _last_closed_trades_data
    try:
        data = {'trades': closed_trades_today, 'last_cleanup': datetime.now(tz).strftime('%Y-%m-%d')}
        _atomic_write_json(CLOSED_TRADES_FILE, data)
        snap = json.dumps(closed_trades_today, sort_keys=True, default=str)
        if _last_closed_trades_data == snap:
            return True
        pushed = push_file_to_github(CLOSED_TRADES_FILE, CLOSED_TRADES_FILE)
        if pushed:
            _last_closed_trades_data = snap
        return bool(pushed)
    except Exception as e:
        print(f'Error saving closed trades: {e}')
        return False

def load_rejected_from_file():
    global rejected_signals
    today_str = datetime.now(tz).strftime('%Y-%m-%d')
    if os.path.exists(REJECTED_FILE):
        try:
            with open(REJECTED_FILE, 'r') as f:
                data = json.load(f)
            (reset, data) = cleanup_if_new_day(data, today_str, 'rejected_signals.json')
            if reset:
                rejected_signals = []
            else:
                rejected_signals = data.get('signals', [])
            with open(REJECTED_FILE, 'w') as f:
                json.dump(data, f, indent=2)
            if reset:
                push_file_to_github(REJECTED_FILE, REJECTED_FILE)
        except Exception as e:
            print(f'Error loading rejected: {e}')
            rejected_signals = []
    else:
        rejected_signals = []

def save_rejected_to_file():
    global _last_rejected_data, _last_rejected_push_time
    now = datetime.now(tz)
    data = {'signals': rejected_signals[-100:], 'last_cleanup': datetime.now(tz).strftime('%Y-%m-%d')}
    if data == _last_rejected_data:
        return
    if _last_rejected_push_time is not None and (now - _last_rejected_push_time).total_seconds() < GITHUB_PUSH_MIN_INTERVAL:
        return
    if not GH_PAT:
        return
    try:
        _atomic_write_json(REJECTED_FILE, data)
        push_file_to_github(REJECTED_FILE, REJECTED_FILE)
        _last_rejected_data = data.copy()
        _last_rejected_push_time = now
    except Exception as e:
        print(f'Error saving rejected: {e}')

def push_status_json(data_dict, force=False):
    global _last_status_data, _last_status_push_time
    now = datetime.now(tz)
    if not force and data_dict == _last_status_data:
        return
    if not force and _last_status_push_time is not None and ((now - _last_status_push_time).total_seconds() < GITHUB_PUSH_MIN_INTERVAL):
        return
    if not GH_PAT:
        return
    try:
        url = f"https://api.github.com/repos/{os.getenv('GITHUB_REPOSITORY')}/contents/status.json"
        headers = {'Authorization': f'token {GH_PAT}', 'Accept': 'application/vnd.github.v3+json', 'Cache-Control': 'no-cache'}
        content = json.dumps(data_dict, indent=2, default=str).encode()
        b64 = base64.b64encode(content).decode()
        status = _github_put_with_retry(url, headers, b64, 'Update status')
        if status in (200, 201):
            _last_status_data = data_dict.copy()
            _last_status_push_time = now
            print('Status pushed')
        else:
            print(f'Status push failed: {status}')
    except Exception as e:
        print(f'Error pushing status.json: {e}')

def get_usd_cad_rate(strict=False):
    """Return CAD per USD. In strict mode, never substitute a guessed rate."""
    try:
        resp = ctx.pricing.get(ACCOUNT_ID, instruments='USD_CAD')
        price = resp.body['prices'][0]
        # Use the ask for conservative CAD risk sizing; use bid for reporting.
        quote = price.asks[0].price if strict else price.bids[0].price
        rate = float(quote)
        if not (rate > 0 and rate < 10):
            raise ValueError(f'Invalid USD/CAD rate: {rate}')
        return rate
    except Exception as e:
        print(f'Could not fetch USD/CAD: {e}')
        return None if strict else 1.0


def get_account_currency():
    """Read the actual OANDA account currency; do not infer it from P&L labels."""
    try:
        resp = retry_api_call(ctx.account.get, ACCOUNT_ID)
        account = _extract_attr(resp.body, 'account', None)
        currency = _extract_attr(account, 'currency', None)
        currency = str(currency or '').strip().upper()
        return currency or None
    except Exception as e:
        print(f'Could not read OANDA account currency: {e}')
        return None

def save_status_json(force=False):
    global BOT_STATUS
    now = datetime.now(tz)
    status = {'time': now.strftime('%Y-%m-%d %H:%M:%S'), 'bot_status': BOT_STATUS, 'version': 'V4-recalibre', 'setup_score_thresholds': SETUP_SCORE_THRESHOLDS, 'setup_priority': SETUP_PRIORITY, 'news_policy': 'downsizing at entry only - no News Partial / Full Close', 'session': {'trades_today': trades_today, 'max_trades': MAX_TRADES_PER_DAY, 'start': f'{TRADING_HOURS_START:02d}:00', 'end': f'{TRADING_HOURS_END:02d}:00'}, 'active_trade': None, 'next_news_event': None, 'strategy': 'H1 Multi-Setup V4 - priority scan, per-setup thresholds, BE 0.75R, trailing ATR after TP1 only', 'max_risk_per_trade_percent': max(RISK_PULLBACK, RISK_BREAKOUT, RISK_PINBAR, RISK_INSIDE_BAR, RISK_SUPPORT_RESISTANCE, RISK_MOMENTUM_CONTINU, RISK_ENGULFING, RISK_ORB, RISK_TREND_BREAKOUT, RISK_COUNTER_TREND_BREAKOUT), 'daily_loss_limit_percent': DAILY_LOSS_LIMIT_PERCENT, 'blocked_pairs': _current_blocked_pairs, 'active_pairs': _current_active_pairs}
    status['last_close_time'] = last_close_time.isoformat() if last_close_time else None
    status['regime_adverse_streak'] = int(_regime_adverse_streak)
    status['next_news_event'] = get_status_next_news_event(now)
    status['today_news_events'] = [
        {
            'title': event['title'],
            'event_time': event['time'].strftime('%H:%M'),
            'event_timestamp': event['time'].timestamp(),
            'pause_start': (event['time'] - timedelta(minutes=NEWS_BLOCK_PRE_MINUTES)).timestamp(),
            'pause_until': (event['time'] + timedelta(minutes=NEWS_BLOCK_POST_MINUTES)).timestamp(),
            'pause_end_time': (event['time'] + timedelta(minutes=NEWS_BLOCK_POST_MINUTES)).strftime('%I:%M %p').lstrip('0'),
            'currency': event['currency'],
            'impact': event['impact'].title(),
            'blocked_pairs': list(event['pairs'])
        }
        for event in get_high_impact_news()
        if event['time'].date() == now.date()
    ]
    status['active_news_pauses'] = [
        {
            'title': event['title'],
            'event_time': event['time'].strftime('%H:%M'),
            'pause_until': event['pause_until'].timestamp(),
            'pause_end_time': event['pause_until'].strftime('%I:%M %p').lstrip('0'),
            'currency': event['currency'],
            'impact': event['impact'].title(),
            'blocked_pairs': list(event['pairs'])
        }
        for event in _current_news_pause_events
    ]
    if active_trade:
        pair = active_trade['pair']
        try:
            resp = ctx.pricing.get(ACCOUNT_ID, instruments=pair)
            pi = resp.body['prices'][0]
            bid = float(pi.bids[0].price)
            ask = float(pi.asks[0].price)
            current_price = bid if active_trade['direction'] == 'sell' else ask
        except Exception:
            current_price = active_trade['entry_price']
        sl_distance = abs(current_price - active_trade['sl'])
        tp_distance = abs(active_trade['tp2'] - current_price) if active_trade.get('tp2') else 0
        # Read the actual open trade from OANDA. Its unrealizedPL is authoritative
        # (account currency) and currentUnits reflects server-side partial closes.
        live_metrics = fetch_oanda_trade_live_metrics(active_trade['trade_id'])
        account_currency = get_account_currency() or 'account currency'
        live_pnl = live_metrics['unrealized_pl'] if live_metrics is not None else None
        remaining_units = live_metrics['current_units'] if live_metrics is not None else None
        status['active_trade'] = {'pair': pair, 'type': 'Buy' if active_trade['direction'] == 'buy' else 'Sell', 'entry': active_trade['entry_price'], 'sl': active_trade['sl'], 'tp1': active_trade.get('tp1'), 'tp2': active_trade.get('tp2'), 'tp2_initial': active_trade.get('tp2_initial'), 'tp2_initial_locked': active_trade.get('tp2_initial_locked', False), 'trailing_stop': 'OANDA native ATR trailing order after TP1', 'trailing_stop_active': active_trade.get('trailing_stop_active', False), 'trailing_stop_order_id': active_trade.get('trailing_stop_order_id'), 'trailing_stop_distance': active_trade.get('trailing_stop_distance'), 'phase': active_trade.get('phase', 0), 'current_price': current_price, 'unrealized_pnl': round(live_pnl, 2) if live_pnl is not None else None, 'unrealized_pnl_cad': round(live_pnl, 2) if live_pnl is not None and account_currency == 'CAD' else None, 'unrealized_pnl_currency': account_currency, 'unrealized_pnl_source': 'OANDA trade.unrealizedPL' if live_pnl is not None else 'unavailable', 'distance_to_sl_pips': round(sl_distance / 0.0001, 1), 'distance_to_tp2_pips': round(tp_distance / 0.0001, 1) if tp_distance else 0, 'atr': active_trade.get('atr'), 'be_triggered': active_trade.get('be_triggered', False), 'tp1_hit': active_trade.get('tp1_hit', False), 'tp2_widened': active_trade.get('tp2_widened', False), 'peak_profit_pips': active_trade.get('peak_profit_pips', 0.0), 'time_lock_done': active_trade.get('time_lock_done', False), 'regime_adverse_handled': active_trade.get('regime_adverse_handled', False), 'checkpoint_sent': active_trade.get('checkpoint_sent', False), 'stagnation_done': active_trade.get('stagnation_done', False), 'last_peak_time': active_trade.get('last_peak_time'), 'setup_type': active_trade.get('setup_type'), 'risk_percent': active_trade.get('risk_percent'), 'initial_risk': active_trade.get('initial_risk'), 'opened_at': active_trade.get('opened_at'), 'units': remaining_units, 'score': active_trade.get('quality_score'), 'news_factor': active_trade.get('news_factor', 1.0), 'size_factor': active_trade.get('news_factor', 1.0), 'base_risk_percent': active_trade.get('base_risk_percent', active_trade.get('risk_percent')), 'adjusted_risk_percent': active_trade.get('adjusted_risk_percent'), 'news_impact': active_trade.get('news_impact'), 'news_currency': active_trade.get('news_currency'), 'early_secure_done': active_trade.get('early_secure_done', False), 'early_widen_done': active_trade.get('early_widen_done', False), 'tp1_order_id': active_trade.get('tp1_order_id'), 'initial_units': active_trade.get('initial_units')}
    push_status_json(status, force=force)

def count_all_trades_today():
    today_str = datetime.now(tz).strftime('%Y-%m-%d')
    count = 0
    try:
        resp_open = retry_api_call(ctx.trade.list, ACCOUNT_ID, state='OPEN', count=100)
        for t in resp_open.body.get('trades', []):
            ot = datetime.fromisoformat(str(t.openTime).replace('Z', '+00:00')).astimezone(tz)
            if ot.strftime('%Y-%m-%d') == today_str:
                count += 1
        resp_closed = retry_api_call(ctx.trade.list, ACCOUNT_ID, state='CLOSED', count=100)
        for t in resp_closed.body.get('trades', []):
            ot = datetime.fromisoformat(str(t.openTime).replace('Z', '+00:00')).astimezone(tz)
            if ot.strftime('%Y-%m-%d') == today_str:
                count += 1
    except Exception as e:
        print(f'Count error: {e}')
    return count

def count_counter_trend_today():
    count = 0
    for t in closed_trades_today:
        if str(t.get('setup', '')).lower() in ('counter trend breakout', 'countertrendbreakout'):
            count += 1
    if active_trade is not None and str(active_trade.get('setup_type', '')).lower() in ('counter trend breakout', 'countertrendbreakout'):
        count += 1
    return count

def _oanda_cancel_order(order_id, label='order cancel'):
    if not order_id:
        return False
    url = f'https://{OANDA_URL}/v3/accounts/{ACCOUNT_ID}/orders/{order_id}/cancel'
    try:
        resp = _oanda_http_retry('PUT', url, {})
    except Exception as e:
        print(f'OANDA {label} failed for order {order_id}: {e}')
        return False
    status = getattr(resp, 'status_code', None) if resp is not None else None
    if status == 200:
        print(f'OANDA {label} confirmed: order {order_id} cancelled')
        return True
    body = getattr(resp, 'text', '')[:300] if resp is not None else 'No response'
    print(f'OANDA {label} not confirmed for order {order_id} (HTTP {status}): {body}')
    return False

def cleanup_orphan_limit_orders():
    """Cancel pending LIMIT orders that do not belong to the active trade.
    The TP1 partial-exit order is a standalone GTC LIMIT: if its trade is
    fully closed while the bot is down, it would otherwise stay latent and
    could partially close a later trade at a stale price."""
    keep_id = str(active_trade.get('tp1_order_id')) if active_trade and active_trade.get('tp1_order_id') else None
    try:
        pending_orders = retry_api_call(ctx.order.list_pending, ACCOUNT_ID)
    except Exception as e:
        print(f'Orphan LIMIT cleanup: pending orders lookup failed: {e}')
        return 0
    cancelled = 0
    for o in pending_orders.body.get('orders', []):
        o_type = _extract_attr(o, 'type', None)
        o_id = _extract_attr(o, 'id', None)
        o_instrument = _extract_attr(o, 'instrument', None)
        if o_type != 'LIMIT' or not o_id:
            continue
        if keep_id and str(o_id) == keep_id:
            continue
        if _oanda_cancel_order(o_id, label=f'orphan LIMIT cleanup {o_instrument}'):
            cancelled += 1
            live_log(f'🧹 Orphan LIMIT order {o_id} on {o_instrument} cancelled (no active trade owns it)', force=True)
    return cancelled

def find_tp1_order_id(instrument, direction):
    try:
        pending_orders = retry_api_call(ctx.order.list_pending, ACCOUNT_ID)
    except Exception as e:
        print(f'pending orders lookup failed: {e}')
        return None
    for o in pending_orders.body.get('orders', []):
        try:
            o_instrument = getattr(o, 'instrument', None)
            o_type = getattr(o, 'type', None)
            o_units = getattr(o, 'units', None)
            o_id = getattr(o, 'id', None)
            if o_instrument is None and isinstance(o, dict):
                o_instrument = o.get('instrument')
                o_type = o.get('type')
                o_units = o.get('units')
                o_id = o.get('id')
            if o_instrument != instrument:
                continue
            if o_type != 'LIMIT':
                continue
            if o_units is None or int(o_units) == 0:
                continue
            if direction == 'buy' and int(o_units) < 0:
                return o_id
            if direction == 'sell' and int(o_units) > 0:
                return o_id
        except Exception as e:
            print(f'skipping pending order during TP1 restore: {e}')
            continue
    return None

def load_existing_open_position():
    global active_trade
    saved_flags = {}
    if os.path.exists(STATUS_FILE):
        try:
            with open(STATUS_FILE, 'r') as f:
                status_data = json.load(f)
            saved_trade = status_data.get('active_trade')
            if saved_trade:
                saved_flags = {'be_triggered': saved_trade.get('be_triggered', False), 'tp1_hit': saved_trade.get('tp1_hit', False), 'tp2_widened': saved_trade.get('tp2_widened', False), 'tp2_initial': saved_trade.get('tp2_initial'), 'tp2_initial_locked': saved_trade.get('tp2_initial_locked', False), 'peak_profit_pips': saved_trade.get('peak_profit_pips', 0.0), 'time_lock_done': saved_trade.get('time_lock_done', False), 'regime_adverse_handled': saved_trade.get('regime_adverse_handled', False), 'checkpoint_sent': saved_trade.get('checkpoint_sent', False), 'stagnation_done': saved_trade.get('stagnation_done', False), 'last_peak_time': saved_trade.get('last_peak_time'), 'setup_type': saved_trade.get('setup_type'), 'risk_percent': saved_trade.get('risk_percent'), 'initial_risk': saved_trade.get('initial_risk'), 'opened_at': saved_trade.get('opened_at'), 'atr': saved_trade.get('atr'), 'units': saved_trade.get('units'), 'quality_score': saved_trade.get('score'), 'news_factor': saved_trade.get('news_factor', 1.0), 'base_risk_percent': saved_trade.get('base_risk_percent'), 'adjusted_risk_percent': saved_trade.get('adjusted_risk_percent'), 'news_impact': saved_trade.get('news_impact'), 'news_currency': saved_trade.get('news_currency'), 'early_secure_done': saved_trade.get('early_secure_done', False), 'early_widen_done': saved_trade.get('early_widen_done', False), 'phase': saved_trade.get('phase', 0), 'tp1_order_id': saved_trade.get('tp1_order_id'), 'initial_units': saved_trade.get('initial_units')}
        except Exception as e:
            print(f'Could not read status.json: {e}')
    try:
        resp_pos = retry_api_call(ctx.position.list, ACCOUNT_ID)
        for pos in resp_pos.body['positions']:
            instrument = pos.instrument
            if instrument not in PAIRS:
                continue
            if int(pos.long.units) == 0 and int(pos.short.units) == 0:
                continue
            resp_trades = retry_api_call(ctx.trade.list, ACCOUNT_ID, instrument=instrument, state='OPEN', count=10)
            open_trades = resp_trades.body.get('trades', [])
            if not open_trades:
                continue
            trade = open_trades[0]
            entry_price = float(trade.price)
            trade_id = trade.id
            trade_json = fetch_trade_raw(trade_id)
            existing_trailing = _get_existing_trailing_stop(trade_json)
            (sl_price, sl_source) = extract_sl_from_trade_json(trade_json)
            if sl_price is not None:
                print(f'SL loaded ({sl_source}): {sl_price:.5f}')
            tp_price = float(trade.takeProfitOrder.price) if trade.takeProfitOrder else None
            direction = 'buy' if int(trade.currentUnits) > 0 else 'sell'
            saved_risk = saved_flags.get('initial_risk')
            initial_risk = saved_risk if saved_risk is not None and saved_risk > 0 else abs(entry_price - sl_price) if sl_price is not None else 0.0
            if initial_risk <= 0 or sl_price is None:
                # Preserve the recovered live position, but do not invent TP1 at
                # entry. Its management remains blocked pending valid protection data.
                tp1_price = None
                print(f'⚠ Recovered {instrument} trade {trade_id} without a valid SL/risk distance; TP1 reconstruction disabled.')
                live_log(f'⚠ Recovered {instrument} trade without valid SL/risk distance; TP1 reconstruction disabled pending reconciliation.', force=True)
            else:
                _tp1_dist = initial_risk * TP1_R_MULT
                tp1_price = entry_price + _tp1_dist if direction == 'buy' else entry_price - _tp1_dist
            tp1_order_id = saved_flags.get('tp1_order_id')
            if not tp1_order_id:
                tp1_order_id = find_tp1_order_id(instrument, direction)
            if tp1_order_id:
                print(f'TP1 Limit restored: {tp1_order_id}')
            else:
                print('TP1 Limit NOT found in pending orders - fallback units check will run in manage_active_trade.')
            phase = saved_flags.get('phase', 0)
            if saved_flags.get('tp1_hit'):
                phase = 3
            elif saved_flags.get('be_triggered'):
                phase = 1
            active_trade = {'trade_id': trade_id, 'tp1_order_id': tp1_order_id, 'pair': instrument, 'units': int(trade.currentUnits), 'initial_units': saved_flags.get('initial_units') or abs(int(trade.currentUnits)), 'entry_price': entry_price, 'sl': sl_price, 'tp1': tp1_price, 'tp2': tp_price, 'tp2_initial': saved_flags.get('tp2_initial', tp_price), 'tp2_initial_locked': saved_flags.get('tp2_initial_locked', False), 'tp': tp_price, 'direction': direction, 'setup_type': saved_flags.get('setup_type', 'recovered'), 'risk_percent': saved_flags.get('risk_percent', RISK_PULLBACK), 'initial_risk': initial_risk, 'be_triggered': saved_flags.get('be_triggered', False), 'tp1_hit': saved_flags.get('tp1_hit', False), 'tp2_widened': saved_flags.get('tp2_widened', False), 'peak_profit_pips': saved_flags.get('peak_profit_pips', 0.0), 'last_peak_time': saved_flags.get('last_peak_time', datetime.now(tz).isoformat()), 'time_lock_done': saved_flags.get('time_lock_done', False), 'regime_adverse_handled': saved_flags.get('regime_adverse_handled', False), 'checkpoint_sent': saved_flags.get('checkpoint_sent', False), 'stagnation_done': saved_flags.get('stagnation_done', False), 'opened_at': saved_flags.get('opened_at', str(trade.openTime) if getattr(trade, 'openTime', None) else None), 'atr': saved_flags.get('atr'), 'quality_score': saved_flags.get('quality_score'), 'news_factor': saved_flags.get('news_factor', 1.0), 'base_risk_percent': saved_flags.get('base_risk_percent'), 'adjusted_risk_percent': saved_flags.get('adjusted_risk_percent'), 'news_impact': saved_flags.get('news_impact'), 'news_currency': saved_flags.get('news_currency'), 'early_secure_done': saved_flags.get('early_secure_done', False), 'early_widen_done': saved_flags.get('early_widen_done', False), 'phase': phase, 'trailing_active': phase >= 3, 'trailing_stop_active': bool(existing_trailing), 'trailing_stop_order_id': (existing_trailing or {}).get('id'), 'trailing_stop_distance': float((existing_trailing or {}).get('distance') or 0) if existing_trailing else None}
            print(f"Existing open position loaded: {instrument} {direction} phase={phase}")
            return True
        return True
    except Exception as e:
        print(f'Could not load existing position: {e}')
        return False

def is_spread_ok(pair, current_spread):
    max_spread = PAIR_CONFIG[pair]['MAX_SPREAD_PIPS'] * 0.0001
    h = spread_history[pair]
    h.append(current_spread)
    if len(h) > SPREAD_WINDOW:
        h.pop(0)
    return sum(h) / len(h) <= max_spread

def send_telegram_message(text):
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        print('Telegram not configured.')
        return
    url = f'https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage'
    payload = {'chat_id': TELEGRAM_CHAT_ID, 'text': text, 'parse_mode': 'HTML'}
    for attempt in range(3):
        try:
            resp = requests.post(url, json=payload, timeout=10)
            if resp.status_code == 200:
                return
            elif resp.status_code == 429:
                try:
                    retry_after = resp.json().get('parameters', {}).get('retry_after', 5)
                except Exception:
                    retry_after = 5
                time.sleep(retry_after)
            else:
                print(f'Telegram failed {resp.status_code}: {resp.text}')
                break
        except Exception as e:
            print(f'Telegram error {attempt + 1}/3: {e}')
            if attempt < 2:
                time.sleep(2)
    print('Telegram send failed after 3 attempts.')

def get_finnhub_sentiment(pair):
    if not FINNHUB_API_KEY:
        print(f'Finnhub sentiment {pair}: no sentiment data -> neutral (observation only)')
        return 'neutral'
    try:
        url = f"https://finnhub.io/api/v1/news-sentiment?symbol={pair.replace('_', '')}&token={FINNHUB_API_KEY}"
        resp = requests.get(url, timeout=10)
        data = resp.json()
        if 'sentiment' in data and data['sentiment'] is not None:
            bullish = data['sentiment'].get('bullishPercent', 0)
            bearish = data['sentiment'].get('bearishPercent', 0)
            if bullish > 60:
                sentiment = 'bullish'
            elif bearish > 60:
                sentiment = 'bearish'
            else:
                sentiment = 'neutral'
            bullish_pct = bullish * 100 if bullish <= 1 else bullish
            bearish_pct = bearish * 100 if bearish <= 1 else bearish
            print(f'Finnhub sentiment {pair}: bullish={bullish_pct:.1f}% bearish={bearish_pct:.1f}% -> {sentiment} (observation only)')
            return sentiment
        print(f'Finnhub sentiment {pair}: no sentiment data -> neutral (observation only)')
        return 'neutral'
    except Exception as e:
        print(f'Finnhub error: {e}')
        print(f'Finnhub sentiment {pair}: no sentiment data -> neutral (observation only)')
        return 'neutral'

def log_trade(data):
    file_exists = os.path.isfile('trades_log.csv')
    with open('trades_log.csv', 'a', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=data.keys())
        if not file_exists:
            writer.writeheader()
        writer.writerow(data)
    live_log(f"trades_log.csv : {data.get('pair')} {data.get('setup')} {data.get('direction')} @ {data.get('entry')}")

def retry_api_call(func, *args, **kwargs):
    if _oanda_is_down():
        raise Exception('OANDA circuit breaker OPEN — skipping call')
    last_err = None
    for i in range(3):
        try:
            result = func(*args, **kwargs)
            _oanda_mark_success()
            return result
        except Exception as e:
            last_err = e
            print(f'API attempt {i + 1}/3 failed: {e}')
            if i < 2:
                time.sleep(3 * (i + 1))
    _oanda_mark_failure()
    if 'timed out' not in str(last_err).lower():
        try:
            send_telegram_message(f'⚠ API error after 3 attempts: {str(last_err)[:100]}')
        except Exception:
            pass
    raise Exception(f'API call failed after 3 attempts: {last_err}')

def compute_adx(df, period=14):
    (high, low, close) = (df['h'], df['l'], df['c'])
    df['tr'] = pd.concat([high - low, (high - close.shift()).abs(), (low - close.shift()).abs()], axis=1).max(axis=1)
    df['atr_adx'] = df['tr'].ewm(alpha=1 / period, adjust=False).mean()
    df['up_move'] = high - high.shift()
    df['down_move'] = low.shift() - low
    df['plus_dm'] = ((df['up_move'] > df['down_move']) & (df['up_move'] > 0)) * df['up_move']
    df['minus_dm'] = ((df['down_move'] > df['up_move']) & (df['down_move'] > 0)) * df['down_move']
    df['plus_di'] = 100 * (df['plus_dm'].ewm(alpha=1 / period, adjust=False).mean() / df['atr_adx'])
    df['minus_di'] = 100 * (df['minus_dm'].ewm(alpha=1 / period, adjust=False).mean() / df['atr_adx'])
    df['dx'] = 100 * (abs(df['plus_di'] - df['minus_di']) / (df['plus_di'] + df['minus_di']))
    df['adx'] = df['dx'].ewm(alpha=1 / period, adjust=False).mean()
    return df

def compute_macd(df, fast=12, slow=26, signal=9):
    df['ema_fast'] = df['c'].ewm(span=fast, adjust=False).mean()
    df['ema_slow'] = df['c'].ewm(span=slow, adjust=False).mean()
    df['macd_line'] = df['ema_fast'] - df['ema_slow']
    df['macd_signal'] = df['macd_line'].ewm(span=signal, adjust=False).mean()
    df['macd_hist'] = df['macd_line'] - df['macd_signal']
    return df

def _obj_get(obj, key, default=None):
    """Read a field from either an SDK model object or a dictionary."""
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)

def _oanda_order_alert(pair, message, interval_seconds=300):
    """Rate-limit repeated order diagnostics per pair and message category."""
    key = (pair, message.split(':', 1)[0][:60])
    now_ts = time.time()
    previous = _last_oanda_order_alert_at.get(key, 0)
    if now_ts - previous >= interval_seconds:
        _last_oanda_order_alert_at[key] = now_ts
        try:
            send_telegram_message(f'🚨 <b>OANDA order issue — {pair}</b>\n{message[:700]}')
        except Exception as alert_error:
            print(f'OANDA alert delivery failed: {alert_error}')

def _format_oanda_order_error(body):
    """Extract reject/error details without assuming one SDK response shape."""
    reject = _obj_get(body, 'orderRejectTransaction')
    code = _obj_get(body, 'errorCode')
    message = _obj_get(body, 'errorMessage')
    reason = _obj_get(reject, 'rejectReason') if reject is not None else None
    txid = _obj_get(reject, 'id') if reject is not None else None
    parts = []
    if reason: parts.append(f'rejectReason={reason}')
    if code: parts.append(f'errorCode={code}')
    if message: parts.append(f'errorMessage={message}')
    if txid: parts.append(f'rejectTransactionID={txid}')
    if not parts:
        parts.append(f'response={str(body)[:500]}')
    return ' | '.join(parts)

def _build_candles_df(instrument, count, granularity):
    params = {'count': count, 'granularity': granularity, 'price': 'M'}
    fetch_started = time.time()
    response = retry_api_call(ctx.instrument.candles, instrument, **params)
    candles = response.body['candles']
    fetch_elapsed = time.time() - fetch_started
    rows = []
    for c in candles:
        if c.complete:
            rows.append({'time': pd.to_datetime(c.time), 'o': float(c.mid.o), 'h': float(c.mid.h), 'l': float(c.mid.l), 'c': float(c.mid.c), 'volume': int(c.volume)})
    df = pd.DataFrame(rows)
    if df.empty:
        live_log(f'⚠ OANDA candles {instrument} {granularity}: API returned no completed candles (fetch {fetch_elapsed:.1f}s)')
        return df
    last_candle_time = pd.to_datetime(df.iloc[-1]['time'], utc=True)
    candle_age = (datetime.now(pytz.UTC) - last_candle_time.to_pydatetime()).total_seconds()
    live_log(f'📡 OANDA candles {instrument} {granularity}: source=API price=M completed={len(df)} last={last_candle_time.isoformat()} age={candle_age:.0f}s fetch={fetch_elapsed:.1f}s')
    df['ema50'] = df['c'].ewm(span=50, adjust=False).mean()
    df['ema200'] = df['c'].ewm(span=200, adjust=False).mean()
    df['atr'] = (df['h'] - df['l']).rolling(ATR_PERIOD).mean()
    delta = df['c'].diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
    loss = -delta.clip(upper=0).ewm(alpha=1 / 14, adjust=False).mean()
    rs = gain / loss
    df['rsi'] = 100 - 100 / (1 + rs)
    df = compute_adx(df, ADX_PERIOD)
    df = compute_macd(df, MACD_FAST, MACD_SLOW, MACD_SIGNAL)
    df['range'] = df['h'] - df['l']
    df['body'] = (df['c'] - df['o']).abs()
    df['body_ratio'] = df['body'] / df['range'].replace(0, pd.NA)
    if USE_VOLUME_FILTER:
        df['volume_ma'] = df['volume'].rolling(window=20).mean()
    return df

def get_candles(instrument, count=300, granularity=EXECUTION_GRANULARITY):
    now = datetime.now(tz)
    cache_key = (instrument, granularity, count)
    if cache_key in _candle_cache and (now - _candle_cache[cache_key]['time']).total_seconds() < CANDLE_CACHE_TTL_SECONDS:
        cache_age = (now - _candle_cache[cache_key]['time']).total_seconds()
        cached_df = _candle_cache[cache_key]['df']
        candle_time = pd.to_datetime(cached_df.iloc[-1]['time'], utc=True).isoformat() if not cached_df.empty else 'none'
        live_log(f'📦 Candle cache {instrument} {granularity}: cache_age={cache_age:.0f}s last_candle={candle_time}')
        return cached_df
    # Important: API errors propagate. Never silently substitute an expired/stale cache.
    df = _build_candles_df(instrument, count, granularity)
    if df.empty:
        raise RuntimeError(f'OANDA returned no completed candles for {instrument} {granularity}; scan aborted for this pair')
    _candle_cache[cache_key] = {'time': now, 'df': df}
    return df

def get_daily_loss_status(balance):
    try:
        realized = sum((float(t.get('pnl', 0)) for t in closed_trades_today))
    except Exception:
        realized = 0.0
    unrealized = 0.0
    if active_trade:
        try:
            resp = ctx.pricing.get(ACCOUNT_ID, instruments=active_trade['pair'])
            pi = resp.body['prices'][0]
            bid = float(pi.bids[0].price)
            ask = float(pi.asks[0].price)
            current = bid if active_trade['direction'] == 'sell' else ask
            move = (current - active_trade['entry_price']) * abs(float(active_trade['units']))
            unrealized = -move if active_trade['direction'] == 'sell' else move
        except Exception:
            unrealized = 0.0
    total_loss = realized + unrealized
    loss_pct = max(0.0, -total_loss / balance * 100) if balance > 0 else 0.0
    return (loss_pct, loss_pct >= DAILY_LOSS_LIMIT_PERCENT)

def orb_stop_details(direction, entry, orb_high, orb_low):
    """Return an ORB invalidation stop beyond the opposite edge of the opening range."""
    if orb_high is None or orb_low is None:
        return (None, None, 'opening range unavailable')
    try:
        orb_high = float(orb_high)
        orb_low = float(orb_low)
        entry = float(entry)
    except (TypeError, ValueError):
        return (None, None, 'opening range or entry is not numeric')
    if not all(map(lambda x: pd.notna(x), (orb_high, orb_low, entry))) or orb_high <= orb_low:
        return (None, None, 'opening range boundaries invalid')

    # A BUY breakout is invalidated below the range low; a SELL breakdown
    # is invalidated above the range high. This is ORB-specific and avoids
    # using the unrelated generic 2x-ATR/three-candle structure stop.
    buffer = ORB_STOP_BUFFER_PIPS * 0.0001
    sl = (orb_low - buffer) if direction == 'buy' else (orb_high + buffer)
    if direction == 'buy' and sl >= entry:
        return (sl, None, 'BUY entry is not above the protective ORB stop')
    if direction == 'sell' and sl <= entry:
        return (sl, None, 'SELL entry is not below the protective ORB stop')
    sl_pips = abs(entry - sl) / 0.0001
    return (sl, sl_pips, None)

def _double_pattern(df, direction):
    """Detect a confirmed Double Top (sell) or Double Bottom (buy).

    Two swing extremes at a similar level, separated by at least
    DOUBLE_PATTERN_MIN_SEPARATION_BARS, and a fresh neckline break on the
    last closed candle. Returns neckline / extreme / height, or None.
    """
    if df is None or len(df) < DOUBLE_PATTERN_LOOKBACK:
        return None
    window = df.tail(DOUBLE_PATTERN_LOOKBACK)
    atr = float(window.iloc[-1]['atr']) if pd.notna(window.iloc[-1]['atr']) else 0.0
    if atr <= 0:
        return None
    tolerance = max(DOUBLE_PATTERN_TOLERANCE_PIPS * 0.0001, DOUBLE_PATTERN_TOLERANCE_ATR * atr)
    highs = [float(v) for v in window['h'].values]
    lows = [float(v) for v in window['l'].values]
    closes = [float(v) for v in window['c'].values]
    last = len(window) - 1
    swings = []
    for i in range(2, last - 1):
        if direction == 'sell':
            if highs[i] > highs[i - 1] and highs[i] > highs[i + 1] and highs[i] >= highs[i - 2] and highs[i] >= highs[i + 2]:
                swings.append(i)
        else:
            if lows[i] < lows[i - 1] and lows[i] < lows[i + 1] and lows[i] <= lows[i - 2] and lows[i] <= lows[i + 2]:
                swings.append(i)
    best = None
    for a in range(len(swings)):
        for b in range(a + 1, len(swings)):
            i = swings[a]
            j = swings[b]
            if j - i < DOUBLE_PATTERN_MIN_SEPARATION_BARS:
                continue
            if last - j > DOUBLE_PATTERN_MAX_SECOND_AGE_BARS:
                continue
            if direction == 'sell':
                if abs(highs[i] - highs[j]) > tolerance:
                    continue
                extreme = max(highs[i], highs[j])
                neckline = min(lows[i:j + 1])
                height = extreme - neckline
                fresh_break = closes[last - 1] >= neckline and closes[last] < neckline - DOUBLE_PATTERN_BREAK_BUFFER_ATR * atr
            else:
                if abs(lows[i] - lows[j]) > tolerance:
                    continue
                extreme = min(lows[i], lows[j])
                neckline = max(highs[i:j + 1])
                height = neckline - extreme
                fresh_break = closes[last - 1] <= neckline and closes[last] > neckline + DOUBLE_PATTERN_BREAK_BUFFER_ATR * atr
            if height < DOUBLE_PATTERN_MIN_HEIGHT_ATR * atr or not fresh_break:
                continue
            if best is None or j > best['second_idx']:
                best = {'neckline': neckline, 'extreme': extreme, 'height': height, 'second_idx': j}
    return best

def setup_stop_and_target(df, direction, entry, pair_config, setup_type='unknown', orb_high=None, orb_low=None):
    last = df.iloc[-1]
    atr = float(last['atr']) if pd.notna(last['atr']) else 0.0
    atr_mult = pair_config.get('ATR_MULTIPLIER', 2.0)
    max_sl = SETUP_MAX_SL_PIPS.get(setup_type, MAX_SL_PIPS_DEFAULT)

    if setup_type in ('Double Top', 'Double Bottom'):
        pattern = _double_pattern(df, direction)
        if pattern is None:
            return None
        buffer = DOUBLE_PATTERN_SL_BUFFER_PIPS * 0.0001
        if direction == 'buy':
            sl = pattern['extreme'] - buffer
            tp = pattern['neckline'] + pattern['height']
        else:
            sl = pattern['extreme'] + buffer
            tp = pattern['neckline'] - pattern['height']
        sl_pips = abs(entry - sl) / 0.0001
        if sl_pips < MIN_SL_PIPS or sl_pips > max_sl:
            return None
        rr = abs(tp - entry) / abs(entry - sl)
        if rr < DOUBLE_PATTERN_MIN_RR:
            return None
        if rr > DOUBLE_PATTERN_MAX_RR:
            rr = DOUBLE_PATTERN_MAX_RR
            tp = entry + sl_pips * 0.0001 * rr if direction == 'buy' else entry - sl_pips * 0.0001 * rr
        return (sl, tp, sl_pips, rr)
    elif setup_type == 'ORB':
        sl, sl_pips, orb_error = orb_stop_details(direction, entry, orb_high, orb_low)
        if orb_error or sl_pips is None:
            return None
    elif direction == 'buy':
        if setup_type == 'Breakout':
            sl = entry - atr * 1.15
        else:
            structure_sl = df['l'].iloc[-4:-1].min() if len(df) >= 4 else df['l'].iloc[-1]
            sl = min(structure_sl, entry - atr * atr_mult)
        if sl >= entry - 0.0008:
            return None
        sl_pips = (entry - sl) / 0.0001
    else:
        if setup_type == 'Breakout':
            sl = entry + atr * 1.15
        else:
            structure_sl = df['h'].iloc[-4:-1].max() if len(df) >= 4 else df['h'].iloc[-1]
            sl = max(structure_sl, entry + atr * atr_mult)
        if sl <= entry + 0.0008:
            return None
        sl_pips = (sl - entry) / 0.0001

    if sl_pips < MIN_SL_PIPS or sl_pips > max_sl:
        return None
    rr_key = {'Pullback': 'pullback', 'Engulfing': 'engulfing', 'Pin Bar': 'pinbar', 'Inside Bar': 'insidebar', 'Support': 'sr', 'Resistance': 'sr', 'Momentum': 'momentum', 'ORB': 'orb', 'Breakout': 'breakout', 'Trend Breakout': 'trendbreakout', 'Counter Trend Breakout': 'countertrendbreakout', 'Double Top': 'doubletop', 'Double Bottom': 'doublebottom'}.get(setup_type, 'pullback')
    rr = SETUP_RR.get(rr_key, 2.0)
    if direction == 'buy':
        tp = entry + sl_pips * 0.0001 * rr
    else:
        tp = entry - sl_pips * 0.0001 * rr
    return (sl, tp, sl_pips, rr)

def _pinbar_wick_body_ratio(wick, body):
    wick = max(0.0, float(wick))
    body = max(0.0, float(body))
    if body == 0.0:
        return float('inf') if wick > 0.0 else 0.0
    return wick / body


def compute_quality_score(df, setup_type, instrument, direction):
    c = df.iloc[-1]
    prev = df.iloc[-2] if len(df) >= 2 else c
    score = 0.0
    adx = float(c['adx']) if pd.notna(c['adx']) else 0.0
    adx_score = min(20, max(0, (adx - 16) / 30 * 20))
    score += adx_score
    di_spread = abs(float(c['plus_di']) - float(c['minus_di'])) if pd.notna(c['plus_di']) and pd.notna(c['minus_di']) else 0.0
    di_score = min(15, di_spread / 30 * 15)
    score += di_score
    rsi = float(c['rsi']) if pd.notna(c['rsi']) else 50.0
    if 40 <= rsi <= 60:
        rsi_score = 15
    elif 30 <= rsi <= 70:
        rsi_score = 10
    else:
        rsi_score = 5
    score += rsi_score
    body_ratio = float(c['body_ratio']) if pd.notna(c['body_ratio']) else 0.0
    body_score = min(20, body_ratio / 0.5 * 20)
    score += body_score
    if setup_type in ('Pullback', 'Pin Bar', 'Support', 'Resistance'):
        score += 10
    elif setup_type in ('Engulfing', 'Double Top', 'Double Bottom'):
        score += 8
    elif setup_type == 'Breakout':
        score += 6
    else:
        score += 5
    if setup_type == 'Pullback':
        score += 10
    else:
        score += 5
    entry = float(c['c'])
    direction = str(direction).lower()
    if direction not in ('buy', 'sell'):
        raise ValueError(f'Invalid signal direction for quality score: {direction!r}')
    if setup_type == 'ORB':
        score_orb_high, score_orb_low = get_orb_for_pair(instrument)
    else:
        score_orb_high, score_orb_low = (None, None)
    levels = setup_stop_and_target(
        df, direction, entry, PAIR_CONFIG.get(instrument, {}), setup_type,
        orb_high=score_orb_high, orb_low=score_orb_low
    )
    if levels is not None:
        sl_pips = levels[2]
        if sl_pips <= 15:
            score += 10
        elif sl_pips <= 25:
            score += 7
        else:
            score += 4
    return float(score)

def _sr_levels_2touches(df):
    window = df.tail(SR_LOOKBACK)
    if len(window) < 10:
        return (None, None, 0, 0)
    lows = window['l'].values
    highs = window['h'].values
    support = float(lows.min())
    resistance = float(highs.max())
    tol = max(SR_TOLERANCE_PIPS * 0.0001, support * 0.0015)
    sup_touches = 0
    res_touches = 0
    last_sup_idx = -100
    last_res_idx = -100
    for i, lv in enumerate(lows):
        if abs(lv - support) <= tol and (i - last_sup_idx) >= SR_MIN_GAP_BARS:
            sup_touches += 1
            last_sup_idx = i
    for i, hv in enumerate(highs):
        if abs(hv - resistance) <= tol and (i - last_res_idx) >= SR_MIN_GAP_BARS:
            res_touches += 1
            last_res_idx = i
    return (support, resistance, sup_touches, res_touches)

def _orb_range_for_today():
    global orb_range
    now = datetime.now(tz)
    today_str = now.strftime('%Y-%m-%d')
    if orb_range['recorded'] and orb_range['date'] == today_str:
        return orb_range
    try:
        params = {'count': 100, 'granularity': 'M15', 'price': 'M'}
        resp = retry_api_call(ctx.instrument.candles, 'EUR_USD', **params)
        orb_range['recorded'] = False
        orb_range['date'] = today_str
    except Exception as e:
        print(f'ORB helper error: {e}')
    return orb_range

_orb_cache = {}

def get_orb_for_pair(pair):
    now = datetime.now(tz)
    date_str = now.strftime('%Y-%m-%d')
    cache_key = (pair, date_str)
    cached = _orb_cache.get(cache_key)
    if cached is not None:
        age_seconds = (now - cached['computed_at']).total_seconds()
        if now.hour >= 8:
            return (cached['high'], cached['low'])
        if now.hour < 8 and age_seconds < 60:
            return (cached['high'], cached['low'])
    try:
        params = {'count': 100, 'granularity': 'M15', 'price': 'M'}
        resp = retry_api_call(ctx.instrument.candles, pair, **params)
        candles = resp.body['candles']
        rows = []
        for c in candles:
            if c.complete:
                rows.append({'time': pd.to_datetime(c.time), 'o': float(c.mid.o), 'h': float(c.mid.h), 'l': float(c.mid.l), 'c': float(c.mid.c)})
        df15 = pd.DataFrame(rows)
        if df15.empty:
            return (None, None)
        today = now.date()
        df15['time_tz'] = df15['time'].dt.tz_convert(tz) if df15['time'].dt.tz is not None else pd.to_datetime(df15['time']).dt.tz_localize('UTC').dt.tz_convert(tz)
        mask = (df15['time_tz'].dt.date == today) & (df15['time_tz'].dt.hour == 7)
        orb_df = df15[mask].copy()
        expected_times = {
            datetime.combine(today, datetime.min.time()).replace(hour=7, minute=minute)
            for minute in (0, 15, 30, 45)
        }
        actual_times = set(orb_df['time_tz'].dt.tz_localize(None).dt.to_pydatetime())
        if len(orb_df) != 4 or actual_times != expected_times:
            print(f'ORB {pair}: Opening Range incomplete ({len(orb_df)}/4 complete M15 candles); will retry.')
            return (None, None)
        orb_high = float(orb_df['h'].max())
        orb_low = float(orb_df['l'].min())
        _orb_cache[cache_key] = {'high': orb_high, 'low': orb_low, 'computed_at': now}
        return (orb_high, orb_low)
    except Exception as e:
        print(f'ORB fetch {pair} failed: {e}')
        return (None, None)

def _build_rejection_diagnostic(df, instrument, c, prev, prev2, sup, res, sup_touches, res_touches, orb_high, orb_low, h1_up, h1_down):
    atr = float(c['atr']) if pd.notna(c['atr']) else 0.0
    entry = float(c['c'])
    items = []
    adx_v = float(c['adx']) if pd.notna(c['adx']) else 0.0
    rsi_v = float(c['rsi']) if pd.notna(c['rsi']) else 50.0
    macd_v = f"{float(c['macd_line']):.5f}/{float(c['macd_signal']):.5f}" if pd.notna(c['macd_line']) and pd.notna(c['macd_signal']) else "N/A"
    trend = "UP" if h1_up else ("DOWN" if h1_down else "RANGE")
    body_r = float(c['body_ratio']) if pd.notna(c['body_ratio']) else 0.0
    rng = float(c['range']) if pd.notna(c['range']) else 0.0
    header = f"ADX={adx_v:.1f}(≥{PAIR_CONFIG[instrument]['ADX_THRESHOLD']}) MACD={macd_v} RSI={rsi_v:.1f} Trend={trend} body={body_r:.2f} rng/atr={(rng/atr if atr>0 else 0):.2f}"
    
    # ORB
    if datetime.now(tz).hour >= ORB_CUTOFF_HOUR:
        items.append(f"ORB=cutoff_{ORB_CUTOFF_HOUR:02d}:00")
    elif orb_high is None or orb_low is None:
        items.append("ORB=no_range")
    else:
        orb_pips = (orb_high - orb_low) / 0.0001
        if not (ORB_MIN_PIPS <= orb_pips <= ORB_MAX_PIPS):
            items.append(f"ORB=range_{orb_pips:.1f}p∉[{ORB_MIN_PIPS}-{ORB_MAX_PIPS}]")
        elif h1_up and entry <= orb_high:
            items.append(f"ORB=no_break(E={entry:.5f}≤H={orb_high:.5f})")
        elif h1_down and entry >= orb_low:
            items.append(f"ORB=no_break(E={entry:.5f}≥L={orb_low:.5f})")
        elif body_r < 0.40:
            items.append(f"ORB=body_{body_r:.2f}<0.40")
        elif rng < 0.6 * atr:
            items.append(f"ORB=rng_{rng/atr:.2f}xATR<0.6")

    # Support / Resistance
    if sup is not None and res is not None:
        if h1_up:
            if sup_touches < SR_MIN_TOUCHES:
                items.append(f"Support=touches_{sup_touches}<{SR_MIN_TOUCHES}")
            elif not (float(c['l']) <= sup * 1.001 and float(c['c']) > sup):
                items.append(f"Support=no_touch(L={float(c['l']):.5f} C={float(c['c']):.5f} S={sup:.5f})")
            elif body_r < 0.35:
                items.append(f"Support=body_{body_r:.2f}<0.35")
        if h1_down:
            if res_touches < SR_MIN_TOUCHES:
                items.append(f"Resistance=touches_{res_touches}<{SR_MIN_TOUCHES}")
            elif not (float(c['h']) >= res * 0.999 and float(c['c']) < res):
                items.append(f"Resistance=no_touch(H={float(c['h']):.5f} C={float(c['c']):.5f} R={res:.5f})")
            elif body_r < 0.35:
                items.append(f"Resistance=body_{body_r:.2f}<0.35")

    # Pin Bar
    body_abs = abs(float(c['c']) - float(c['o']))
    open_price = float(c['o'])
    close_price = float(c['c'])
    low = float(c['l'])
    high = float(c['h'])
    wick_buy_num = max(0.0, min(open_price, close_price) - low)
    wick_sell_num = max(0.0, high - max(open_price, close_price))
    wick_r_b = _pinbar_wick_body_ratio(wick_buy_num, body_abs)
    wick_r_s = _pinbar_wick_body_ratio(wick_sell_num, body_abs)
    close_pos = (float(c['c']) - float(c['l'])) / rng if rng > 0 else 0.5
    if h1_up:
        if wick_r_b < PINBAR_MIN_WICK_RATIO:
            items.append(f"PinBarB=wick_{wick_r_b:.1f}<{PINBAR_MIN_WICK_RATIO}")
        elif body_r > PINBAR_MAX_BODY_RATIO:
            items.append(f"PinBarB=body_{body_r:.2f}>{PINBAR_MAX_BODY_RATIO}")
        elif rng < PINBAR_MIN_RANGE_ATR * atr:
            items.append(f"PinBarB=range_{rng/atr:.2f}xATR<{PINBAR_MIN_RANGE_ATR}")
        elif close_pos < 0.66:
            items.append(f"PinBarB=close_{close_pos:.2f}<0.66")
        elif sup is not None and not (abs(float(c['l']) - sup) <= max(0.0002, sup * 0.0015) or (float(c['l']) <= float(c['ema50']) <= float(c['h']))):
            items.append(f"PinBarB=no_SR_or_EMA")
    if h1_down:
        if wick_r_s < PINBAR_MIN_WICK_RATIO:
            items.append(f"PinBarS=wick_{wick_r_s:.1f}<{PINBAR_MIN_WICK_RATIO}")
        elif body_r > PINBAR_MAX_BODY_RATIO:
            items.append(f"PinBarS=body_{body_r:.2f}>{PINBAR_MAX_BODY_RATIO}")
        elif rng < PINBAR_MIN_RANGE_ATR * atr:
            items.append(f"PinBarS=range_{rng/atr:.2f}xATR<{PINBAR_MIN_RANGE_ATR}")
        elif close_pos > 0.33:
            items.append(f"PinBarS=close_{close_pos:.2f}>0.33")
        elif res is not None and not (abs(float(c['h']) - res) <= max(0.0002, res * 0.0015) or (float(c['l']) <= float(c['ema50']) <= float(c['h']))):
            items.append(f"PinBarS=no_SR_or_EMA")

    # Engulfing
    if h1_up:
        prev_min_l = min(float(prev['l']), float(prev2['l']))
        prev_max_h = max(float(prev['h']), float(prev2['h']))
        if not (float(c['o']) < prev_min_l and float(c['c']) > prev_max_h and float(c['c']) > float(c['o'])):
            items.append(f"EngulfB=no_pattern")
        elif body_r < ENGULFING_MIN_BODY_RATIO:
            items.append(f"EngulfB=body_{body_r:.2f}<{ENGULFING_MIN_BODY_RATIO}")
    if h1_down:
        prev_min_l = min(float(prev['l']), float(prev2['l']))
        prev_max_h = max(float(prev['h']), float(prev2['h']))
        if not (float(c['o']) > prev_max_h and float(c['c']) < prev_min_l and float(c['c']) < float(c['o'])):
            items.append(f"EngulfS=no_pattern")
        elif body_r < ENGULFING_MIN_BODY_RATIO:
            items.append(f"EngulfS=body_{body_r:.2f}<{ENGULFING_MIN_BODY_RATIO}")

    # Inside Bar
    inside_found = False
    for _k in [1, 2, 3]:
        _inside = df.iloc[-1 - _k] if len(df) >= _k + 2 else None
        _mother = df.iloc[-2 - _k] if len(df) >= _k + 3 else None
        if _inside is None or _mother is None:
            continue
        _mother_range = float(_mother['h']) - float(_mother['l'])
        _inside_body = abs(float(_inside['c']) - float(_inside['o']))
        _inside_range = float(_inside['h']) - float(_inside['l'])
        if _mother_range >= INSIDE_MOTHER_MIN_RANGE_ATR * atr and _inside_body <= INSIDE_MAX_BODY_RATIO * _mother_range and _inside_range <= INSIDE_MAX_RANGE_RATIO * _mother_range and float(_inside['h']) < float(_mother['h']) and float(_inside['l']) > float(_mother['l']):
            inside_found = True
            break
    if not inside_found:
        items.append("Inside=no_pattern")

    # Breakout
    box = df['h'].tail(BREAKOUT_LOOKBACK + 1).iloc[:-1].max() if len(df) >= BREAKOUT_LOOKBACK + 1 else None
    box_low = df['l'].tail(BREAKOUT_LOOKBACK + 1).iloc[:-1].min() if len(df) >= BREAKOUT_LOOKBACK + 1 else None
    if box is not None and box_low is not None:
        buf = BREAKOUT_BUFFER_ATR * atr
        if h1_up:
            if not (float(c['c']) > float(box) + buf or (float(prev['c']) > float(box) + buf and float(c['l']) <= float(box) + buf and float(c['c']) > float(box))):
                items.append(f"BreakoutB=no_break(H={box:.5f}+{buf:.5f})")
        if h1_down:
            if not (float(c['c']) < float(box_low) - buf or (float(prev['c']) < float(box_low) - buf and float(c['h']) >= float(box_low) - buf and float(c['c']) < float(box_low))):
                items.append(f"BreakoutS=no_break(L={box_low:.5f}-{buf:.5f})")

    # Trend Breakout
    if len(df) >= TREND_BREAKOUT_LOOKBACK + 1:
        tb_high = df['h'].tail(TREND_BREAKOUT_LOOKBACK + 1).iloc[:-1].max()
        tb_low = df['l'].tail(TREND_BREAKOUT_LOOKBACK + 1).iloc[:-1].min()
        if h1_up:
            if float(c['c']) <= float(tb_high) + 0.10 * atr:
                items.append(f"TrendBk=no_break(H={tb_high:.5f})")
            elif adx_v < TREND_BREAKOUT_ADX_MIN:
                items.append(f"TrendBk=adx_{adx_v:.1f}<{TREND_BREAKOUT_ADX_MIN}")
        if h1_down:
            if float(c['c']) >= float(tb_low) - 0.10 * atr:
                items.append(f"TrendBk=no_break(L={tb_low:.5f})")
            elif adx_v < TREND_BREAKOUT_ADX_MIN:
                items.append(f"TrendBk=adx_{adx_v:.1f}<{TREND_BREAKOUT_ADX_MIN}")

    # Counter Trend
    if len(df) >= COUNTER_TREND_LOOKBACK + 1:
        sr_ext_buy = (rsi_v < 30) or (sup is not None and abs(float(c['l']) - sup) <= max(0.0002, sup * 0.0015))
        sr_ext_sell = (rsi_v > 70) or (res is not None and abs(float(c['h']) - res) <= max(0.0002, res * 0.0015))
        if h1_down and not sr_ext_buy:
            items.append(f"CntTrend=no_extreme(RSI={rsi_v:.1f})")
        if h1_up and not sr_ext_sell:
            items.append(f"CntTrend=no_extreme(RSI={rsi_v:.1f})")

    # Pullback
    dist_ema_atr = abs(entry - float(c['ema50'])) / atr if atr > 0 else 999
    if dist_ema_atr > PULLBACK_MAX_DIST_EMA_ATR:
        items.append(f"Pullback=ema_{dist_ema_atr:.2f}xATR>{PULLBACK_MAX_DIST_EMA_ATR}")
    else:
        if h1_up and not (wick_r_b >= PINBAR_MIN_WICK_RATIO and float(c['c']) > float(c['o'])):
            items.append(f"PullbackB=no_pinbar")
        if h1_down and not (wick_r_s >= PINBAR_MIN_WICK_RATIO and float(c['c']) < float(c['o'])):
            items.append(f"PullbackS=no_pinbar")

    # Double Top / Double Bottom
    if h1_down:
        if _double_pattern(df, 'sell') is None:
            items.append("DoubleTop=no_pattern_or_no_neckline_break")
        elif body_r < DOUBLE_PATTERN_MIN_BODY_RATIO:
            items.append(f"DoubleTop=body_{body_r:.2f}<{DOUBLE_PATTERN_MIN_BODY_RATIO}")
        elif close_pos > 0.35:
            items.append(f"DoubleTop=close_{close_pos:.2f}>0.35")
    if h1_up:
        if _double_pattern(df, 'buy') is None:
            items.append("DoubleBottom=no_pattern_or_no_neckline_break")
        elif body_r < DOUBLE_PATTERN_MIN_BODY_RATIO:
            items.append(f"DoubleBottom=body_{body_r:.2f}<{DOUBLE_PATTERN_MIN_BODY_RATIO}")
        elif close_pos < 0.65:
            items.append(f"DoubleBottom=close_{close_pos:.2f}<0.65")

    # Momentum
    if len(df) >= 4:
        mom_high = df['h'].tail(4).iloc[:-1].max()
        mom_low = df['l'].tail(4).iloc[:-1].min()
        if h1_up:
            if float(c['c']) <= float(mom_high):
                items.append(f"MomentumB=no_break(H={mom_high:.5f})")
            elif rsi_v < 45 or rsi_v > 65:
                items.append(f"MomentumB=rsi_{rsi_v:.1f}∉[45-65]")
            elif close_pos < 0.70:
                items.append(f"MomentumB=close_{close_pos:.2f}<0.70")
        if h1_down:
            if float(c['c']) >= float(mom_low):
                items.append(f"MomentumS=no_break(L={mom_low:.5f})")
            elif rsi_v < 35 or rsi_v > 55:
                items.append(f"MomentumS=rsi_{rsi_v:.1f}∉[35-55]")
            elif close_pos > 0.30:
                items.append(f"MomentumS=close_{close_pos:.2f}>0.30")
    
    full_diag = header + " | " + " | ".join(items[:14])
    if len(items) > 14:
        full_diag += f" | ...+{len(items)-14}"
    return full_diag

def check_signal(df, instrument):
    global orb_range
    if df is None or len(df) < 60:
        return (False, None, None, None, None, None, None, None, 0, 'Insufficient data')
    c = df.iloc[-1]
    prev = df.iloc[-2]
    prev2 = df.iloc[-3] if len(df) >= 3 else prev
    atr = float(c['atr']) if pd.notna(c['atr']) else 0.0
    if atr <= 0:
        return (False, None, None, None, None, None, None, None, 0, 'ATR invalid')
    entry = float(c['c'])
    # H1 direction remains a hard trade-entry filter, but must not stop
    # the diagnostic scan: evaluate every setup independently for BUY and SELL.
    # Directional gate: price versus EMA50 only. EMA200 alignment is kept
    # in the diagnostic below but no longer vetoes entries: requiring both
    # created a dead zone blocking BUY and SELL whenever price crossed
    # EMA50 against the EMA50/EMA200 alignment.
    h1_buy_ok = entry > float(c['ema50'])
    h1_sell_ok = entry < float(c['ema50'])
    h1_status = (
        f"H1 BUY={'OK' if h1_buy_ok else 'BLOCKED'} / "
        f"SELL={'OK' if h1_sell_ok else 'BLOCKED'} "
        f"(EMA50={float(c['ema50']):.5f}, EMA200={float(c['ema200']):.5f}, Price={entry:.5f})"
    )

    # Strict H1 gate, no bypass: price versus EMA50 decides direction.
    def _h1_gate_passes(direction, adx_value, macd_aligned, rsi_value):
        # Strict H1 gate: price versus EMA50 only, no exception.
        # BUY only above EMA50, SELL only below EMA50.
        # Counter Trend Breakout remains the sole counter-trend channel,
        # and it is still subject to this gate like every other setup.
        return h1_buy_ok if direction == 'buy' else h1_sell_ok

    # These flags enable both directional setup scans below. Actual entries
    # are filtered by the strict H1 gate, without exception.
    h1_up = True
    h1_down = True
    sentiment = news_sentiment_filter.get(instrument)
    if sentiment is None:
        sentiment = get_finnhub_sentiment(instrument)
        news_sentiment_filter[instrument] = sentiment
    macd_ok_buy = True
    macd_ok_sell = True
    if USE_MACD_FILTER:
        if pd.notna(c['macd_line']) and pd.notna(c['macd_signal']):
            macd_ok_buy = float(c['macd_line']) > float(c['macd_signal']) - MACD_TOLERANCE
            macd_ok_sell = float(c['macd_line']) < float(c['macd_signal']) + MACD_TOLERANCE
    signals = []
    def add(setup_type, direction, reason):
        signals.append({'setup_type': setup_type, 'direction': direction, 'reason': reason})
    (orb_high, orb_low) = get_orb_for_pair(instrument)
    if datetime.now(tz).hour >= ORB_CUTOFF_HOUR:
        orb_high = None
        orb_low = None
    if orb_high is not None and orb_low is not None:
        orb_range_pips = (orb_high - orb_low) / 0.0001
        if ORB_MIN_PIPS <= orb_range_pips <= ORB_MAX_PIPS:
            body_r = float(c['body_ratio']) if pd.notna(c['body_ratio']) else 0.0
            rng = float(c['range']) if pd.notna(c['range']) else 0.0
            if h1_up and entry > orb_high and body_r >= 0.40 and rng >= 0.6 * atr:
                add('ORB', 'buy', 'ORB breakout above range 07:00-08:00')
            if h1_down and entry < orb_low and body_r >= 0.40 and rng >= 0.6 * atr:
                add('ORB', 'sell', 'ORB breakdown below range 07:00-08:00')
    (sup, res, sup_touches, res_touches) = _sr_levels_2touches(df)
    if sup is not None and res is not None:
        body_r2 = float(c['body_ratio']) if pd.notna(c['body_ratio']) else 0.0
        if h1_up and sup_touches >= SR_MIN_TOUCHES and float(c['l']) <= sup * 1.001 and float(c['c']) > sup and body_r2 >= 0.35:
            add('Support', 'buy', 'Support 2-touches rejection')
        if h1_down and res_touches >= SR_MIN_TOUCHES and float(c['h']) >= res * 0.999 and float(c['c']) < res and body_r2 >= 0.35:
            add('Resistance', 'sell', 'Resistance 2-touches rejection')
    body_abs = abs(float(c['c']) - float(c['o']))
    open_price = float(c['o'])
    close_price = float(c['c'])
    low = float(c['l'])
    high = float(c['h'])
    wick_buy_num = max(0.0, min(open_price, close_price) - low)
    wick_sell_num = max(0.0, high - max(open_price, close_price))
    wick_r_b = _pinbar_wick_body_ratio(wick_buy_num, body_abs)
    wick_r_s = _pinbar_wick_body_ratio(wick_sell_num, body_abs)
    body_ratio_c = float(c['body_ratio']) if pd.notna(c['body_ratio']) else 1.0
    range_c = float(c['range']) if pd.notna(c['range']) else 0.0
    close_pos = (float(c['c']) - float(c['l'])) / range_c if range_c > 0 else 0.5
    if h1_up and wick_r_b >= PINBAR_MIN_WICK_RATIO and body_ratio_c <= PINBAR_MAX_BODY_RATIO and range_c >= PINBAR_MIN_RANGE_ATR * atr and close_pos >= 0.66:
        touches_level = False
        if sup is not None and abs(float(c['l']) - sup) <= max(0.0002, sup * 0.0015):
            touches_level = True
        if float(c['l']) <= float(c['ema50']) <= float(c['h']):
            touches_level = True
        if touches_level:
            add('Pin Bar', 'buy', 'Pin Bar rejection on S/R or EMA50')
    if h1_down and wick_r_s >= PINBAR_MIN_WICK_RATIO and body_ratio_c <= PINBAR_MAX_BODY_RATIO and range_c >= PINBAR_MIN_RANGE_ATR * atr and close_pos <= 0.33:
        touches_level = False
        if res is not None and abs(float(c['h']) - res) <= max(0.0002, res * 0.0015):
            touches_level = True
        if float(c['l']) <= float(c['ema50']) <= float(c['h']):
            touches_level = True
        if touches_level:
            add('Pin Bar', 'sell', 'Pin Bar rejection on S/R or EMA50')
    if h1_up:
        prev_min_l = min(float(prev['l']), float(prev2['l']))
        prev_max_h = max(float(prev['h']), float(prev2['h']))
        if float(c['o']) < prev_min_l and float(c['c']) > prev_max_h and float(c['c']) > float(c['o']) and body_ratio_c >= ENGULFING_MIN_BODY_RATIO and range_c >= ENGULFING_MIN_RANGE_ATR * atr:
            add('Engulfing', 'buy', 'Engulfing 1-2 candles')
    if h1_down:
        prev_min_l = min(float(prev['l']), float(prev2['l']))
        prev_max_h = max(float(prev['h']), float(prev2['h']))
        if float(c['o']) > prev_max_h and float(c['c']) < prev_min_l and float(c['c']) < float(c['o']) and body_ratio_c >= ENGULFING_MIN_BODY_RATIO and range_c >= ENGULFING_MIN_RANGE_ATR * atr:
            add('Engulfing', 'sell', 'Engulfing 1-2 candles')
    inside_found = None
    for _k in [1, 2, 3]:
        _inside = df.iloc[-1 - _k] if len(df) >= _k + 2 else None
        _mother = df.iloc[-2 - _k] if len(df) >= _k + 3 else None
        if _inside is None or _mother is None:
            continue
        _mother_range = float(_mother['h']) - float(_mother['l'])
        _inside_body = abs(float(_inside['c']) - float(_inside['o']))
        _inside_range = float(_inside['h']) - float(_inside['l'])
        if _mother_range >= INSIDE_MOTHER_MIN_RANGE_ATR * atr and _inside_body <= INSIDE_MAX_BODY_RATIO * _mother_range and _inside_range <= INSIDE_MAX_RANGE_RATIO * _mother_range and float(_inside['h']) < float(_mother['h']) and float(_inside['l']) > float(_mother['l']):
            inside_found = _mother
            break
    if inside_found is not None:
        if h1_up and float(c['c']) > float(inside_found['h']) and body_ratio_c >= 0.40:
            add('Inside Bar', 'buy', 'Inside Bar breakout within 3 bars')
        if h1_down and float(c['c']) < float(inside_found['l']) and body_ratio_c >= 0.40:
            add('Inside Bar', 'sell', 'Inside Bar breakdown within 3 bars')
    box = df['h'].tail(BREAKOUT_LOOKBACK + 1).iloc[:-1].max() if len(df) >= BREAKOUT_LOOKBACK + 1 else None
    box_low = df['l'].tail(BREAKOUT_LOOKBACK + 1).iloc[:-1].min() if len(df) >= BREAKOUT_LOOKBACK + 1 else None
    if box is not None and box_low is not None:
        buf = BREAKOUT_BUFFER_ATR * atr
        if h1_up and float(c['c']) > float(box) + buf and body_ratio_c >= 0.40:
            add('Breakout', 'buy', 'Breakout franche')
        elif h1_up and float(prev['c']) > float(box) + buf and float(c['l']) <= float(box) + buf and float(c['c']) > float(box):
            add('Breakout', 'buy', 'Breakout retest')
        if h1_down and float(c['c']) < float(box_low) - buf and body_ratio_c >= 0.40:
            add('Breakout', 'sell', 'Breakdown franche')
        elif h1_down and float(prev['c']) < float(box_low) - buf and float(c['h']) >= float(box_low) - buf and float(c['c']) < float(box_low):
            add('Breakout', 'sell', 'Breakdown retest')
    if len(df) >= TREND_BREAKOUT_LOOKBACK + 1:
        tb_high = df['h'].tail(TREND_BREAKOUT_LOOKBACK + 1).iloc[:-1].max()
        tb_low = df['l'].tail(TREND_BREAKOUT_LOOKBACK + 1).iloc[:-1].min()
        adx_v = float(c['adx']) if pd.notna(c['adx']) else 0.0
        if h1_up and float(c['c']) > float(tb_high) + 0.10 * atr and adx_v >= TREND_BREAKOUT_ADX_MIN and body_ratio_c >= TREND_BREAKOUT_MIN_BODY_RATIO:
            add('Trend Breakout', 'buy', 'Trend Breakout 20 bars')
        if h1_down and float(c['c']) < float(tb_low) - 0.10 * atr and adx_v >= TREND_BREAKOUT_ADX_MIN and body_ratio_c >= TREND_BREAKOUT_MIN_BODY_RATIO:
            add('Trend Breakout', 'sell', 'Trend Breakdown 20 bars')
    if len(df) >= COUNTER_TREND_LOOKBACK + 1:
        ct_high = df['h'].tail(COUNTER_TREND_LOOKBACK + 1).iloc[:-1].max()
        ct_low = df['l'].tail(COUNTER_TREND_LOOKBACK + 1).iloc[:-1].min()
        adx_v2 = float(c['adx']) if pd.notna(c['adx']) else 0.0
        rsi_v = float(c['rsi']) if pd.notna(c['rsi']) else 50.0
        sr_or_extreme_buy = (rsi_v < 30) or (sup is not None and abs(float(c['l']) - sup) <= max(0.0002, sup * 0.0015))
        sr_or_extreme_sell = (rsi_v > 70) or (res is not None and abs(float(c['h']) - res) <= max(0.0002, res * 0.0015))
        if h1_down and float(c['c']) > float(ct_high) + 0.10 * atr and adx_v2 >= COUNTER_TREND_ADX_MIN and body_ratio_c >= COUNTER_TREND_MIN_BODY_RATIO and sr_or_extreme_buy:
            add('Counter Trend Breakout', 'buy', 'Counter Trend on S/R or RSI extreme')
        if h1_up and float(c['c']) < float(ct_low) - 0.10 * atr and adx_v2 >= COUNTER_TREND_ADX_MIN and body_ratio_c >= COUNTER_TREND_MIN_BODY_RATIO and sr_or_extreme_sell:
            add('Counter Trend Breakout', 'sell', 'Counter Trend on S/R or RSI extreme')
    dist_ema_atr = abs(float(c['c']) - float(c['ema50'])) / atr if atr > 0 else 999
    if h1_up and dist_ema_atr <= PULLBACK_MAX_DIST_EMA_ATR:
        if wick_r_b >= PINBAR_MIN_WICK_RATIO and float(c['c']) > float(c['o']):
            add('Pullback', 'buy', 'Pullback to EMA50 + Pin Bar')
    if h1_down and dist_ema_atr <= PULLBACK_MAX_DIST_EMA_ATR:
        if wick_r_s >= PINBAR_MIN_WICK_RATIO and float(c['c']) < float(c['o']):
            add('Pullback', 'sell', 'Pullback to EMA50 + Pin Bar')
    if body_ratio_c >= DOUBLE_PATTERN_MIN_BODY_RATIO:
        if h1_down and close_pos <= 0.35 and _double_pattern(df, 'sell') is not None:
            add('Double Top', 'sell', 'Double Top neckline breakdown')
        if h1_up and close_pos >= 0.65 and _double_pattern(df, 'buy') is not None:
            add('Double Bottom', 'buy', 'Double Bottom neckline breakout')
    if len(df) >= 4:
        mom_high = df['h'].tail(4).iloc[:-1].max()
        mom_low = df['l'].tail(4).iloc[:-1].min()
        adx_m = float(c['adx']) if pd.notna(c['adx']) else 0.0
        rsi_m = float(c['rsi']) if pd.notna(c['rsi']) else 50.0
        if h1_up and float(c['c']) > float(mom_high) and adx_m >= MOMENTUM_ADX_MIN and body_ratio_c >= MOMENTUM_MIN_BODY_RATIO and close_pos >= 0.70 and 45 <= rsi_m <= 65:
            add('Momentum', 'buy', 'Momentum V4 - close above 3 highs')
        if h1_down and float(c['c']) < float(mom_low) and adx_m >= MOMENTUM_ADX_MIN and body_ratio_c >= MOMENTUM_MIN_BODY_RATIO and close_pos <= 0.30 and 35 <= rsi_m <= 55:
            add('Momentum', 'sell', 'Momentum V4 - close below 3 lows')
    if not signals:
        buy_diag = _build_rejection_diagnostic(
            df, instrument, c, prev, prev2, sup, res, sup_touches, res_touches,
            orb_high, orb_low, True, False
        )
        sell_diag = _build_rejection_diagnostic(
            df, instrument, c, prev, prev2, sup, res, sup_touches, res_touches,
            orb_high, orb_low, False, True
        )
        buy_gate = "" if h1_buy_ok else f" | H1 gate: {h1_status}"
        sell_gate = "" if h1_sell_ok else f" | H1 gate: {h1_status}"
        return (
            False, None, None, None, None, None, None, None, 0,
            f"BUY: {buy_diag}{buy_gate} || SELL: {sell_diag}{sell_gate}"
        )
    filtered = []
    for s in signals:
        adx_val = float(c['adx']) if pd.notna(c['adx']) else 0.0
        adx_ok = adx_val >= PAIR_CONFIG[instrument]['ADX_THRESHOLD']
        macd_ok = macd_ok_buy if s['direction'] == 'buy' else macd_ok_sell
        rsi_val = float(c['rsi']) if pd.notna(c['rsi']) else 50.0
        rsi_ok = True if s['setup_type'] == 'Counter Trend Breakout' else (RSI_GENERAL_MIN < rsi_val < RSI_GENERAL_MAX)
        h1_ok = _h1_gate_passes(s['direction'], adx_val, macd_ok, rsi_val)
        if adx_ok and macd_ok and rsi_ok and h1_ok:
            filtered.append(s)
    if not filtered:
        rej_details = []
        for s in signals:
            adx_val = float(c['adx']) if pd.notna(c['adx']) else 0.0
            adx_ok = adx_val >= PAIR_CONFIG[instrument]['ADX_THRESHOLD']
            macd_ok = macd_ok_buy if s['direction'] == 'buy' else macd_ok_sell
            rsi_val = float(c['rsi']) if pd.notna(c['rsi']) else 50.0
            rsi_ok = True if s['setup_type'] == 'Counter Trend Breakout' else (RSI_GENERAL_MIN < rsi_val < RSI_GENERAL_MAX)
            fails = []
            h1_ok = _h1_gate_passes(s['direction'], adx_val, macd_ok, rsi_val)
            if not adx_ok: fails.append(f"ADX_{adx_val:.1f}<{PAIR_CONFIG[instrument]['ADX_THRESHOLD']}")
            if not macd_ok: fails.append("MACD_flip")
            if not rsi_ok: fails.append(f"RSI_{rsi_val:.1f}∉(25-75)")
            if not h1_ok: fails.append(f"H1_blocked ({h1_status})")
            if fails:
                rej_details.append(f"{s['direction'].upper()} {s['setup_type']}[{','.join(fails)}]")
        # Explicitly report all 11 setups in both directions. The signals list
        # contains only patterns that actually triggered; without this summary,
        # the Rejected log misleadingly displayed only those matched patterns.
        matched = {(x['setup_type'], x['direction']): x for x in signals}
        scan_rows = []
        for setup_name in SETUP_PRIORITY:
            direction_states = []
            for direction in ('buy', 'sell'):
                candidate = matched.get((setup_name, direction))
                if candidate is None:
                    state = 'no_signal'
                else:
                    adx_val = float(c['adx']) if pd.notna(c['adx']) else 0.0
                    adx_ok = adx_val >= PAIR_CONFIG[instrument]['ADX_THRESHOLD']
                    macd_ok = macd_ok_buy if direction == 'buy' else macd_ok_sell
                    rsi_val = float(c['rsi']) if pd.notna(c['rsi']) else 50.0
                    rsi_ok = True if setup_name == 'Counter Trend Breakout' else (RSI_GENERAL_MIN < rsi_val < RSI_GENERAL_MAX)
                    h1_ok = _h1_gate_passes(direction, adx_val, macd_ok, rsi_val)
                    blockers = []
                    if not adx_ok: blockers.append(f"ADX={adx_val:.1f}")
                    if not macd_ok: blockers.append('MACD')
                    if not rsi_ok: blockers.append(f"RSI={rsi_val:.1f}")
                    if not h1_ok: blockers.append(f"H1={(entry - float(c['ema50'])) / 0.0001:.1f}p")
                    state = 'matched' + (f"_blocked({','.join(blockers)})" if blockers else '_eligible')
                direction_states.append(f"{direction.upper()}={state}")
            scan_rows.append(f"{setup_name}[{' / '.join(direction_states)}]")
        diag_str = ' | '.join(scan_rows)
        return (False, None, None, None, None, None, None, None, 0, f"Filtered: {diag_str}")
    scored = []
    for s in filtered:
        sc = compute_quality_score(df, s['setup_type'], instrument, s['direction'])
        scored.append({'setup_type': s['setup_type'], 'direction': s['direction'], 'reason': s['reason'], 'score': sc})
    scored_sorted = sorted(scored, key=lambda x: SETUP_PRIORITY_INDEX.get(x['setup_type'], 99))
    best = None
    for cand in scored_sorted:
        thresh = SETUP_SCORE_THRESHOLDS.get(cand['setup_type'], 60)
        if cand['score'] >= thresh:
            best = cand
            break
    if best is None:
        max_score = max(x['score'] for x in scored)
        buy_scores = " | ".join(
            f"{x['setup_type']}={x['score']:.1f}<{SETUP_SCORE_THRESHOLDS.get(x['setup_type'], 60)}"
            for x in scored if x['direction'] == 'buy'
        ) or "No BUY setup passed H1/ADX/MACD/RSI filters"
        sell_scores = " | ".join(
            f"{x['setup_type']}={x['score']:.1f}<{SETUP_SCORE_THRESHOLDS.get(x['setup_type'], 60)}"
            for x in scored if x['direction'] == 'sell'
        ) or "No SELL setup passed H1/ADX/MACD/RSI filters"
        return (
            False, None, None, None, None, None, None, None, max_score,
            f"BUY: Low scores: {buy_scores} || SELL: Low scores: {sell_scores}"
        )
    pin_valid = any(x['setup_type'] == 'Pin Bar' for x in filtered)
    if best['setup_type'] == 'Pullback' and pin_valid:
        for cand in scored_sorted:
            if cand['setup_type'] == 'Pin Bar' and cand['score'] >= SETUP_SCORE_THRESHOLDS['Pin Bar']:
                best = cand
                break
    if best['setup_type'] == 'Counter Trend Breakout' and count_counter_trend_today() >= MAX_COUNTER_TREND_PER_DAY:
        return (False, None, None, None, None, None, None, None, best['score'], f"CntTrend max {MAX_COUNTER_TREND_PER_DAY}/day (count={count_counter_trend_today()})")
    levels = setup_stop_and_target(
        df, best['direction'], entry, PAIR_CONFIG[instrument], best['setup_type'],
        orb_high=orb_high, orb_low=orb_low
    )
    if levels is None:
        if best['setup_type'] == 'ORB':
            orb_sl, orb_sl_pips, orb_error = orb_stop_details(best['direction'], entry, orb_high, orb_low)
            if orb_error:
                reject_detail = f'ORB stop unavailable: {orb_error}'
            elif orb_sl_pips is not None and orb_sl_pips < MIN_SL_PIPS:
                reject_detail = f'ORB stop too tight: {orb_sl_pips:.1f}p < {MIN_SL_PIPS}p (SL={orb_sl:.5f})'
            elif orb_sl_pips is not None and orb_sl_pips > SETUP_MAX_SL_PIPS['ORB']:
                reject_detail = f'ORB range-invalidation SL too wide: {orb_sl_pips:.1f}p > {SETUP_MAX_SL_PIPS["ORB"]}p (entry={entry:.5f}, SL={orb_sl:.5f}, ORH={float(orb_high):.5f}, ORL={float(orb_low):.5f})'
            else:
                reject_detail = f'ORB stop invalid (entry={entry:.5f}, SL={orb_sl:.5f}, distance={orb_sl_pips})'
        else:
            reject_detail = f"{best['setup_type']} SL out of range (max {SETUP_MAX_SL_PIPS.get(best['setup_type'], MAX_SL_PIPS_DEFAULT)}p)"
        return (False, None, None, None, None, None, None, None, best['score'], reject_detail)
    (sl, tp, sl_pips, rr) = levels
    risk_map = {'Pullback': RISK_PULLBACK, 'Breakout': RISK_BREAKOUT, 'Pin Bar': RISK_PINBAR, 'Inside Bar': RISK_INSIDE_BAR, 'Support': RISK_SUPPORT_RESISTANCE, 'Resistance': RISK_SUPPORT_RESISTANCE, 'Momentum': RISK_MOMENTUM_CONTINU, 'Engulfing': RISK_ENGULFING, 'ORB': RISK_ORB, 'Trend Breakout': RISK_TREND_BREAKOUT, 'Counter Trend Breakout': RISK_COUNTER_TREND_BREAKOUT, 'Double Top': RISK_DOUBLE_TOP, 'Double Bottom': RISK_DOUBLE_BOTTOM}
    base_risk = risk_map.get(best['setup_type'], 0.5)
    return (True, entry, sl, tp, sl_pips, best['direction'], best['setup_type'], base_risk, best['score'], best['reason'])

def check_closed_trade():
    global active_trade, trades_today, last_close_time, late_shutdown_required
    if active_trade is None:
        return
    try:
        trades_resp = retry_api_call(ctx.trade.list, ACCOUNT_ID, instrument=active_trade['pair'], state='OPEN', count=100)
        open_ids = [str(_extract_attr(t, 'id', '')) for t in trades_resp.body.get('trades', [])]
    except Exception as e:
        print(f'Error checking open trades: {e}')
        return

    trade_id = str(active_trade['trade_id'])
    if trade_id in open_ids:
        # TP1 state is monitored once in manage_active_trade(); avoid duplicate polling/log spam here.
        return

    fills = fetch_closing_fills(trade_id)
    if not fills:
        # Absence from OPEN plus an empty/temporarily incomplete transaction
        # response is NOT proof of an external close. Keep the trade in memory
        # and retry reconciliation on the next management cycle.
        if not active_trade.get('_close_reconcile_warned'):
            msg = f'⚠ Trade {trade_id} absent from OANDA OPEN, but no closing fill is available yet. Keeping state and retrying reconciliation; no close reason inferred.'
            print(msg)
            live_log(msg, force=True)
            active_trade['_close_reconcile_warned'] = True
        reconcile_now = datetime.now(tz)
        if reconcile_now.hour > SHUTDOWN_1205_HOUR or (reconcile_now.hour == SHUTDOWN_1205_HOUR and reconcile_now.minute >= SHUTDOWN_1205_MINUTE):
            phantom_pair = active_trade.get('pair')
            alert_msg = f'🚨 <b>Close reconciliation failed</b>\nPair: {phantom_pair}\nTrade {trade_id} is absent from OANDA OPEN but closing details could not be retrieved. Clearing phantom state so the bot stops at 12:05 instead of running to Relay. Verify the close on OANDA.'
            send_telegram_message(alert_msg)
            live_log(f'🚨 Close reconciliation failed for {phantom_pair} trade {trade_id} after 12:05; phantom state cleared, bot will stop.', force=True)
            active_trade = None
            last_close_time = reconcile_now
            save_status_json(force=True)
        return

    # Layer 1: the trade is fully closed at OANDA, cancel its standalone
    # TP1 LIMIT order immediately so it cannot stay latent.
    if active_trade.get('tp1_order_id'):
        _oanda_cancel_order(active_trade['tp1_order_id'], label=f"TP1 LIMIT cancel after full close {active_trade.get('pair')}")
        active_trade['tp1_order_id'] = None
    # Idempotency: never append or notify twice for the same OANDA trade ID.
    existing = next((x for x in closed_trades_today if str(x.get('trade_id', '')) == trade_id), None)
    if existing is None:
        entry = float(active_trade['entry_price'])
        direction = active_trade['direction']
        initial_units = abs(int(active_trade.get('initial_units') or active_trade.get('units') or 0))
        realized = 0.0
        closed_units = 0
        for fill in fills:
            units = int(fill['units'])
            realized += ((fill['price'] - entry) if direction == 'buy' else (entry - fill['price'])) * units
            closed_units += units
        close_price = (sum(float(f['price']) * int(f['units']) for f in fills) / closed_units) if closed_units > 0 else float(fills[-1]['price'])
        init_risk = float(active_trade.get('initial_risk') or 0)
        risk_cash = init_risk * initial_units
        r_mult = realized / risk_cash if risk_cash > 0 else 0.0
        reasons = sorted({f.get('reason', 'UNKNOWN') for f in fills})
        reason_raw = ','.join(reasons)
        reason_map = {
            'STOP_LOSS_ORDER': 'Stop Loss (SL)',
            'TRAILING_STOP_LOSS_ORDER': 'Trailing Stop (OANDA)',
            'TAKE_PROFIT_ORDER': 'Take Profit (TP)',
            'MARKET_ORDER': 'Market close',
            'MARGIN_CLOSEOUT': 'Margin closeout',
            'POSITION_CLOSEOUT': 'Position closeout',
        }
        reason_label = ' + '.join(reason_map.get(x, x.replace('_', ' ').title()) for x in reasons)
        opened_at = active_trade.get('opened_at')
        closed_at = fills[-1].get('time') or datetime.now(tz).isoformat()
        duration_text = 'n/a'
        try:
            opened_dt = datetime.fromisoformat(str(opened_at).replace('Z', '+00:00'))
            closed_dt = datetime.fromisoformat(str(closed_at).replace('Z', '+00:00'))
            duration_seconds = max(0, int((closed_dt - opened_dt).total_seconds()))
            duration_text = f'{duration_seconds // 60}m {duration_seconds % 60}s'
        except Exception:
            pass
        oanda_realized_cad = get_oanda_realized_pl_cad(trade_id)
        usd_cad = get_usd_cad_rate(strict=True)
        pnl_cad = float(oanda_realized_cad) if oanda_realized_cad is not None else None
        pnl_usd = realized
        closed_record = {
            'trade_id': trade_id, 'pair': active_trade['pair'],
            'type': 'Buy' if direction == 'buy' else 'Sell',
            'setup': active_trade.get('setup_type'), 'pnl': round(pnl_cad, 2) if pnl_cad is not None else None,
            'pnl_cad': round(pnl_cad, 2) if pnl_cad is not None else None,
            'pnl_usd': round(pnl_usd, 2), 'time': datetime.now(tz).strftime('%H:%M:%S'),
            'closed_at': closed_at, 'opened_at': opened_at, 'duration': duration_text,
            'r_multiple': round(r_mult, 3), 'units': initial_units, 'closed_units': closed_units,
            'entry': entry, 'exit': close_price, 'reason': reason_label, 'reason_raw': reason_raw,
            'score': active_trade.get('quality_score'), 'phase': active_trade.get('phase', 0), 'tp2': active_trade.get('tp2'), 'tp2_widened': bool(active_trade.get('tp2_widened')),
        }
        closed_trades_today.append(closed_record)
        # Persist before Telegram and before clearing active_trade. If the cloud
        # sync fails, keep the closed trade quarantined and retry next cycle.
        if not save_closed_trades_to_file():
            active_trade['_close_record_persisted'] = True
            live_log(f'⚠ Trade {trade_id} closed at OANDA but closed_trades.json cloud sync is pending; retaining reconciliation state.', force=True)
            return
        last_close_time = datetime.now(tz)
        active_trade = None
        save_status_json(force=True)
        pnl_cad_text = f'{pnl_cad:+.2f} CAD' if pnl_cad is not None else 'unavailable (OANDA P&L query failed)'
        send_telegram_message(
            f"🔴 <b>Trade closed ({trades_today}/{MAX_TRADES_PER_DAY})</b>\n"
            f"Pair: {closed_record['pair']}\nSetup: {closed_record['setup']}\n"
            f"Type: {closed_record['type']}\nEntry: {entry:.5f}\nExit: {close_price:.5f}\n"
            f"Reason: {reason_label}\nVolume closed: {closed_units}/{initial_units}\n"
            f"P&L: {pnl_cad_text}\n"
            f"R: {r_mult:+.2f}R\n"
            f"Final phase: {closed_record['phase']}\nClosed: {str(closed_at)[:10]}"
        )
        live_log(f"📉 Trade closed {closed_record['pair']} {direction} reason={reason_raw} PnL={realized:.2f} quote-currency R={r_mult:.2f}", force=True)
        return

    # A prior cycle created the record; retry cloud persistence before clearing.
    if not save_closed_trades_to_file():
        return
    active_trade = None
    last_close_time = datetime.now(tz)
    save_status_json(force=True)

def _closed_trade_direction(record):
    return str(record.get('type') or record.get('direction') or '').strip().lower()

def _closed_trade_is_loss(record):
    for key in ('pnl_cad', 'pnl', 'pnl_usd', 'r_multiple'):
        value = record.get(key)
        if value is not None:
            try:
                return float(value) < 0
            except (TypeError, ValueError):
                pass
    return False

def _closed_on_tp2(record):
    reason_raw = str(record.get('reason_raw') or '')
    reason = str(record.get('reason') or '')
    if 'TAKE_PROFIT_ORDER' not in reason_raw and 'Take Profit' not in reason:
        return False
    tp2_value = record.get('tp2')
    exit_value = record.get('exit')
    if tp2_value is None or exit_value is None:
        return True
    try:
        return abs(float(exit_value) - float(tp2_value)) <= 5 * 0.0001
    except (TypeError, ValueError):
        return True

def strict_entry_block_reason(pair, setup_type, direction):
    direction = str(direction or '').strip().lower()
    setup_norm = str(setup_type or '').strip().lower()
    # Rule 1: One Shot, One Kill - one attempt per pair, per setup type,
    # per direction and per day, whatever the outcome.
    for record in closed_trades_today:
        if record.get('pair') == pair and str(record.get('setup') or '').strip().lower() == setup_norm and _closed_trade_direction(record) == direction:
            return f"Rule 1 One Shot One Kill: {pair} {setup_type} {direction.upper()} already attempted today, no second attempt"
    # Rule 2: anti-acharnement against the trend.
    counter_trend_closed = [r for r in closed_trades_today if str(r.get('setup') or '').strip().lower() == 'counter trend breakout']
    if setup_norm == 'counter trend breakout' and counter_trend_closed:
        return "Rule 2 anti-acharnement: counter-trend attempt already used today (all pairs)"
    for record in counter_trend_closed:
        if _closed_trade_is_loss(record) and _closed_trade_direction(record) == direction:
            return f"Rule 2 anti-acharnement: losing counter-trend {direction.upper()} today, direction banned for the day"
    same_direction_losses = [r for r in closed_trades_today if _closed_trade_direction(r) == direction and _closed_trade_is_loss(r)]
    if len(same_direction_losses) >= 2:
        return f"Rule 2 anti-acharnement: 2 losing {direction.upper()} trades today, direction banned for the day"
    # Rule 3: no re-entry on pair, setup or direction after a non-TP2 close.
    for record in closed_trades_today:
        if _closed_on_tp2(record):
            continue
        if record.get('pair') == pair:
            return f"Rule 3 no re-entry: {pair} closed today without TP2/TP2 widened, pair banned for the day"
        if str(record.get('setup') or '').strip().lower() == setup_norm and setup_norm:
            return f"Rule 3 no re-entry: setup {setup_type} closed today without TP2/TP2 widened, setup banned for the day"
        if _closed_trade_direction(record) == direction and direction:
            return f"Rule 3 no re-entry: direction {direction.upper()} closed today without TP2/TP2 widened, direction banned for the day"
    return None

def place_trade(pair, price, sl, tp, direction, setup_type, risk_pct, reason, df, balance, quality_score=None):
    global active_trade, trades_today, last_close_time, late_shutdown_required, trade_opened_during_window_today, _execution_uncertain
    if active_trade is not None:
        print('Active trade exists, skipping new trade')
        return False
    if _execution_uncertain:
        print('OANDA execution state remains uncertain; new entries blocked until process restart/reconciliation to prevent duplicates')
        return False
    cleanup_orphan_limit_orders()
    strict_block = strict_entry_block_reason(pair, setup_type, direction)
    if strict_block:
        print(f'Entry blocked - {strict_block}')
        live_log(f'🚫 Entry blocked {pair} {direction.upper()} {setup_type}: {strict_block}', force=True)
        return False
    if setup_type == 'Counter Trend Breakout' and count_counter_trend_today() >= MAX_COUNTER_TREND_PER_DAY:
        print('Counter Trend max 1 per day - skipped')
        return False
    now = datetime.now(tz)
    if is_news_no_trade_window(pair, now):
        print('News no-trade window - skipped')
        return False
    try:
        resp_price = retry_api_call(ctx.pricing.get, ACCOUNT_ID, instruments=pair)
        pi = resp_price.body['prices'][0]
        bid = float(pi.bids[0].price)
        ask = float(pi.asks[0].price)
        spread = ask - bid
        pip_size = 0.0001
        spread_pips = spread / pip_size
        current_spread_ok = is_spread_ok(pair, spread)
        instant_spread_limit = PAIR_CONFIG[pair]['MAX_SPREAD_PIPS']
        instant_spread_ok = spread_pips <= instant_spread_limit
        live_log(f'💱 {pair} quote bid={bid:.5f} ask={ask:.5f} spread={spread_pips:.2f}p (instant limit {instant_spread_limit:.2f}p)', force=True)
        if not current_spread_ok or not instant_spread_ok:
            print(f'High spread {spread_pips:.2f}p (instant limit {instant_spread_limit:.2f}p; rolling average OK={current_spread_ok}) - skip trade')
            rejected_signals.append({'pair': pair, 'setup': setup_type, 'direction': direction, 'reason': f'High spread {spread_pips:.2f} pips', 'buy_reason': f'High spread {spread_pips:.2f} pips', 'sell_reason': f'High spread {spread_pips:.2f} pips', 'price': price, 'time': now.strftime('%Y-%m-%d %H:%M:%S')})
            save_rejected_to_file()
            return False

        # Do not chase a signal after the executable quote has moved materially
        # away from the signal candle reference. This is a pre-order guard: once
        # a MARKET order is sent, it cannot safely be "aborted" retroactively.
        signal_price = float(price)
        executable_quote = ask if direction == 'buy' else bid
        signal_drift_pips = abs(executable_quote - signal_price) / pip_size
        MAX_SIGNAL_DRIFT_PIPS = 4.0
        if signal_drift_pips > MAX_SIGNAL_DRIFT_PIPS:
            detail = f'Stale/displaced signal: quote={executable_quote:.5f}, signal={signal_price:.5f}, drift={signal_drift_pips:.1f}p > {MAX_SIGNAL_DRIFT_PIPS:.1f}p'
            live_log(f'⛔ {pair} entry skipped — {detail}', force=True)
            rejected_signals.append({'pair': pair, 'setup': setup_type, 'direction': direction, 'reason': detail, 'buy_reason': detail, 'sell_reason': detail, 'price': executable_quote, 'time': now.strftime('%Y-%m-%d %H:%M:%S')})
            save_rejected_to_file()
            return False

        # Signal levels are calculated from the signal candle's mid close.
        # Translate SL/TP by the same entry delta to preserve the strategy's
        # original stop distance and reward/risk ratio at the executable bid/ask.
        entry = ask if direction == 'buy' else bid
        entry_delta = entry - signal_price
        sl = float(sl) + entry_delta
        tp = float(tp) + entry_delta
        sl_distance = abs(entry - sl)
        if sl_distance <= 0 or (direction == 'buy' and sl >= bid) or (direction == 'sell' and sl <= ask):
            detail = f'Invalid attached SL after executable-price adjustment: entry={entry:.5f} bid={bid:.5f} ask={ask:.5f} SL={sl:.5f}'
            live_log(f'⛔ {pair} {detail}', force=True)
            _oanda_order_alert(pair, detail)
            return False
        if (direction == 'buy' and tp <= entry) or (direction == 'sell' and tp >= entry):
            detail = f'Invalid TP after executable-price adjustment: entry={entry:.5f} TP={tp:.5f}'
            live_log(f'⛔ {pair} {detail}', force=True)
            _oanda_order_alert(pair, detail)
            return False

        news_info = get_news_position_size_info(pair, now)
        factor = news_info.get('factor', 1.0)
        base_risk_pct = risk_pct
        adjusted_risk_pct = base_risk_pct
        account_risk = float(balance) * (float(base_risk_pct) / 100.0)
        account_currency = get_account_currency()
        if account_currency == 'CAD':
            usd_cad_rate = get_usd_cad_rate(strict=True)
            if usd_cad_rate is None:
                print('Position sizing aborted: USD/CAD conversion unavailable; no fallback rate used.')
                live_log('⛔ Entry skipped: USD/CAD conversion unavailable for CAD risk sizing.', force=True)
                return False
            quote_to_account_rate = usd_cad_rate
        elif account_currency == 'USD':
            quote_to_account_rate = 1.0
        else:
            print(f'Position sizing aborted: unsupported or unknown OANDA account currency {account_currency!r}.')
            live_log(f'⛔ Entry skipped: unsupported/unknown account currency {account_currency!r}.', force=True)
            return False

        risk_per_unit_account = sl_distance * quote_to_account_rate
        if account_risk <= 0 or risk_per_unit_account <= 0:
            print('Invalid account risk or per-unit stop risk - skip trade')
            return False
        normal_units = int(account_risk // risk_per_unit_account)
        factor = float(factor)
        if not (0 < factor <= 1):
            print(f'Invalid news size factor {factor}; skip trade')
            return False
        # News sizing applies ONLY to position volume. The setup's allocated
        # base risk is immutable and is never reduced by the news factor.
        adjusted_risk_pct = base_risk_pct  # legacy/status compatibility; equals base risk
        units = int(normal_units * factor)
        if units < 1000:
            print(f'Units {units} too small (minimum strategy size: 1000 units) - skip')
            return False

        units_signed = units if direction == 'buy' else -units
        tp1_price = entry + sl_distance * TP1_R_MULT if direction == 'buy' else entry - sl_distance * TP1_R_MULT
        tp2_price = tp
        tp1_units = min(units - 1, max(1, int(units * TP_PARTIAL_RATIO)))
        if tp1_units <= 0 or tp1_units >= units:
            print(f'Invalid TP1 partial size ({tp1_units}) for position {units} - skip trade')
            return False

        order_body = {'order': {'type': 'MARKET', 'instrument': pair, 'units': str(units_signed), 'stopLossOnFill': {'price': f'{sl:.5f}', 'timeInForce': 'GTC'}, 'takeProfitOnFill': {'price': f'{tp2_price:.5f}', 'timeInForce': 'GTC'}, 'positionFill': 'DEFAULT'}}
        # Do not blindly retry a MARKET order: a network timeout may occur after
        # OANDA accepted it. An ambiguous result is quarantined for reconciliation.
        try:
            resp = ctx.order.create(ACCOUNT_ID, order=order_body['order'])
        except Exception as order_error:
            error_body = _obj_get(order_error, 'body')
            if error_body is not None and _obj_get(error_body, 'orderRejectTransaction') is not None:
                detail = f'OANDA rejected MARKET order: {_format_oanda_order_error(error_body)}'
            else:
                _execution_uncertain = True
                detail = f'MARKET submission outcome uncertain; no automatic resend. {type(order_error).__name__}: {order_error}'
                if error_body is not None:
                    detail += f' | response={str(error_body)[:500]}'
            live_log(f'🚨 {pair} {detail}', force=True)
            _oanda_order_alert(pair, detail)
            return False

        body = getattr(resp, 'body', {}) or {}
        fill_tx = _obj_get(body, 'orderFillTransaction')
        reject_tx = _obj_get(body, 'orderRejectTransaction')
        create_tx = _obj_get(body, 'orderCreateTransaction')
        if reject_tx is not None or fill_tx is None:
            detail = _format_oanda_order_error(body) if reject_tx is not None else f'No orderFillTransaction; createTransaction={str(create_tx)[:350]}; response={str(body)[:500]}'
            live_log(f'❌ OANDA MARKET order not confirmed for {pair}: {detail}', force=True)
            _oanda_order_alert(pair, detail)
            return False

        opened_trade = _obj_get(fill_tx, 'tradeOpened')
        trade_id = _obj_get(opened_trade, 'tradeID') if opened_trade is not None else None
        if trade_id is None:
            # Never attach an arbitrary first open trade on the same instrument.
            detail = f'Fill transaction received but tradeOpened.tradeID is missing; fill={str(fill_tx)[:500]}'
            _execution_uncertain = True
            live_log(f'🚨 {pair} {detail}', force=True)
            _oanda_order_alert(pair, detail)
            return False

        # Re-anchor the planned protection levels to OANDA's confirmed MARKET fill.
        # The original stop distance, TP1 R multiple and TP2 reward distance are
        # preserved; only their absolute prices move with the actual entry.
        fill_price_raw = _obj_get(fill_tx, 'price')
        if fill_price_raw is None:
            fill_price_raw = _obj_get(opened_trade, 'price')
        try:
            fill_price = float(fill_price_raw)
        except (TypeError, ValueError):
            fill_price = 0.0
        if not (fill_price > 0):
            _execution_uncertain = True
            detail = f'Confirmed OANDA fill has no valid execution price; trade_id={trade_id}; fill={str(fill_tx)[:500]}'
            live_log(f'🚨 {pair} {detail}', force=True)
            _oanda_order_alert(pair, detail)
            return False

        planned_sl_distance = sl_distance
        planned_tp2_distance = abs(tp2_price - entry)
        if direction == 'buy':
            reanchored_sl = round(fill_price - planned_sl_distance, 5)
            reanchored_tp1 = round(fill_price + planned_sl_distance * TP1_R_MULT, 5)
            reanchored_tp2 = round(fill_price + planned_tp2_distance, 5)
        else:
            reanchored_sl = round(fill_price + planned_sl_distance, 5)
            reanchored_tp1 = round(fill_price - planned_sl_distance * TP1_R_MULT, 5)
            reanchored_tp2 = round(fill_price - planned_tp2_distance, 5)

        # OANDA already created SL/TP2 with the MARKET order. Replace both
        # dependent orders on the confirmed Trade so the server-side protection
        # matches the actual fill, and verify OANDA confirms both replacements.
        protection_reanchored = False
        immediate_protective_fill = False
        protection_body = {
            'stopLoss': {'price': f'{reanchored_sl:.5f}', 'timeInForce': 'GTC'},
            'takeProfit': {'price': f'{reanchored_tp2:.5f}', 'timeInForce': 'GTC'}
        }
        protection_url = f'https://{OANDA_URL}/v3/accounts/{ACCOUNT_ID}/trades/{trade_id}/orders'
        try:
            protection_resp = _oanda_http_retry('PUT', protection_url, protection_body)
            if protection_resp is not None and protection_resp.status_code == 200:
                protection_result = protection_resp.json()
                sl_confirmed = bool(
                    protection_result.get('stopLossOrderTransaction')
                    or protection_result.get('stopLossOrderFillTransaction')
                )
                tp2_confirmed = bool(
                    protection_result.get('takeProfitOrderTransaction')
                    or protection_result.get('takeProfitOrderFillTransaction')
                )
                protection_reanchored = sl_confirmed and tp2_confirmed
                immediate_protective_fill = bool(
                    protection_result.get('stopLossOrderFillTransaction')
                    or protection_result.get('takeProfitOrderFillTransaction')
                )
        except Exception as protection_error:
            print(f'Post-fill SL/TP re-anchoring failed: {protection_error}')

        if protection_reanchored:
            sl = reanchored_sl
            tp1_price = reanchored_tp1
            tp2_price = reanchored_tp2
            sl_distance = abs(fill_price - sl)
            live_log(
                f'🛡 Post-fill protection re-anchored {pair}: fill={fill_price:.5f} '
                f'SL={sl:.5f} TP1={tp1_price:.5f} TP2={tp2_price:.5f} '
                f'(planned SL distance preserved: {sl_distance / pip_size:.1f}p)',
                force=True
            )
        else:
            # Keep the original OANDA-attached SL/TP2 if their replacement was
            # not positively confirmed. Track the actual fill and actual SL risk;
            # do not pretend that the planned stop distance was preserved.
            _execution_uncertain = True
            sl_distance = abs(fill_price - sl)
            if sl_distance <= 0:
                detail = f'Post-fill protection update failed and existing SL is invalid; trade_id={trade_id}, fill={fill_price:.5f}, SL={sl:.5f}'
                live_log(f'🚨 {pair} {detail}', force=True)
                _oanda_order_alert(pair, detail)
                return False
            tp1_price = (
                round(fill_price + sl_distance * TP1_R_MULT, 5)
                if direction == 'buy'
                else round(fill_price - sl_distance * TP1_R_MULT, 5)
            )
            detail = (
                f'Post-fill SL/TP2 replacement was not confirmed by OANDA; '
                f'keeping original attached protection. Trade {trade_id}, fill={fill_price:.5f}, '
                f'actual SL distance={sl_distance / pip_size:.1f}p. New entries blocked.'
            )
            live_log(f'🚨 {pair} {detail}', force=True)
            _oanda_order_alert(pair, detail)

        tp1_order_id = None
        if not immediate_protective_fill:
            try:
                tp1_units_signed = -tp1_units if direction == 'buy' else tp1_units
                tp1_body = {'order': {'type': 'LIMIT', 'instrument': pair, 'units': str(tp1_units_signed), 'price': f'{tp1_price:.5f}', 'timeInForce': 'GTC', 'positionFill': 'REDUCE_ONLY'}}
                tp1_resp = ctx.order.create(ACCOUNT_ID, order=tp1_body['order'])
                tp1_create_tx = _obj_get(getattr(tp1_resp, 'body', {}) or {}, 'orderCreateTransaction')
                tp1_order_id = _obj_get(tp1_create_tx, 'id') if tp1_create_tx is not None else None
                if tp1_order_id is None:
                    _execution_uncertain = True
                    _oanda_order_alert(pair, f'TP1 LIMIT response did not contain orderCreateTransaction.id after confirmed entry {trade_id}.')
            except Exception as e:
                print(f'TP1 limit creation failed: {e}')
                _execution_uncertain = True
                _oanda_order_alert(pair, f'TP1 LIMIT creation failed after confirmed entry: {type(e).__name__}: {e}')

        atr_val = float(df.iloc[-1]['atr']) if pd.notna(df.iloc[-1]['atr']) else 0.0
        active_trade = {'trade_id': str(trade_id), 'tp1_order_id': tp1_order_id, 'pair': pair, 'units': units_signed, 'initial_units': abs(units_signed), 'entry_price': fill_price, 'sl': sl, 'tp1': tp1_price, 'tp2': tp2_price, 'tp2_initial': tp2_price, 'tp2_initial_locked': False, 'tp': tp2_price, 'direction': direction, 'setup_type': setup_type, 'risk_percent': base_risk_pct, 'base_risk_percent': base_risk_pct, 'adjusted_risk_percent': adjusted_risk_pct, 'news_factor': factor, 'news_impact': news_info.get('impact'), 'news_currency': news_info.get('currency'), 'initial_risk': sl_distance, 'be_triggered': False, 'tp1_hit': False, 'tp2_widened': False, 'peak_profit_pips': 0.0, 'last_peak_time': now.isoformat(), 'time_lock_done': False, 'regime_adverse_handled': False, 'checkpoint_sent': False, 'opened_at': now.isoformat(), 'atr': atr_val, 'quality_score': float(quality_score) if quality_score is not None else None, 'early_secure_done': False, 'early_widen_done': False, 'phase': 0, 'trailing_active': False, 'trailing_stop_active': False, 'trailing_stop_order_id': None, 'trailing_stop_distance': None, 'trailing_stop_last_attempt': 0.0}
        trades_today += 1
        last_close_time = None
        live_log(f"Trade opened: {pair} {direction} {setup_type} @ {fill_price:.5f} SL {sl:.5f} TP1 {tp1_price:.5f} TP2 {tp2_price:.5f} units {units} (normal {normal_units} x news volume factor {factor:.2f}) allocated base risk {base_risk_pct:.3f}% (unchanged) - {reason}", force=True)
        slippage_pips_calc = abs(fill_price - signal_price) / pip_size
        rr_ratio_calc = abs(tp2_price - fill_price) / sl_distance if sl_distance > 0 else 0.0
        msg = f"✅ <b>Trade opened ({trades_today}/{MAX_TRADES_PER_DAY})</b>\nPair: {pair}\nSetup: {setup_type.upper()}\nType: {direction.upper()}\nBase risk: {base_risk_pct:.3f}% (allocated risk — unchanged)\nVolume: {units} units ({int(factor*100)}% of normal size)\nEntry: {fill_price:.5f} (slippage {slippage_pips_calc:.1f}p)\nSpread: {spread_pips:.2f} pips\nInitial SL (Fixed): {sl:.5f} — Phase 0, trailing OFF\nTP1: {tp1_price:.5f} ({TP1_R_MULT:.2f}R, {TP_PARTIAL_RATIO:.0%}) - Server-side Limit\nTP2: {tp2_price:.5f} ({rr_ratio_calc:.1f}R)\nR/R: 1:{rr_ratio_calc:.1f}\nScore: {float(quality_score):.1f}\nTime: {datetime.now(tz).strftime('%Y-%m-%d %H:%M:%S')}"
        send_telegram_message(msg)
        save_status_json(force=True)
        if immediate_protective_fill:
            live_log(f'⚠ {pair} a protective order filled immediately during post-fill re-anchoring; synchronizing trade state.', force=True)
            check_closed_trade()
            save_status_json(force=True)
        return True
    except Exception as e:
        print(f'place_trade error: {e}')
        traceback.print_exc()
        return False

def close_partial_position(units_to_close, expected_remaining=None):
    global active_trade
    if active_trade is None:
        return False
    try:
        direction = active_trade['direction']
        # OANDA position-close API expects longUnits or shortUnits.
        # A generic signed 'units' field is silently ignored: the call
        # returns without error but closes nothing (observed 2026-12-24).
        if direction == 'buy':
            body = {'longUnits': str(int(units_to_close))}
        else:
            body = {'shortUnits': str(int(units_to_close))}
        resp = ctx.position.close(ACCOUNT_ID, active_trade['pair'], data=body)
        resp_body = getattr(resp, 'body', {}) or {}
        fill_tx = resp_body.get('longOrderFillTransaction') or resp_body.get('shortOrderFillTransaction')
        if fill_tx is None:
            print(f'Partial close NOT confirmed by OANDA (no fill transaction): {str(resp_body)[:300]}')
            live_log(f"⚠ Partial close of {units_to_close} units on {active_trade['pair']} not confirmed by OANDA, no fill received", force=True)
            return False
        filled_units = abs(int(float(_extract_attr(fill_tx, 'units', 0) or 0)))
        if filled_units <= 0:
            print(f'Partial close fill reports 0 units: {str(resp_body)[:300]}')
            return False
        current_units = int(active_trade.get('units') or 0)
        if current_units > 0:
            active_trade['units'] = max(0, current_units - filled_units)
        elif current_units < 0:
            active_trade['units'] = min(0, current_units + filled_units)
        print(f'Partial close confirmed: {filled_units} units closed on {active_trade["pair"]}')
        return True
    except Exception as e:
        print(f'Partial close failed: {e}')
        return False

def close_full_position_market():
    global active_trade
    if active_trade is None:
        return False
    try:
        resp = ctx.position.close(ACCOUNT_ID, active_trade['pair'])
        print('Full close OK')
        return True
    except Exception as e:
        print(f'Full close failed: {e}')
        return False

def manage_active_trade():
    global active_trade, _regime_adverse_streak
    if active_trade is None:
        return
    now = datetime.now(tz)
    pair = active_trade['pair']
    direction = active_trade['direction']
    try:
        resp_price = ctx.pricing.get(ACCOUNT_ID, instruments=pair)
        pi = resp_price.body['prices'][0]
        bid = float(pi.bids[0].price)
        ask = float(pi.asks[0].price)
        current_price = bid if direction == 'sell' else ask
    except Exception as e:
        print(f'Pricing error in manage: {e}')
        return
    entry = active_trade['entry_price']
    sl = active_trade['sl']
    tp1 = active_trade['tp1']
    tp2 = active_trade['tp2']
    initial_risk = active_trade['initial_risk']
    live_metrics = fetch_oanda_trade_live_metrics(active_trade['trade_id'])
    if live_metrics is not None and live_metrics.get('current_units'):
        active_trade['units'] = int(live_metrics['current_units']) if direction == 'buy' else -abs(int(live_metrics['current_units']))
    if initial_risk <= 0:
        if not active_trade.get('_initial_risk_alert_sent'):
            active_trade['_initial_risk_alert_sent'] = True
            send_telegram_message(f"🚨 <b>Active trade management blocked</b> · {pair}\ninitial_risk unavailable after recovery. Verify SL on OANDA.")
        return
    if direction == 'buy':
        profit_pips = (current_price - entry) / 0.0001
        r_mult = (current_price - entry) / initial_risk
    else:
        profit_pips = (entry - current_price) / 0.0001
        r_mult = (entry - current_price) / initial_risk
    if profit_pips > active_trade.get('peak_profit_pips', 0):
        active_trade['peak_profit_pips'] = profit_pips
        active_trade['last_peak_time'] = now.isoformat()
    if not active_trade.get('early_secure_done') and r_mult >= EARLY_SECURE_R:
        be_price = entry + EARLY_SECURE_BE_OFFSET_PIPS * 0.0001 if direction == 'buy' else entry - EARLY_SECURE_BE_OFFSET_PIPS * 0.0001
        try:
            confirmed = _oanda_update_trade_order(
                active_trade['trade_id'],
                {'stopLoss': {'price': f'{be_price:.5f}', 'timeInForce': 'GTC'}},
                'Early Secure Stop Loss'
            )
            if confirmed:
                active_trade['sl'] = be_price
                active_trade['be_triggered'] = True
                active_trade['early_secure_done'] = True
                active_trade['phase'] = max(active_trade.get('phase', 0), 1)
                live_log(f"Early Secure 0.70R -> BE+2 {pair} @ {be_price:.5f}", force=True)
                send_telegram_message(f"🛡 <b>Early Secure (Phase 1)</b> · {pair} {direction.upper()}\nProfit {r_mult:.2f}R ({profit_pips:.1f}p). SL -> BE+{EARLY_SECURE_BE_OFFSET_PIPS:.0f}p.")
        except Exception as e:
            print(f'Early Secure failed: {e}')
    if not active_trade.get('tp1_hit') and active_trade.get('tp1_order_id'):
        try:
            oresp = retry_api_call(ctx.order.get, ACCOUNT_ID, active_trade['tp1_order_id'])
            ostate = oresp.body.get('order', {}).get('state') if isinstance(oresp.body.get('order'), dict) else getattr(oresp.body.get('order', None), 'state', None)
            if ostate == 'FILLED':
                active_trade['tp1_hit'] = True
                active_trade['phase'] = 3
                live_log(f'TP1 hit {pair}', force=True)
                tp1_pnl_cad = get_oanda_realized_pl_cad(active_trade['trade_id']) + get_oanda_unrealized_pl_cad(active_trade['trade_id'])
                send_telegram_message(f"✅ <b>TP1 hit</b> · {pair} {direction.upper()}\nProfit {profit_pips:.1f}p ({r_mult:.2f}R) — Phase 3: OANDA native trailing stop (ATR distance)\nP&L: {tp1_pnl_cad:+.2f} CAD (OANDA)")
        except Exception:
            pass
    if active_trade.get('tp1_hit') and not active_trade.get('tp2_widened') and active_trade.get('setup_type') in TP2_WIDEN_SETUPS:
        if r_mult >= TP2_WIDEN_TRIGGER:
            tp2_initial_val = active_trade.get('tp2_initial', tp2)
            new_tp2 = entry + (tp2 - entry) * TP2_WIDEN_FACTOR if direction == 'buy' else entry - (entry - tp2) * TP2_WIDEN_FACTOR
            confirmed = _oanda_update_trade_order(
                active_trade['trade_id'],
                {'takeProfit': {'price': f'{new_tp2:.5f}', 'timeInForce': 'GTC'}},
                'TP2 widening'
            )
            if confirmed:
                active_trade['tp2'] = new_tp2
                active_trade['tp'] = new_tp2
                active_trade['tp2_widened'] = True
                live_log(f'TP2 widened x{TP2_WIDEN_FACTOR} {pair} TP2 at opening {tp2_initial_val:.5f} -> New TP2 {new_tp2:.5f}', force=True)
                send_telegram_message(f"🔁 <b>TP2 widened</b> · {pair} x{TP2_WIDEN_FACTOR}\nTP2 at opening {tp2_initial_val:.5f} -> New TP2 {new_tp2:.5f} ({active_trade.get('setup_type')})")
    if active_trade.get('tp2_widened') and not active_trade.get('tp2_initial_locked'):
        lock_level = active_trade.get('tp2_initial')
        if lock_level:
            lock_trigger = TP2_LOCK_TRIGGER_PIPS * 0.0001
            lock_crossed = (direction == 'buy' and current_price >= lock_level + lock_trigger) or (direction == 'sell' and current_price <= lock_level - lock_trigger)
            if lock_crossed:
                confirmed = _oanda_update_trade_order(
                    active_trade['trade_id'],
                    {'stopLoss': {'price': f'{lock_level:.5f}', 'timeInForce': 'GTC'}},
                    'TP2 initial lock'
                )
                if confirmed:
                    active_trade['sl'] = lock_level
                    active_trade['tp2_initial_locked'] = True
                    live_log(f'Fixed SL moved to initial TP2 level {pair} SL -> {lock_level:.5f}', force=True)
                    send_telegram_message(f"🔒 Fixed SL now moved to initial TP2 level · {pair}, SL -> {lock_level:.5f}.")
    if not active_trade.get('checkpoint_sent') and active_trade.get('opened_at'):
        checkpoint_opened = datetime.fromisoformat(active_trade['opened_at'])
        if checkpoint_opened.tzinfo is None:
            checkpoint_opened = tz.localize(checkpoint_opened)
        checkpoint_age_min = (now - checkpoint_opened).total_seconds() / 60
        if checkpoint_age_min >= CHECKPOINT_AFTER_MINUTES:
            active_trade['checkpoint_sent'] = True
            phase = active_trade.get('phase', 0)
            send_telegram_message(f"📊 <b>Checkpoint +{CHECKPOINT_AFTER_MINUTES}m</b> · {pair} {direction.upper()} {active_trade.get('setup_type')}\nEntry {entry:.5f} | Now {current_price:.5f} | Profit {profit_pips:.1f}p ({r_mult:.2f}R) | Peak {active_trade.get('peak_profit_pips', 0):.1f}p | Phase {phase} | Age {checkpoint_age_min:.0f}m")
            live_log(f"Checkpoint +{CHECKPOINT_AFTER_MINUTES}m {pair} Profit {profit_pips:.1f}p Phase {phase} Age {checkpoint_age_min:.0f}m", force=True)
    if not active_trade.get('stagnation_done') and not active_trade.get('tp1_hit'):
        last_peak_str = active_trade.get('last_peak_time')
        if last_peak_str:
            last_peak = datetime.fromisoformat(last_peak_str)
            if last_peak.tzinfo is None:
                last_peak = tz.localize(last_peak)
            if (now - last_peak).total_seconds() / 60 >= STAGNATION_MINUTES:
                be_price_stag = entry + EARLY_SECURE_BE_OFFSET_PIPS * 0.0001 if direction == 'buy' else entry - EARLY_SECURE_BE_OFFSET_PIPS * 0.0001
                # Never move the SL to breakeven when price is already beyond
                # it on the losing side: the new SL would sit past the current
                # price and execute immediately at a loss (observed 2026-12-24,
                # Phase 0 trade killed by its own Stagnation Lock).
                price_beyond_be = current_price > be_price_stag if direction == 'buy' else current_price < be_price_stag
                if not price_beyond_be:
                    active_trade['stagnation_done'] = True
                    phase_now = active_trade.get('phase', 0)
                    send_telegram_message(f"🔒 <b>Stagnation Lock</b> · {pair} {direction.upper()}\nPrice stagnant {STAGNATION_MINUTES}m, below breakeven. Phase {phase_now}, SL unchanged at {active_trade.get('sl', 0):.5f}.")
                    live_log(f'🔒 Stagnation Lock Phase {phase_now} on {pair}: price beyond breakeven on losing side, SL left unchanged', force=True)
                try:
                    if not price_beyond_be:
                        raise RuntimeError('stagnation SL skipped: price beyond breakeven')
                    confirmed = _oanda_update_trade_order(
                        active_trade['trade_id'],
                        {'stopLoss': {'price': f'{be_price_stag:.5f}', 'timeInForce': 'GTC'}},
                        'Stagnation Lock Stop Loss'
                    )
                    if confirmed:
                        active_trade['sl'] = be_price_stag
                        active_trade['stagnation_done'] = True
                        send_telegram_message(f"🔒 <b>Stagnation Lock</b> · {pair} {direction.upper()}\nPrice stagnant {STAGNATION_MINUTES}m. Phase {active_trade.get('phase', 0)}, SL -> <b>Breakeven+{EARLY_SECURE_BE_OFFSET_PIPS:.0f}p</b> ({be_price_stag:.5f}).")
                        live_log(f"🔒 Stagnation Lock Phase {active_trade.get('phase', 0)} on {pair}: SL -> BE+{EARLY_SECURE_BE_OFFSET_PIPS:.0f}p", force=True)
                except RuntimeError:
                    pass
                except Exception as e:
                    print(f'Stagnation Lock SL failed: {e}')
    if active_trade.get('tp1_hit'):
        atr_val = float(active_trade.get('atr') or 0.0)
        if atr_val > 0:
            trail_dist = min(max(TRAILING_ATR_MULT * atr_val, TRAILING_MIN_PIPS * 0.0001), TRAILING_MAX_PIPS * 0.0001)
            early_widen_triggered = r_mult >= EARLY_WIDEN_R and not active_trade.get('early_widen_done')
            if early_widen_triggered:
                trail_dist = min(max(EARLY_WIDEN_ATR_MULT * atr_val, TRAILING_MIN_PIPS * 0.0001), TRAILING_MAX_PIPS * 0.0001)

            # First reconcile with OANDA: do not rely only on a local phase flag.
            if not active_trade.get('trailing_stop_active'):
                now_ts = time.time()
                last_attempt = float(active_trade.get('trailing_stop_last_attempt') or 0.0)
                if now_ts - last_attempt >= 60:
                    active_trade['trailing_stop_last_attempt'] = now_ts
                    try:
                        trade_json = fetch_trade_raw(active_trade['trade_id'])
                        existing_ts = _get_existing_trailing_stop(trade_json)
                        if existing_ts:
                            active_trade['trailing_stop_active'] = True
                            active_trade['trailing_stop_order_id'] = existing_ts.get('id')
                            active_trade['trailing_stop_distance'] = float(existing_ts.get('distance') or trail_dist)
                            live_log(
                                f'🛡 OANDA ATR Trailing Stop confirmed {pair}: order={existing_ts.get("id")} distance={active_trade["trailing_stop_distance"]:.5f}',
                                force=True
                            )
                        else:
                            created, ts_order_id = _oanda_create_trailing_stop_order(
                                active_trade['trade_id'], trail_dist
                            )
                            if created:
                                active_trade['trailing_stop_active'] = True
                                active_trade['trailing_stop_order_id'] = ts_order_id
                                active_trade['trailing_stop_distance'] = trail_dist
                                active_trade['trailing_active'] = True
                                active_trade['phase'] = max(active_trade.get('phase', 0), 3)
                                if early_widen_triggered:
                                    active_trade['early_widen_done'] = True
                                live_log(
                                    f'🛡 OANDA TRAILING_STOP_LOSS CREATED {pair}: order={ts_order_id} distance={trail_dist:.5f} ({trail_dist / 0.0001:.1f}p)',
                                    force=True
                                )
                            else:
                                live_log(
                                    f'⚠ Phase 3: OANDA trailing order not confirmed for {pair}; fixed-SL ATR fallback remains active.',
                                    force=True
                                )
                    except Exception as e:
                        live_log(f'⚠ Phase 3 trailing-order check/create failed {pair}: {type(e).__name__}: {e}', force=True)

            # Phase 3: native OANDA trailing stop, with the fixed SL as a floor (BE+2, then initial TP2 level once locked).
            if early_widen_triggered and active_trade.get('trailing_stop_active'):
                active_trade['early_widen_done'] = True
        else:
            if not active_trade.get('phase3_atr_warning_sent'):
                active_trade['phase3_atr_warning_sent'] = True
                live_log(f'⚠ Phase 3 blocked for {pair}: ATR unavailable/zero; no native trailing order can be created.', force=True)
    if not active_trade.get('time_lock_done'):
        opened = datetime.fromisoformat(active_trade['opened_at']) if active_trade.get('opened_at') else now
        if opened.tzinfo is None:
            opened = tz.localize(opened)
        age_min = (now - opened).total_seconds() / 60
        if opened.hour < ORB_CUTOFF_HOUR:
            in_window = (now.hour == TIME_LOCK_WINDOW_START_H and now.minute >= TIME_LOCK_WINDOW_START_M) or (now.hour == TIME_LOCK_WINDOW_END_H and now.minute <= TIME_LOCK_WINDOW_END_M) or (TIME_LOCK_WINDOW_START_H < now.hour < TIME_LOCK_WINDOW_END_H)
            time_lock_window_label = f"{TIME_LOCK_WINDOW_START_H:02d}:{TIME_LOCK_WINDOW_START_M:02d}-{TIME_LOCK_WINDOW_END_H:02d}:{TIME_LOCK_WINDOW_END_M:02d}"
        else:
            time_lock_start = opened + timedelta(minutes=TIME_LOCK_MIN_TRADE_AGE_MIN)
            time_lock_end = opened.replace(hour=TIME_LOCK_LATE_WINDOW_END_H, minute=TIME_LOCK_LATE_WINDOW_END_M, second=0, microsecond=0)
            in_window = time_lock_start <= now <= time_lock_end
            time_lock_window_label = f"{time_lock_start.strftime('%H:%M')}-{time_lock_end.strftime('%H:%M')}"
        if in_window and age_min >= TIME_LOCK_MIN_TRADE_AGE_MIN:
            peak = active_trade.get('peak_profit_pips', 0)
            tp1_dist_pips = abs(tp1 - entry) / 0.0001 if tp1 else 0
            if tp1_dist_pips > 0 and TIME_LOCK_PEAK_MIN_FRACTION <= (peak / tp1_dist_pips if tp1_dist_pips else 0) <= TIME_LOCK_PEAK_MAX_FRACTION:
                retrace = (peak - profit_pips) / peak if peak > 0 else 0
                if retrace >= TIME_LOCK_RETRACE_MIN:
                    units_to_close = int(abs(int(active_trade['units'])) * TIME_LOCK_CLOSE_PCT)
                    if close_partial_position(units_to_close):
                        active_trade['time_lock_done'] = True
                        live_log(f'⏱ Time Lock: partial {TIME_LOCK_CLOSE_PCT:.0%} {pair}', force=True)
                        send_telegram_message(f"⏱ <b>Time Lock {time_lock_window_label}</b> · {pair}\nPeak {peak:.1f}p, now {profit_pips:.1f}p (retrace {retrace:.0%}). Partial close {TIME_LOCK_CLOSE_PCT:.0%}.")
    try:
        df_reg = get_candles(pair, count=100, granularity=REGIME_GRANULARITY)
        if len(df_reg) >= 2:
            rc = df_reg.iloc[-1]
            signals_against = 0
            sig_list = []
            if direction == 'buy':
                if float(rc['c']) < float(rc['ema50']):
                    signals_against += 1
                    sig_list.append('Price < EMA50')
                if float(rc['minus_di']) > float(rc['plus_di']):
                    signals_against += 1
                    sig_list.append('DI- > DI+')
                if pd.notna(rc['macd_line']) and pd.notna(rc['macd_signal']) and float(rc['macd_line']) < float(rc['macd_signal']):
                    signals_against += 1
                    sig_list.append('MACD < Signal')
            else:
                if float(rc['c']) > float(rc['ema50']):
                    signals_against += 1
                    sig_list.append('Price > EMA50')
                if float(rc['plus_di']) > float(rc['minus_di']):
                    signals_against += 1
                    sig_list.append('DI+ > DI-')
                if pd.notna(rc['macd_line']) and pd.notna(rc['macd_signal']) and float(rc['macd_line']) > float(rc['macd_signal']):
                    signals_against += 1
                    sig_list.append('MACD > Signal')
            if signals_against >= REGIME_ADVERSE_MIN_SIGNALS:
                _regime_adverse_streak += 1
            else:
                _regime_adverse_streak = 0
            if _regime_adverse_streak >= REGIME_CONFIRM_BARS and not active_trade.get('regime_adverse_handled'):
                peak = active_trade.get('peak_profit_pips', 0)
                tp1_dist_pips = abs(tp1 - entry) / 0.0001 if tp1 else 0
                if tp1_dist_pips > 0 and (peak / tp1_dist_pips) >= REGIME_ADVERSE_MIN_PEAK_FRACTION:
                    units_to_close = int(abs(int(active_trade['units'])) * REGIME_ADVERSE_CLOSE_PCT)
                    if close_partial_position(units_to_close):
                        active_trade['regime_adverse_handled'] = True
                        live_log(f'Regime adverse partial {REGIME_ADVERSE_CLOSE_PCT:.0%} {pair}', force=True)
                        send_telegram_message(f"⚠ <b>Regime Adverse</b> · {pair}\nSignals: {', '.join(sig_list)} ({_regime_adverse_streak} bars). Partial close {REGIME_ADVERSE_CLOSE_PCT:.0%}.")
                        _regime_adverse_streak = 0
    except Exception as e:
        print(f'Regime check failed: {e}')
    save_status_json()

def _health_check_oanda():
    try:
        url = f'https://{OANDA_URL}/v3/accounts/{ACCOUNT_ID}/summary'
        r = requests.get(url, headers=_oanda_headers(), timeout=10)
        if r.status_code == 200:
            print('✅ OANDA health check OK (HTTP 200)')
            _oanda_mark_success()
            return True
        print(f'⚠ OANDA health check HTTP {r.status_code}: {r.text[:200]}')
        return False
    except Exception as e:
        print(f'❌ OANDA health check FAILED: {type(e).__name__}: {e}')
        return False

def main():
    global trades_today, last_trade_date, last_close_time, late_shutdown_required, trade_opened_during_window_today, daily_start_balance, BOT_STATUS, active_trade, _regime_adverse_streak, _last_news_block_message_sent, _critical_alert_sent, _last_news_pause_event, _last_reminder_minute, Forced_close_happened
    # FX market fully closed on Christmas Day and New Year's Day.
    # Stop within seconds of startup, silently: no Telegram, no scan.
    _startup_date = datetime.now(tz)
    if (_startup_date.month, _startup_date.day) in ((12, 25), (1, 1)):
        print(f'FX market closed today ({_startup_date.strftime("%Y-%m-%d")}) - bot stopping silently.')
        return
    print('Forex Sniper V7 recalibre starting...')
    if os.path.exists(STATUS_FILE):
        try:
            with open(STATUS_FILE, 'r') as _f:
                _saved_status = json.load(_f)
            if str(_saved_status.get('time') or '')[:10] == datetime.now(tz).strftime('%Y-%m-%d'):
                _regime_adverse_streak = int(_saved_status.get('regime_adverse_streak') or 0)
                if _saved_status.get('last_close_time'):
                    _restored_close = datetime.fromisoformat(_saved_status['last_close_time'])
                    last_close_time = _restored_close if _restored_close.tzinfo else tz.localize(_restored_close)
        except Exception as _e:
            print(f'Could not restore session state from status.json: {_e}')
    load_closed_trades_from_file()
    load_rejected_from_file()
    startup_now = datetime.now(tz)
    is_afternoon_start = startup_now.hour > 12 or (startup_now.hour == 12 and startup_now.minute >= 30)
    if not _health_check_oanda():
        send_telegram_message('🚨 <b>OANDA unreachable at startup</b>\nRetrying 3× with 60s delay before exit. No conclusion about active trades until OANDA answers.')
        live_log('❌ OANDA unreachable at startup — retry loop (3 attempts)', force=True)
        _startup_ok = False
        for _i in range(3):
            time.sleep(60)
            if _health_check_oanda():
                _startup_ok = True
                break
            live_log(f'❌ OANDA retry {_i+1}/3 failed', force=True)
        if not _startup_ok:
            msg = '🛑 <b>Bot stopped — OANDA unreachable at startup (3 attempts)</b>\nCheck https://www.oandastatus.com'
            send_telegram_message(msg)
            live_log(msg.replace('<b>', '').replace('</b>', ''), force=True)
            BOT_STATUS = 'stopped'
            save_status_json(force=True)
            return
    position_checked = load_existing_open_position()
    load_attempt = 0
    while not position_checked and load_attempt < 3:
        load_attempt += 1
        live_log(f'❌ Open-position check failed at startup — retry {load_attempt}/3 in 60s; not concluding no active trade.', force=True)
        time.sleep(60)
        position_checked = load_existing_open_position()
    if position_checked:
        cleanup_orphan_limit_orders()
    if not position_checked:
        msg = '🛑 <b>Bot stopped — open-position check failed at startup (3 attempts)</b>\nActive-trade state unknown. Verify on OANDA.'
        send_telegram_message(msg)
        live_log(msg.replace('<b>', '').replace('</b>', ''), force=True)
        BOT_STATUS = 'stopped'
        save_status_json(force=True)
        return
    trades_today = count_all_trades_today()
    print(f'Trades today at startup: {trades_today}')
    if is_afternoon_start and active_trade is None:
        live_log('Afternoon/Relay start with no active trade confirmed on OANDA; exiting silently, no Relay takeover.', force=True)
        BOT_STATUS = 'stopped'
        save_status_json(force=True)
        return
    if not is_afternoon_start:
        news_status = get_startup_news_status()
        startup_msg = f"🟢 <b>Forex Sniper 7-12 started</b> | Multi-Setup, priority ranking setups, score thresholds per setup, max {MAX_TRADES_PER_DAY} trades/day, buffer {MIN_MINUTES_BETWEEN_TRADES} min, {DAILY_LOSS_LIMIT_PERCENT:.0f}% daily loss limit, news downsizing at entry only — State machine: Phase 0 (fixed SL) -> Phase 1 (Early Secure at {EARLY_SECURE_R:.2f}R and BE+{EARLY_SECURE_BE_OFFSET_PIPS:.0f} pips) -> Phase 2 (TP1 at {TP1_R_MULT:.2f}R) -> Phase 3 (OANDA native trailing stop, ATR distance). ({trades_today} trade already taken)\n📅 News pause: {NEWS_BLOCK_PRE_MINUTES} min pre + {NEWS_BLOCK_POST_MINUTES} min post.\n\n"
        if news_status:
            startup_msg += build_startup_news_section(news_status)
        else:
            startup_msg += '📰 <b>Today Upcoming Forex news:</b>\nNo relevant EUR / GBP / USD news today.'
        send_telegram_message(startup_msg)
    live_log('Bot V7 started', force=True)

    relay_now = datetime.now(tz)
    if active_trade is not None and (relay_now.hour > 12 or (relay_now.hour == 12 and relay_now.minute >= 30)):
        relay_pnl_cad = get_oanda_unrealized_pl_cad(active_trade['trade_id'])
        relay_be = "✅" if active_trade.get('be_triggered') or active_trade.get('early_secure_done') else "❌"
        relay_early = "✅" if active_trade.get('early_secure_done') else "❌"
        relay_metrics = fetch_oanda_trade_live_metrics(active_trade['trade_id'])
        relay_runner = abs(int(relay_metrics['current_units'])) if relay_metrics is not None and relay_metrics.get('current_units') else abs(int(active_trade['units']))
        relay_phase = active_trade.get('phase', 0)
        relay_tp2 = active_trade.get('tp2', 0)
        relay_next_parts = []
        relay_opened = None
        if active_trade.get('opened_at'):
            try:
                relay_opened = datetime.fromisoformat(active_trade['opened_at'])
                if relay_opened.tzinfo is None:
                    relay_opened = tz.localize(relay_opened)
            except Exception:
                relay_opened = None
        if relay_opened is not None and not active_trade.get('checkpoint_sent'):
            relay_next_parts.append(f"Checkpoint {(relay_opened + timedelta(minutes=CHECKPOINT_AFTER_MINUTES)).strftime('%H:%M')}")
        if relay_opened is not None and not active_trade.get('time_lock_done'):
            if relay_opened.hour < ORB_CUTOFF_HOUR:
                relay_next_parts.append(f"Time Lock until {TIME_LOCK_WINDOW_END_H:02d}:{TIME_LOCK_WINDOW_END_M:02d}")
            else:
                relay_next_parts.append(f"Time Lock until {TIME_LOCK_LATE_WINDOW_END_H:02d}:{TIME_LOCK_LATE_WINDOW_END_M:02d}")
        if not active_trade.get('stagnation_done') and not active_trade.get('tp1_hit') and active_trade.get('last_peak_time'):
            try:
                relay_last_peak = datetime.fromisoformat(active_trade['last_peak_time'])
                if relay_last_peak.tzinfo is None:
                    relay_last_peak = tz.localize(relay_last_peak)
                relay_next_parts.append(f"Stagnation if no new peak before {(relay_last_peak + timedelta(minutes=STAGNATION_MINUTES)).strftime('%H:%M')}")
            except Exception:
                pass
        relay_next = ('\nNext: ' + ' · '.join(relay_next_parts)) if relay_next_parts else ''
        relay_msg = f"🔄 <b>Relay takeover</b> • {relay_now.strftime('%H:%M')} ET\n<b>Session: {trades_today}/{MAX_TRADES_PER_DAY} trades</b>\n\n🔥 <b>Active Trade on {active_trade['pair']} ({active_trade['direction'].upper()})</b>\nEntry: {active_trade['entry_price']:.5f} • SL: {active_trade['sl']:.5f}\nTP2 {relay_tp2:.5f} • Runner {relay_runner} units\nPhase: {relay_phase}\nBE secured: {relay_be}\nEarly Secure: {relay_early}\nP&L: {relay_pnl_cad:+.2f} CAD{relay_next}\n\nRelay runs until 17:05 ET (forced close at 16:55)."
        send_telegram_message(relay_msg)
        live_log(f"Relay takeover {active_trade['pair']} at {relay_now.strftime('%H:%M')}", force=True)

    while True:
        try:
            now = datetime.now(tz)
            today_str = now.strftime('%Y-%m-%d')

            if _oanda_is_down():
                print('⏸ OANDA circuit breaker OPEN — skipping full scan cycle')
                time.sleep(30)
                continue

            if last_trade_date != today_str:
                last_trade_date = today_str
                trades_today = count_all_trades_today()
                closed_trades_today.clear()
                rejected_signals.clear()
                late_shutdown_required = False
                Forced_close_happened = False
                trade_opened_during_window_today = False
                daily_start_balance = None
                try:
                    resp = retry_api_call(ctx.account.get, ACCOUNT_ID)
                    daily_start_balance = float(resp.body['account'].balance)
                except Exception:
                    pass

            if active_trade is not None and now.hour == Forced_CLOSE_START_HOUR and Forced_CLOSE_START_MINUTE <= now.minute <= Forced_CLOSE_END_MINUTE:
                pnl_Forced_before_close = get_oanda_unrealized_pl_cad(active_trade['trade_id'])
                pair_Forced = active_trade['pair']
                if close_full_position_market():
                    Forced_close_happened = True
                    send_telegram_message(f"🔒 <b>Trade closed (Forced, End of session)</b>\nPair: {pair_Forced}\nP&L before close: {pnl_Forced_before_close:+.2f} CAD\nReason: End of session")
                    live_log(f"Forced close 16:{now.minute:02d} {pair_Forced} P&L {pnl_Forced_before_close:+.2f} CAD", force=True)
                    time.sleep(2)
                    check_closed_trade()
                    save_status_json(force=True)
                else:
                    send_telegram_message(f"⚠ <b>Forced closure FAILED on {pair_Forced}.</b>\nPlease close manually before 16:59 NY.")
                time.sleep(20)
                continue

            if active_trade is not None and now.hour == 16 and now.minute == 58 and not _critical_alert_sent:
                send_telegram_message(f"🚨 <b>CRITICAL: trade still open at 16:58</b>\nPair: {active_trade['pair']}\nForced closure failed. ~60s to close manually before 16:59 NY.")
                live_log(f"CRITICAL alert 16:58 {active_trade['pair']}", force=True)
                _critical_alert_sent = True
                time.sleep(20)
                continue

            if active_trade is not None and now.hour == 16 and 50 <= now.minute <= 54:
                if _last_reminder_minute != now.minute:
                    _last_reminder_minute = now.minute
                    pnl_reminder_cad = get_oanda_unrealized_pl_cad(active_trade['trade_id'])
                    send_telegram_message(f"⏰ <b>Reminder {now.strftime('%H:%M')}</b>\nPair: {active_trade['pair']}\nP&L (OANDA): {pnl_reminder_cad:.2f} CAD\nMarket closes at 16:59 NY.\nAutomatic Forced closure at 16:55-16:57.")
                    live_log(f"Reminder 16:{now.minute:02d} trade still open {active_trade['pair']}", force=True)

            shutdown_reason = None
            if now.hour > SHUTDOWN_1705_HOUR or (now.hour == SHUTDOWN_1705_HOUR and now.minute >= SHUTDOWN_1705_MINUTE):
                shutdown_reason = "17:05 hard limit reached"
                if active_trade is not None:
                    send_telegram_message(f"🚨 <b>Trade still open after market close</b>\nPair: {active_trade['pair']}\nVerify on OANDA.")
            elif ((now.hour > SHUTDOWN_1205_HOUR or
                   (now.hour == SHUTDOWN_1205_HOUR and now.minute >= SHUTDOWN_1205_MINUTE))
                  and active_trade is None):
                shutdown_reason = f"End of session (no active trade) at {now.strftime('%H:%M')}"
            elif active_trade is None and Forced_close_happened:
                shutdown_reason = "post Forced-close (16:55-16:57)"

            if shutdown_reason:
                print(f'Shutdown: {shutdown_reason}')
                BOT_STATUS = 'stopped'
                save_status_json()
                send_telegram_message(f'🔴 Bot stopped - {shutdown_reason}')
                live_log(f'Bot stopped - {shutdown_reason}', force=True)
                break

            # Telegram lifecycle notifications are event-specific: one message
            # at each pause start and a separate message at each pause end.
            send_news_pause_lifecycle_notifications(now)
            (blocked, news_event, time_until, blocked_pairs) = check_and_block_news(now)
            if blocked and news_event is not None:
                _last_news_block_message_sent = True
                if active_trade is not None:
                    log_news_trade_kept_running(now)
                    manage_active_trade()
                check_closed_trade()
                save_status_json()
                time.sleep(20)
                continue
            else:
                _last_news_block_message_sent = False

            if active_trade is not None:
                manage_active_trade()
                check_closed_trade()
                if active_trade is None:
                    save_status_json(force=True)
                time.sleep(20)
                continue

            can_trade = (TRADING_HOURS_START <= now.hour < TRADING_HOURS_END and trades_today < MAX_TRADES_PER_DAY)

            if not can_trade:
                save_status_json()
                time.sleep(30)
                continue

            try:
                resp_acc = retry_api_call(ctx.account.get, ACCOUNT_ID)
                balance_now = float(resp_acc.body['account'].balance)
            except Exception:
                save_status_json()
                time.sleep(30)
                continue

            if balance_now <= 0:
                time.sleep(30)
                continue

            (loss_pct, loss_exceeded) = get_daily_loss_status(balance_now)
            if loss_exceeded:
                live_log(f'Daily loss limit {loss_pct:.2f}% reached - no new trade', force=True)
                save_status_json()
                time.sleep(60)
                continue

            if last_close_time is not None:
                mins_since_close = (now - last_close_time).total_seconds() / 60
                if mins_since_close < MIN_MINUTES_BETWEEN_TRADES:
                    print(f'Buffer {mins_since_close:.1f}/{MIN_MINUTES_BETWEEN_TRADES} min - skip')
                    save_status_json()
                    time.sleep(30)
                    continue

            candidates = []
            for pair in PAIRS:
                if pair in _current_blocked_pairs:
                    print(f'[{now.strftime("%H:%M:%S")}] {pair} blocked by news - skip')
                    continue
                if is_news_no_trade_window(pair, now):
                    print(f'[{now.strftime("%H:%M:%S")}] {pair} in news no-trade window - skip')
                    continue
                try:
                    df_sig = get_candles(pair, count=EXECUTION_CANDLES, granularity=EXECUTION_GRANULARITY)
                except Exception as e:
                    print(f'[{now.strftime("%H:%M:%S")}] get_candles {pair} failed: {e}')
                    continue
                try:
                    (sig, price, sl, tp, sl_pips, direction, setup_type, risk_pct, score, reason) = check_signal(df_sig, pair)
                except Exception as e:
                    print(f'[{now.strftime("%H:%M:%S")}] check_signal {pair} exception: {e}')
                    traceback.print_exc()
                    continue
                if not sig:
                    print(f'[{now.strftime("%H:%M:%S")}] {pair} Rejected: {reason}')
                    buy_reason = reason
                    sell_reason = reason
                    if " || SELL: " in reason and reason.startswith("BUY: "):
                        buy_reason, sell_reason = reason.split(" || SELL: ", 1)
                        buy_reason = buy_reason[5:] if buy_reason.startswith("BUY: ") else buy_reason
                    rejected_signals.append({
                        'time': now.strftime('%H:%M:%S'),
                        'pair': pair,
                        'reason': reason,
                        'buy_reason': buy_reason,
                        'sell_reason': sell_reason,
                        'score': score,
                        'setup_type': None
                    })
                    save_rejected_to_file()
                    continue
                strict_block = strict_entry_block_reason(pair, setup_type, direction)
                if strict_block:
                    print(f'[{now.strftime("%H:%M:%S")}] {pair} SIGNAL BLOCKED: {direction.upper()} {setup_type} - {strict_block}')
                    rejected_signals.append({
                        'time': now.strftime('%H:%M:%S'),
                        'pair': pair,
                        'reason': strict_block,
                        'buy_reason': strict_block if direction == 'buy' else '',
                        'sell_reason': strict_block if direction == 'sell' else '',
                        'score': score,
                        'setup_type': setup_type
                    })
                    save_rejected_to_file()
                    continue
                print(f'[{now.strftime("%H:%M:%S")}] {pair} SIGNAL: {direction.upper()} {setup_type} (score: {score})')
                candidates.append({'score': score, 'pair': pair, 'price': price, 'sl': sl, 'tp': tp,
                                   'sl_pips': sl_pips, 'direction': direction, 'setup_type': setup_type,
                                   'risk_pct': risk_pct, 'reason': reason, 'df': df_sig})

            if not candidates:
                print(f'[{now.strftime("%H:%M:%S")}] No signals found. Sleeping 30s...')
                save_status_json()
                time.sleep(30)
                continue

            candidates.sort(key=lambda c: c['score'], reverse=True)
            best = candidates[0]

            place_trade(best['pair'], best['price'], best['sl'], best['tp'], best['direction'],
                        best['setup_type'], best['risk_pct'], best['reason'], best['df'], balance_now, best['score'])
            save_status_json()
            time.sleep(30)

        except Exception as e:
            print(f'Main loop error: {e}')
            traceback.print_exc()
            time.sleep(30)


if __name__ == '__main__':
    main()
