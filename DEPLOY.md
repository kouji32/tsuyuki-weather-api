# デプロイ手順

## FastAPI天気情報API

RenderなどのPython Web Serviceへデプロイできます。

### Render向け設定

- Build Command: `python3 -m pip install -r requirements.txt`
- Start Command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Health Check URL: `/health`
- Environment Variables:
  - `OPENWEATHERMAP_API_KEY=本番用APIキー`
  - `ALLOWED_ORIGINS=https://tsuyuki-customer-menu.netlify.app`

`ALLOWED_ORIGINS` は本番の `tsuyuki_customer_menu_` のURLをカンマ区切りで追加できます。

### Build Command

```bash
python3 -m pip install -r requirements.txt
```

### Start Command

```bash
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

`$PORT` が使えない環境では以下を使ってください。

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### 環境変数

本番環境では `.env` をアップロードせず、サービス側の環境変数に設定してください。

```env
OPENWEATHERMAP_API_KEY=本番用APIキー
ALLOWED_ORIGINS=https://tsuyuki-customer-menu.netlify.app
```

開発中は必要に応じて以下のようにカンマ区切りで指定できます。

```env
ALLOWED_ORIGINS=https://tsuyuki-customer-menu.netlify.app,http://localhost:5173,http://127.0.0.1:8092
```

### ヘルスチェック

```text
GET /health
```

期待レスポンス:

```json
{
  "status": "healthy",
  "service": "FastAPI天気情報API"
}
```

## tsuyuki_customer_menu_

Netlify公開を想定しています。

### Build Command

```bash
npm run build
```

### Publish Directory

```text
dist
```

### 環境変数

Netlifyの環境変数に、公開済みFastAPI天気APIのURLを設定してください。

```env
VITE_WEATHER_API_BASE_URL=https://your-weather-api.example.com
```

ローカル開発では未設定の場合、以下へ接続します。

```text
http://127.0.0.1:8000
```

本番では `http://127.0.0.1:8000` を使わず、Netlify の `VITE_WEATHER_API_BASE_URL` に公開済みFastAPIのURLを入れてください。

## 公開後の確認URL

FastAPI:

```text
https://your-weather-api.example.com/health
https://your-weather-api.example.com/weather/atsugi
https://your-weather-api.example.com/weather/forecast?city=Atsugi,JP&cnt=24
```

スマホHP:

```text
https://tsuyuki-customer-menu.netlify.app
```

確認項目:

- 厚木市の現在天気が表示される
- 明日・明後日の予報だけが表示される
- 更新ボタンで再取得できる
- 既存メニューとリンクが動く
- CORSエラーが出ていない

## 注意事項

- OpenWeatherMap APIキーをGitに入れないでください。
- OpenWeatherMap APIキーをフロント側へ入れないでください。
- `.env` はGitにコミットしないでください。
- 本番では `http://127.0.0.1:8000` は使えません。
- 本番CORSはスマホHPの公開URLだけに絞ってください。

## 公開後チェックリスト

### FastAPI天気情報API

- [ ] `/health` が `200` を返す
- [ ] `/weather/atsugi` が `200` を返す
- [ ] `/weather/forecast?city=Atsugi,JP&cnt=24` が `200` を返す
- [ ] 現在天気と予報で簡易キャッシュが動作している
- [ ] `OPENWEATHERMAP_API_KEY` が環境変数で設定されている
- [ ] APIキーがコードやログに出ていない
- [ ] `ALLOWED_ORIGINS` にスマホHPの公開URLだけを含めている

### tsuyuki_customer_menu_

- [ ] 公開URLでページが開く
- [ ] 厚木市の現在天気が表示される
- [ ] 明日・明後日の予報だけが表示される
- [ ] 更新ボタンで再取得できる
- [ ] 失敗時でもキャッシュ済みの表示で大きく崩れない
- [ ] 既存メニューとリンクが壊れていない
- [ ] スマホ幅で自然に表示される
- [ ] `VITE_WEATHER_API_BASE_URL` に公開済みFastAPI天気APIのURLを設定している

### 公開前ビルド

- [ ] `python3 -m pytest` が通る
- [ ] `npm run build` が通る
- [ ] `dist/weather-config.js` に本番API URLが反映されている

## 公開後の最終確認

### FastAPI天気情報API

- [ ] `/health` が `200` を返す
- [ ] `/weather/atsugi` が `200` を返す
- [ ] `/weather/forecast?city=Atsugi,JP&cnt=24` が `200` を返す
- [ ] `OPENWEATHERMAP_API_KEY` が環境変数で設定されている
- [ ] `ALLOWED_ORIGINS` に `tsuyuki_customer_menu_` の本番URLが入っている
- [ ] APIキーがコードやログに出ていない

### tsuyuki_customer_menu_

- [ ] 本番URLでページが開く
- [ ] 厚木市の現在天気が表示される
- [ ] 明日・明後日の予報だけが表示される
- [ ] 更新ボタンが動く
- [ ] 既存メニューやリンクが壊れていない
- [ ] スマホ幅で自然に表示される
- [ ] `VITE_WEATHER_API_BASE_URL` に公開済みFastAPIのURLが設定されている
- [ ] フロント側に OpenWeatherMap APIキーが入っていない
