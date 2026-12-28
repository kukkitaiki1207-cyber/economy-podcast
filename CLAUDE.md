# 朝の世界経済ニュース ポッドキャスト

変更する前に、関係する方針を読むこと。
- 何を良しとするか: `docs/PRODUCT.md`
- 作り方の決まり: `docs/DESIGN.md`
- 安全と脅威モデル: `docs/SECURITY.md`

## 変更を確かめる方法
APIキーも VOICEVOX もなしで、台本の解析からフィード作成まで確かめられる。
`podcast.feed` は `data/episodes.json` を書き換えるので、作業用のコピーで実行すること。

```bash
python -m podcast.generate --out out --script-file sample.txt --no-audio
python -m podcast.feed --add out/episode.json --site site
```

`sample.txt` には `A: ` と `B: ` で始まる行を合わせて5行以上書く。

- 市況に関わる変更は、`python -c "from podcast import market; print(market.fetch_markets())"` で実際の値を見る。
- ワークフローの変更は、マージ後に最初の定時実行が成功し、6:30 に公開されたことを確かめる。
- このリポジトリは公開されている。個人情報やキーをコミットしない。
