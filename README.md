# FastAPI Weather API

## プロジェクト概要

OpenWeatherMap APIを利用したFastAPI製の天気情報APIです。

ローカル環境で起動し、現在の天気、5日間天気予報、複数都市の天気比較を取得できます。

## 主な機能

- 東京・厚木市の天気取得
- 固定都市の天気取得
- 任意都市の現在天気取得
- 5日間天気予報
- 複数都市の天気比較
- エラーハンドリング統一

## セットアップ方法

### 1. 仮想環境作成

```bash
python3 -m venv .venv
```

### 2. 仮想環境有効化

macOS / Linux:

```bash
source .venv/bin/activate
```

Windows:

```bash
.venv\Scripts\activate
```

### 3. requirements.txtからインストール

```bash
python3 -m pip install -r requirements.txt
```

### 4. .env作成

プロジェクトルートに `.env` を作成してください。

```env
OPENWEATHERMAP_API_KEY=your_api_key_here
```

## 起動方法

```bash
python3 -m uvicorn app.main:app --reload
```

本番向けの起動コマンド例:

```bash
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

起動後、以下でAPIドキュメントを確認できます。

```text
http://127.0.0.1:8000/docs
```

## テスト実行方法

```bash
python3 -m pytest
```

## エンドポイント一覧

- `GET /`
- `GET /health`
- `GET /weather/tokyo`
- `GET /weather/atsugi`
- `GET /weather/{city}`
- `GET /weather/current?city=Atsugi,JP`
- `GET /weather/current?city=London`
- `GET /weather/forecast?city=Atsugi,JP&cnt=8`
- `GET /weather/forecast?city=Tokyo&cnt=8`
- `GET /weather/compare?cities=atsugi,Tokyo,Osaka`
- `GET /weather/compare?cities=Tokyo,Osaka,Fukuoka`
- `GET /docs`

## 注意事項

- `.env` はGitにコミットしないでください。
- APIキーは外部に公開しないでください。
- OpenWeatherMap Freeプランにはレート制限があります。
- デプロイ手順は `DEPLOY.md` を参照してください。
