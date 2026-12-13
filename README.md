# Salon Note — ネイルサロン予約・売上管理システム

個人開発ポートフォリオ / PMO・BrSE・IT職向け

## 日本語
ネイルサロンの予約情報を一元管理し、担当者の予約重複を防止し、施術完了分の売上を可視化するローカルWebアプリケーションです。データはすべて架空です。

### 実行方法
Python 3.10以上（外部ライブラリ不要）。フォルダを解凍し、ターミナルでフォルダに移動します。

```sh
python app.py
```
Windowsで `python` が使えない場合は `py app.py`、Macであれば `python3 app.py` を試してください。
ブラウザで http://127.0.0.1:8000 を開きます。停止は Ctrl+C。
初回に `data/salon.db` が自動作成され、サンプル予約が投入されます。

```sh
python -m unittest discover -s tests -v
```
自動テストを実行するコマンドです。既存データを削除せず、独立した一時DBでテストします。

### 主な機能
- 予約登録・編集・キャンセル（履歴保持）
- 同一担当者の時間重複チェック、営業時間チェック
- 対象月・担当者・状態による予約の絞り込み
- 月間売上、予約件数、完了件数、平均客単価、担当別売上
- SQLiteによるデータ永続化

### ドキュメント
`docs/01_要件定義書.md`、`02_基本設計書.md`、`03_WBS.csv`、`04_課題管理表.csv`、`05_テスト仕様書.csv`、`06_面接準備.md`。
WBSと課題管理表はポートフォリオ用の計画・例示であり、実際の企業案件の実績ではありません。

## Tiếng Việt
Dự án mô phỏng quản lý lịch hẹn và doanh thu salon nail. Dùng Python, SQLite, HTML/CSS/JavaScript thuần. Không cần cài thư viện ngoài. Giải nén, mở terminal tại thư mục dự án, chạy `python app.py`, truy cập địa chỉ trên bằng Chrome/Edge/Safari trên máy tính. Dữ liệu mẫu được tạo tự động theo tháng chạy ứng dụng. Thử thêm lịch, sửa trạng thái thành 完了 và kiểm tra doanh thu tăng; đặt hai lịch trùng giờ cho cùng nhân viên để thấy thông báo lỗi. Chọn キャンセル để hủy lịch nhưng giữ lịch sử.

### Giới hạn
Chỉ dùng demo trên máy cá nhân, chưa có đăng nhập, phân quyền, mã hóa đường truyền, sao lưu tự động, tích hợp Hot Pepper, quản lý ca làm hay triển khai production. Không dùng dữ liệu thật của khách. Không tuyên bố là hệ thống đã triển khai tại doanh nghiệp. Mã nguồn được tạo với hỗ trợ AI; người ứng tuyển cần tự chạy, đọc hiểu, chỉnh sửa và mô tả chính xác phần việc mình thực hiện trước khi đưa vào CV.
