# 診断（自動生成: src/diagnose.py）

rag_diff の top10 に、正解に必要な差分チャンク（その条の全イベント／該当リビジョン）がどれだけ入ったか。

| qid | type | 必要チャンク数 | top10に入った数 | 結果 |
|---|---|---|---|---|
| Q01 | change_dates | 2 | 0 | × |
| Q02 | change_dates | 2 | 0 | × |
| Q03 | change_count | 2 | 0 | × |
| Q04 | last_amending_law | 1 | 0 | × |
| Q05 | articles_changed_by | 1 | 0 | × |
| Q06 | phrase_introduced | 1 | 0 | × |
| Q07 | phrase_introduced | 1 | 1 | ○ |
| Q08 | article_added | 1 | 0 | × |
| Q09 | change_dates | 2 | 1 | × |
| Q10 | change_dates | 2 | 2 | ○ |
| Q11 | change_count | 3 | 2 | × |
| Q12 | last_amending_law | 1 | 0 | × |
| Q13 | articles_changed_by | 2 | 1 | × |
| Q14 | phrase_introduced | 1 | 0 | × |
| Q15 | phrase_introduced | 1 | 0 | ○ |
| Q16 | article_added | 1 | 1 | ○ |
| Q17 | change_dates | 3 | 3 | ○ |
| Q18 | change_count | 3 | 3 | ○ |
| Q19 | last_amending_law | 1 | 0 | × |
| Q20 | articles_changed_by | 1 | 1 | ○ |
| Q21 | phrase_introduced | 1 | 1 | ○ |
| Q22 | article_added | 1 | 0 | × |

必要チャンクを全て取得できた設問: 7/22
