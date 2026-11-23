# houritsu × PageIndex: 「条文の改正履歴」質問で reasoning-based index は vector RAG に勝てるか

問い: 法令を git 履歴（1改正=1コミット, Kohei-Wada/houritsu）で持つとき、「第X条は時間とともにどう変わったか」に答える精度は、PageIndex 型の推論ベース（ベクトルなし）索引が通常の埋め込みRAGより高いか。

## 構成
- `src/history.py` — houritsu の `git log` から法令ごとの各リビジョン全文と条単位テキストを機械抽出（`data/snapshots.pkl`、自作の信頼データ）。
- `src/make_questions.py` — 22問と正解を**機械的に**生成（`data/questions.json`）。対象: 個人情報保護法(30rev) / 不正競争防止法(17rev) / 公益通報者保護法(9rev)。
- `src/lib.py` — コーパス、e5埋め込み、PageIndex木（実物の `pageindex.page_index_md.md_to_tree`）、`claude -p` ラッパ。
- `src/run.py` — 6つのパイプラインを実行し、機械採点（LLM審判なし）、コスト・遅延をJSON記録 → `results/runs/<pipeline>/<qid>.json`。
- `src/report.py` — 集計 → `results/summary.md`。考察は `results/findings.md`。

## パイプライン（全て同一LLM: `claude -p --model haiku`、ツール無効・設定読み込み無効）
| 名前 | 内容 |
|---|---|
| llm_only | 資料なし（記憶のみ）。対照 |
| rag_snap_naive | 全リビジョン×全条のチャンクを multilingual-e5-large で埋め込み、top10 |
| rag_snap_versions | 同一文言の条を有効期間付きに重複排除したチャンク、top10（改良版ベクトル基準） |
| rag_diff | 改正ごと・条ごとの差分チャンク（施行日・改正法令・［新設/変更/削除］付き）、top10 |
| pi_snap | リビジョンごとのPageIndex木。LLMが目次を見て（リビジョン,条）を読む多段推論（最大8手）。差分は自分で比較 |
| pi_diff | 改正履歴markdown（改正→変更条→差分）をPageIndex木にし、LLMがツリーを辿る多段推論（最大6手） |

重要な統制: **pi_diff と rag_diff は同じ差分コーパス**（索引方式だけが違う）。pi_snap と rag_snap_* は生の全文（差分前処理なし）。

## 再現
```bash
cd houritsu-pageindex
uv venv --python 3.13 .venv
uv pip install -p .venv -e ~/Developer/src/github.com/Nicolas0315/PageIndex/worktree/PageIndex/research-houritsu-history-rag fastembed numpy
.venv/bin/python src/history.py            # 検算表示
python3 src/make_questions.py              # data/questions.json
./run_all.sh                               # 全パイプライン（初回は e5-large ~2GB をDL）
.venv/bin/python src/report.py             # results/summary.md
```
houritsu は `ghq get Nicolas0315/houritsu`（フォーク、upstream=Kohei-Wada/houritsu）。**SHAは再構築で変わる**ため、データは施行日＋改正法令番号で参照し、SHAは実行時にのみ使う。houritsu 本体は読み取り専用（mainを触らない）。

## 正解の定義と既知の限界
- 「条が変わった」= 本則内の同一条番号の見出し＋本文が隣接リビジョン間で不一致。附則・別表のみの改正コミットは0件扱い。
- 個人情報保護法は 2022-04-01（令和三年法律第三十七号施行分）で条番号が大規模に振り直される（88→180条）。条番号をキーにした履歴は直前以前と比較不能なので、個人情報保護法の質問は同コミット後のウィンドウに限定し、質問文に明記した（設問自体が「条番号の付け替え」の罠を避けている。これは限界でもある）。
- 同じ施行日に複数コミットがある（例 2017-05-30, 2022-04-01, 2026-07-17）。日付のみ回答の設問は、条ごとに日付が一意なものだけ採用。
- e-Gov データは約2015年以降しか履歴がない（制定時からではない）。
- 質問は22問のみ・1回実行（temperature固定不可）・haiku。統計的な有意差は主張しない。
