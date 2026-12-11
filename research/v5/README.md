# OJI KEIBA LAB / v5
研究専用、正式4.5.1は不変。R5-001の仕様草案。P0は python prompts/build_p0.py 原本ディレクトリ 出力ファイル で生成（原本をGitHubに複製しない）。P1は登録原本参照、P2は抽出草案。全方式に同じデータセットとprediction.schema.jsonを添付。詳細対応表の独立レビュー、JSON意味検査（全馬照合・群・監査）、予備実験、採用条件承認が必要。スキーマは構造の初版で、意味の保証はしない。実験未開始。

v0.1.1：LAB-001〜012対応草案。全方式のJSONでhorse_idを使用し、印・群も同IDを参照。出走一覧はrace_idとhorses（horse_id,name,number）を持つ。number未定はnull。JSON Schema検証後に python validate_roster.py prediction.json roster.json を実行。環境隔離は手順のみ、実際の設定・検証は未実施。本試験は採用閾値承認まで停止。
 v0.1.2: validate_run(run,roster,previous) を構造検査後に呼ぶ。previousは全既存記録。保存・ロック自体は未実装。