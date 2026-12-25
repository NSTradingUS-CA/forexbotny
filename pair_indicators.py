import v20
import pandas as pd
import pytz
from datetime import datetime, timedelta
import time
import os
import json
import base64
import requests
import traceback
from dotenv import load_dotenv

load_dotenv()

# ========== CONFIGURATION ==========
API_KEY = os.getenv("OANDA_API_KEY")
ACCOUNT_ID = os.getenv("OANDA_ACCOUNT_ID")
OANDA_URL = "api-fxpractice.oanda.com"
GH_PAT = os.getenv("GH_PAT")
PAIRS = ["EUR_USD", "GBP_USD"]
TIMEZONE = 'America/Toronto'
SHUTDOWN_HOUR = 17          # Arrêt normal à 17:05
EARLY_SHUTDOWN_HOUR = 12    # Arrêt anticipé à 12:05 si aucun trade
ATR_PERIOD = 14
ADX_PERIOD = 10
MACD_FAST = 5
MACD_SLOW = 13
MACD_SIGNAL = 9
REFRESH_SECONDS = 10      # collecte toutes les 10s
PUSH_INTERVAL = 30        # push au maximum toutes les 30s

# Variables Telegram
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
# ============================

ctx = v20.Context(OANDA_URL, token=API_KEY)
tz = pytz.timezone(TIMEZONE)

_last_pushed_data = {}
_last_push_time = None


def send_telegram_message(text):
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        print("Telegram not configured. Skipping notification.")
        return
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {"chat_id": TELEGRAM_CHAT_ID, "text": text, "parse_mode": "HTML"}
    try:
        resp = requests.post(url, json=payload, timeout=10)
        if resp.status_code != 200:
            print(f"Telegram send failed: {resp.text}")
    except Exception as e:
        print(f"Telegram error: {e}")


def retry_api_call(func, *args, **kwargs):
    for i in range(3):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            print(f"API attempt {i+1}/3 failed: {e}")
            time.sleep(3)
    raise Exception("API call failed after 3 attempts")


def compute_adx(df, period=14):
    high, low, close = df['h'], df['l'], df['c']
    df['tr'] = pd.concat([high - low,
                          (high - close.shift()).abs(),
                          (low - close.shift()).abs()], axis=1).max(axis=1)
    df['atr_adx'] = df['tr'].ewm(alpha=1/period, adjust=False).mean()
    df['up_move'] = high - high.shift()
    df['down_move'] = low.shift() - low
    df['plus_dm'] = ((df['up_move'] > df['down_move']) & (df['up_move'] > 0)) * df['up_move']
    df['minus_dm'] = ((df['down_move'] > df['up_move']) & (df['down_move'] > 0)) * df['down_move']
    df['plus_di'] = 100 * (df['plus_dm'].ewm(alpha=1/period, adjust=False).mean() / df['atr_adx'])
    df['minus_di'] = 100 * (df['minus_dm'].ewm(alpha=1/period, adjust=False).mean() / df['atr_adx'])
    df['dx'] = 100 * (abs(df['plus_di'] - df['minus_di']) / (df['plus_di'] + df['minus_di']))
    df['adx'] = df['dx'].ewm(alpha=1/period, adjust=False).mean()
    return df


def compute_macd(df, fast=12, slow=26, signal=9):
    df['ema_fast'] = df['c'].ewm(span=fast, adjust=False).mean()
    df['ema_slow'] = df['c'].ewm(span=slow, adjust=False).mean()
    df['macd_line'] = df['ema_fast'] - df['ema_slow']
    df['macd_signal'] = df['macd_line'].ewm(span=signal, adjust=False).mean()
    return df


def get_candles(instrument, count=300):
    params = {"count": count, "granularity": "H1", "price": "M"}
    response = retry_api_call(ctx.instrument.candles, instrument, **params)
    candles = response.body['candles']
    rows = []
    for c in candles:
        if c.complete:
            rows.append({
                'time': pd.to_datetime(c.time),
                'o': float(c.mid.o),
                'h': float(c.mid.h),
                'l': float(c.mid.l),
                'c': float(c.mid.c),
                'volume': int(c.volume)
            })
    df = pd.DataFrame(rows)
    df['ema50'] = df['c'].ewm(span=50, adjust=False).mean()
    df['ema200'] = df['c'].ewm(span=200, adjust=False).mean()
    df['atr'] = (df['h'] - df['l']).rolling(ATR_PERIOD).mean()
    delta = df['c'].diff()
    gain = delta.clip(lower=0).ewm(alpha=1/14, adjust=False).mean()
    loss = -delta.clip(upper=0).ewm(alpha=1/14, adjust=False).mean()
    rs = gain / loss
    df['rsi'] = 100 - (100 / (1 + rs))
    df = compute_adx(df, ADX_PERIOD)
    df = compute_macd(df, MACD_FAST, MACD_SLOW, MACD_SIGNAL)
    return df


def get_spread(instrument):
    response = retry_api_call(ctx.pricing.get, ACCOUNT_ID, instruments=instrument)
    price = response.body['prices'][0]
    spread = float(price.asks[0].price) - float(price.bids[0].price)
    return spread


def collect_indicators(pair):
    try:
        spread = get_spread(pair)
    except Exception as e:
        print(f"Spread error {pair}: {e}")
        return None
    try:
        df = get_candles(pair)
        if df.empty:
            print(f"Candles empty for {pair}")
            return None
        last_candle = df.iloc[-2]
        return {
            "price": last_candle['c'],
            "spread": spread,
            "adx": last_candle['adx'],
            "plus_di": last_candle['plus_di'],
            "minus_di": last_candle['minus_di'],
            "ema50": last_candle['ema50'],
            "ema200": last_candle['ema200'],
            "rsi": last_candle['rsi'],
            "atr": last_candle['atr'],
            "ema_orientation": "bullish" if last_candle['ema50'] > last_candle['ema200'] else "bearish",
            "macd_signal": "bullish" if last_candle['macd_line'] > last_candle['macd_signal'] else "bearish",
            "last_signal": None
        }
    except Exception as e:
        print(f"Erreur get_candles {pair} : {e}")
        traceback.print_exc()
        return None


def push_indicators_with_retry(pair_indicators):
    global _last_pushed_data, _last_push_time

    if pair_indicators == _last_pushed_data:
        return

    now = datetime.now(tz)
    if _last_push_time is not None:
        if (now - _last_push_time).total_seconds() < PUSH_INTERVAL:
            return

    if not GH_PAT:
        return

    max_retries = 3
    for attempt in range(max_retries):
        try:
            url = f"https://api.github.com/repos/{os.getenv('GITHUB_REPOSITORY')}/contents/pair_indicators.json"
            headers = {"Authorization": f"token {GH_PAT}",
                       "Accept": "application/vnd.github.v3+json",
                       "Cache-Control": "no-cache"}

            resp = requests.get(url, headers=headers, timeout=10)
            if resp.status_code == 200:
                sha = resp.json().get("sha")
            else:
                sha = None

            content = json.dumps(pair_indicators, indent=2, default=str).encode()
            payload = {
                "message": "Update pair indicators",
                "content": base64.b64encode(content).decode(),
                "branch": "main"
            }
            if sha:
                payload["sha"] = sha

            put_resp = requests.put(url, headers=headers, json=payload, timeout=10)

            if put_resp.status_code in (200, 201):
                _last_pushed_data = pair_indicators.copy()
                _last_push_time = now
                print(f"✅ Push pair_indicators.json réussi (tentative {attempt+1})")
                return
            elif put_resp.status_code == 409:
                print(f"⚠️ Conflit 409, nouvelle tentative {attempt+1}/{max_retries}...")
                time.sleep(1)
                continue
            else:
                print(f"❌ Push échoué (status {put_resp.status_code}) : {put_resp.text}")
                return
        except Exception as e:
            print(f"❌ Erreur lors du push (tentative {attempt+1}) : {e}")
            time.sleep(1)

    print("❌ Échec définitif du push après 3 tentatives.")


# ============ FIX : vérification directe chez OANDA ============
def has_open_position_any_pair():
    """
    Interroge OANDA directement pour savoir s'il y a une position ouverte
    sur une des paires suivies. Source de vérité absolue : ne dépend ni du bot
    principal, ni de status.json, ni du timing de push.
    Retourne (has_position: bool, instrument: str | None).
    """
    try:
        response = retry_api_call(ctx.position.list, ACCOUNT_ID)
        for pos in response.body['positions']:
            if pos.instrument not in PAIRS:
                continue
            long_units = int(pos.long.units)
            short_units = int(pos.short.units)
            if long_units != 0 or short_units != 0:
                return True, pos.instrument
        return False, None
    except Exception as e:
        print(f"⚠️ Position check failed: {e}")
        # En cas d'échec réseau, on suppose qu'il y a peut-être un trade (prudence)
        return True, "unknown"


def should_stop(now):
    # Arrêt normal à 17:05
    if now.hour > SHUTDOWN_HOUR or (now.hour == SHUTDOWN_HOUR and now.minute >= 5):
        return True

    # Arrêt anticipé après 12:05 si AUCUNE position ouverte chez OANDA
    if now.hour >= EARLY_SHUTDOWN_HOUR and now.minute >= 5:
        has_pos, pair = has_open_position_any_pair()
        if has_pos:
            print(f"🟢 Active position detected on {pair} (via OANDA API) – Pair Indicators continues.")
            return False
        else:
            print("🔴 No active position on any pair (via OANDA API) – stopping Pair Indicators.")
            return True
    return False


def main():
    global _last_pushed_data, _last_push_time

    # FX market fully closed on Christmas Day and New Year's Day.
    # Stop within seconds of startup, silently: no Telegram, no collection.
    _startup_date = datetime.now(tz)
    if (_startup_date.month, _startup_date.day) in ((12, 25), (1, 1)):
        print(f'FX market closed today ({_startup_date.strftime("%Y-%m-%d")}) - Pair Indicators stopping silently.')
        return

    start_msg = (
        f"🟢 Pair Indicators started – refresh every {REFRESH_SECONDS}s, push every {PUSH_INTERVAL}s\n"
        f"Normal shutdown at {SHUTDOWN_HOUR}:05, or at {EARLY_SHUTDOWN_HOUR}:05 if no active trade."
    )
    print(start_msg)
    send_telegram_message(start_msg)

    error_count = 0
    while True:
        try:
            now = datetime.now(tz)

            if should_stop(now):
                stop_msg = f"🔴 Pair Indicators stopped – Shutdown condition met at {now.strftime('%H:%M')}"
                print(stop_msg)
                send_telegram_message(stop_msg)
                break

            pair_indicators = {}
            for pair in PAIRS:
                indicators = collect_indicators(pair)
                if indicators:
                    pair_indicators[pair] = indicators
                    print(f"{now.strftime('%H:%M:%S')} {pair} price={indicators['price']:.5f} spread={indicators['spread']:.5f}")

            if pair_indicators:
                push_indicators_with_retry(pair_indicators)

            error_count = 0
            time.sleep(REFRESH_SECONDS)

        except KeyboardInterrupt:
            print("\nPair Indicators stopped manually.")
            send_telegram_message("🔴 Pair Indicators stopped manually (Ctrl+C)")
            break

        except Exception as e:
            error_count += 1
            error_msg = f"⚠️ Pair Indicators error (count {error_count}): {str(e)[:200]}"
            print(error_msg)
            traceback.print_exc()
            send_telegram_message(error_msg)
            if error_count >= 5:
                send_telegram_message("🚨 Pair Indicators stopped after 5 consecutive errors.")
                break
            time.sleep(60)


if __name__ == "__main__":
    main()
