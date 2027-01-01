# 朝の世界経済ニュース ポッドキャスト（自動生成）

毎朝 **6:30（日本時間）** に、世界のマーケット・重要ニュース・大きな流れ・投資家目線の注目点を
2人の掛け合い（約20分）にまとめた番組を、スマホのポッドキャストアプリに届けます。

番組の構成（平日）:
1. 今日の3大ニュース
2. 世界のマーケット（米国株・日経・欧州株・ドル円・米金利・原油・金・ビットコイン）
3. 世界の重要ニュース 8〜10本（米国・欧州・中国/アジア・日本・新興国）
4. 大きな流れ（世界経済の潮流を2テーマ解説）
5. 投資家の視点と注目点
6. 今日のポイント3つ

土日は「今週の振り返り＋来週に向けた注目点」の構成になります。

**しくみ**: 5:00 に GitHub Actions が準備を始め、ニューヨーク市場が閉まったあとの 6:05 に生成し、6:30 に公開します。
**すべて無料**で動きます（下の「費用」参照）。

```
RSS（CNBC / BBC / Googleニュース 日米 / Yahoo!ニュース）＋ 市況データ（Yahoo Finance）
   └─▶ Gemini API（無料枠）で対話台本を作成
         └─▶ Gemini の音声合成（無料枠）→ MP3　※使えない日は VOICEVOX に自動で切り替え
               ├─▶ GitHub Release に MP3 を添付
               └─▶ GitHub Pages に feed.xml（RSS）を公開 ─▶ ポッドキャストアプリ
```

## 必要なもの（どちらも無料・クレジットカード不要）
- GitHub アカウント
- Google アカウント（Gemini API キーの作成に使用）

## セットアップ（初回のみ・15分ほど）

### 1. リポジトリを作る
1. GitHub で新しいリポジトリを作成（例: `economy-podcast`）。**Public** にします
   （無料プランの GitHub Pages は Public リポジトリのみ。フィードのURLを知っている人だけが聴ける状態になります）。
2. このフォルダの中身をすべてアップロードします。
   - git がある場合: `git init` → `git add .` → `git commit` → `git push`
   - git がない場合: リポジトリ画面の「Add file → Upload files」に、このフォルダの中身（`.github` フォルダを含む）をドラッグ＆ドロップ

### 2. Gemini API キーを作って登録
1. https://aistudio.google.com/apikey を開き、Google アカウントでログインして「API キーを作成」。
   **お支払い情報（請求先アカウント）は設定しない**でください。設定しなければ無料枠の範囲でしか動かず、課金されることはありません。
2. GitHub のリポジトリで Settings → Secrets and variables → Actions → **New repository secret**
   - Name: `GEMINI_API_KEY`
   - Secret: 作成した API キー

### 3. GitHub Pages を有効化
Settings → Pages → Build and deployment → Source を **GitHub Actions** にする。

### 4. 初回を手動で実行
Actions タブ → 「Daily economy podcast」→ **Run workflow**。
10〜20分ほどで完了します。完了後、`https://<ユーザー名>.github.io/<リポジトリ名>/` を開くと
エピソード一覧とフィードURLが表示されます。

### 5. スマホに登録
フィードURL `https://<ユーザー名>.github.io/<リポジトリ名>/feed.xml` を登録します。
- **Apple Podcast（iPhone）**: ライブラリ → 右上の「…」→「URLで番組をフォロー」
- **Pocket Casts / Overcast / AntennaPod など**: 検索欄に URL を貼り付け
- ※ Spotify は任意の RSS を登録できないため非対応です

以降は毎朝自動で新しい回が届きます。

アプリを使わずに聴く場合は `https://<ユーザー名>.github.io/<リポジトリ名>/today/` を開くと、いつでも最新回を再生できます
（カレンダーの予定などに貼る固定リンク用）。

## カスタマイズ
`podcast/config.py` を編集します。

| 変えたいこと | 設定 |
|---|---|
| 配信時刻 | `.github/workflows/daily-podcast.yml` の「Wait until 06:30 JST」の時刻と、`cron`（生成開始時刻。UTC表記＝JST − 9時間。公開の1時間半前が目安） |
| ニュース源 | `NEWS_FEEDS` に RSS の URL を追加・削除 |
| 番組の長さ | `TARGET_MINUTES` |
| 声 | `HOST` / `GUEST` の `gemini_voice`（[声の一覧](https://ai.google.dev/gemini-api/docs/speech-generation#voices)）。予備の声は `speaker_id` |
| 話し方・役割 | `persona` |
| 話す速さ | `GEMINI_TTS_STYLE` に短い指示（例: `speaking slightly fast`）。予備の声は `SPEED_SCALE` |
| 使う AI モデル | Settings → Secrets and variables → Actions → **Variables** に `GEMINI_MODELS`（カンマ区切り、先頭から順に試す）を追加 |
| 取り上げる市況 | `podcast/market.py` の `MARKETS` |

## 費用（すべて無料）
| 部分 | 無料の理由 |
|---|---|
| GitHub Actions / Pages / Releases | Public リポジトリは無料 |
| Gemini API | 無料枠（台本と音声で1日数回の呼び出し）。上限に達した場合もエラーになるだけで、請求先を設定しない限り課金されません |
| 市況データ | Yahoo Finance の公開データ（yfinance） |
| 音声合成 | Gemini API の無料枠。予備は VOICEVOX（無料・クレジット表記で利用可） |

無料枠の Gemini では、Google が入力内容を製品改善に使うことがあります。送るのは公開ニュースの見出しと、それをもとにした台本だけなので、個人情報は含まれません。

## 注意
- 公開は 6:30 すぎ（数分以内）です。ただしアプリが新しい回に気づくタイミングはアプリ側の更新間隔しだいなので、
  通知が数十分遅れることがあります。すぐ聴きたいときはアプリで番組を下に引っ張って更新してください。
- GitHub の定時実行が大幅に遅れた日は、完成しだいすぐ公開されます（6:30 より遅くなることがあります）。
- 内容は情報提供であり、投資助言ではありません。
- 台本は AI がニュースの見出し・要約から作るため、誤りを含む可能性があります（市況の数字は取得したデータを使わせています）。重要な判断は一次情報で確認してください。
- Google が無料枠の対象モデルを変更することがあります。台本生成が失敗するようになったら、Google AI Studio で無料のモデル名を確認し、`GEMINI_MODELS` を更新してください。
- 音声は AI による合成音声（Google Gemini）です。Gemini が使えない日は VOICEVOX を使用します（クレジット表記: VOICEVOX:玄野武宏 / VOICEVOX:春日部つむぎ）。各キャラクターの利用規約に従ってください。
- フィードは `itunes:block` を付けて Apple のディレクトリには載らない設定です。個人で聴く用途を想定しています。
- GitHub はリポジトリに60日間動きがないと定期実行を止めます。このワークフローは毎回 `data/episodes.json` をコミットするので通常は止まりませんが、止まった場合は Actions タブから再有効化してください。

## ローカルで試す
```powershell
pip install -r requirements.txt
python -m podcast.generate --out out --no-audio   # 台本だけ作る（環境変数 GEMINI_API_KEY が必要）
```
音声まで作る場合は `--no-audio` を外します（予備の声も使うなら VOICEVOX を起動しておきます）。
