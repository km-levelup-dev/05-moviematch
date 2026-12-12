import os
import random
from datetime import date
from pathlib import Path

import requests
import streamlit as st
from dotenv import dotenv_values

API_URL = "https://api.themoviedb.org/3/discover/movie"
POSTER_BASE = "https://image.tmdb.org/t/p/w500"
MOODS = {
    "Посмеяться": "35",
    "Пощекотать нервы": "27|53",
    "Хочется романтики": "10749",
    "Отправиться в приключение": "12|28",
    "Есть над чем подумать": "18|9648|878",
    "Что-нибудь лёгкое": "35|10751|16",
    "Разгадать тайну": "9648",
}


def fetch(url, params):
    token = os.getenv("TMDB_TOKEN") or dotenv_values(Path(__file__).with_name(".env")).get("TMDB_TOKEN")
    if not token or not token.strip():
        raise ValueError("Добавь TMDB_TOKEN в файл .env рядом с app.py.")
    try:
        response = requests.get(url, params=params, timeout=10, headers={
            "Authorization": "Bearer " + token.strip(), "Accept": "application/json"
        })
        response.raise_for_status()
        data = response.json()
    except requests.HTTPError as error:
        status = error.response.status_code
        messages = {401: "Проверь TMDB_TOKEN в .env.", 429: "Слишком много запросов. Попробуй позже."}
        raise ValueError(f"Ошибка {status}. " + messages.get(status, "TMDB временно недоступен.")) from None
    except requests.exceptions.JSONDecodeError:
        raise ValueError("TMDB вернул ответ в неожиданном формате.") from None
    except requests.RequestException:
        raise ValueError("Нет связи с TMDB. Проверь интернет и повтори запрос.") from None
    if not isinstance(data, dict):
        raise ValueError("Не удалось прочитать данные TMDB.")
    return data


def get_movies(mood, company, rating, year, minutes):
    params = {
        "language": "ru-RU", "sort_by": "popularity.desc", "include_adult": "false",
        "with_genres": "10751" if company == "С семьёй" else MOODS[mood],
        "vote_average.gte": rating, "vote_count.gte": 200,
        "primary_release_date.gte": f"{year}-01-01",
        "primary_release_date.lte": date.today().isoformat(),
    }
    if minutes:
        params["with_runtime.gte"] = 1
        params["with_runtime.lte"] = minutes
    data = fetch(API_URL, params)
    if not isinstance(data.get("results"), list):
        raise ValueError("В ответе TMDB нет списка фильмов.")
    films = [m for m in data["results"] if isinstance(m, dict) and m.get("title")]
    random.shuffle(films)
    if not minutes:
        return films[:3], data
    # В выдаче Discover иногда встречается другая длительность фильма.
    selected = []
    for film in films:
        if not isinstance(film.get("id"), int):
            continue
        details = fetch(f"https://api.themoviedb.org/3/movie/{film['id']}", {"language": "ru-RU"})
        runtime = details.get("runtime")
        if isinstance(runtime, int) and 0 < runtime <= minutes:
            selected.append(dict(film, runtime=runtime))
        if len(selected) == 3:
            break
    return selected, data


def card(movie):
    with st.container(border=True):
        path = movie.get("poster_path")
        if path:
            st.image(POSTER_BASE + path, width=146)
        else:
            st.caption("Постер недоступен")
        st.subheader(movie["title"])
        year = (movie.get("release_date") or "—")[:4]
        duration = f" · {movie['runtime']} мин" if movie.get("runtime") else ""
        st.write(f"⭐ {movie.get('vote_average') or 0:.1f} · {year}{duration} · оценок: {movie.get('vote_count', 0)}")
        overview = movie.get("overview") or "Описание пока не добавили."
        if len(overview) > 160:
            st.write(overview[:160].rsplit(" ", 1)[0] + "…")
            with st.expander("Полное описание"):
                st.write(overview)
        else:
            st.write(overview)
        if isinstance(movie.get("id"), int):
            st.link_button("Открыть на TMDB ↗", f"https://www.themoviedb.org/movie/{movie['id']}")


def main():
    st.set_page_config(page_title="MovieMatch", page_icon="🎬", layout="wide")
    st.markdown(":orange[КИНО НА ВЕЧЕР]")
    st.title("MovieMatch")
    provider = st.radio("Каталог", ["TMDB", "Studio Ghibli · без ключа"], horizontal=True)
    if provider != "TMDB":
        import ghibli
        ghibli.show()
        return
    st.write("Выбери настроение и время на просмотр. Подберём до трёх фильмов.")
    with st.container(border=True):
        a, b = st.columns([2, 3])
        mood = a.selectbox("Настроение", list(MOODS))
        company = b.radio("С кем смотрим?", ["Один", "Вдвоём", "С друзьями", "С семьёй"], horizontal=True)
        if company == "С семьёй":
            st.caption("Для семьи ищем фильмы и мультфильмы с жанром «Семейный» независимо от настроения. Проверь возрастной рейтинг перед просмотром.")
        a, b, c = st.columns(3)
        rating = a.slider("Рейтинг от", 5.0, 9.0, 7.0, 0.1)
        year = b.number_input("Год выхода от", 1980, date.today().year, 2010)
        minutes = c.selectbox("Длительность", [0, 90, 105, 120, 150, 180],
                              format_func=lambda n: f"До {n} мин" if n else "Любая")
        options = mood, company, rating, year, minutes
        if st.button("Подобрать фильмы", type="primary"):
            st.session_state.pop("selection", None)
            try:
                with st.spinner("Ищем фильмы в TMDB…"):
                    st.session_state.selection = options, *get_movies(*options)
            except ValueError as error:
                st.error(str(error))
    result = st.session_state.get("selection")
    if result and result[0] == options:
        _, films, data = result
        if films:
            for column, movie in zip(st.columns(len(films)), films):
                with column:
                    card(movie)
        else:
            st.warning("Ничего не найдено. Снизь рейтинг или увеличь время просмотра.")
        with st.expander("Ответ TMDB · JSON"):
            st.json(data, expanded=1)
    st.caption("This product uses the TMDB API but is not endorsed or certified by TMDB.")


if __name__ == "__main__":
    main()
