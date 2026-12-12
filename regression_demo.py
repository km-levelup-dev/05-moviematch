import matplotlib.pyplot as plt
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error

from app import API_URL, fetch


def main():
    data = fetch(API_URL, {"sort_by": "popularity.desc", "vote_count.gte": 1000})
    rows = []
    for film in data.get("results", [])[:20]:
        details = fetch(f"https://api.themoviedb.org/3/movie/{film['id']}", {"language": "ru-RU"})
        if (details.get("budget") or 0) > 0 and (details.get("revenue") or 0) > 0:
            rows.append({k: details[k] for k in ("title", "budget", "revenue")})
    if len(rows) < 2:
        print("Недостаточно данных о бюджете и сборах.")
        return
    df = pd.DataFrame(rows).sort_values("budget")
    print(df.to_string(index=False))
    X, y = df[["budget"]], df["revenue"]
    model = LinearRegression()
    model.fit(X, y)
    predictions = model.predict(X)
    mae = mean_absolute_error(y, predictions)
    print(f"MAE на обучающей выборке: {mae:,.0f} долларов")
    fig, ax = plt.subplots(figsize=(11, 7))
    fig.subplots_adjust(left=.12, bottom=.23, top=.81, right=.96)
    ax.scatter(df["budget"] / 1e6, y / 1e6, color="#284edb", s=55)
    ax.plot(df["budget"] / 1e6, predictions / 1e6, color="#ef801a")
    ax.set(xlabel="Бюджет, млн долларов", ylabel="Мировые сборы, млн долларов")
    ax.grid(alpha=.18)
    ax.set_axisbelow(True)
    fig.text(.08, .92, "Как связаны бюджет фильма и сборы?", size=20, weight="bold")
    fig.text(.08, .86, f"TMDB API · {len(df)} фильмов с известными бюджетом и сборами из 20 популярных фильмов с 1000 и более оценками.")
    error = f"{mae / 1e6:.1f}".replace(".", ",")
    fig.text(.08, .11, f"Средняя абсолютная ошибка на обучающей выборке — {error} млн долларов.", size=12, weight="bold")
    fig.text(.08, .065, "Каждая точка обозначает фильм. Линия показывает прогноз линейной регрессии по бюджету.")
    fig.text(.08, .02, "Выборка меняется вместе с рейтингом популярности TMDB. Оценка на новых данных может отличаться.", size=9)
    fig.savefig("regression.png", dpi=145)
    if plt.get_backend().lower() != "agg":
        plt.show()


if __name__ == "__main__":
    try:
        main()
    except ValueError as error:
        print(error)
