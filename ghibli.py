import requests
import streamlit as st

URL = "https://ghibliapi.vercel.app/films"
# Имена обложек в каталоге студии. Фильмы и все данные приходят из API.
COVERS = dict(zip(
    "天空の城ラピュタ|火垂るの墓|となりのトトロ|魔女の宅急便|おもひでぽろぽろ|紅の豚|平成狸合戦ぽんぽこ|耳をすませば|もののけ姫|ホーホケキョ となりの山田くん|千と千尋の神隠し|猫の恩返し|ハウルの動く城|ゲド戦記|崖の上のポニョ|借りぐらしのアリエッティ|コクリコ坂から|風立ちぬ|かぐや姫の物語|思い出のマーニー|レッドタートル ある島の物語|アーヤと魔女".split("|"),
    "laputa hotarunohaka totoro majo omoide porco tanuki mimi mononoke yamada chihiro baron howl ged ponyo karigurashi kokurikozaka kazetachinu kaguyahime marnie red-turtle aya".split()
))


def select_films(year, score, duration, order):
    try:
        response = requests.get(URL, timeout=10)
        response.raise_for_status()
        data = response.json()
        if not isinstance(data, list):
            raise ValueError
        results = [f for f in data if int(f['release_date']) >= year
                   and int(f['rt_score']) >= score and int(f['running_time']) <= duration]
        key = {"Выше оценка": "rt_score", "Сначала новые": "release_date", "Сначала короткие": "running_time"}[order]
        results.sort(key=lambda f: int(f[key]), reverse=key != "running_time")
        return results[:3], data
    except (requests.RequestException, ValueError, KeyError, TypeError):
        raise ValueError("Не удалось получить каталог Ghibli. Попробуй ещё раз.") from None


def show():
    st.caption("Studio Ghibli API · оценка Rotten Tomatoes в процентах · описания на английском")
    with st.container(border=True):
        a,b,c,d = st.columns(4)
        year = a.number_input("Год выхода от", 1980, 2026, 1990)
        score = b.slider("Оценка от, %", 0, 100, 75)
        duration = c.selectbox("До скольких минут", [90, 105, 120, 150], index=2)
        order = d.selectbox("Порядок", ["Выше оценка", "Сначала новые", "Сначала короткие"])
        options = year,score,duration,order
        if st.button("Подобрать фильмы", type="primary"):
            st.session_state.pop('gh',None)
            try:
                with st.spinner("Загружаем каталог…"):
                    st.session_state.gh = options, *select_films(*options)
            except ValueError as error:
                st.error(str(error))
    result = st.session_state.get('gh')
    if not result or result[0] != options:
        return
    _, films, data = result
    if not films:
        st.warning("Ничего не найдено. Попробуй уменьшить минимальную оценку.")
    else:
        for col, film in zip(st.columns(len(films)), films):
            with col, st.container(border=True):
                key = COVERS.get(film.get("original_title"))
                if key:
                    st.image(f"https://www.ghibli.jp/images/{key}.jpg",width=145)
                st.subheader(film['title'])
                st.write(f"⭐ {film['rt_score']}% · {film['release_date']} · {film['running_time']} мин")
                st.caption(film.get('director', ''))
                description = film.get('description') or "Нет описания"
                st.write(description.split('. ')[0].rstrip('.') + '.')
                with st.expander("Полное описание"):
                    st.write(description)
                if key:
                    st.link_button("На сайт студии ↗", f"https://www.ghibli.jp/works/{key}/")
    with st.expander("Ответ Studio Ghibli API · JSON"):
        st.json(data,expanded=False)
    st.caption("Обложки © Studio Ghibli и правообладатели фильмов · www.ghibli.jp")
