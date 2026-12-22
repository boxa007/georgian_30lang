# Luna pipeline C в n8n (тестовый)

- Workflow: `B0lX8UVXcGeMIAo8` «LEGO · Luna pipeline C (test…)», активен. Webhook POST `/webhook/luna-c-5711b1a07229` с телом `{"donor": "<текст>"}` (без авторизации, каждый вызов платный).
- Узлы: Webhook → Build Plan → Luna Plan (medium, самоаудит внутри промпта v28) → Build Write → Luna Write (medium) → Check Draft → «Draft OK?» (нет → Build Rewrite → Luna Rewrite) → Build Edit → Luna Edit (medium) → Build Headline (строка 203 + RULES 201, снимок) → Luna Headline (low) → Build Proof → Luna Proof (medium, JSON-патчи) → Final.
- Ответ: headline, part1–part4, lengths, issues, patches_applied/skipped, first_person_per_1000, cost_usd, seconds, plan.
- issues: parts≠4, lang_bad (латиница/укр. буквы остались), third_person, short_part (<2800), no_headline, edit_fallback. Автоисправления языка и лица в n8n нет (в Python-пайплайне full4.py есть).
- Промпты встроены копиями (plan v28, write v24, edit v24, proof v27); заголовочный промпт и RULES — снимок из Baserow (таблица 980, строки 203 и 201).
- Тесты: 5356: 209 с, $0.0171; 5372 (сработал retry записи): 209 с, $0.0195; 5379: 141 с, $0.0139. Все issues пустые.
- Баг, найденный и закрытый: Luna write иногда пишет только часть 1 (2.9k знаков, status completed): добавлены Check Draft + повтор записи.
- Старый тестовый workflow bOR5q6j8oeAC2j5B (двухшаговый, без редактора) не тронут.


## Обновление: автоправки в n8n (build_c3.py, 25 узлов)
- После корректора: Prep (патчи, нормализация, поиск латиницы/укр. букв, проверка лица) → «Need fix?» → Build Fix (один запрос на язык + по запросу на каждую часть при третьем лице) → Luna Fix (по элементу) → Apply Fix → Final.
- Повтор плана: Check Plan → «Plan OK?» → при пустом/коротком плане Build Plan Retry → Luna Plan Retry.
- Final возвращает auto_fixed и issues (остаются только если автоправка не помогла).
- Проверка: временный workflow с вброшенными дефектами (латиница, «Mercedes», повествование от третьего лица, «Mercedes» в заголовке) на доноре 5379: всё исправлено, issues пусто, 152 с, $0.0146; временный workflow удалён. Обычный прогон 5242: 165 с, $0.0158, issues пусто.
- Ветка повтора плана в боевых запусках не срабатывала, проверена только офлайн-харнессом.
