# _blog: генератор SEO-блога yumyummy.ai

Папка начинается с «_», поэтому GitHub Pages (Jekyll) её не публикует.

- `pages/<slug>/<lang>.json` — контент страницы (формат в правилах блога).
- `python3 _blog/build.py --check` — собирает `guides/<slug>/`, `es/guides/<slug>/`, `ru/guides/<slug>/`, добавляет страницы в `sitemap.xml` (блок `blog:start…blog:end`) и в блок «Новые статьи» на трёх страницах `/guides/`, проверяет форму (длины, FAQ, ссылки, источники).
- Оболочка страницы (шапка, подвал, аналитика) берётся из `guides/restaurant-calories` того же языка.
- Кнопка App Store несёт `ct=blog_<slug>` (кампания в App Analytics) и `data-cta-location=blog_<slug>` (PostHog).

Правила текста, очередь тем и журнал выпусков лежат во внутренних файлах проекта, не в этом публичном репо.
