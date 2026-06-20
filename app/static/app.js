const currentForm = document.querySelector("#current-form");
const forecastForm = document.querySelector("#forecast-form");
const compareForm = document.querySelector("#compare-form");
const atsugiCurrentButton = document.querySelector("#atsugi-current-button");
const atsugiForecastButton = document.querySelector("#atsugi-forecast-button");

function setStatus(id, message, isError = false) {
  const element = document.querySelector(id);
  element.textContent = message;
  element.classList.toggle("status--error", isError);
}

function clearElement(id) {
  document.querySelector(id).innerHTML = "";
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

async function fetchJson(url) {
  const response = await fetch(url);
  const body = await response.json();
  if (!response.ok) {
    const message = body.message || body.detail || "入力内容を確認してください";
    throw new Error(typeof message === "string" ? message : "入力内容を確認してください");
  }
  return body;
}

function renderWeatherCard(weather) {
  return `
    <article class="weather-card">
      <div class="weather-card__top">
        <h3>${escapeHtml(weather.city)}</h3>
        <div class="temperature">${escapeHtml(weather.temperature)}℃</div>
      </div>
      <div class="weather-meta">
        <div class="metric"><span>天気</span><span>${escapeHtml(weather.weather_description)}</span></div>
        <div class="metric"><span>湿度</span><span>${escapeHtml(weather.humidity)}%</span></div>
      </div>
    </article>
  `;
}

function renderErrorCard(error) {
  return `
    <article class="error-card">
      <h3>${escapeHtml(error.city || "エラー")}</h3>
      <p>${escapeHtml(error.error || error.message || "入力内容を確認してください")}</p>
    </article>
  `;
}

currentForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  clearElement("#current-result");

  const city = document.querySelector("#current-city").value.trim();
  const lang = document.querySelector("#current-lang").value;
  if (!city) {
    setStatus("#current-status", "都市名を入力してください。", true);
    return;
  }

  setStatus("#current-status", "天気情報を取得しています...");
  try {
    const data = await fetchJson(
      `/weather/current?city=${encodeURIComponent(city)}&lang=${encodeURIComponent(lang)}`,
    );
    document.querySelector("#current-result").innerHTML = renderWeatherCard(data);
    setStatus("#current-status", "");
  } catch (error) {
    setStatus("#current-status", error.message, true);
  }
});

atsugiCurrentButton.addEventListener("click", () => {
  document.querySelector("#current-city").value = "Atsugi,JP";
  currentForm.requestSubmit();
});

forecastForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  clearElement("#forecast-result");

  const city = document.querySelector("#forecast-city").value.trim();
  const cnt = document.querySelector("#forecast-cnt").value;
  if (!city) {
    setStatus("#forecast-status", "都市名を入力してください。", true);
    return;
  }

  setStatus("#forecast-status", "天気情報を取得しています...");
  try {
    const data = await fetchJson(
      `/weather/forecast?city=${encodeURIComponent(city)}&cnt=${encodeURIComponent(cnt)}`,
    );
    document.querySelector("#forecast-result").innerHTML = data.forecasts
      .map((forecast) =>
        renderWeatherCard({
          city: forecast.datetime,
          temperature: forecast.temperature,
          weather_description: forecast.weather_description,
          humidity: forecast.humidity,
        }),
      )
      .join("");
    setStatus("#forecast-status", `${data.city} の予報を表示しています。`);
  } catch (error) {
    setStatus("#forecast-status", error.message, true);
  }
});

atsugiForecastButton.addEventListener("click", () => {
  document.querySelector("#forecast-city").value = "Atsugi,JP";
  document.querySelector("#forecast-cnt").value = "8";
  forecastForm.requestSubmit();
});

compareForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  clearElement("#compare-result");
  clearElement("#compare-errors");

  const cities = document.querySelector("#compare-cities").value.trim();
  if (!cities) {
    setStatus("#compare-status", "都市名を1件以上入力してください。", true);
    return;
  }

  setStatus("#compare-status", "天気情報を取得しています...");
  try {
    const data = await fetchJson(`/weather/compare?cities=${encodeURIComponent(cities)}`);
    document.querySelector("#compare-result").innerHTML = data.cities
      .map(renderWeatherCard)
      .join("");
    document.querySelector("#compare-errors").innerHTML = data.errors
      .map(renderErrorCard)
      .join("");
    setStatus(
      "#compare-status",
      data.errors.length ? "一部の都市でエラーがありました。" : "",
      data.errors.length > 0,
    );
  } catch (error) {
    setStatus("#compare-status", error.message, true);
  }
});
