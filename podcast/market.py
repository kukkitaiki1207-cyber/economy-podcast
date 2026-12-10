"""主要な市況データ（終値と前日比）を無料で取得する（Yahoo Finance / yfinance）。

台本の数字はここで取れた値だけを使わせることで、AIが数字を作り出すのを防ぐ。
"""
import yfinance as yf

# (表示名, ティッカー, 単位の書き方)
MARKETS = [
    ("ダウ平均", "^DJI", "ドル"),
    ("S&P500", "^GSPC", "ポイント"),
    ("ナスダック総合", "^IXIC", "ポイント"),
    ("日経平均", "^N225", "円"),
    ("ドイツDAX", "^GDAXI", "ポイント"),
    ("上海総合", "000001.SS", "ポイント"),
    ("ドル円", "JPY=X", "円"),
    ("ユーロドル", "EURUSD=X", "ドル"),
    ("米10年債利回り", "^TNX", "%"),
    ("原油WTI", "CL=F", "ドル"),
    ("金", "GC=F", "ドル"),
    ("ビットコイン", "BTC-USD", "ドル"),
]


def fetch_markets() -> str:
    lines = []
    for name, ticker, unit in MARKETS:
        try:
            hist = yf.Ticker(ticker).history(period="10d", interval="1d", auto_adjust=False)
            closes = hist["Close"].dropna()
            if len(closes) < 2:
                raise ValueError("not enough data")
            last, prev = float(closes.iloc[-1]), float(closes.iloc[-2])
            date = closes.index[-1].strftime("%m/%d")
            diff = last - prev
            pct = diff / prev * 100
            if unit == "%":
                lines.append(f"- {name}: {last:.3f}% （前日比 {diff:+.3f}ポイント） [{date}]")
            else:
                # 読み上げやすいよう、株価指数やビットコインは整数に丸める
                digits = {"EURUSD=X": 4, "JPY=X": 2, "CL=F": 1, "GC=F": 0}.get(ticker, 0)
                lines.append(f"- {name}: {last:,.{digits}f}{unit} （前日比 {diff:+,.{digits}f}、{pct:+.2f}%） [{date}]")
        except Exception as e:  # noqa: BLE001
            print(f"[market] skip {name}: {e}")
    print(f"[market] {len(lines)}/{len(MARKETS)} markets")
    return "\n".join(lines)
