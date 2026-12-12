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
    print(f"MAE на обучающей выборке: {mean_absolute_error(y, predictions):,.0f} долларов")
    plt.scatter(df["budget"], y)
    plt.plot(df["budget"], predictions, color="orange")
    plt.xlabel("Бюджет, доллары")
    plt.ylabel("Сборы, доллары")
    plt.title("Бюджет и сборы фильмов")
    plt.show()


if __name__ == "__main__":
    try:
        main()
    except ValueError as error:
        print(error)
