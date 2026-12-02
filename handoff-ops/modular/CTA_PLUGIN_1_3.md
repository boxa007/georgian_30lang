# FB Comment CTA 1.3 — язык блока = язык статьи, режимы comments/page (02.12)

## Режимы
- **comments** — у статьи есть ссылка на публикацию FB (cta_posts.fb_post_url или WP fbc_fb_post): заголовок+призыв статьи, 3 комментария из cta_pool, запас 5, пополнение при <2 (как было).
- **page** — есть только ссылка на страницу FB: заголовок+призыв «откройте страницу и поставьте лайк», кнопка → fb_page_url. Комментарии НЕ выдаются и НЕ генерируются (pop/refill/Kick refill отключены и в cta-get, и в cta-hit, и в cta-refill).
- **none** — ссылок нет: v2 отвечает `{ok:false, v:2, mode:'none'}`, плагин убирает блок.

## Контракт cta-get v2 (тот же путь POST /webhook/cta-get)
Запрос (плагин 1.3): `{v:2, plugin, url, site, title, text, ua, lang_hint, fb_post, fb_page}` — lang_hint = запасной язык сайта, используется только если язык статьи неизвестен И LLM не ответил.
Ответ: `{ok, v:2, mode:'comments'|'page'|'none', lang, title, body, comments[3]|[], set_id, nr:0, fb_post_url, fb_page_url, ui:{…подписи…}, src:{texts:'db'|'llm'|'fallback', ui:…}, usage?}`
ui (comments): from, q, hint, or, nocomm, disc, btn, foot, copied, copy, cmts, title, body. ui (page): from, disc, btn, hint, foot, title, body (title/body в ui — общий запасной текст языка).
Язык статьи: cta_posts.lang (из Baserow) → если NULL: определяет LLM по тексту (записывается в cta_posts.lang, только если было NULL) → если LLM не ответил: lang_hint.

## Обратная совместимость
Запрос без `v` (плагины 1.0–1.2) — прежний формат ответа `{ok,set_id,nr,title,body,comments,fb_post_url,fb_page_url}`; старый промпт комментариев. Отличие: в режиме page comments=[] (старый плагин сам показывает «перейдите в FB, поставьте лайк…»). Статьи без ссылок в cta_posts для v1 — как раньше (comments).

## БД (аддитивно)
- `cta_texts(post_key, mode, lang, title, body, src, model, usage jsonb, created_at)`, PK(post_key, mode) — уникальный заголовок+призыв статьи; генерируется при первом просмотре в том же вызове LLM, что и первый набор (comments) — один вызов, таймаут 9 с, без повтора.
- `cta_ui(lang, mode, labels jsonb, src, created_at)`, PK(lang, mode) — подписи на язык. Предзаполнено 27 языков × 2 режима (14 языков comments — словарь плагина 1.2 + LLM-заголовок; остальное LLM, всё прошло проверку). Новый язык — генерируется в первом вызове и сохраняется.
- `cta_events.mode`, `cta_events.api_v` — новые колонки.
- v2 заполняет пустые cta_posts.fb_post_url/fb_page_url ссылками из WP (только если NULL/пусто).

## Проверки текста (код, не модель)
- scriptOk: буквы только алфавита языка (кириллица ru/uk/bg, грузинский ka, греческий el, латиница остальные), слово Facebook разрешено; uk без ыэъё, ru без іїєґ. Нарушение → запасной вариант (cta_ui title/body), наборы комментариев с нарушением отбрасываются.
- Длины: title 8–100, body 40–420, подписи — свои лимиты; без ссылок/HTML.
- LLM не ответил / ошибка / таймаут → title/body из cta_ui языка, комментариев 0 (плагин: «перейдите в FB…»), в cta_texts НЕ пишется (следующий просмотр попробует снова).

## LANGS (генерация)
Было 16. Добавлено: ka, et, fi, lv, lt, da, sv, no, el, hr, sl. Нормализация значений Baserow: russian, ukrainian, english, germany/german, france/french, spanish, portuguese, romunian/romanian, hungerian/hungarian, czech, polish, italian, bulgarian, turkish, georgian, estonian, finnish, latvian, danish, … и ISO-коды.
В Baserow (26 таблиц 4parts, по 200 строк) встречаются: russian, polish, germany, romunian, france, spanish, italian, hungerian, portuguese, czech, english, estonian, finnish, latvian, danish. Синк 5YyViCVrNnTyv7jQ (не менялся) не знает estonian/finnish/latvian/danish → у 91 статьи lang=NULL; для них язык теперь определяется по тексту.

## Плагин 1.3.0
Все видимые тексты блока заполняет JS из ответа API; PHP печатает пустой каркас (нет `<br>`). Настройка «Язык блока» → «Запасной язык» (только при недоступном API, или «не показывать блок»). Таймаут API 15 с → запасной вариант.
