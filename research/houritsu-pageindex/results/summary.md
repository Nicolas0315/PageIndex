# 集計（自動生成: src/report.py）

| pipeline | 正解/問 | 平均F1 | LLM呼び出し/問 | 入力tok/問 | $/問(list価格) | 合計$ | 平均wall秒/問 |
|---|---|---|---|---|---|---|---|
| llm_only | 6/22 | 0.30 | 1.0 | 1,084 | 0.0009 | 0.02 | 11 |
| rag_snap_naive | 1/22 | 0.11 | 1.0 | 8,736 | 0.0021 | 0.05 | 8 |
| rag_snap_versions | 5/22 | 0.30 | 1.0 | 9,209 | 0.0023 | 0.05 | 8 |
| rag_diff | 8/22 | 0.42 | 1.0 | 8,590 | 0.0019 | 0.04 | 6 |
| pi_snap | 19/22 | 0.89 | 2.5 | 48,130 | 0.0113 | 0.25 | 27 |
| pi_diff | 20/22 | 0.98 | 1.2 | 6,748 | 0.0016 | 0.04 | 11 |

## 設問タイプ別 正解数

| type (n) | llm_only | rag_snap_naive | rag_snap_versions | rag_diff | pi_snap | pi_diff |
|---|---|---|---|---|---|---|
| article_added (3) | 1 | 0 | 1 | 1 | 3 | 3 |
| articles_changed_by (3) | 0 | 0 | 0 | 1 | 2 | 3 |
| change_count (3) | 0 | 1 | 1 | 1 | 3 | 3 |
| change_dates (5) | 0 | 0 | 1 | 2 | 3 | 3 |
| last_amending_law (3) | 3 | 0 | 1 | 0 | 3 | 3 |
| phrase_introduced (5) | 2 | 0 | 1 | 3 | 5 | 5 |

## 法令別 正解数

| law | llm_only | rag_snap_naive | rag_snap_versions | rag_diff | pi_snap | pi_diff |
|---|---|---|---|---|---|---|
| 不正競争防止法 | 2/8 | 1/8 | 3/8 | 3/8 | 8/8 | 8/8 |
| 個人情報保護法 | 1/8 | 0/8 | 1/8 | 1/8 | 6/8 | 6/8 |
| 公益通報者保護法 | 3/6 | 0/6 | 1/6 | 4/6 | 5/6 | 6/6 |

## 設問ごと（○=正解）

| qid | type | llm_only | rag_snap_naive | rag_snap_versions | rag_diff | pi_snap | pi_diff |
|---|---|---|---|---|---|---|---|
| Q01 | change_dates | × | × | × | × | × | × |
| Q02 | change_dates | × | × | × | × | ○ | × |
| Q03 | change_count | × | × | × | × | ○ | ○ |
| Q04 | last_amending_law | ○ | × | ○ | × | ○ | ○ |
| Q05 | articles_changed_by | × | × | × | × | × | ○ |
| Q06 | phrase_introduced | × | × | × | × | ○ | ○ |
| Q07 | phrase_introduced | × | × | × | ○ | ○ | ○ |
| Q08 | article_added | × | × | × | × | ○ | ○ |
| Q09 | change_dates | × | × | ○ | × | ○ | ○ |
| Q10 | change_dates | × | × | × | ○ | ○ | ○ |
| Q11 | change_count | × | ○ | × | × | ○ | ○ |
| Q12 | last_amending_law | ○ | × | × | × | ○ | ○ |
| Q13 | articles_changed_by | × | × | × | × | ○ | ○ |
| Q14 | phrase_introduced | ○ | × | ○ | × | ○ | ○ |
| Q15 | phrase_introduced | × | × | × | ○ | ○ | ○ |
| Q16 | article_added | × | × | ○ | ○ | ○ | ○ |
| Q17 | change_dates | × | × | × | ○ | × | ○ |
| Q18 | change_count | × | × | ○ | ○ | ○ | ○ |
| Q19 | last_amending_law | ○ | × | × | × | ○ | ○ |
| Q20 | articles_changed_by | × | × | × | ○ | ○ | ○ |
| Q21 | phrase_introduced | ○ | × | × | ○ | ○ | ○ |
| Q22 | article_added | ○ | × | × | × | ○ | ○ |
