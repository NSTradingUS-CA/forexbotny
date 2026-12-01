import v20
import pandas as pd
import pytz
from datetime import datetime, timedelta
import time, csv, os, json, base64, requests, re, traceback, signal
from dotenv import load_dotenv
load_dotenv()
API_KEY = os.getenv('OANDA_API_KEY')
ACCOUNT_ID = os.getenv('OANDA_ACCOUNT_ID')
OANDA_URL = 'api-fxpractice.oanda.com'
TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
TELEGRAM_CHAT_ID = os.getenv('TELEGRAM_CHAT_ID')
FINNHUB_API_KEY = os.getenv('FINNHUB_API_KEY')
GH_PAT = os.getenv('GH_PAT')
ALPHA_VANTAGE_API_KEY = os.getenv('ALPHA_VANTAGE_API_KEY')
PAIRS = ['EUR_USD', 'GBP_USD']
RISK_PULLBACK = 0.65
RISK_BREAKOUT = 0.35
RISK_PINBAR = 0.55
RISK_INSIDE_BAR = 0.45
RISK_SUPPORT_RESISTANCE = 0.5
RISK_MOMENTUM_CONTINU = 0.4
RISK_ENGULFING = 0.6
RISK_ORB = 0.5
RISK_TREND_BREAKOUT = 0.3
RISK_COUNTER_TREND_BREAKOUT = 0.25
DAILY_LOSS_LIMIT_PERCENT = 2.0
TRADING_HOURS_START = 7
TRADING_HOURS_END = 11
BOT_SHUTDOWN_HOUR = 17
TIMEZONE = 'America/Toronto'
MAX_TRADES_PER_DAY = 3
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
MAX_SL_PIPS = 35
NEWS_BLOCK_PRE_MINUTES = 7
NEWS_BLOCK_POST_MINUTES = 10
NEWS_DOWNSIZE_PRE_MINUTES = 7
HIGH_IMPACT_EVENTS = []
HIGH_IMPACT_EVENTS.append('NFP')
HIGH_IMPACT_EVENTS.append('CPI')
HIGH_IMPACT_EVENTS.append('FOMC')
HIGH_IMPACT_EVENTS.append('Interest Rate')
HIGH_IMPACT_EVENTS.append('GDP')
HIGH_IMPACT_EVENTS.append('Retail Sales')
HIGH_IMPACT_EVENTS.append('Nonfarm Payrolls')
HIGH_IMPACT_EVENTS.append('Employment')
HIGH_IMPACT_EVENTS.append('Rate Decision')
USE_MACD_FILTER = True
MACD_FAST = 5
MACD_SLOW = 13
MACD_SIGNAL = 9
MACD_TOLERANCE = 0.0001
USE_VOLUME_FILTER = False
TP1_R_MULT = 0.75
TP_PARTIAL_RATIO = 0.33
TRAILING_SL_MULT = 1.0
EARLY_SECURE_R = 0.5
EARLY_SECURE_BE_OFFSET_PIPS = 2.0
EARLY_WIDEN_R = 1.0
EARLY_WIDEN_ATR_MULT = 2.0
TRAILING_ATR_MULT = 1.5
TRAILING_MIN_PIPS = 20.0
STAGNATION_MINUTES = 60
TP2_WIDEN_TRIGGER = 0.9
TP2_WIDEN_FACTOR = 1.5
TP2_WIDEN_SETUPS = set()
TP2_WIDEN_SETUPS.add('Momentum')
TP2_WIDEN_SETUPS.add('Breakout')
TP2_WIDEN_SETUPS.add('ORB')
TP2_WIDEN_SETUPS.add('Trend Breakout')
TP2_INITIAL_LOCK_OFFSET_PIPS = 5.0
NEWS_CLOSE_PCT_EXTENSION = 0.33
NEWS_CLOSE_PCT_OTHER = 0.5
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
CHECKPOINT_HOUR = 11
CHECKPOINT_MINUTE = 0
SLIPPAGE_ATR_FACTOR = 0.4
SLIPPAGE_MIN_PIPS = 2.0
NEWS_CLOSE_BEFORE_MINUTES = 5
NEWS_CHECK_FUTURE_HOURS = 24
BE_TOLERANCE_PIPS = 0.5
PAIR_CONFIG = {}
PAIR_CONFIG['EUR_USD'] = {}
PAIR_CONFIG['EUR_USD']['MAX_SPREAD_PIPS'] = 2.5
PAIR_CONFIG['EUR_USD']['ADX_THRESHOLD'] = 16
PAIR_CONFIG['EUR_USD']['ATR_MULTIPLIER'] = 2.0
PAIR_CONFIG['GBP_USD'] = {}
PAIR_CONFIG['GBP_USD']['MAX_SPREAD_PIPS'] = 3.0
PAIR_CONFIG['GBP_USD']['ADX_THRESHOLD'] = 13
PAIR_CONFIG['GBP_USD']['ATR_MULTIPLIER'] = 2.0
SETUP_RR = {}
SETUP_RR['pullback'] = 1.5
SETUP_RR['engulfing'] = 1.8
SETUP_RR['pinbar'] = 2.0
SETUP_RR['insidebar'] = 2.0
SETUP_RR['sr'] = 2.0
SETUP_RR['momentum'] = 2.2
SETUP_RR['orb'] = 2.5
SETUP_RR['breakout'] = 2.5
SETUP_RR['trendbreakout'] = 3.0
SETUP_RR['countertrendbreakout'] = 2.0
GITHUB_PUSH_MIN_INTERVAL = 300
CANDLE_CACHE_TTL_SECONDS = 120
GITHUB_MAX_PUSH_ATTEMPTS = 3
LIVE_LOG_FILE = 'live_log.md'
LIVE_LOG_MAX_LINES = 400
_live_log_buffer = []
_last_live_push = None
LIVE_LOG_PUSH_INTERVAL = 60
ctx = v20.Context(OANDA_URL, token=API_KEY)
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
trade_opened_during_window_today = False
daily_start_balance = None
_current_blocked_pairs = []
_current_active_pairs = []
_current_news_event = None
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
_last_reminder_minute = None
_critical_alert_sent = False
_regime_adverse_streak = 0
NEWS_DOWNSIZE_CONFIG = {}
NEWS_DOWNSIZE_CONFIG['EUR'] = {}
NEWS_DOWNSIZE_CONFIG['EUR']['HIGH'] = []
NEWS_DOWNSIZE_CONFIG['EUR']['HIGH'].append('ECB Rate Decision')
NEWS_DOWNSIZE_CONFIG['EUR']['HIGH'].append('ECB Press Conference')
NEWS_DOWNSIZE_CONFIG['EUR']['HIGH'].append(' Lagarde')
NEWS_DOWNSIZE_CONFIG['EUR']['HIGH'].append('CPI Eurozone')
NEWS_DOWNSIZE_CONFIG['EUR']['HIGH'].append('CPI Germany')
NEWS_DOWNSIZE_CONFIG['EUR']['HIGH'].append('GDP Eurozone')
NEWS_DOWNSIZE_CONFIG['EUR']['HIGH'].append('GDP Germany')
NEWS_DOWNSIZE_CONFIG['EUR']['HIGH_FACTOR'] = 0.25
NEWS_DOWNSIZE_CONFIG['EUR']['MEDIUM'] = []
NEWS_DOWNSIZE_CONFIG['EUR']['MEDIUM'].append('PMI Manufacturing Eurozone')
NEWS_DOWNSIZE_CONFIG['EUR']['MEDIUM'].append('PMI Services Eurozone')
NEWS_DOWNSIZE_CONFIG['EUR']['MEDIUM'].append('PMI Manufacturing Germany')
NEWS_DOWNSIZE_CONFIG['EUR']['MEDIUM'].append('PMI Services Germany')
NEWS_DOWNSIZE_CONFIG['EUR']['MEDIUM'].append('PMI Manufacturing France')
NEWS_DOWNSIZE_CONFIG['EUR']['MEDIUM'].append('PMI Services France')
NEWS_DOWNSIZE_CONFIG['EUR']['MEDIUM'].append('PPI Eurozone')
NEWS_DOWNSIZE_CONFIG['EUR']['MEDIUM'].append('Unemployment Rate Eurozone')
NEWS_DOWNSIZE_CONFIG['EUR']['MEDIUM'].append(' Lagarde Speech')
NEWS_DOWNSIZE_CONFIG['EUR']['MEDIUM'].append('ECB Member Speech')
NEWS_DOWNSIZE_CONFIG['EUR']['MEDIUM_FACTOR'] = 0.5
NEWS_DOWNSIZE_CONFIG['EUR']['LOW'] = []
NEWS_DOWNSIZE_CONFIG['EUR']['LOW'].append('Retail Sales Eurozone')
NEWS_DOWNSIZE_CONFIG['EUR']['LOW'].append('Industrial Production Germany')
NEWS_DOWNSIZE_CONFIG['EUR']['LOW_FACTOR'] = 0.75
NEWS_DOWNSIZE_CONFIG['EUR']['PAIRS'] = []
NEWS_DOWNSIZE_CONFIG['EUR']['PAIRS'].append('EUR_USD')
NEWS_DOWNSIZE_CONFIG['GBP'] = {}
NEWS_DOWNSIZE_CONFIG['GBP']['HIGH'] = []
NEWS_DOWNSIZE_CONFIG['GBP']['HIGH'].append('BoE Rate Decision')
NEWS_DOWNSIZE_CONFIG['GBP']['HIGH'].append('BoE Minutes')
NEWS_DOWNSIZE_CONFIG['GBP']['HIGH'].append('BoE Vote')
NEWS_DOWNSIZE_CONFIG['GBP']['HIGH'].append('CPI UK')
NEWS_DOWNSIZE_CONFIG['GBP']['HIGH'].append('Core CPI UK')
NEWS_DOWNSIZE_CONFIG['GBP']['HIGH'].append('GDP UK')
NEWS_DOWNSIZE_CONFIG['GBP']['HIGH'].append('Employment UK')
NEWS_DOWNSIZE_CONFIG['GBP']['HIGH'].append('Unemployment UK')
NEWS_DOWNSIZE_CONFIG['GBP']['HIGH'].append('Average Earnings UK')
NEWS_DOWNSIZE_CONFIG['GBP']['HIGH'].append('Claimant Count UK')
NEWS_DOWNSIZE_CONFIG['GBP']['HIGH_FACTOR'] = 0.25
NEWS_DOWNSIZE_CONFIG['GBP']['MEDIUM'] = []
NEWS_DOWNSIZE_CONFIG['GBP']['MEDIUM'].append('PMI Manufacturing UK')
NEWS_DOWNSIZE_CONFIG['GBP']['MEDIUM'].append('PMI Services UK')
NEWS_DOWNSIZE_CONFIG['GBP']['MEDIUM'].append('Retail Sales UK')
NEWS_DOWNSIZE_CONFIG['GBP']['MEDIUM'].append('Bailey Speech')
NEWS_DOWNSIZE_CONFIG['GBP']['MEDIUM'].append('BoE Member Speech')
NEWS_DOWNSIZE_CONFIG['GBP']['MEDIUM_FACTOR'] = 0.5
NEWS_DOWNSIZE_CONFIG['GBP']['LOW'] = []
NEWS_DOWNSIZE_CONFIG['GBP']['LOW'].append('PPI UK')
NEWS_DOWNSIZE_CONFIG['GBP']['LOW'].append('Industrial Production UK')
NEWS_DOWNSIZE_CONFIG['GBP']['LOW_FACTOR'] = 0.75
NEWS_DOWNSIZE_CONFIG['GBP']['PAIRS'] = []
NEWS_DOWNSIZE_CONFIG['GBP']['PAIRS'].append('GBP_USD')
NEWS_DOWNSIZE_CONFIG['USD'] = {}
NEWS_DOWNSIZE_CONFIG['USD']['HIGH'] = []
NEWS_DOWNSIZE_CONFIG['USD']['HIGH'].append('FOMC Rate Decision')
NEWS_DOWNSIZE_CONFIG['USD']['HIGH'].append('FOMC')
NEWS_DOWNSIZE_CONFIG['USD']['HIGH'].append('Powell')
NEWS_DOWNSIZE_CONFIG['USD']['HIGH'].append('NFP')
NEWS_DOWNSIZE_CONFIG['USD']['HIGH'].append('Nonfarm Payrolls')
NEWS_DOWNSIZE_CONFIG['USD']['HIGH'].append('Unemployment Rate US')
NEWS_DOWNSIZE_CONFIG['USD']['HIGH'].append('Average Hourly Earnings US')
NEWS_DOWNSIZE_CONFIG['USD']['HIGH'].append('CPI US')
NEWS_DOWNSIZE_CONFIG['USD']['HIGH'].append('Core CPI US')
NEWS_DOWNSIZE_CONFIG['USD']['HIGH'].append('PCE US')
NEWS_DOWNSIZE_CONFIG['USD']['HIGH'].append('GDP US')
NEWS_DOWNSIZE_CONFIG['USD']['HIGH'].append('ISM Manufacturing')
NEWS_DOWNSIZE_CONFIG['USD']['HIGH'].append('ISM Services')
NEWS_DOWNSIZE_CONFIG['USD']['HIGH_FACTOR'] = 0.25
NEWS_DOWNSIZE_CONFIG['USD']['MEDIUM'] = []
NEWS_DOWNSIZE_CONFIG['USD']['MEDIUM'].append('ADP Employment')
NEWS_DOWNSIZE_CONFIG['USD']['MEDIUM'].append('JOLTS')
NEWS_DOWNSIZE_CONFIG['USD']['MEDIUM'].append('Retail Sales US')
NEWS_DOWNSIZE_CONFIG['USD']['MEDIUM'].append('PPI US')
NEWS_DOWNSIZE_CONFIG['USD']['MEDIUM'].append('Initial Jobless Claims')
NEWS_DOWNSIZE_CONFIG['USD']['MEDIUM'].append('PMI Manufacturing US')
NEWS_DOWNSIZE_CONFIG['USD']['MEDIUM'].append('PMI Services US')
NEWS_DOWNSIZE_CONFIG['USD']['MEDIUM'].append('Powell Speech')
NEWS_DOWNSIZE_CONFIG['USD']['MEDIUM'].append('Fed Member Speech')
NEWS_DOWNSIZE_CONFIG['USD']['MEDIUM_FACTOR'] = 0.5
NEWS_DOWNSIZE_CONFIG['USD']['LOW'] = []
NEWS_DOWNSIZE_CONFIG['USD']['LOW'].append('Consumer Confidence CB')
NEWS_DOWNSIZE_CONFIG['USD']['LOW'].append('Consumer Confidence Michigan')
NEWS_DOWNSIZE_CONFIG['USD']['LOW'].append('Durable Goods')
NEWS_DOWNSIZE_CONFIG['USD']['LOW_FACTOR'] = 0.75
NEWS_DOWNSIZE_CONFIG['USD']['PAIRS'] = []
NEWS_DOWNSIZE_CONFIG['USD']['PAIRS'].append('EUR_USD')
NEWS_DOWNSIZE_CONFIG['USD']['PAIRS'].append('GBP_USD')
NEWS_DOWNSIZE_CONFIG['IGNORED_CURRENCIES'] = []
NEWS_DOWNSIZE_CONFIG['IGNORED_CURRENCIES'].append('JPY')
NEWS_DOWNSIZE_CONFIG['IGNORED_CURRENCIES'].append('AUD')
NEWS_DOWNSIZE_CONFIG['IGNORED_CURRENCIES'].append('CAD')
NEWS_DOWNSIZE_CONFIG['IGNORED_CURRENCIES'].append('CHF')
NEWS_DOWNSIZE_CONFIG['IGNORED_CURRENCIES'].append('NZD')
NEWS_DOWNSIZE_CONFIG['IGNORED_CURRENCIES'].append('CNY')
NEWS_DOWNSIZE_CONFIG['FACTOR_BY_IMPACT'] = {}
NEWS_DOWNSIZE_CONFIG['FACTOR_BY_IMPACT']['HIGH'] = 0.25
NEWS_DOWNSIZE_CONFIG['FACTOR_BY_IMPACT']['MEDIUM'] = 0.5
NEWS_DOWNSIZE_CONFIG['FACTOR_BY_IMPACT']['LOW'] = 0.75
NEWS_DOWNSIZE_CONFIG['FACTOR_BY_IMPACT']['NONE'] = 1.0


# ------------------------------------------------------------------
# OANDA / HTTP helpers
# ------------------------------------------------------------------
def _oanda_headers():
    return {'Authorization': f'Bearer {API_KEY}', 'Content-Type': 'application/json'}


def _oanda_http_retry(method, url, json_body=None, max_attempts=3):
    for i in range(max_attempts):
        try:
            r = requests.request(method, url, headers=_oanda_headers(), json=json_body, timeout=15)
            if r.status_code in (200, 201, 400, 404):
                return r
            print(f'⚠ HTTP {r.status_code}: {r.text[:200]}')
        except Exception as e:
            print(f'HTTP attempt {i + 1}/{max_attempts} failed: {e}')
        if i < max_attempts - 1:
            time.sleep(3 * (i + 1))
    return None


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


# ------------------------------------------------------------------
# GitHub / Live log
# ------------------------------------------------------------------
def push_file_to_github(local_path, remote_path):
    if not GH_PAT:
        return
    try:
        with open(local_path, 'r') as f:
            content = base64.b64encode(f.read().encode()).decode()
        url = f"https://api.github.com/repos/{os.getenv('GITHUB_REPOSITORY')}/contents/{remote_path}"
        headers = {'Authorization': f'token {GH_PAT}', 'Accept': 'application/vnd.github.v3+json', 'Cache-Control': 'no-cache'}
        status = _github_put_with_retry(url, headers, content, f'Update {remote_path}')
        print(f'✅ Push {remote_path} succeeded' if status in (200, 201) else f'Push {remote_path} failed: {status}')
    except Exception as e:
        print(f'Error pushing {remote_path}: {e}')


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
        header = f"# Live Log — Forex Sniper\n\nSession du {now.strftime('%Y-%m-%d')} — MAJ {now.strftime('%H:%M:%S')} ET — Bot: {BOT_STATUS}\n\n"
        if active_trade:
            header += f"**Trade actif :** {active_trade.get('pair')} {active_trade.get('direction')} @ {active_trade.get('entry_price')} — Phase {active_trade.get('phase', 0)} — Peak {active_trade.get('peak_profit_pips', 0):.1f}p\n\n"
        body = header + '\n'.join(_live_log_buffer) + '\n'
        with open(LIVE_LOG_FILE, 'w') as f:
            f.write(body)
        url = f"https://api.github.com/repos/{os.getenv('GITHUB_REPOSITORY')}/contents/{LIVE_LOG_FILE}"
        headers = {'Authorization': f'token {GH_PAT}', 'Accept': 'application/vnd.github.v3+json', 'Cache-Control': 'no-cache'}
        status = _github_put_with_retry(url, headers, base64.b64encode(body.encode()).decode(), 'Live log update')
        if status in (200, 201):
            _last_live_push = now
    except Exception as e:
        print(f'⚠ live_log push failed: {e}')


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
            except:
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
                except:
                    pass
        return total if total != 0.0 else None
    except Exception as e:
        print(f'⚠ fetch_position_pnl failed: {e}')
        return None


def fetch_trade_raw(trade_id):
    url = f'https://{OANDA_URL}/v3/accounts/{ACCOUNT_ID}/trades/{trade_id}'
    r = _oanda_http_retry('GET', url)
    if r is None or r.status_code != 200:
        return None
    try:
        return r.json().get('trade')
    except Exception as e:
        print(f'⚠ Could not parse trade JSON: {e}')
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
            except:
                pass
        p = trailing.get('price')
        if p is not None:
            try:
                return (float(p), 'trailing_price')
            except:
                pass
    sl = trade_json.get('stopLossOrder')
    if sl:
        p = sl.get('price')
        if p is not None:
            try:
                return (float(p), 'fixed_sl')
            except:
                pass
    return (None, None)


def fetch_closing_fills(trade_id):
    fills = []
    try:
        tr_resp = retry_api_call(ctx.transaction.list, ACCOUNT_ID, count=500)
    except Exception as e:
        print(f'⚠ fetch_closing_fills: {e}')
        return fills
    for tx in tr_resp.body.get('transactions', []):
        if getattr(tx, 'type', None) != 'ORDER_FILL':
            continue
        trades_closed = getattr(tx, 'tradesClosed', None)
        if not trades_closed:
            continue
        if not isinstance(trades_closed, (list, tuple)):
            trades_closed = [trades_closed]
        for tc in trades_closed:
            if str(getattr(tc, 'tradeID', '')) != str(trade_id):
                continue
            try:
                cu = abs(int(getattr(tc, 'units', 0)))
                fp = float(getattr(tx, 'price', 0))
                ft = str(getattr(tx, 'time', ''))
                if cu > 0 and fp > 0:
                    fills.append({'units': cu, 'price': fp, 'time': ft})
            except:
                continue
    fills.sort(key=lambda x: x.get('time', ''))
    return fills


def get_pause_until():
    if os.path.exists(PAUSE_FILE):
        with open(PAUSE_FILE, 'r') as f:
            return json.load(f).get('pause_until', 0)
    return 0


def set_pause_until(timestamp):
    with open(PAUSE_FILE, 'w') as f:
        json.dump({'pause_until': timestamp}, f)
    push_file_to_github(PAUSE_FILE, PAUSE_FILE)


# ------------------------------------------------------------------
# News logic - par devise (EUR / GBP / USD)
# Downsizing, pas de blocage journee entiere
# HIGH = 25% | MEDIUM = 50% | LOW = 75% | No news = 100%
# Fenetre downsizing : 07:00 jusqu a news_time - 7 min
# Fenetre no-position : news_time - 7 min a news_time + 10 min
# ------------------------------------------------------------------
def _news_currency_for_title(title, currency_hint=None):
    if currency_hint:
        hint = str(currency_hint).upper().strip()
        if hint in ('EUR', 'GBP', 'USD'):
            return hint
    t = str(title or '').lower()
    if 'uk' in t or 'boe' in t or 'bailey' in t:
        return 'GBP'
    if 'eurozone' in t or 'germany' in t or 'france' in t or 'ecb' in t or 'lagarde' in t:
        return 'EUR'
    if 'us' in t or 'fomc' in t or 'powell' in t or 'fed' in t or 'nfp' in t or 'nonfarm' in t:
        return 'USD'
    return None


def _news_impact_for_title(title, currency, raw_impact=None):
    t = str(title or '')
    tl = t.lower()
    cfg = NEWS_DOWNSIZE_CONFIG.get(currency, {})
    for level in ('HIGH', 'MEDIUM', 'LOW'):
        for kw in cfg.get(level, []):
            if kw.lower() in tl:
                return level
    if raw_impact:
        ri = str(raw_impact).lower()
        if 'high' in ri:
            return 'HIGH'
        if 'medium' in ri or 'moderate' in ri:
            return 'MEDIUM'
        if 'low' in ri:
            return 'LOW'
    return None


def _news_pairs_for_currency(currency):
    cfg = NEWS_DOWNSIZE_CONFIG.get(currency, {})
    pairs = cfg.get('PAIRS', [])
    result = []
    for p in pairs:
        result.append(p)
    return result


def _is_ignored_currency_title(title, currency_hint=None):
    if currency_hint:
        hint = str(currency_hint).upper().strip()
        if hint in NEWS_DOWNSIZE_CONFIG['IGNORED_CURRENCIES']:
            return True
        if hint in ('EUR', 'GBP', 'USD'):
            return False
    t = str(title or '').lower()
    if 'canada' in t or 'canadian' in t:
        if 'usd' not in t:
            return True
    if 'japan' in t or 'jpy' in t or 'yen' in t:
        return True
    if 'australia' in t or 'aud' in t:
        return True
    if 'switzerland' in t or 'chf' in t or 'swiss' in t:
        return True
    if 'new zealand' in t or 'nzd' in t:
        return True
    if 'china' in t or 'cny' in t or 'chinese' in t:
        return True
    return False


def get_news_position_size_factor(pair, current_time):
    events = get_high_impact_news()
    best_factor = 1.0
    best_reason = 'Position size normal - No relevant news'
    for event in events:
        ev_pairs = event.get('pairs', [])
        if pair not in ev_pairs:
            continue
        news_time = event['time']
        start = datetime.combine(current_time.date(), datetime.min.time(), tzinfo=tz)
        start = start.replace(hour=TRADING_HOURS_START, minute=0, second=0, microsecond=0)
        cutoff = news_time - timedelta(minutes=NEWS_DOWNSIZE_PRE_MINUTES)
        if current_time < start:
            continue
        if current_time < cutoff:
            factor = event.get('factor', 1.0)
            if factor < best_factor:
                best_factor = factor
                best_reason = f"Position size downsized to {int(factor * 100)}% due to {event.get('impact', 'UNKNOWN')} impact {event.get('currency', '')} news - trade opened before news pause"
    return (best_factor, best_reason)


def is_news_no_trade_window(pair, current_time):
    events = get_high_impact_news()
    for event in events:
        ev_pairs = event.get('pairs', [])
        if pair not in ev_pairs:
            continue
        news_time = event['time']
        start = news_time - timedelta(minutes=NEWS_BLOCK_PRE_MINUTES)
        end = news_time + timedelta(minutes=NEWS_BLOCK_POST_MINUTES)
        if start <= current_time <= end:
            return True
    return False


def get_startup_news_status():
    events = get_high_impact_news()
    now = datetime.now(tz)
    result = []
    for event in events:
        if event['time'].date() != now.date():
            continue
        if event['time'] < now:
            continue
        item = {}
        item['title'] = event['title']
        item['time'] = event['time']
        item['currency'] = event.get('currency', '')
        item['impact'] = event.get('impact', '')
        item['factor'] = event.get('factor', 1.0)
        item['pairs'] = event.get('pairs', [])
        item['no_trade_start'] = event['time'] - timedelta(minutes=NEWS_BLOCK_PRE_MINUTES)
        item['no_trade_end'] = event['time'] + timedelta(minutes=NEWS_BLOCK_POST_MINUTES)
        item['downsizing_cutoff'] = event['time'] - timedelta(minutes=NEWS_DOWNSIZE_PRE_MINUTES)
        result.append(item)
    result.sort(key=lambda x: x['time'])
    return result


def get_next_high_impact_news(now):
    events = get_high_impact_news()
    fut = [e for e in events if e['time'] > now]
    return min(fut, key=lambda x: x['time']) if fut else None


def get_affected_pairs(event_title):
    currency = _news_currency_for_title(event_title)
    if currency is None:
        return []
    return _news_pairs_for_currency(currency)


def check_and_block_news(now):
    global _current_blocked_pairs, _current_active_pairs, _current_news_event
    events = get_high_impact_news()
    for event in events:
        bs = event['time'] - timedelta(minutes=NEWS_BLOCK_PRE_MINUTES)
        be = event['time'] + timedelta(minutes=NEWS_BLOCK_POST_MINUTES)
        if bs <= now <= be:
            pu = be.timestamp()
            first = get_pause_until() < pu
            if first:
                set_pause_until(pu)
            aff = event.get('pairs', [])
            _current_blocked_pairs = aff
            _current_active_pairs = [p for p in PAIRS if p not in aff]
            _current_news_event = event
            return (True, event, event['time'] - now, aff)
    if get_pause_until() > 0 and now.timestamp() >= get_pause_until():
        set_pause_until(0)
        _current_blocked_pairs = []
        _current_active_pairs = PAIRS
        _current_news_event = None
        print('News pause lifted.')
    return (False, None, None, [])


# ------------------------------------------------------------------
# Fichiers / status / persistence
# ------------------------------------------------------------------
def cleanup_if_new_day(data, today_str, label):
    if data.get('last_cleanup') != today_str:
        print(f'New day — resetting {label}.')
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


def save_closed_trades_to_file():
    global _last_closed_trades_data
    try:
        data = {'trades': closed_trades_today, 'last_cleanup': datetime.now(tz).strftime('%Y-%m-%d')}
        with open(CLOSED_TRADES_FILE, 'w') as f:
            json.dump(data, f, indent=2)
        snap = json.dumps(closed_trades_today, sort_keys=True, default=str)
        if _last_closed_trades_data == snap:
            return
        push_file_to_github(CLOSED_TRADES_FILE, CLOSED_TRADES_FILE)
        _last_closed_trades_data = snap
    except Exception as e:
        print(f'Error saving closed trades: {e}')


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
        with open(REJECTED_FILE, 'w') as f:
            json.dump(data, f, indent=2)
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
            print('✅ Status pushed')
        else:
            print(f'Status push failed: {status}')
    except Exception as e:
        print(f'Error pushing status.json: {e}')


def get_usd_cad_rate():
    try:
        resp = ctx.pricing.get(ACCOUNT_ID, instruments='USD_CAD')
        return float(resp.body['prices'][0].bids[0].price)
    except Exception as e:
        print(f'⚠ Could not fetch USD/CAD: {e}')
        return 1.0


def save_status_json(force=False):
    global BOT_STATUS
    now = datetime.now(tz)
    status = {'time': now.strftime('%Y-%m-%d %H:%M:%S'), 'bot_status': BOT_STATUS, 'session': {'trades_today': trades_today, 'max_trades': MAX_TRADES_PER_DAY, 'start': f'{TRADING_HOURS_START:02d}:00', 'end': f'{TRADING_HOURS_END:02d}:00'}, 'active_trade': None, 'next_news_event': None, 'strategy': 'H1 Multi-Setup — State machine v2 (stop fixe -> BE+2 -> TP1 -> trailing ATR)', 'max_risk_per_trade_percent': max(RISK_PULLBACK, RISK_BREAKOUT, RISK_PINBAR, RISK_INSIDE_BAR, RISK_SUPPORT_RESISTANCE, RISK_MOMENTUM_CONTINU, RISK_ENGULFING, RISK_ORB, RISK_TREND_BREAKOUT, RISK_COUNTER_TREND_BREAKOUT), 'daily_loss_limit_percent': DAILY_LOSS_LIMIT_PERCENT, 'blocked_pairs': _current_blocked_pairs, 'active_pairs': _current_active_pairs}
    if _current_news_event:
        status['next_news_event'] = {'title': _current_news_event['title'], 'time': _current_news_event['time'].strftime('%H:%M'), 'impact': _current_news_event.get('impact', 'High'), 'currency': _current_news_event.get('currency', ''), 'pairs': _current_news_event.get('pairs', [])}
    elif news_cache['events']:
        for e in news_cache['events']:
            if now - e['time'] < timedelta(minutes=30):
                status['next_news_event'] = {'title': e['title'], 'time': e['time'].strftime('%H:%M'), 'impact': e.get('impact', 'High'), 'currency': e.get('currency', ''), 'pairs': e.get('pairs', [])}
                break
    if active_trade:
        pair = active_trade['pair']
        try:
            resp = ctx.pricing.get(ACCOUNT_ID, instruments=pair)
            pi = resp.body['prices'][0]
            bid = float(pi.bids[0].price)
            ask = float(pi.asks[0].price)
            current_price = bid if active_trade['direction'] == 'sell' else ask
        except:
            current_price = active_trade['entry_price']
        sl_distance = abs(current_price - active_trade['sl'])
        tp_distance = abs(active_trade['tp2'] - current_price) if active_trade.get('tp2') else 0
        units_abs = abs(int(active_trade['units']))
        unreal = (active_trade['entry_price'] - current_price) * units_abs if active_trade['direction'] == 'sell' else (current_price - active_trade['entry_price']) * units_abs
        usd_cad = get_usd_cad_rate()
        status['active_trade'] = {'pair': pair, 'type': 'Buy' if active_trade['direction'] == 'buy' else 'Sell', 'entry': active_trade['entry_price'], 'sl': active_trade['sl'], 'tp1': active_trade.get('tp1'), 'tp2': active_trade.get('tp2'), 'tp2_initial': active_trade.get('tp2_initial'), 'tp2_initial_locked': active_trade.get('tp2_initial_locked', False), 'trailing_stop': 'ATR after TP1 only (v2)', 'phase': active_trade.get('phase', 0), 'current_price': current_price, 'unrealized_pnl_usd': round(unreal, 2), 'unrealized_pnl_cad': round(unreal * usd_cad, 2), 'usd_cad_rate': round(usd_cad, 4), 'distance_to_sl_pips': round(sl_distance / 0.0001, 1), 'distance_to_tp2_pips': round(tp_distance / 0.0001, 1) if tp_distance else 0, 'atr': active_trade.get('atr'), 'be_triggered': active_trade.get('be_triggered', False), 'tp1_hit': active_trade.get('tp1_hit', False), 'tp2_widened': active_trade.get('tp2_widened', False), 'peak_profit_pips': active_trade.get('peak_profit_pips', 0.0), 'time_lock_done': active_trade.get('time_lock_done', False), 'regime_adverse_handled': active_trade.get('regime_adverse_handled', False), 'setup_type': active_trade.get('setup_type'), 'risk_percent': active_trade.get('risk_percent'), 'initial_risk': active_trade.get('initial_risk'), 'opened_at': active_trade.get('opened_at'), 'units': active_trade.get('units'), 'score': active_trade.get('quality_score'), 'news_partial_done': active_trade.get('news_partial_done', False), 'news_partial_close': active_trade.get('news_partial_close', False), 'early_secure_done': active_trade.get('early_secure_done', False), 'early_widen_done': active_trade.get('early_widen_done', False), 'tp1_order_id': active_trade.get('tp1_order_id'), 'initial_units': active_trade.get('initial_units'), 'base_risk_percent': active_trade.get('base_risk_percent'), 'news_factor': active_trade.get('news_factor', 1.0)}
    push_status_json(status, force=force)


def count_all_trades_today():
    today_str = datetime.now(tz).strftime('%Y-%m-%d')
    count = 0
    try:
        resp_open = retry_api_call(ctx.trade.list, ACCOUNT_ID, state='OPEN', count=100)
        for t in resp_open.body.get('trades', []):
            if str(t.openTime if isinstance(t.openTime, str) else str(t.openTime)).startswith(today_str):
                count += 1
        resp_closed = retry_api_call(ctx.trade.list, ACCOUNT_ID, state='CLOSED', count=100)
        for t in resp_closed.body.get('trades', []):
            if str(t.openTime if isinstance(t.openTime, str) else str(t.openTime)).startswith(today_str):
                count += 1
    except Exception as e:
        print(f'Count error: {e}')
    return count


def find_tp1_order_id(instrument, direction):
    try:
        pending_orders = retry_api_call(ctx.order.list_pending, ACCOUNT_ID)
    except Exception as e:
        print(f'⚠ pending orders lookup failed: {e}')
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
            print(f'⚠ skipping pending order during TP1 restore: {e}')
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
                saved_flags = {'be_triggered': saved_trade.get('be_triggered', False), 'tp1_hit': saved_trade.get('tp1_hit', False), 'tp2_widened': saved_trade.get('tp2_widened', False), 'tp2_initial': saved_trade.get('tp2_initial'), 'tp2_initial_locked': saved_trade.get('tp2_initial_locked', False), 'peak_profit_pips': saved_trade.get('peak_profit_pips', 0.0), 'time_lock_done': saved_trade.get('time_lock_done', False), 'regime_adverse_handled': saved_trade.get('regime_adverse_handled', False), 'setup_type': saved_trade.get('setup_type'), 'risk_percent': saved_trade.get('risk_percent'), 'initial_risk': saved_trade.get('initial_risk'), 'opened_at': saved_trade.get('opened_at'), 'atr': saved_trade.get('atr'), 'units': saved_trade.get('units'), 'quality_score': saved_trade.get('score'), 'last_peak_time': saved_trade.get('last_peak_time'), 'news_partial_done': saved_trade.get('news_partial_done', False), 'news_partial_close': saved_trade.get('news_partial_close', False), 'early_secure_done': saved_trade.get('early_secure_done', False), 'early_widen_done': saved_trade.get('early_widen_done', False), 'phase': saved_trade.get('phase', 0), 'tp1_order_id': saved_trade.get('tp1_order_id'), 'initial_units': saved_trade.get('initial_units'), 'base_risk_percent': saved_trade.get('base_risk_percent'), 'news_factor': saved_trade.get('news_factor', 1.0)}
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
            (sl_price, sl_source) = extract_sl_from_trade_json(trade_json)
            if sl_price is not None:
                print(f'🔍 SL loaded ({sl_source}): {sl_price:.5f}')
            tp_price = float(trade.takeProfitOrder.price) if trade.takeProfitOrder else None
            direction = 'buy' if int(trade.currentUnits) > 0 else 'sell'
            saved_risk = saved_flags.get('initial_risk')
            initial_risk = saved_risk if saved_risk is not None and saved_risk > 0 else abs(entry_price - sl_price) if sl_price is not None else 0.0
            _tp1_dist = initial_risk * TP1_R_MULT
            tp1_price = entry_price + _tp1_dist if direction == 'buy' else entry_price - _tp1_dist
            tp1_order_id = saved_flags.get('tp1_order_id')
            if not tp1_order_id:
                tp1_order_id = find_tp1_order_id(instrument, direction)
            if tp1_order_id:
                print(f'🔍 TP1 Limit restored: {tp1_order_id}')
            else:
                print('⚠ TP1 Limit NOT found in pending orders (may be filled, cancelled, or restore failed) — fallback units check will run in manage_active_trade.')
            phase = saved_flags.get('phase', 0)
            if saved_flags.get('tp1_hit'):
                phase = 3
            elif saved_flags.get('be_triggered'):
                phase = 1
            active_trade = {'trade_id': trade_id, 'tp1_order_id': tp1_order_id, 'pair': instrument, 'units': int(trade.currentUnits), 'initial_units': saved_flags.get('initial_units') or abs(int(trade.currentUnits)), 'entry_price': entry_price, 'sl': sl_price, 'tp1': tp1_price, 'tp2': tp_price, 'tp2_initial': saved_flags.get('tp2_initial', tp_price), 'tp2_initial_locked': saved_flags.get('tp2_initial_locked', False), 'tp': tp_price, 'direction': direction, 'setup_type': saved_flags.get('setup_type', 'recovered'), 'risk_percent': saved_flags.get('risk_percent', RISK_PULLBACK), 'base_risk_percent': saved_flags.get('base_risk_percent', saved_flags.get('risk_percent', RISK_PULLBACK)), 'news_factor': saved_flags.get('news_factor', 1.0), 'initial_risk': initial_risk, 'be_triggered': saved_flags.get('be_triggered', False), 'tp1_hit': saved_flags.get('tp1_hit', False), 'tp2_widened': saved_flags.get('tp2_widened', False), 'peak_profit_pips': saved_flags.get('peak_profit_pips', 0.0), 'last_peak_time': saved_flags.get('last_peak_time', datetime.now(tz).isoformat()), 'time_lock_done': saved_flags.get('time_lock_done', False), 'regime_adverse_handled': saved_flags.get('regime_adverse_handled', False), 'checkpoint_sent': False, 'opened_at': saved_flags.get('opened_at', str(trade.openTime) if getattr(trade, 'openTime', None) else None), 'atr': saved_flags.get('atr'), 'quality_score': saved_flags.get('quality_score'), 'news_partial_done': saved_flags.get('news_partial_done', False), 'early_secure_done': saved_flags.get('early_secure_done', False), 'early_widen_done': saved_flags.get('early_widen_done', False), 'phase': phase, 'trailing_active': phase >= 3}
            print(f"Existing open position loaded: {instrument} {direction} phase={phase} early_secure={active_trade['early_secure_done']}")
            return
    except Exception as e:
        print(f'Could not load existing position: {e}')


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
                except:
                    retry_after = 5
                time.sleep(retry_after)
            else:
                print(f'Telegram failed {resp.status_code}: {resp.text}')
                break
        except Exception as e:
            print(f'Telegram error {attempt + 1}/3: {e}')
            if attempt < 2:
                time.sleep(2)
    print('❌ Telegram send failed after 3 attempts.')


def get_finnhub_sentiment(pair):
    if not FINNHUB_API_KEY:
        return 'neutral'
    try:
        url = f"https://finnhub.io/api/v1/news-sentiment?symbol={pair.replace('_', '')}&token={FINNHUB_API_KEY}"
        resp = requests.get(url, timeout=10)
        data = resp.json()
        if 'sentiment' in data and data['sentiment'] is not None:
            bullish = data['sentiment'].get('bullishPercent', 0)
            bearish = data['sentiment'].get('bearishPercent', 0)
            if bullish > 60:
                return 'bullish'
            elif bearish > 60:
                return 'bearish'
        for article in data.get('news', [])[:3]:
            if int(datetime.now(tz).timestamp()) - article.get('datetime', 0) < 1800:
                if article.get('sentiment') == 'positive':
                    return 'bullish'
                elif article.get('sentiment') == 'negative':
                    return 'bearish'
        return 'neutral'
    except Exception as e:
        print(f'Finnhub error: {e}')
        return 'neutral'


def _normalize_news_title(title):
    if not title:
        return title
    t = title.strip().lower()
    t = re.sub('^(core|prelim|preliminary|final|advance|revised|flash)\\s+', '', t)
    t = re.sub('\\s*\\((m/m|y/y|q/q|mom|yoy|qoq)\\)\\s*$', '', t)
    t = re.sub('\\s+(m/m|y/y|q/q|mom|yoy|qoq)\\s*$', '', t)
    t = re.sub('\\s+', ' ', t).strip()
    for (pattern, canon) in [('\\bcpi\\b', 'CPI'), ('\\bnon-?farm payroll', 'NFP'), ('\\bnfp\\b', 'NFP'), ('\\binterest rate\\b', 'Interest Rate Decision'), ('\\brate decision\\b', 'Interest Rate Decision'), ('\\bfomc\\b', 'FOMC'), ('\\bgdp\\b', 'GDP'), ('\\bretail sales\\b', 'Retail Sales'), ('\\bemployment\\b', 'Employment')]:
        if re.search(pattern, t):
            return canon
    return t.title()


def get_high_impact_news():
    global news_cache
    now = datetime.now(tz)
    if news_cache['time'] and (now - news_cache['time']).seconds < 3600:
        return news_cache['events']
    raw_events = []
    try:
        resp = requests.get('https://nfs.faireconomy.media/ff_calendar_thisweek.json', headers={'User-Agent': 'Mozilla/5.0'}, timeout=10)
        if resp.status_code == 200:
            for item in resp.json():
                currency = str(item.get('currency', '')).upper().strip()
                if currency not in ('EUR', 'GBP', 'USD'):
                    continue
                if _is_ignored_currency_title(item.get('title', ''), currency):
                    continue
                raw_events.append({'time': datetime.fromisoformat(item['date'].replace('Z', '+00:00')).astimezone(tz), 'title': item.get('title', ''), 'currency': currency, 'impact_raw': item.get('impact', '')})
    except Exception as e:
        print(f'⚠ faireconomy error: {e}')
    if ALPHA_VANTAGE_API_KEY:
        try:
            resp = requests.get(f'https://www.alphavantage.co/query?function=CALENDAR_EVENT&apikey={ALPHA_VANTAGE_API_KEY}', timeout=10)
            if resp.status_code == 200:
                for item in resp.json().get('data', []):
                    currency = str(item.get('currency', '')).upper().strip()
                    if currency not in ('EUR', 'GBP', 'USD'):
                        continue
                    if _is_ignored_currency_title(item.get('event_type', ''), currency):
                        continue
                    raw_events.append({'time': datetime.fromisoformat(item['date']).astimezone(tz), 'title': item.get('event_type', ''), 'currency': currency, 'impact_raw': item.get('impact', '')})
        except Exception as e:
            print(f'⚠ Alpha Vantage error: {e}')
    try:
        resp = requests.get('https://api-fxpractice.oanda.com/labs/v1/calendar', headers={'Authorization': f'Bearer {API_KEY}', 'Content-Type': 'application/json'}, params={'instrument': 'EUR_USD,GBP_USD', 'period': 86400}, timeout=10)
        if resp.status_code == 200:
            for item in resp.json().get('events', []):
                currency = str(item.get('currency', '')).upper().strip()
                if currency and currency not in ('EUR', 'GBP', 'USD'):
                    continue
                title_tmp = item.get('title', '')
                cur_tmp = currency if currency else _news_currency_for_title(title_tmp)
                if cur_tmp is None:
                    continue
                if _is_ignored_currency_title(title_tmp, cur_tmp):
                    continue
                raw_events.append({'time': datetime.fromtimestamp(int(item['timestamp']) / 1000, tz), 'title': title_tmp, 'currency': cur_tmp, 'impact_raw': item.get('impact', '')})
    except Exception as e:
        print(f'⚠ OANDA ForexLabs error: {e}')
    unique = {}
    for e in raw_events:
        norm_title = _normalize_news_title(e['title'])
        currency = e.get('currency') or _news_currency_for_title(norm_title)
        if currency is None:
            continue
        if currency not in ('EUR', 'GBP', 'USD'):
            continue
        if _is_ignored_currency_title(norm_title, currency):
            continue
        if 'Canada' in str(e['title']):
            continue
        impact = _news_impact_for_title(norm_title, currency, e.get('impact_raw'))
        if impact is None:
            continue
        factor = NEWS_DOWNSIZE_CONFIG['FACTOR_BY_IMPACT'].get(impact, 1.0)
        pairs = _news_pairs_for_currency(currency)
        key = (e['time'].strftime('%Y-%m-%d %H:%M'), norm_title, currency)
        if key not in unique:
            unique[key] = {'time': e['time'], 'title': norm_title, 'currency': currency, 'impact': impact, 'factor': factor, 'pairs': pairs}
        else:
            if factor < unique[key]['factor']:
                unique[key]['factor'] = factor
                unique[key]['impact'] = impact
    final_events = sorted(list(unique.values()), key=lambda x: x['time'])
    news_cache = {'time': now, 'events': final_events}
    print(f'📰 News calendar: {len(final_events)} relevant EUR/GBP/USD events.')
    return final_events


def log_trade(data):
    file_exists = os.path.isfile('trades_log.csv')
    with open('trades_log.csv', 'a', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=data.keys())
        if not file_exists:
            writer.writeheader()
        writer.writerow(data)
    live_log(f"📝 trades_log.csv : {data.get('pair')} {data.get('setup')} {data.get('direction')} @ {data.get('entry')}")


def retry_api_call(func, *args, **kwargs):
    for i in range(3):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            print(f'API attempt {i + 1}/3 failed: {e}')
            if i == 2 and 'timed out' not in str(e).lower():
                send_telegram_message(f'⚠ API error after 3 attempts: {str(e)[:100]}')
            time.sleep(5 * 2 ** i)
    raise Exception('API call failed after 3 attempts')


# ------------------------------------------------------------------
# Indicateurs / bougies
# ------------------------------------------------------------------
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


def _build_candles_df(instrument, count, granularity):
    params = {'count': count, 'granularity': granularity, 'price': 'M'}
    response = retry_api_call(ctx.instrument.candles, instrument, **params)
    candles = response.body['candles']
    rows = []
    for c in candles:
        if c.complete:
            rows.append({'time': pd.to_datetime(c.time), 'o': float(c.mid.o), 'h': float(c.mid.h), 'l': float(c.mid.l), 'c': float(c.mid.c), 'volume': int(c.volume)})
    df = pd.DataFrame(rows)
    if df.empty:
        return df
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
        return _candle_cache[cache_key]['df']
    df = _build_candles_df(instrument, count, granularity)
    _candle_cache[cache_key] = {'time': now, 'df': df}
    return df


def get_daily_loss_status(balance):
    try:
        realized = sum((float(t.get('pnl', 0)) for t in closed_trades_today))
    except:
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
        except:
            unrealized = 0.0
    total_loss = realized + unrealized
    loss_pct = max(0.0, -total_loss / balance * 100) if balance > 0 else 0.0
    return (loss_pct, loss_pct >= DAILY_LOSS_LIMIT_PERCENT)


# ------------------------------------------------------------------
# SL / TP / spread / units
# ------------------------------------------------------------------
def setup_stop_and_target(df, direction, entry, pair_config, setup_type):
    atr = float(df['atr'].iloc[-1])
    swing = df.iloc[-4:-1]
    rr = SETUP_RR.get(setup_type.lower().replace(' ', '').replace('/', ''), 2.0)
    if direction == 'buy':
        structure_sl = float(swing['l'].min())
        raw_sl = min(structure_sl, entry - pair_config['ATR_MULTIPLIER'] * atr)
        if setup_type == 'breakout':
            raw_sl = min(structure_sl, entry - 1.15 * atr)
        risk = entry - raw_sl
        tp = entry + rr * risk
    else:
        structure_sl = float(swing['h'].max())
        raw_sl = max(structure_sl, entry + pair_config['ATR_MULTIPLIER'] * atr)
        if setup_type == 'breakout':
            raw_sl = max(structure_sl, entry + 1.15 * atr)
        risk = raw_sl - entry
        tp = entry - rr * risk
    sl_pips = risk / 0.0001
    if sl_pips < MIN_SL_PIPS or sl_pips > MAX_SL_PIPS:
        return None
    return (raw_sl, tp, sl_pips, atr)


def get_spread(instrument):
    response = retry_api_call(ctx.pricing.get, ACCOUNT_ID, instruments=instrument)
    price = response.body['prices'][0]
    return float(price.asks[0].price) - float(price.bids[0].price)


def has_open_position(instrument):
    try:
        response = retry_api_call(ctx.position.list, ACCOUNT_ID)
        for pos in response.body['positions']:
            if pos.instrument == instrument and (int(pos.long.units) != 0 or int(pos.short.units) != 0):
                return True
        return False
    except Exception as e:
        print(f'Position check failed: {e}')
        return False


def calculate_units(balance, sl_price_distance, instrument, risk_percent):
    risk_amount = balance * (risk_percent / 100.0)
    if sl_price_distance <= 0:
        return 0
    units = int(risk_amount / sl_price_distance * 0.98)
    return max(1000, units)


def get_account_balance(response):
    try:
        return float(response.body.account.balance)
    except AttributeError:
        return float(response.body['account'].balance)


# ------------------------------------------------------------------
# Cloture partielle / totale / SL / trailing
# ------------------------------------------------------------------
def cancel_tp1_order():
    global active_trade
    if active_trade is None:
        return
    tp1_order_id = active_trade.get('tp1_order_id')
    if tp1_order_id:
        try:
            retry_api_call(ctx.order.cancel, ACCOUNT_ID, tp1_order_id)
            print(f'🧹 TP1 Limit {tp1_order_id} canceled.')
        except:
            pass
        active_trade['tp1_order_id'] = None


def close_partial_position(units_to_close, expected_remaining=None):
    cancel_tp1_order()
    pair = active_trade['pair']
    direction = active_trade['direction']
    url = f'https://{OANDA_URL}/v3/accounts/{ACCOUNT_ID}/positions/{pair}/close'
    units_abs = str(abs(int(units_to_close)))
    field = 'longUnits' if direction == 'buy' else 'shortUnits'
    r = _oanda_http_retry('PUT', url, json_body={field: units_abs})
    if r is None or r.status_code != 200:
        if r is not None:
            print(f'⚠ {field} rejected {r.status_code}: {r.text[:150]}')
        print(f'↻ Fallback units for partial {pair}')
        r = _oanda_http_retry('PUT', url, json_body={'units': units_abs})
    if r is None or r.status_code != 200:
        print(f'❌ Partial close failed {pair}')
        return False
    if expected_remaining is not None:
        try:
            check = retry_api_call(ctx.trade.get, ACCOUNT_ID, active_trade['trade_id'])
            server_units = int(check.body['trade'].currentUnits)
            if abs(server_units) != expected_remaining:
                print(f'❌ PARTIAL CHECK FAILED server={server_units} expected=±{expected_remaining}')
                send_telegram_message(f'🚨 Partial close NOT applied {pair}: server={server_units} expected=±{expected_remaining}')
                return False
            print(f'🔍 Verified server after partial: {server_units}')
        except Exception as e:
            print(f'⚠ Partial verification impossible: {e}')
    print(f'Partial close OK: {units_to_close} on {pair}')
    return True


def close_full_position_market():
    global active_trade
    if active_trade is None:
        return False
    cancel_tp1_order()
    pair = active_trade['pair']
    direction = active_trade['direction']
    url = f'https://{OANDA_URL}/v3/accounts/{ACCOUNT_ID}/positions/{pair}/close'
    field = 'longUnits' if direction == 'buy' else 'shortUnits'
    r = _oanda_http_retry('PUT', url, json_body={field: 'ALL'})
    if r is None or r.status_code != 200:
        if r is not None:
            print(f'⚠ {field}=ALL rejected {r.status_code}')
            print(f'↻ Fallback units=ALL {pair}')
            r = _oanda_http_retry('PUT', url, json_body={'units': 'ALL'})
    if r is not None and r.status_code == 200:
        print(f'Full close OK {pair}')
        return True
    print(f'❌ Full close failed {pair}')
    return False


def update_trade_sl_tp(trade_id, sl_price=None, tp_price=None):
    body = {}
    if sl_price is not None:
        body['stopLoss'] = {'price': f'{sl_price:.5f}'}
    if tp_price is not None:
        body['takeProfit'] = {'price': f'{tp_price:.5f}'}
    if not body:
        return False
    try:
        r = retry_api_call(ctx.trade.set_dependent_orders, ACCOUNT_ID, trade_id, **body)
        if getattr(r, 'status', None) != 200:
            print(f"⚠ set_dependent_orders status={getattr(r, 'status', None)} body={getattr(r, 'body', None)}")
            return False
    except Exception as e:
        print(f'❌ set_dependent_orders failed: {e}')
        return False
    if sl_price is not None:
        try:
            check = retry_api_call(ctx.trade.get, ACCOUNT_ID, trade_id)
            trade = check.body['trade']
            server_sl = None
            if getattr(trade, 'stopLossOrder', None) and trade.stopLossOrder:
                server_sl = float(trade.stopLossOrder.price)
            if server_sl is None or abs(server_sl - sl_price) > 5e-05:
                print(f'❌ SL CHECK FAILED server={server_sl} expected={sl_price:.5f}')
                send_telegram_message(f'🚨 SL NOT transmitted {trade_id}: server={server_sl} expected={sl_price:.5f}')
                return False
            print(f'🔍 Verified SL={server_sl:.5f}')
        except Exception as e:
            print(f'⚠ SL verification impossible: {e}')
    return True


def move_sl_to_be():
    global active_trade
    if active_trade is None:
        return False
    entry = active_trade['entry_price']
    direction = active_trade['direction']
    offset = EARLY_SECURE_BE_OFFSET_PIPS * 0.0001
    new_sl = entry + offset if direction == 'buy' else entry - offset
    current_sl = active_trade.get('sl')
    if direction == 'buy' and current_sl is not None and (new_sl <= current_sl):
        return False
    if direction == 'sell' and current_sl is not None and (new_sl >= current_sl):
        return False
    if update_trade_sl_tp(active_trade['trade_id'], sl_price=new_sl):
        active_trade['sl'] = new_sl
        active_trade['be_triggered'] = True
        live_log(f'🛡 Early Secure (Phase 1) : SL -> BE+{EARLY_SECURE_BE_OFFSET_PIPS:.0f}p = {new_sl:.5f}', force=True)
        return True
    return False


def set_trailing_atr(atr_mult, allow_widen=False):
    global active_trade
    if active_trade is None or active_trade.get('phase', 0) < 3:
        return False
    atr = active_trade.get('atr') or 0
    if not atr or atr <= 0:
        return False
    ts_pips = max(atr_mult * atr / 0.0001, TRAILING_MIN_PIPS)
    try:
        trade_json = fetch_trade_raw(active_trade['trade_id'])
        current_ts = None
        if trade_json:
            ts_order = trade_json.get('trailingStopLossOrder')
            if ts_order and ts_order.get('trailingStopValue'):
                try:
                    current_ts = abs(float(ts_order.get('trailingStopValue'))) / 0.0001
                except:
                    pass
        if not allow_widen and current_ts is not None and (ts_pips >= current_ts):
            return False
        r = retry_api_call(ctx.trade.set_dependent_orders, ACCOUNT_ID, active_trade['trade_id'], **{'trailingStopLoss': {'distance': f'{ts_pips * 0.0001:.5f}'}})
        if getattr(r, 'status', None) != 200:
            print(f"⚠ TS ATR status={getattr(r, 'status', None)}")
            return False
        active_trade['trailing_active'] = True
        live_log(f"🔄 Trailing ATR -> {ts_pips:.1f}p (x{atr_mult}) sur {active_trade['pair']}")
        return True
    except Exception as e:
        print(f'❌ TS ATR failed: {e}')
        return False


def lock_ts_to_breakeven():
    global active_trade
    if active_trade is None:
        return False
    pair = active_trade['pair']
    direction = active_trade['direction']
    try:
        resp = ctx.pricing.get(ACCOUNT_ID, instruments=pair)
        pi = resp.body['prices'][0]
        bid = float(pi.bids[0].price)
        ask = float(pi.asks[0].price)
        current_price = bid if direction == 'sell' else ask
    except Exception as e:
        print(f'⚠ price for TS lock: {e}')
        return False
    entry = active_trade['entry_price']
    distance = abs(current_price - entry)
    if distance <= 0:
        return False
    buffer = 0.5 * 0.0001
    ts_distance = distance - buffer if distance > buffer else distance
    try:
        r = retry_api_call(ctx.trade.set_dependent_orders, ACCOUNT_ID, active_trade['trade_id'], **{'trailingStopLoss': {'distance': f'{ts_distance:.5f}'}})
        if getattr(r, 'status', None) != 200:
            print(f"⚠ TS lock status={getattr(r, 'status', None)}")
            return False
    except Exception as e:
        print(f'❌ TS lock failed: {e}')
        return False
    print(f'🔒 TS locked to BE {pair} Distance={ts_distance:.5f}')
    send_telegram_message(f'🔒 <b>Stagnation Lock</b> · {pair} {direction.upper()}\nPrice stagnant {STAGNATION_MINUTES}m. Trailing Stop -> <b>Breakeven</b>.')
    live_log(f'🔒 Stagnation Lock (Phase 3) : TS -> BE sur {pair}', force=True)
    active_trade['be_triggered'] = True
    save_status_json(force=True)
    return True


def check_adverse_regime_closed(direction, current_price, df):
    if df is None or df.empty:
        return (False, [], 0)
    try:
        c = df.iloc[-1]
    except:
        return (False, [], 0)
    for k in ['ema50', 'plus_di', 'minus_di', 'macd_line', 'macd_signal']:
        if k not in c or pd.isna(c[k]):
            return (False, [], 0)
    signals = []
    if direction == 'buy':
        if current_price < float(c['ema50']):
            signals.append('Price<EMA50')
        if float(c['minus_di']) > float(c['plus_di']):
            signals.append('-DI>+DI')
        if float(c['macd_line']) < float(c['macd_signal']):
            signals.append('MACD flip')
    else:
        if current_price > float(c['ema50']):
            signals.append('Price>EMA50')
        if float(c['plus_di']) > float(c['minus_di']):
            signals.append('+DI>-DI')
        if float(c['macd_line']) > float(c['macd_signal']):
            signals.append('MACD flip')
    return (len(signals) >= REGIME_ADVERSE_MIN_SIGNALS, signals, len(signals))


# ------------------------------------------------------------------
# Gestion trade actif - Phase 0 a Phase 3
# Phase 0 : stop fixe
# Phase 1 : Early Secure -> SL BE+2 a 0.5R
# Phase 2 : TP1
# Phase 3 : trailing ATR uniquement apres TP1
# ------------------------------------------------------------------
def manage_active_trade():
    global active_trade, _regime_adverse_streak
    if active_trade is None:
        return
    now = datetime.now(tz)
    pair = active_trade['pair']
    direction = active_trade['direction']
    setup_type = active_trade.get('setup_type', 'Unknown')
    entry = active_trade['entry_price']
    phase = active_trade.get('phase', 0)
    try:
        resp = ctx.pricing.get(ACCOUNT_ID, instruments=pair)
        pi = resp.body['prices'][0]
        bid = float(pi.bids[0].price)
        ask = float(pi.asks[0].price)
        current_price = bid if direction == 'sell' else ask
    except Exception as e:
        print(f'⚠ price fetch failed {pair}: {e}')
        return
    try:
        check = retry_api_call(ctx.trade.get, ACCOUNT_ID, active_trade['trade_id'])
        trade_state = check.body['trade'].state
        server_units = int(check.body['trade'].currentUnits)
        if trade_state != 'OPEN':
            print(f'ℹ Trade {active_trade["trade_id"]} not OPEN on server ({trade_state}).')
            active_trade = None
            return
        if phase >= 2 and active_trade.get('tp1_hit') and abs(server_units) != abs(int(active_trade['units'])):
            print(f'ℹ TP1 filled detected server={server_units} local={active_trade["units"]}')
            active_trade['units'] = server_units
            active_trade['tp1_hit'] = True
            active_trade['phase'] = 3
            active_trade['tp1_order_id'] = None
            live_log(f'✅ TP1 filled {pair} ({TP_PARTIAL_RATIO:.0%}) — Phase 3: ATR trailing', force=True)
            if not active_trade.get('tp2_widened') and setup_type in TP2_WIDEN_SETUPS:
                active_trade['tp2_widened'] = True
                new_tp2 = entry + (active_trade['tp2'] - entry) * TP2_WIDEN_FACTOR if direction == 'buy' else entry - (entry - active_trade['tp2']) * TP2_WIDEN_FACTOR
                if update_trade_sl_tp(active_trade['trade_id'], tp_price=new_tp2):
                    active_trade['tp2'] = new_tp2
                    live_log(f'🔁 TP2 widened x{TP2_WIDEN_FACTOR} -> {new_tp2:.5f} ({setup_type})', force=True)
            set_trailing_atr(TRAILING_ATR_MULT)
    except Exception as e:
        print(f'⚠ server check failed {pair}: {e}')
    initial_risk = active_trade.get('initial_risk', 0) or 0
    if initial_risk <= 0:
        return
    profit_pips = (current_price - entry) / 0.0001 if direction == 'buy' else (entry - current_price) / 0.0001
    profit_r = profit_pips / (initial_risk / 0.0001) if initial_risk else 0
    if profit_pips > active_trade.get('peak_profit_pips', 0):
        active_trade['peak_profit_pips'] = profit_pips
        active_trade['last_peak_time'] = now.isoformat()
    if phase == 0:
        if profit_r >= EARLY_SECURE_R and not active_trade.get('be_triggered'):
            if move_sl_to_be():
                active_trade['phase'] = 1
                active_trade['early_secure_done'] = True
                active_trade['be_triggered'] = True
                print(f'🛡 Phase 0 -> 1 Early Secure {pair} profit={profit_r:.2f}R')
                send_telegram_message(f'🛡 <b>Early Secure (Phase 1)</b> · {pair} {direction.upper()}\nProfit {profit_r:.2f}R ({profit_pips:.1f}p). SL -> BE+{EARLY_SECURE_BE_OFFSET_PIPS:.0f}p.')
                save_status_json(force=True)
        if profit_r >= EARLY_WIDEN_R and not active_trade.get('early_widen_done'):
            active_trade['early_widen_done'] = True
            new_sl = entry - EARLY_WIDEN_ATR_MULT * (active_trade.get('atr') or initial_risk) if direction == 'buy' else entry + EARLY_WIDEN_ATR_MULT * (active_trade.get('atr') or initial_risk)
            if direction == 'buy' and new_sl < active_trade['sl']:
                if update_trade_sl_tp(active_trade['trade_id'], sl_price=new_sl):
                    active_trade['sl'] = new_sl
                    live_log(f'↔ Early Widen: SL -> {new_sl:.5f} ({pair})', force=True)
            if direction == 'sell' and new_sl > active_trade['sl']:
                if update_trade_sl_tp(active_trade['trade_id'], sl_price=new_sl):
                    active_trade['sl'] = new_sl
                    live_log(f'↔ Early Widen: SL -> {new_sl:.5f} ({pair})', force=True)
    if phase in (1, 2):
        tp1_price = active_trade.get('tp1')
        if tp1_price is not None:
            hit = (current_price >= tp1_price) if direction == 'buy' else (current_price <= tp1_price)
            if hit and not active_trade.get('tp1_hit'):
                print(f'ℹ TP1 price touched {pair} but server fill not yet confirmed — waiting for server check.')
    if phase == 3:
        try:
            df = get_candles(pair, count=100, granularity=REGIME_GRANULARITY)
            (adverse, sig_list, n_sig) = check_adverse_regime_closed(direction, current_price, df)
            if adverse:
                _regime_adverse_streak += 1
            else:
                _regime_adverse_streak = 0
            if _regime_adverse_streak >= REGIME_CONFIRM_BARS and not active_trade.get('regime_adverse_handled'):
                active_trade['regime_adverse_handled'] = True
                peak = active_trade.get('peak_profit_pips', 0)
                peak_frac = profit_pips / peak if peak > 0 else 0
                if peak_frac >= REGIME_ADVERSE_MIN_PEAK_FRACTION:
                    units_to_close = int(abs(int(active_trade['units'])) * REGIME_ADVERSE_CLOSE_PCT)
                    remaining = abs(int(active_trade['units'])) - units_to_close
                    if close_partial_position(units_to_close, expected_remaining=remaining):
                        active_trade['units'] = remaining if direction == 'buy' else -remaining
                        send_telegram_message(f'⚠ <b>Regime Adverse</b> · {pair}\nSignals: {", ".join(sig_list)} ({_regime_adverse_streak} bars). Partial close {REGIME_ADVERSE_CLOSE_PCT:.0%}.')
                        live_log(f'⚠ Regime Adverse: partial {REGIME_ADVERSE_CLOSE_PCT:.0%} {pair}', force=True)
                    offset = REGIME_ADVERSE_SL_OFFSET_PIPS * 0.0001
                    new_sl = entry + offset if direction == 'buy' else entry - offset
                    if update_trade_sl_tp(active_trade['trade_id'], sl_price=new_sl):
                        active_trade['sl'] = new_sl
                        active_trade['be_triggered'] = True
        except Exception as e:
            print(f'⚠ regime check failed {pair}: {e}')
        try:
            last_peak = datetime.fromisoformat(active_trade.get('last_peak_time', now.isoformat()))
            if (now - last_peak).total_seconds() / 60 >= STAGNATION_MINUTES and not active_trade.get('stagnation_done'):
                active_trade['stagnation_done'] = True
                lock_ts_to_breakeven()
        except Exception as e:
            print(f'⚠ stagnation check failed: {e}')
        try:
            if active_trade.get('tp2_initial_locked') is False and active_trade.get('tp2_initial') is not None:
                peak_r = active_trade.get('peak_profit_pips', 0) / (initial_risk / 0.0001) if initial_risk else 0
                if peak_r >= TP2_WIDEN_TRIGGER and not active_trade.get('tp2_widened') and setup_type in TP2_WIDEN_SETUPS:
                    active_trade['tp2_widened'] = True
                    new_tp2 = entry + (active_trade['tp2'] - entry) * TP2_WIDEN_FACTOR if direction == 'buy' else entry - (entry - active_trade['tp2']) * TP2_WIDEN_FACTOR
                    if update_trade_sl_tp(active_trade['trade_id'], tp_price=new_tp2):
                        active_trade['tp2'] = new_tp2
                        live_log(f'🔁 TP2 widened x{TP2_WIDEN_FACTOR} -> {new_tp2:.5f}', force=True)
        except Exception as e:
            print(f'⚠ TP2 widen check failed: {e}')
    if now.hour == CHECKPOINT_HOUR and now.minute == CHECKPOINT_MINUTE and not active_trade.get('checkpoint_sent'):
        active_trade['checkpoint_sent'] = True
        send_telegram_message(f'📊 <b>Checkpoint 11:00</b> · {pair} {direction.upper()} {setup_type}\nEntry {entry:.5f} | Now {current_price:.5f} | Profit {profit_pips:.1f}p ({profit_r:.2f}R) | Peak {active_trade.get("peak_profit_pips", 0):.1f}p | Phase {phase}')
    if now.hour == TIME_LOCK_WINDOW_START_H and TIME_LOCK_WINDOW_START_M <= now.minute <= TIME_LOCK_WINDOW_END_M and not active_trade.get('time_lock_done'):
        try:
            opened = datetime.fromisoformat(active_trade.get('opened_at', now.isoformat()))
            age_min = (now - opened).total_seconds() / 60
            peak = active_trade.get('peak_profit_pips', 0)
            if age_min >= TIME_LOCK_MIN_TRADE_AGE_MIN and peak > 0:
                peak_frac = profit_pips / peak if peak > 0 else 0
                if TIME_LOCK_PEAK_MIN_FRACTION <= peak_frac <= TIME_LOCK_PEAK_MAX_FRACTION:
                    retrace = 1 - peak_frac
                    if retrace >= TIME_LOCK_RETRACE_MIN:
                        active_trade['time_lock_done'] = True
                        units_to_close = int(abs(int(active_trade['units'])) * TIME_LOCK_CLOSE_PCT)
                        remaining = abs(int(active_trade['units'])) - units_to_close
                        if close_partial_position(units_to_close, expected_remaining=remaining):
                            active_trade['units'] = remaining if direction == 'buy' else -remaining
                            send_telegram_message(f'⏱ <b>Time Lock 11:05-12:30</b> · {pair}\nPeak {peak:.1f}p, now {profit_pips:.1f}p (retrace {retrace:.0%}). Partial close {TIME_LOCK_CLOSE_PCT:.0%}.')
                            live_log(f'⏱ Time Lock: partial {TIME_LOCK_CLOSE_PCT:.0%} {pair}', force=True)
                        offset = TIME_LOCK_SL_OFFSET_PIPS * 0.0001
                        new_sl = entry + offset if direction == 'buy' else entry - offset
                        if update_trade_sl_tp(active_trade['trade_id'], sl_price=new_sl):
                            active_trade['sl'] = new_sl
                            active_trade['be_triggered'] = True
        except Exception as e:
            print(f'⚠ time-lock check failed: {e}')
    save_status_json()


def compute_quality_score(signal, c, df, instrument, config, atr):
    (price, sl, tp, sl_pips, direction, setup_type, risk_pct) = signal
    adx_score = min(c['adx'] / 50.0, 1.0) * 20
    di_spread = abs(c['plus_di'] - c['minus_di'])
    di_score = min(di_spread / 30.0, 1.0) * 15
    if direction == 'buy':
        (ideal_low, ideal_high) = (55, 65)
    else:
        (ideal_low, ideal_high) = (35, 45)
    rsi = c['rsi']
    rsi_score = 15 if ideal_low <= rsi <= ideal_high else max(0, rsi / ideal_low * 15) if rsi < ideal_low else max(0, (100 - rsi) / (100 - ideal_high) * 15)
    body_ratio = c['body_ratio'] if not pd.isna(c['body_ratio']) else 0.0
    body_score = min(body_ratio, 1.0) * 20
    rejection_score = 5
    if setup_type in ['Pullback', 'Pin Bar', 'Support', 'Resistance']:
        rejection = (c['o'] - c['l']) / c['range'] if direction == 'buy' and c['range'] > 0 else (c['h'] - c['o']) / c['range'] if c['range'] > 0 else 0
        rejection_score = min(rejection * 2, 1.0) * 10
    elif setup_type == 'Engulfing':
        rejection_score = 8
    elif setup_type == 'Breakout':
        rejection_score = 6
    ema_proximity_score = 5
    if setup_type == 'Pullback':
        dist_ema = abs(c['c'] - c['ema50']) / atr if atr > 0 else 99
        ema_proximity_score = 10 if dist_ema < 0.2 else min(max(0, 10 * (1 - (dist_ema - 0.2) / 5)), 10)
    sl_score = (1 - min(max((sl_pips - MIN_SL_PIPS) / (MAX_SL_PIPS - MIN_SL_PIPS), 0), 1)) * 10 if MIN_SL_PIPS < MAX_SL_PIPS else 5
    return min(max(adx_score + di_score + rsi_score + body_score + rejection_score + ema_proximity_score + sl_score, 0), 100)


def _best_hypothetical_setup(c, df, instrument, config, atr, h1_up, h1_down, sentiment):
    best = None
    catalog = [('Pullback', RISK_PULLBACK, 'pullback'), ('Breakout', RISK_BREAKOUT, 'breakout'), ('Pin Bar', RISK_PINBAR, 'pinbar'), ('Inside Bar', RISK_INSIDE_BAR, 'insidebar'), ('Engulfing', RISK_ENGULFING, 'engulfing'), ('Momentum', RISK_MOMENTUM_CONTINU, 'momentum'), ('Trend Breakout', RISK_TREND_BREAKOUT, 'trendbreakout'), ('ORB', RISK_ORB, 'orb'), ('Counter Trend Breakout', RISK_COUNTER_TREND_BREAKOUT, 'countertrendbreakout'), ('Support', RISK_SUPPORT_RESISTANCE, 'sr'), ('Resistance', RISK_SUPPORT_RESISTANCE, 'sr')]
    for direction in ('buy', 'sell'):
        if direction == 'buy' and (not (h1_up and sentiment != 'bearish')):
            continue
        if direction == 'sell' and (not (h1_down and sentiment != 'bullish')):
            continue
        for (name, risk, key) in catalog:
            try:
                levels = setup_stop_and_target(df, direction, c['c'], config, key)
                if levels:
                    (sl, tp, sl_pips, _) = levels
                    sig = (c['c'], sl, tp, sl_pips, direction, name, risk)
                    score = compute_quality_score(sig, c, df, instrument, config, atr)
                    if best is None or score > best[0]:
                        best = (score, name, direction)
            except:
                continue
    return best


def get_orb_range_exact(instrument):
    try:
        params = {'count': 200, 'granularity': 'M15', 'price': 'M'}
        response = retry_api_call(ctx.instrument.candles, instrument, **params)
        highs = []
        lows = []
        for c in response.body['candles']:
            if not c.complete:
                continue
            try:
                dt_utc = pd.to_datetime(c.time)
                if dt_utc.tzinfo is None:
                    dt_utc = dt_utc.tz_localize('UTC')
                dt_local = dt_utc.tz_convert(TIMEZONE)
            except Exception:
                continue
            today = datetime.now(tz).date()
            if dt_local.date() == today and dt_local.hour == 7 and (dt_local.minute in (0, 15, 30, 45)):
                highs.append(float(c.mid.h))
                lows.append(float(c.mid.l))
        if len(highs) == 4 and len(lows) == 4:
            return (max(highs), min(lows))
        return (None, None)
    except Exception as e:
        print(f'⚠ ORB exact failed {instrument}: {e}')
        return (None, None)


# ------------------------------------------------------------------
# Signaux - tous les setups conserves
# Pullback / Breakout / Pin Bar / Inside Bar / Engulfing
# Momentum / ORB / Trend Breakout / Counter Trend Breakout
# Support / Resistance
# ------------------------------------------------------------------
def check_signal(instrument):
    global rejected_signals
    config = PAIR_CONFIG[instrument]
    df = get_candles(instrument, count=EXECUTION_CANDLES, granularity=EXECUTION_GRANULARITY)
    if df is None or df.empty or len(df) < 60:
        print(f'Not enough data {instrument}')
        return None
    c = df.iloc[-1]
    atr = float(c['atr']) if not pd.isna(c['atr']) else 0
    if atr <= 0:
        return None
    spread = get_spread(instrument)
    if not is_spread_ok(instrument, spread):
        print(f'Spread too high {instrument}: {spread:.5f}')
        return None
    adx_val = c['adx'] if not pd.isna(c['adx']) else 0
    rsi = c['rsi'] if not pd.isna(c['rsi']) else 50
    if USE_MACD_FILTER:
        macd_ok_buy = (c['macd_line'] > c['macd_signal'] - MACD_TOLERANCE)
        macd_ok_sell = (c['macd_line'] < c['macd_signal'] + MACD_TOLERANCE)
    else:
        macd_ok_buy = True
        macd_ok_sell = True
    sentiment = get_finnhub_sentiment(instrument)
    h1_up = (c['c'] > c['ema50']) and (c['plus_di'] > c['minus_di'])
    h1_down = (c['c'] < c['ema50']) and (c['minus_di'] > c['plus_di'])
    signals = []
    reasons_buy = []
    reasons_sell = []
    prev = df.iloc[-2]
    prev2 = df.iloc[-3]
    # Pullback
    if h1_up and macd_ok_buy and sentiment != 'bearish':
        if prev['l'] <= prev['ema50'] <= prev['h'] or abs(c['c'] - c['ema50']) < 0.3 * atr:
            if c['c'] > prev['c'] and 45 <= rsi <= 75:
                levels = setup_stop_and_target(df, 'buy', c['c'], config, 'pullback')
                if levels:
                    (sl, tp, sl_pips, _) = levels
                    signals.append((c['c'], sl, tp, sl_pips, 'buy', 'Pullback', RISK_PULLBACK))
    if h1_down and macd_ok_sell and sentiment != 'bullish':
        if prev['l'] <= prev['ema50'] <= prev['h'] or abs(c['c'] - c['ema50']) < 0.3 * atr:
            if c['c'] < prev['c'] and 25 <= rsi <= 55:
                levels = setup_stop_and_target(df, 'sell', c['c'], config, 'pullback')
                if levels:
                    (sl, tp, sl_pips, _) = levels
                    signals.append((c['c'], sl, tp, sl_pips, 'sell', 'Pullback', RISK_PULLBACK))
    # Engulfing
    if c['c'] > c['o'] and prev['c'] < prev['o'] and c['o'] <= prev['c'] and c['c'] >= prev['o'] and h1_up and macd_ok_buy:
        levels = setup_stop_and_target(df, 'buy', c['c'], config, 'engulfing')
        if levels:
            (sl, tp, sl_pips, _) = levels
            signals.append((c['c'], sl, tp, sl_pips, 'buy', 'Engulfing', RISK_ENGULFING))
    if c['c'] < c['o'] and prev['c'] > prev['o'] and c['o'] >= prev['c'] and c['c'] <= prev['o'] and h1_down and macd_ok_sell:
        levels = setup_stop_and_target(df, 'sell', c['c'], config, 'engulfing')
        if levels:
            (sl, tp, sl_pips, _) = levels
            signals.append((c['c'], sl, tp, sl_pips, 'sell', 'Engulfing', RISK_ENGULFING))
    # Pin Bar
    body = abs(c['c'] - c['o'])
    rng = c['h'] - c['l'] if c['h'] > c['l'] else 0
    if rng > 0 and body / rng < 0.35:
        upper_wick = c['h'] - max(c['c'], c['o'])
        lower_wick = min(c['c'], c['o']) - c['l']
        if lower_wick > 2 * body and h1_up and macd_ok_buy:
            levels = setup_stop_and_target(df, 'buy', c['c'], config, 'pinbar')
            if levels:
                (sl, tp, sl_pips, _) = levels
                signals.append((c['c'], sl, tp, sl_pips, 'buy', 'Pin Bar', RISK_PINBAR))
        if upper_wick > 2 * body and h1_down and macd_ok_sell:
            levels = setup_stop_and_target(df, 'sell', c['c'], config, 'pinbar')
            if levels:
                (sl, tp, sl_pips, _) = levels
                signals.append((c['c'], sl, tp, sl_pips, 'sell', 'Pin Bar', RISK_PINBAR))
    # Inside Bar
    if prev['h'] < prev2['h'] and prev['l'] > prev2['l']:
        if c['c'] > prev['h'] and h1_up and macd_ok_buy:
            levels = setup_stop_and_target(df, 'buy', c['c'], config, 'insidebar')
            if levels:
                (sl, tp, sl_pips, _) = levels
                signals.append((c['c'], sl, tp, sl_pips, 'buy', 'Inside Bar', RISK_INSIDE_BAR))
        if c['c'] < prev['l'] and h1_down and macd_ok_sell:
            levels = setup_stop_and_target(df, 'sell', c['c'], config, 'insidebar')
            if levels:
                (sl, tp, sl_pips, _) = levels
                signals.append((c['c'], sl, tp, sl_pips, 'sell', 'Inside Bar', RISK_INSIDE_BAR))
    # Breakout
    look = df.iloc[-BREAKOUT_LOOKBACK-1:-1]
    res = float(look['h'].max())
    sup = float(look['l'].min())
    if c['c'] > res + BREAKOUT_BUFFER_ATR * atr and h1_up and adx_val >= config['ADX_THRESHOLD'] and macd_ok_buy:
        levels = setup_stop_and_target(df, 'buy', c['c'], config, 'breakout')
        if levels:
            (sl, tp, sl_pips, _) = levels
            signals.append((c['c'], sl, tp, sl_pips, 'buy', 'Breakout', RISK_BREAKOUT))
    if c['c'] < sup - BREAKOUT_BUFFER_ATR * atr and h1_down and adx_val >= config['ADX_THRESHOLD'] and macd_ok_sell:
        levels = setup_stop_and_target(df, 'sell', c['c'], config, 'breakout')
        if levels:
            (sl, tp, sl_pips, _) = levels
            signals.append((c['c'], sl, tp, sl_pips, 'sell', 'Breakout', RISK_BREAKOUT))
    # Support / Resistance
    if abs(c['l'] - sup) < 0.2 * atr and c['c'] > c['o'] and h1_up:
        levels = setup_stop_and_target(df, 'buy', c['c'], config, 'sr')
        if levels:
            (sl, tp, sl_pips, _) = levels
            signals.append((c['c'], sl, tp, sl_pips, 'buy', 'Support', RISK_SUPPORT_RESISTANCE))
    if abs(c['h'] - res) < 0.2 * atr and c['c'] < c['o'] and h1_down:
        levels = setup_stop_and_target(df, 'sell', c['c'], config, 'sr')
        if levels:
            (sl, tp, sl_pips, _) = levels
            signals.append((c['c'], sl, tp, sl_pips, 'sell', 'Resistance', RISK_SUPPORT_RESISTANCE))
    # Momentum
    if h1_up and c['c'] > prev['c'] > prev2['c'] and rsi > 55 and macd_ok_buy:
        levels = setup_stop_and_target(df, 'buy', c['c'], config, 'momentum')
        if levels:
            (sl, tp, sl_pips, _) = levels
            signals.append((c['c'], sl, tp, sl_pips, 'buy', 'Momentum', RISK_MOMENTUM_CONTINU))
    if h1_down and c['c'] < prev['c'] < prev2['c'] and rsi < 45 and macd_ok_sell:
        levels = setup_stop_and_target(df, 'sell', c['c'], config, 'momentum')
        if levels:
            (sl, tp, sl_pips, _) = levels
            signals.append((c['c'], sl, tp, sl_pips, 'sell', 'Momentum', RISK_MOMENTUM_CONTINU))
    # ORB exact M15 7h-8h
    (orb_high, orb_low) = get_orb_range_exact(instrument)
    if orb_high is not None and orb_low is not None:
        if c['c'] > orb_high and h1_up and macd_ok_buy:
            levels = setup_stop_and_target(df, 'buy', c['c'], config, 'orb')
            if levels:
                (sl, tp, sl_pips, _) = levels
                signals.append((c['c'], sl, tp, sl_pips, 'buy', 'ORB', RISK_ORB))
        if c['c'] < orb_low and h1_down and macd_ok_sell:
            levels = setup_stop_and_target(df, 'sell', c['c'], config, 'orb')
            if levels:
                (sl, tp, sl_pips, _) = levels
                signals.append((c['c'], sl, tp, sl_pips, 'sell', 'ORB', RISK_ORB))
    # Trend Breakout (all trades of day check for 5a/5b is done in main via closed_trades_today)
    if adx_val >= config['ADX_THRESHOLD'] + 5:
        if c['c'] > res and h1_up and macd_ok_buy:
            levels = setup_stop_and_target(df, 'buy', c['c'], config, 'trendbreakout')
            if levels:
                (sl, tp, sl_pips, _) = levels
                signals.append((c['c'], sl, tp, sl_pips, 'buy', 'Trend Breakout', RISK_TREND_BREAKOUT))
        if c['c'] < sup and h1_down and macd_ok_sell:
            levels = setup_stop_and_target(df, 'sell', c['c'], config, 'trendbreakout')
            if levels:
                (sl, tp, sl_pips, _) = levels
                signals.append((c['c'], sl, tp, sl_pips, 'sell', 'Trend Breakout', RISK_TREND_BREAKOUT))
    # Counter Trend Breakout
    if h1_down and c['c'] > res and macd_ok_buy and rsi < 65:
        levels = setup_stop_and_target(df, 'buy', c['c'], config, 'countertrendbreakout')
        if levels:
            (sl, tp, sl_pips, _) = levels
            signals.append((c['c'], sl, tp, sl_pips, 'buy', 'Counter Trend Breakout', RISK_COUNTER_TREND_BREAKOUT))
    if h1_up and c['c'] < sup and macd_ok_sell and rsi > 35:
        levels = setup_stop_and_target(df, 'sell', c['c'], config, 'countertrendbreakout')
        if levels:
            (sl, tp, sl_pips, _) = levels
            signals.append((c['c'], sl, tp, sl_pips, 'sell', 'Counter Trend Breakout', RISK_COUNTER_TREND_BREAKOUT))
    if not signals:
        best = _best_hypothetical_setup(c, df, instrument, config, atr, h1_up, h1_down, sentiment)
        if best:
            (bscore, bname, bdir) = best
            rejected_signals.append({'time': datetime.now(tz).strftime('%H:%M:%S'), 'pair': instrument, 'buy_reason': f'No valid signal. Best hypothetical: {bname} {bdir} score {bscore:.1f} (ADX {adx_val:.1f} RSI {rsi:.1f} spread {spread:.5f})', 'sell_reason': f'No valid signal. Best hypothetical: {bname} {bdir} score {bscore:.1f}'})
        else:
            rejected_signals.append({'time': datetime.now(tz).strftime('%H:%M:%S'), 'pair': instrument, 'buy_reason': f'No signal. ADX {adx_val:.1f} RSI {rsi:.1f} spread {spread:.5f} H1_up={h1_up} H1_down={h1_down}', 'sell_reason': f'No signal. ADX {adx_val:.1f} RSI {rsi:.1f}'})
        save_rejected_to_file()
        return None
    best_signal = None
    best_score = -1
    for sig in signals:
        score = compute_quality_score(sig, c, df, instrument, config, atr)
        if score > best_score:
            best_score = score
            best_signal = sig
    if best_signal is None:
        return None
    (price, sl, tp, sl_pips, direction, setup_type, risk_pct) = best_signal
    reason = f'{setup_type} score {best_score:.1f} ADX {adx_val:.1f} RSI {rsi:.1f} spread {spread:.5f} sentiment {sentiment}'
    return (price, sl, tp, sl_pips, direction, setup_type, risk_pct, reason)


def check_future_news_and_alert():
    now = datetime.now(tz)
    events = get_startup_news_status()
    future = [e for e in events if e['time'] > now and e['time'] - now < timedelta(hours=NEWS_CHECK_FUTURE_HOURS)]
    if future:
        msg = '⚠ <b>Upcoming Forex news:</b>\n'
        for e in future:
            msg += f"• {e['title']} at {e['time'].strftime('%H:%M')} ({e['time'].strftime('%a %d %b')})\n"
        msg += '\nPlease close any open positions manually before market close.'
        send_telegram_message(msg)
        print('Future news alert sent.')


def recover_recent_closed_trades(hours=24):
    global closed_trades_today
    try:
        resp = retry_api_call(ctx.trade.list, ACCOUNT_ID, state='CLOSED', count=100)
        closed = resp.body.get('trades', [])
    except Exception as e:
        print(f'⚠ Recovery closed: {e}')
        return
    now_mtl = datetime.now(tz)
    cutoff = now_mtl.replace(hour=0, minute=0, second=0, microsecond=0).astimezone(pytz.utc)
    existing = {(t.get('pair'), t.get('time'), t.get('entry')) for t in closed_trades_today}
    added = 0
    for t in closed:
        try:
            close_time_str = str(getattr(t, 'closeTime', ''))
            if not close_time_str:
                continue
            close_time = datetime.fromisoformat(close_time_str.replace('Z', '+00:00'))
            if close_time < cutoff:
                continue
            pair = t.instrument
            entry = float(t.price)
            units = int(getattr(t, 'initialUnits', getattr(t, 'currentUnits', 0)))
            realized = float(getattr(t, 'realizedPL', 0))
            direction = 'buy' if units > 0 else 'sell'
            units_abs = abs(units)
            close_price = float(t.averageClosePrice) if getattr(t, 'averageClosePrice', None) else float(t.closePrice) if getattr(t, 'closePrice', None) else (entry + realized / units_abs if direction == 'buy' else entry - realized / units_abs) if units_abs > 0 else entry
            sl_price = float(t.stopLossOrder.price) if getattr(t, 'stopLossOrder', None) else None
            init_risk = abs(entry - sl_price) if sl_price else 0
            r_mult = ((close_price - entry) / init_risk if direction == 'buy' else (entry - close_price) / init_risk) if init_risk > 0 else 0
            usd_cad = get_usd_cad_rate()
            time_str = close_time.astimezone(tz).strftime('%H:%M:%S')
            key = (pair, time_str, entry)
            if key in existing:
                continue
            closed_trades_today.append({'pair': pair, 'type': 'Buy' if direction == 'buy' else 'Sell', 'setup': 'recovered', 'pnl': round(realized, 2), 'pnl_usd': round(realized / usd_cad, 2) if usd_cad > 0 else round(realized, 2), 'time': time_str, 'r_multiple': round(r_mult, 2), 'units': units_abs, 'entry': entry, 'exit': close_price, 'score': None})
            existing.add(key)
            added += 1
        except Exception as e:
            print(f'⚠ Recovery parse: {e}')
            continue
    if added:
        print(f'♻ Recovered {added} closed trade(s).')
        save_closed_trades_to_file()
    else:
        print('♻ Recovery: no missing closed trade.')


# ------------------------------------------------------------------
# Ouverture trade - adjusted_risk = base_risk * factor
# Base Risk Allocation par setup inchangee
# Factor applique uniquement a l entree
# ------------------------------------------------------------------
def place_trade(instrument, entry_price_signal, sl_signal, tp_signal, direction, setup_type, risk_percent, reason, df, balance):
    global active_trade, trades_today, rejected_signals
    if active_trade is not None:
        return False
    try:
        resp = ctx.pricing.get(ACCOUNT_ID, instruments=instrument)
        pi = resp.body['prices'][0]
        bid = float(pi.bids[0].price)
        ask = float(pi.asks[0].price)
        current_price = bid if direction == 'sell' else ask
    except Exception as e:
        send_telegram_message(f'⚠ Could not get price {instrument}: {e}')
        return False
    current_spread = ask - bid
    slippage_pips = abs(current_price - entry_price_signal) / 0.0001
    try:
        atr = float(df['atr'].iloc[-1])
        atr_pips = atr / 0.0001
        max_slippage_pips = min(max(SLIPPAGE_MIN_PIPS, SLIPPAGE_ATR_FACTOR * atr_pips), 8.0)
    except:
        max_slippage_pips = 3.0
    if slippage_pips > max_slippage_pips:
        msg = f'Slippage too high ({slippage_pips:.1f}p) on {instrument} – rejected. Max: {max_slippage_pips:.1f}p.'
        print(msg)
        rejected_signals.append({'time': datetime.now(tz).strftime('%H:%M:%S'), 'pair': instrument, 'buy_reason': msg, 'sell_reason': msg})
        save_rejected_to_file()
        return False
    config = PAIR_CONFIG[instrument]
    levels = setup_stop_and_target(df, direction, current_price, config, setup_type)
    if not levels:
        msg = f'SL/TP recalc failed {instrument} at {current_price:.5f}'
        rejected_signals.append({'time': datetime.now(tz).strftime('%H:%M:%S'), 'pair': instrument, 'buy_reason': msg, 'sell_reason': msg})
        save_rejected_to_file()
        return False
    (new_sl, new_tp, sl_pips, atr_val) = levels
    sl_distance = abs(current_price - new_sl)
    if sl_distance <= 0:
        return False
    base_risk_percent = risk_percent
    now_dt = datetime.now(tz)
    (news_factor, news_reason) = get_news_position_size_factor(instrument, now_dt)
    adjusted_risk = base_risk_percent * news_factor
    full_size_units = calculate_units(balance, sl_distance, instrument, base_risk_percent)
    new_units = calculate_units(balance, sl_distance, instrument, adjusted_risk)
    if news_factor < 1.0:
        live_log(f'Position size downsized to {int(news_factor * 100)}% due to news - {news_reason}', force=True)
    else:
        live_log(f'Position size normal - {news_reason}', force=True)
    if new_units < 1000:
        print(f'Volume too low ({new_units}) {instrument}')
        return False
    signed_units = -abs(new_units) if direction == 'sell' else abs(new_units)
    order = {'type': 'MARKET', 'instrument': instrument, 'units': str(signed_units), 'stopLossOnFill': {'price': f'{new_sl:.5f}'}, 'takeProfitOnFill': {'price': f'{new_tp:.5f}'}}
    r = retry_api_call(ctx.order.create, ACCOUNT_ID, order=order)
    if hasattr(r.body, 'errorMessage') and r.body.errorMessage:
        msg = r.body.errorMessage
        send_telegram_message(f'⚠ Market order rejected: {msg}')
        rejected_signals.append({'time': datetime.now(tz).strftime('%H:%M:%S'), 'pair': instrument, 'buy_reason': f'Market rejected: {msg}', 'sell_reason': f'Market rejected: {msg}'})
        save_rejected_to_file()
        return False
    try:
        fill = r.body.get('orderFillTransaction', r.body.get('orderCreateTransaction'))
        if not fill:
            print(f'Market order not filled immediately {instrument}')
            return False
        trade = fill.tradeOpened
        actual_entry_price = float(trade.price)
    except Exception as e:
        send_telegram_message(f'⚠ Error extracting trade: {str(e)[:100]}')
        return False
    tp1_order_id = None
    tp1_units = int(new_units * TP_PARTIAL_RATIO)
    if tp1_units >= 1000:
        real_sl_distance = abs(actual_entry_price - new_sl)
        _tp1_dist = real_sl_distance * TP1_R_MULT
        tp1_price = actual_entry_price + _tp1_dist if direction == 'buy' else actual_entry_price - _tp1_dist
        signed_tp1_units = -tp1_units if direction == 'buy' else tp1_units
        order_tp1 = {'type': 'LIMIT', 'instrument': instrument, 'units': str(signed_tp1_units), 'price': f'{tp1_price:.5f}', 'positionFill': 'REDUCE_ONLY', 'timeInForce': 'GTC'}
        r_tp1 = retry_api_call(ctx.order.create, ACCOUNT_ID, order=order_tp1)
        if not hasattr(r_tp1.body, 'errorMessage') or not r_tp1.body.errorMessage:
            create_tx = r_tp1.body.get('orderCreateTransaction')
            if create_tx:
                tp1_order_id = create_tx.id
    score_match = re.search('score\\s+([\\d.]+)', reason, re.IGNORECASE)
    quality_score = float(score_match.group(1)) if score_match else None
    real_sl_distance = abs(actual_entry_price - new_sl)
    real_tp1_dist = real_sl_distance * TP1_R_MULT
    real_tp1_price = actual_entry_price + real_tp1_dist if direction == 'buy' else actual_entry_price - real_tp1_dist
    active_trade = {'trade_id': trade.tradeID, 'tp1_order_id': tp1_order_id, 'pair': instrument, 'units': int(trade.units), 'initial_units': new_units, 'entry_price': actual_entry_price, 'sl': new_sl, 'tp1': real_tp1_price, 'tp2': new_tp, 'tp2_initial': new_tp, 'tp2_initial_locked': False, 'direction': direction, 'setup_type': setup_type, 'risk_percent': base_risk_percent, 'base_risk_percent': base_risk_percent, 'news_factor': news_factor, 'initial_risk': real_sl_distance, 'be_triggered': False, 'tp1_hit': False, 'tp2_widened': False, 'peak_profit_pips': 0.0, 'last_peak_time': datetime.now(tz).isoformat(), 'time_lock_done': False, 'regime_adverse_handled': False, 'checkpoint_sent': False, 'trailing_active': False, 'atr': atr_val, 'opened_at': datetime.now(tz).isoformat(), 'quality_score': quality_score, 'news_partial_done': False, 'news_partial_close': False, 'early_secure_done': False, 'early_widen_done': False, 'phase': 0, 'stagnation_done': False}
    trades_today += 1
    rr_ratio = SETUP_RR.get(setup_type.lower().replace(' ', '').replace('/', ''), 2.0)
    if news_factor < 1.0:
        volume_line = f'Volume: {new_units} units ({int(news_factor * 100)}% downsized)             Full size position = {full_size_units} units'
    else:
        volume_line = f'Volume: {new_units} units'
    msg = f"<b>✅ Trade opened ({trades_today}/{MAX_TRADES_PER_DAY})</b>\nPair: {instrument}\nSetup: {setup_type.upper()}\nType: {('Buy' if direction == 'buy' else 'Sell')}\nRisk: {base_risk_percent:.2f}%\n{volume_line}\nEntry: {actual_entry_price:.5f} (slippage {slippage_pips:.1f}p)\nInitial SL (FIXED): {new_sl:.5f} — Phase 0, trailing OFF\nTP1: {real_tp1_price:.5f} ({TP1_R_MULT:.2f}R, {TP_PARTIAL_RATIO:.0%}) - Server-side Limit\nTP2: {new_tp:.5f} ({rr_ratio:.1f}R)\nR/R: 1:{rr_ratio:.1f}\nQuality: {quality_score:.1f}\nTime: {datetime.now(tz).strftime('%Y-%m-%d %H:%M:%S')}\n🛡 v2: Early Secure -> SL BE+2p at 0.5R · ATR trailing after TP1 only"
    send_telegram_message(msg)
    live_log(f'✅ Trade opened {instrument} {direction} {setup_type} @ {actual_entry_price:.5f} SL {new_sl:.5f} TP1 {real_tp1_price:.5f} TP2 {new_tp:.5f} — Phase 0', force=True)
    log_trade({'time': datetime.now(tz).isoformat(), 'pair': instrument, 'setup': setup_type, 'entry': actual_entry_price, 'sl': new_sl, 'tp1': real_tp1_price, 'tp2': new_tp, 'units': new_units, 'direction': direction, 'risk_percent': base_risk_percent, 'news_factor': news_factor, 'status': 'OPEN'})
    return True


def check_closed_trade():
    global active_trade, last_close_time, trades_today
    if active_trade is None:
        return
    try:
        check = retry_api_call(ctx.trade.get, ACCOUNT_ID, active_trade['trade_id'])
        if check.body['trade'].state != 'OPEN':
            fills = fetch_closing_fills(active_trade['trade_id'])
            close_price = fills[-1]['price'] if fills else active_trade['entry_price']
            entry = active_trade['entry_price']
            direction = active_trade['direction']
            units_abs = abs(int(active_trade['initial_units']))
            realized = 0.0
            for f in fills:
                if direction == 'buy':
                    realized += (f['price'] - entry) * f['units']
                else:
                    realized += (entry - f['price']) * f['units']
            if not fills:
                try:
                    tr_resp = retry_api_call(ctx.transaction.list, ACCOUNT_ID, count=500)
                    for tx in tr_resp.body.get('transactions', []):
                        if getattr(tx, 'type', None) == 'ORDER_FILL':
                            tc_list = getattr(tx, 'tradesClosed', None)
                            if tc_list:
                                if not isinstance(tc_list, (list, tuple)):
                                    tc_list = [tc_list]
                                for tc in tc_list:
                                    if str(getattr(tc, 'tradeID', '')) == str(active_trade['trade_id']):
                                        realized += float(getattr(tc, 'realizedPL', 0) or 0)
                except Exception as e:
                    print(f'⚠ realizedPL fallback failed: {e}')
            usd_cad = get_usd_cad_rate()
            init_risk = active_trade.get('initial_risk', 0) or 0
            r_mult = ((close_price - entry) / init_risk if direction == 'buy' else (entry - close_price) / init_risk) if init_risk > 0 else 0
            closed_trades_today.append({'pair': active_trade['pair'], 'type': 'Buy' if direction == 'buy' else 'Sell', 'setup': active_trade.get('setup_type'), 'pnl': round(realized, 2), 'pnl_usd': round(realized / usd_cad, 2) if usd_cad > 0 else round(realized, 2), 'time': datetime.now(tz).strftime('%H:%M:%S'), 'r_multiple': round(r_mult, 2), 'units': units_abs, 'entry': entry, 'exit': close_price, 'score': active_trade.get('quality_score')})
            save_closed_trades_to_file()
            send_telegram_message(f"📉 <b>Trade closed</b> · {active_trade['pair']} {direction.upper()} {active_trade.get('setup_type')}\nEntry {entry:.5f} -> Exit {close_price:.5f}\nPnL: {realized:.2f} USD ({realized * usd_cad:.2f} CAD) | R: {r_mult:.2f}R")
            live_log(f"📉 Trade closed {active_trade['pair']} {direction} PnL {realized:.2f} USD R {r_mult:.2f}", force=True)
            last_close_time = datetime.now(tz)
            active_trade = None
            save_status_json(force=True)
    except Exception as e:
        print(f'⚠ check_closed_trade failed: {e}')


def _handle_sigterm(signum, frame):
    global BOT_STATUS
    BOT_STATUS = 'stopped'
    print(f'Received signal {signum}, shutting down gracefully...')
    try:
        save_status_json(force=True)
    except:
        pass
    raise SystemExit(0)


# ------------------------------------------------------------------
# Boucle principale
# Fenetre trading 07:00-11:00 Montreal
# Fermeture 12:05 si aucun trade, 17:05 si trade en cours apres 12:05
# Pas de cron hardcode, pas de GITHUB_EVENT_SCHEDULE hardcode
# ------------------------------------------------------------------
def main():
    global active_trade, trades_today, last_trade_date, last_close_time, daily_start_balance, BOT_STATUS, late_shutdown_required, trade_opened_during_window_today, _last_news_block_message_sent, _last_reminder_minute, _critical_alert_sent, _regime_adverse_streak
    signal.signal(signal.SIGTERM, _handle_sigterm)
    signal.signal(signal.SIGINT, _handle_sigterm)
    load_closed_trades_from_file()
    load_rejected_from_file()
    try:
        resp = retry_api_call(ctx.account.get, ACCOUNT_ID)
        daily_start_balance = get_account_balance(resp)
    except Exception as e:
        print(f'Balance fetch failed: {e}')
        daily_start_balance = 10000.0
    trades_today = count_all_trades_today()
    print(f'Trades already taken today: {trades_today}')
    load_existing_open_position()
    if active_trade is not None:
        trades_today = max(trades_today, 1)
    recover_recent_closed_trades()
    startup_news = get_startup_news_status()
    start_msg = f'🟢 Forex Sniper 7-12 Multi-Setup v2 started – max {MAX_TRADES_PER_DAY} trades/day, buffer {MIN_MINUTES_BETWEEN_TRADES}min. State machine: Phase 0 fixed stop -> Phase 1 BE+2 at 0.5R -> Phase 2 TP1 -> Phase 3 ATR trailing. ({trades_today} already taken)\n📅 News pause: {NEWS_BLOCK_PRE_MINUTES} min pre + {NEWS_BLOCK_POST_MINUTES} min post.'
    if startup_news:
        start_msg += '\n\n📰 Upcoming Forex news:'
        for e in startup_news:
            start_msg += f"\n- {e['title']} at {e['time'].strftime('%H:%M')} ({e['time'].strftime('%a %d %b')})"
            pairs_label = ' and '.join(e['pairs'])
            cutoff_label = e['downsizing_cutoff'].strftime('%H:%M')
            pct = int(e['factor'] * 100)
            start_msg += f"\n{pct}% size ({e['impact']} impact) rule will apply if trade opened on {pairs_label} before {cutoff_label} today."
    send_telegram_message(start_msg)
    live_log('🟢 Bot started', force=True)
    check_future_news_and_alert()
    while True:
        try:
            now = datetime.now(tz)
            today_str = now.strftime('%Y-%m-%d')
            if last_trade_date != today_str:
                last_trade_date = today_str
                trades_today = count_all_trades_today()
                closed_trades_today.clear()
                rejected_signals.clear()
                late_shutdown_required = False
                trade_opened_during_window_today = False
                daily_start_balance = None
                try:
                    resp = retry_api_call(ctx.account.get, ACCOUNT_ID)
                    daily_start_balance = get_account_balance(resp)
                except:
                    pass
            (blocked, news_event, time_until, blocked_pairs) = check_and_block_news(now)
            if blocked and news_event is not None:
                if not _last_news_block_message_sent:
                    send_telegram_message(f"⏸ <b>News pause</b> · {news_event['title']} at {news_event['time'].strftime('%H:%M')}\nBlocked pairs: {', '.join(blocked_pairs)}. Other pair(s) remain tradable.")
                    _last_news_block_message_sent = True
                    live_log(f"⏸ News pause {news_event['title']} blocked {', '.join(blocked_pairs)}", force=True)
                if active_trade is not None and time_until is not None and time_until.total_seconds() <= NEWS_CLOSE_BEFORE_MINUTES * 60:
                    if active_trade['pair'] not in news_event.get('pairs', []):
                        live_log('Trade kept running - News currency not involved in this pair', force=True)
                    else:
                        if not active_trade.get('news_partial_done'):
                            active_trade['news_partial_done'] = True
                            is_extension = active_trade.get('phase', 0) >= 3
                            pct = NEWS_CLOSE_PCT_EXTENSION if is_extension else NEWS_CLOSE_PCT_OTHER
                            units_to_close = int(abs(int(active_trade['units'])) * pct)
                            remaining = abs(int(active_trade['units'])) - units_to_close
                            if remaining >= 1000 and close_partial_position(units_to_close, expected_remaining=remaining):
                                active_trade['units'] = remaining if active_trade['direction'] == 'buy' else -remaining
                                active_trade['news_partial_close'] = True
                                send_telegram_message(f"📰 <b>News partial close</b> · {active_trade['pair']} {news_event['title']} in {int(time_until.total_seconds() // 60)}m. Closed {pct:.0%}, remaining {remaining}.")
                                live_log(f"📰 News partial {pct:.0%} {active_trade['pair']}", force=True)
                            else:
                                if close_full_position_market():
                                    send_telegram_message(f"📰 <b>News full close</b> · {active_trade['pair']} {news_event['title']}.")
                                    active_trade = None
                if active_trade is not None:
                    manage_active_trade()
                check_closed_trade()
                save_status_json()
                time.sleep(20)
                continue
            else:
                if _last_news_block_message_sent:
                    _last_news_block_message_sent = False
            if active_trade is not None:
                manage_active_trade()
                check_closed_trade()
                if active_trade is None:
                    save_status_json(force=True)
                time.sleep(20)
                continue
            if now.hour < TRADING_HOURS_START or now.hour >= TRADING_HOURS_END:
                if now.hour >= BOT_SHUTDOWN_HOUR or (now.hour >= TRADING_HOURS_END and active_trade is None and trades_today == 0):
                    if now.hour >= BOT_SHUTDOWN_HOUR:
                        send_telegram_message('🛑 Bot shutting down for the day (17:00).')
                        break
                if now.hour < TRADING_HOURS_START:
                    time.sleep(60)
                    continue
                if now.hour >= TRADING_HOURS_END and active_trade is None:
                    if not late_shutdown_required:
                        time.sleep(60)
                        continue
            if trades_today >= MAX_TRADES_PER_DAY:
                time.sleep(60)
                continue
            if last_close_time is not None and (now - last_close_time).total_seconds() / 60 < MIN_MINUTES_BETWEEN_TRADES:
                time.sleep(20)
                continue
            try:
                resp_bal = retry_api_call(ctx.account.get, ACCOUNT_ID)
                balance = get_account_balance(resp_bal)
            except Exception as e:
                print(f'Balance error: {e}')
                time.sleep(20)
                continue
            (loss_pct, hit_limit) = get_daily_loss_status(balance)
            if hit_limit:
                if not _critical_alert_sent:
                    send_telegram_message(f'🚨 <b>Daily loss limit reached</b> ({loss_pct:.2f}%). No new trades today.')
                    _critical_alert_sent = True
                time.sleep(60)
                continue
            for pair in PAIRS:
                if active_trade is not None:
                    break
                if is_news_no_trade_window(pair, now):
                    continue
                if has_open_position(pair):
                    continue
                try:
                    sig = check_signal(pair)
                except Exception as e:
                    print(f'check_signal {pair} failed: {e}')
                    traceback.print_exc()
                    continue
                if sig is None:
                    continue
                (price, sl, tp, sl_pips, direction, setup_type, risk_pct, reason) = sig
                df_sig = get_candles(pair, count=EXECUTION_CANDLES, granularity=EXECUTION_GRANULARITY)
                if place_trade(pair, price, sl, tp, direction, setup_type, risk_pct, reason, df_sig, balance):
                    trade_opened_during_window_today = True
                    save_status_json(force=True)
                    break
            save_status_json()
            time.sleep(20)
        except SystemExit:
            raise
        except Exception as e:
            print(f'⚠ Main loop error: {e}')
            traceback.print_exc()
            send_telegram_message(f'⚠ Main loop error: {str(e)[:200]}')
            time.sleep(30)

if __name__ == '__main__':
    main()
