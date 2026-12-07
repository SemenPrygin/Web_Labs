# Лаба 7. Транзакции и индексы

При выдаче блокирую строку книги через `FOR UPDATE`. Уменьшение остатка и создание записи о выдаче идут в одной транзакции. В тесте с последним экземпляром один запрос получил 201, другой — 409. Два возврата одной выдачи увеличивают остаток только один раз.

Индекс по аккаунту и дате помогает получить последние выдачи. На временной таблице из 20 000 строк PostgreSQL перешёл с `Seq Scan` и сортировки на `Index Only Scan`. В этом замере время снизилось с 0,683 до 0,140 мс.

Названия книг для истории выдач берутся через JOIN. На пробных данных один JOIN вернул те же строки, что и 101 отдельный запрос.

```powershell
Get-Content demo/explain.sql -Raw | docker compose exec -T db psql -v ON_ERROR_STOP=1 -U library -d library
Get-Content demo/nplus1.py -Raw | docker compose exec -T api python -
```

[Транзакции](../app/repository.py) · [Индексы](../migrations/003_indexes.sql) · [План запроса](evidence/local-checks.txt) · [Замер N+1](evidence/nplus1.txt)
