# 基本設計書 — Salon Note

## 1. 構成
```mermaid
flowchart LR
  U[店舗管理者] --> B[ブラウザ HTML CSS JS]
  B <-->|HTTP JSON| A[Python HTTP Server]
  A <-->|SQL| D[(SQLite)]
```
ブラウザは入力・表示を担当し、サーバーは入力検証、予約重複チェック、集計を担当する。SQLiteは永続化を担当する。予約更新は書き込みトランザクション内で重複を検証する。

## 2. 画面設計
| 画面 | 項目・操作 |
|---|---|
| S01 ダッシュボード | 対象月、売上、予約件数、完了件数、平均客単価、担当別売上 |
| S02 予約一覧 | 日時、顧客、担当、施術、金額、状態、編集、絞り込み |
| S03 予約編集 | 顧客名、担当、日付、開始、施術時間、施術名、金額、状態、保存 |

## 3. DB設計
staff: id (INTEGER, PK), name (TEXT, NOT NULL)。
bookings: id (INTEGER, PK), customer (TEXT), staff_id (INTEGER, FK→staff.id), day (TEXT YYYY-MM-DD), start (TEXT HH:MM), duration (INTEGER 分), service (TEXT), price (INTEGER 円), status (TEXT)。全項目必須。day, staff_id, startに複合インデックス。metaテーブルは初期データ投入済みフラグを保持。
関係：staff 1:N bookings。

## 4. API設計
| メソッド・パス | 処理 |
|---|---|
| GET /api/staff | 担当者一覧 |
| GET /api/bookings?month=YYYY-MM | 予約一覧、staff・status・dayは任意 |
| GET /api/metrics?month=YYYY-MM | 月次KPI・担当別売上 |
| POST /api/bookings | 新規登録、201 |
| PUT /api/bookings/{id} | 更新、200 |
入力不正・重複は400、存在しない予約の更新は404。応答はJSON。

## 5. 詳細処理
予約区間を [開始, 終了) として扱う。既存開始 < 新規終了 かつ 新規開始 < 既存終了 の場合に重複と判定する。キャンセル済みと編集中の予約自身は除外する。登録と重複チェックは同一トランザクションで行う。
