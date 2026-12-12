"""主要な市況データ（終値と前日比）を無料で取得する（Yahoo Finance / yfinance）。

数字はAIに書き換えさせず、ここで「そのまま読み上げられる日本語の形」に整えてから渡す。
（AIが「3,653」を「3万653」と読み違えるなどの誤りを防ぐため）
"""
import yfinance as yf

# (表示名, ティッカー, 書式)
MARKETS = [
    ("ダウ平均", "^DJI", "dollar_int"),
    ("S&P500", "^GSPC", "point"),
    ("ナスダック総合指数", "^IXIC", "point"),
    ("日経平均株価", "^N225", "yen_int"),
    ("ドイツのダックス指数", "^GDAXI", "point"),
    ("上海総合指数", "000001.SS", "point"),
    ("ドル円", "JPY=X", "usdjpy"),
    ("ユーロドル", "EURUSD=X", "eurusd"),
    ("米国10年国債利回り", "^TNX", "yield"),
    ("原油WTI先物", "CL=F", "dollar_1"),
    ("金先物", "GC=F", "dollar_int"),
    ("ビットコイン", "BTC-USD", "dollar_int"),
]


def ja_int(n: float) -> str:
    """59814 -> '5万9814'、3653 -> '3653'、120000 -> '12万'"""
    n = int(round(abs(n)))
    oku, rest = divmod(n, 100_000_000)
    man, one = divmod(rest, 10_000)
    s = (f"{oku}億" if oku else "") + (f"{man}万" if man else "") + (str(one) if one else "")
    return s or "0"


def _fmt(kind: str, last: float, diff: float) -> str:
    up = "高" if diff > 0 else "安" if diff < 0 else "変わらず"
    if kind == "point":
        return f"{ja_int(last)}ポイント、前日比{ja_int(diff)}ポイント{up}"
    if kind == "yen_int":
        return f"{ja_int(last)}円、前日比{ja_int(diff)}円{up}"
    if kind == "dollar_int":
        return f"{ja_int(last)}ドル、前日比{ja_int(diff)}ドル{up}"
    if kind == "dollar_1":
        return f"{last:.1f}ドル、前日比{abs(diff):.1f}ドル{up}"
    if kind == "usdjpy":
        yen, sen = divmod(int(round(last * 100)), 100)
        move = "円安ドル高" if diff > 0 else "円高ドル安" if diff < 0 else "変わらず"
        return f"1ドル{yen}円{sen}銭、前日比{abs(diff) * 100:.0f}銭の{move}"
    if kind == "eurusd":
        move = "ユーロ高" if diff > 0 else "ユーロ安" if diff < 0 else "変わらず"
        return f"1ユーロ{last:.2f}ドル、前日比{move}"
    if kind == "yield":
        move = "上昇" if diff > 0 else "低下" if diff < 0 else "変わらず"
        return f"{last:.2f}%、前日比{abs(diff):.2f}ポイント{move}"
    raise ValueError(kind)


def fetch_markets() -> str:
    lines = []
    for name, ticker, kind in MARKETS:
        try:
            hist = yf.Ticker(ticker).history(period="10d", interval="1d", auto_adjust=False)
            closes = hist["Close"].dropna()
            if len(closes) < 2:
                raise ValueError("not enough data")
            last, prev = float(closes.iloc[-1]), float(closes.iloc[-2])
            d = closes.index[-1]
            lines.append(f"- {name}（{d.month}月{d.day}日）: {_fmt(kind, last, last - prev)}")
        except Exception as e:  # noqa: BLE001
            print(f"[market] skip {name}: {e}")
    print(f"[market] {len(lines)}/{len(MARKETS)} markets")
    return "\n".join(lines)
