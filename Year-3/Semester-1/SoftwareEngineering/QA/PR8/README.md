# ПР8. Тестування API вебсервісу в Postman

## 1. Призначення API та формат даних

API розроблено для командного проєкту «Мультиагентна програмна система моделювання та координації групи БПЛА на основі Mesa». Воно реалізує мою історію UAVS-30: дослідник створює серію експериментів (стратегія розподілу цілей, кількість дронів, ліміт кроків, список seed), запускає модель рою по одному разу для кожного seed і отримує зведені результати. Прогони виконує справжня модель з практичної роботи № 7 (модуль енергії UAVS-19, карта UAVS-16), тому результати відтворювані: seed 7 завершує місію за 95 кроків.

Таблиця 1.1 — Характеристики API

| Характеристика | Значення |
|---|---|
| Стиль | REST, ресурс /experiments і вкладений ресурс /experiments/{id}/runs |
| Формат даних | JSON у UTF-8, Content-Type: application/json; дати — ISO 8601 (UTC) |
| Автентифікація | POST /auth/token видає bearer-токен на 1 год; далі заголовок Authorization: Bearer <token> |
| Службові заголовки | X-API-Version: 1.0 у кожній відповіді; Location у відповіді 201; WWW-Authenticate: Bearer у відповіді 401 |
| Реалізація | Python 3.12, FastAPI 0.165, Pydantic 2 (валідація тіла), Uvicorn; дані в пам'яті |
| Запуск | uvicorn api.main:app --port 8000, адреса http://127.0.0.1:8000 |

Тіло експерименту містить поля name (3–100 символів, унікальне), strategy (auction або greedy), n_drones (1–20), max_steps (1–2000, типово 300) і seeds (1–10 цілих чисел). Сервер додає id, status (created або finished), created_at і updated_at. Код API наведено в додатку А.

## 2. Таблиця ендпоінтів

Таблиця 2.1 — Ендпоінти API

| Метод | Ендпоінт | Параметри | Призначення | Статус-коди |
|---|---|---|---|---|
| GET | /health | — | Стан сервісу (без токена) | 200 |
| POST | /auth/token | тіло: username, password | Отримати bearer-токен | 200, 401, 422 |
| GET | /experiments | query: strategy, limit (1–100) | Список експериментів з фільтром | 200, 401, 422 |
| POST | /experiments | тіло: ExperimentIn | Створити експеримент | 201, 401, 409, 422 |
| GET | /experiments/{id} | path: id | Отримати експеримент | 200, 401, 404 |
| PUT | /experiments/{id} | path: id; тіло: ExperimentIn | Повністю замінити експеримент | 200, 401, 404, 409, 422 |
| PATCH | /experiments/{id} | path: id; тіло: будь-які поля | Частково змінити експеримент | 200, 401, 404, 409, 422 |
| DELETE | /experiments/{id} | path: id | Видалити експеримент разом із результатами | 204, 401, 404 |
| POST | /experiments/{id}/runs | path: id | Запустити модель для кожного seed | 201, 401, 404 |
| GET | /experiments/{id}/runs | path: id | Отримати результати прогонів | 200, 401, 404 |

Коди помилок мають однакову структуру тіла: {"detail": ...}. Для 422 поле detail — масив з описом кожного некоректного поля (loc, msg, type).

## 3. Колекція запитів у Postman

Колекцію «UAV Swarm Experiments API» створено у форматі Postman Collection v2.1 і імпортовано в Postman 12.39 (файл postman/UAV-Swarm-Experiments.postman_collection.json). Вона містить 17 запитів у трьох папках (таблиця 3.1). Автентифікацію задано на рівні колекції (Bearer Token зі змінною {{token}}), тому запити її успадковують; запити, що мають працювати без токена, мають тип авторизації No Auth.

Таблиця 3.1 — Запити колекції

| № | Папка | Метод | Шлях | Запит |
|---|---|---|---|---|
| 1 | 1 | GET | /health | Стан сервісу |
| 2 | 1 | POST | /auth/token | Вхід із неправильним паролем |
| 3 | 1 | POST | /auth/token | Отримати токен доступу |
| 4 | 2 | POST | /experiments | Створити експеримент |
| 5 | 2 | GET | /experiments/{{expId}} | Отримати створений експеримент |
| 6 | 2 | PUT | /experiments/{{expId}} | Замінити експеримент (PUT) |
| 7 | 2 | GET | /experiments/{{expId}} | Перевірити результат заміни |
| 8 | 2 | PATCH | /experiments/{{expId}} | Частково змінити експеримент (PATCH) |
| 9 | 2 | POST | /experiments/{{expId}}/runs | Запустити серію прогонів |
| 10 | 2 | GET | /experiments?strategy=greedy&limit=20 | Список експериментів зі стратегією greedy |
| 11 | 2 | DELETE | /experiments/{{expId}} | Видалити експеримент |
| 12 | 2 | GET | /experiments/{{expId}} | Перевірити видалення |
| 13 | 2 | GET | /experiments/{{expId}}/runs | Перевірити видалення результатів |
| 14 | 3 | GET | /experiments | Запит без токена |
| 15 | 3 | POST | /experiments | Створення з некоректними даними |
| 16 | 3 | POST | /experiments | Створення з назвою, що вже існує |
| 17 | 3 | PATCH | /experiments/999999 | Зміна неіснуючого експерименту |

Таблиця 3.2 — Змінні колекції

| Змінна | Призначення |
|---|---|
| baseUrl | Адреса сервісу, http://127.0.0.1:8000 |
| username, password | Обліковий запис дослідника для POST /auth/token |
| token | Токен, який зберігає запит «Отримати токен доступу» |
| expId, expName, createdAt | Ідентифікатор, назва й дата створення експерименту наскрізного сценарію — передаються між запитами |
| dupName, dupId | Допоміжний експеримент негативного сценарію «назва вже існує» |

Використано п'ять HTTP-методів: GET, POST, PUT, PATCH і DELETE. На рисунку 1 показано запит «Створити експеримент»: скрипт перевірок (вкладка Scripts → After response) і результат його виконання — 201 Created, усі 6 перевірок пройдено.

![](screenshots/01-request-scripts.png)

Рисунок 1 — Запит «Створити експеримент» у Postman: скрипт перевірок і відповідь 201

## 4. Автоматизовані перевірки

Перевірки написано як скрипти After response (pm.test). Дві перевірки задано на рівні колекції, тому вони виконуються після кожного запиту: заголовок X-API-Version дорівнює 1.0 і час відповіді менший за 2 с. Види перевірок наведено в таблиці 4.1.

Таблиця 4.1 — Види автоматизованих перевірок

| Вид перевірки | Приклад у колекції | Запити |
|---|---|---|
| Статус-код | pm.response.to.have.status(201) | усі 17 |
| Заголовки | pm.response.to.have.header("Content-Type", "application/json"); Location збігається з /experiments/{id}; WWW-Authenticate: Bearer | стан, токен, створення, без токена |
| Структура JSON | pm.response.to.have.jsonSchema(experimentSchema) — обов'язкові поля, additionalProperties: false | стан, створення, отримання, прогони |
| Типи даних | pm.expect(body.access_token).to.be.a("string"); Number.isInteger(body.n_drones) | токен, PATCH, прогони |
| Конкретні значення | pm.expect(body.strategy).to.eql("greedy"); seeds .to.eql([7, 42]); detail .to.include("already exists") | більшість |
| Обчислені значення | avg_steps дорівнює середньому кроків прогонів; кроків не більше ліміту | прогони |
| Порожнє тіло | pm.expect(pm.response.text()).to.eql("") | DELETE |

Скрипти також передають дані між запитами: «Отримати токен доступу» зберігає токен, «Створити експеримент» — ідентифікатор. Pre-request script генерує унікальну назву експерименту, а в негативному сценарії «назва вже існує» створює конфліктний експеримент через pm.sendRequest і видаляє його після перевірки, щоб колекцію можна було запускати повторно.

Лістинг 1 — Перевірки запиту «Отримати токен доступу»

```
pm.test("Статус 200", () => pm.response.to.have.status(200));
pm.test("Заголовок Content-Type — application/json", () =>
    pm.expect(pm.response.headers.get("Content-Type")).to.include("application/json"));
const body = pm.response.json();
pm.test("Типи полів", () => {
    pm.expect(body.access_token).to.be.a("string").with.lengthOf.above(20);
    pm.expect(body.expires_in).to.be.a("number");
});
pm.test("Значення полів", () => {
    pm.expect(body.token_type).to.eql("bearer");
    pm.expect(body.expires_in).to.eql(3600);
});
pm.collectionVariables.set("token", body.access_token);
```

Лістинг 2 — Перевірки запиту «Створити експеримент»

```
const experimentSchema = {
    type: "object",
    required: ["id", "name", "strategy", "n_drones", "max_steps", "seeds", "status", "created_at", "updated_at"],
    additionalProperties: false,
    properties: {
        id: { type: "integer", minimum: 1 },
        name: { type: "string", minLength: 3, maxLength: 100 },
        strategy: { type: "string", enum: ["auction", "greedy"] },
        n_drones: { type: "integer", minimum: 1, maximum: 20 },
        max_steps: { type: "integer", minimum: 1, maximum: 2000 },
        seeds: { type: "array", minItems: 1, maxItems: 10, items: { type: "integer" } },
        status: { type: "string", enum: ["created", "finished"] },
        created_at: { type: "string", format: "date-time" },
        updated_at: { type: "string", format: "date-time" }
    }
};
pm.test("Статус 201 Created", () => pm.response.to.have.status(201));
pm.test("Заголовок Location вказує на новий ресурс", () => {
    const location = pm.response.headers.get("Location");
    pm.expect(location).to.match(/^\/experiments\/\d+$/);
    pm.expect(location).to.eql("/experiments/" + pm.response.json().id);
});
pm.test("Структура JSON відповідає схемі", () => pm.response.to.have.jsonSchema(experimentSchema));
const body = pm.response.json();
pm.test("Значення збігаються з тілом запиту", () => {
    pm.expect(body.name).to.eql(pm.collectionVariables.get("expName"));
    pm.expect(body.strategy).to.eql("auction");
    pm.expect(body.n_drones).to.eql(4);
    pm.expect(body.seeds).to.eql([7, 1]);
    pm.expect(body.max_steps).to.eql(300);
    pm.expect(body.status).to.eql("created");
});
pm.collectionVariables.set("expId", body.id);
```

Лістинг 3 — Перевірки запиту «Запустити серію прогонів»

```
pm.test("Статус 201", () => pm.response.to.have.status(201));
const body = pm.response.json();
pm.test("Структура JSON", () => pm.response.to.have.jsonSchema({
    type: "object", required: ["experiment_id", "runs", "avg_steps", "avg_success_rate"],
    properties: {
        experiment_id: { type: "integer" },
        avg_steps: { type: "number" }, avg_success_rate: { type: "number" },
        runs: { type: "array", items: { type: "object",
            required: ["seed", "steps", "targets_found", "targets_total", "success_rate", "depleted_drones"],
            properties: { seed: { type: "integer" }, steps: { type: "integer" },
                          targets_found: { type: "integer" }, targets_total: { type: "integer" },
                          success_rate: { type: "number", minimum: 0, maximum: 100 },
                          depleted_drones: { type: "integer", minimum: 0 } } } }
    }
}));
pm.test("По одному прогону на кожен seed", () =>
    pm.expect(body.runs.map(r => r.seed)).to.eql([7, 42]));
pm.test("Кроків не більше ліміту 400", () => body.runs.forEach(r => pm.expect(r.steps).to.be.at.most(400)));
pm.test("Середня кількість кроків порахована правильно", () => {
    const avg = body.runs.reduce((s, r) => s + r.steps, 0) / body.runs.length;
    pm.expect(body.avg_steps).to.be.closeTo(avg, 0.05);
});
```

## 5. Наскрізний сценарій життєвого циклу ресурсу

Папка «2. Життєвий цикл експерименту» разом із запитом автентифікації утворює наскрізний сценарій (таблиця 5.1). Запити виконуються послідовно, ідентифікатор ресурсу передається через змінну expId.

Таблиця 5.1 — Етапи наскрізного сценарію

| Етап | Запит | Що перевіряється |
|---|---|---|
| Автентифікація | POST /auth/token | 200, token_type = bearer, токен збережено |
| Створення | POST /experiments | 201, Location, схема, значення з тіла запиту |
| Отримання | GET /experiments/{{expId}} | 200, той самий ресурс |
| Оновлення | PUT /experiments/{{expId}} | 200, нові значення, created_at не змінився |
| Перевірка оновлення | GET /experiments/{{expId}} | сервер зберіг greedy, 3 дрони, seeds 7 і 42 |
| Часткове оновлення | PATCH /experiments/{{expId}} | змінено лише n_drones |
| Використання | POST …/runs, GET /experiments?strategy=greedy | по прогону на seed, статус finished у списку |
| Видалення | DELETE /experiments/{{expId}} | 204, порожнє тіло |
| Перевірка видалення | GET /experiments/{{expId}}, GET …/runs | 404 для ресурсу і результатів |

Папка «3. Негативні сценарії» перевіряє відмови: запит без токена (401), некоректне тіло (422 з назвами полів n_drones і strategy), назву, що вже існує (409), і зміну неіснуючого ресурсу (404).

## 6. Виконання колекції в Collection Runner

Колекцію запущено в Collection Runner Postman: тип запуску Functional, спосіб Local, одна ітерація, усі 17 запитів у заданому порядку (рисунок 2).

![](screenshots/02-runner-config.png)

Рисунок 2 — Налаштування Collection Runner: 17 запитів, Functional, Local

Запуск тривав 1,8 с; виконано 81 перевірок, з них 81 пройдено, 0 не пройдено, помилок 0 (рисунки 3, 4).

![](screenshots/03-runner-results.png)

Рисунок 3 — Результати Collection Runner: усі перевірки пройдено

![](screenshots/04-runner-summary.png)

Рисунок 4 — Зведення Collection Runner за запитами: кількість пройдених і непройдених перевірок

Ту саму колекцію запущено з командного рядка в Newman — консольному Collection Runner Postman, який використовують у CI (лістинг 4). Результат збігається: 81 перевірок, 0 невдалих.

Лістинг 4 — Підсумок запуску колекції в Newman (newman run … -e …)

```
┌─────────────────────────┬─────────────────┬─────────────────┐
│                         │        executed │          failed │
├─────────────────────────┼─────────────────┼─────────────────┤
│              iterations │               1 │               0 │
├─────────────────────────┼─────────────────┼─────────────────┤
│                requests │              19 │               0 │
├─────────────────────────┼─────────────────┼─────────────────┤
│            test-scripts │              34 │               0 │
├─────────────────────────┼─────────────────┼─────────────────┤
│      prerequest-scripts │               2 │               0 │
├─────────────────────────┼─────────────────┼─────────────────┤
│              assertions │              81 │               0 │
├─────────────────────────┴─────────────────┴─────────────────┤
│ total run duration: 1622ms                                  │
├─────────────────────────────────────────────────────────────┤
│ total data received: 2.48kB (approx)                        │
├─────────────────────────────────────────────────────────────┤
│ average response time: 4ms [min: 1ms, max: 43ms, s.d.: 9ms] │
└─────────────────────────────────────────────────────────────┘
```

## 7. Документація API засобами Postman

Документацію сформовано з самої колекції: описи колекції, папок і запитів написано в Markdown, а Postman показує їх у вкладці Overview і в режимі View complete documentation разом з URL, заголовками, тілом запиту та прикладами коду (рисунки 5, 6). Документацію можна опублікувати кнопкою Publish docs site.

![](screenshots/05-docs-overview.png)

Рисунок 5 — Документація колекції: призначення API, формат даних, автентифікація

![](screenshots/06-docs-request.png)

Рисунок 6 — Документація запиту «Створити експеримент»: опис, очікуваний результат, заголовки й тіло

## 8. Зміни після перевірки

Зауваження викладача (12.12.2026): у схемі experimentSchema (лістинг 2), на відміну від класу ExperimentIn (лістинг 5), немає обмеження на максимальну довжину name і на кількість елементів seeds. Схему доповнено: name — maxLength 100, seeds — maxItems 10. Під час звірки знайдено ще одну розбіжність: для max_steps не було меж, додано minimum 1 і maximum 2000. Тепер схема відповіді повторює всі обмеження моделі.

Колекцію запущено повторно в Newman: 81 перевірок, 0 невдалих. Рисунок 1 зроблено до цієї зміни, актуальний текст скрипту наведено в лістингу 2.

## Висновки

Для історії UAVS-30 командного проєкту розроблено REST API серій експериментів моделі рою БПЛА, а для нього — колекцію Postman із 17 запитів, що використовують методи GET, POST, PUT, PATCH і DELETE. Автоматизовані перевірки охоплюють статус-коди, заголовки, структуру JSON за схемою, типи даних і конкретні значення.

Наскрізний сценарій проходить повний життєвий цикл ресурсу: автентифікацію, створення, отримання, оновлення з перевіркою збереження, видалення й перевірку видалення. У Collection Runner і в Newman усі 81 перевірок пройдено. Документацію API сформовано засобами Postman з описів колекції.

## Додаток А. Код API

Лістинг 5 — Схеми запитів і відповідей (api/schemas.py)

```
"""Request and response bodies of the experiments API (JSON)."""
from datetime import datetime
from typing import Literal
 
from pydantic import BaseModel, ConfigDict, Field
 
Strategy = Literal["auction", "greedy"]
 
 
class Credentials(BaseModel):
    username: str = Field(min_length=1)
    password: str = Field(min_length=1)
 
 
class Token(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
 
 
class ExperimentIn(BaseModel):
    """Body of POST and PUT: a complete description of an experiment series."""
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=3, max_length=100)
    strategy: Strategy
    n_drones: int = Field(ge=1, le=20)
    max_steps: int = Field(default=300, ge=1, le=2000)
    seeds: list[int] = Field(min_length=1, max_length=10)
 
 
class ExperimentPatch(BaseModel):
    """Body of PATCH: any subset of the fields."""
    model_config = ConfigDict(extra="forbid")
    name: str | None = Field(default=None, min_length=3, max_length=100)
    strategy: Strategy | None = None
    n_drones: int | None = Field(default=None, ge=1, le=20)
    max_steps: int | None = Field(default=None, ge=1, le=2000)
    seeds: list[int] | None = Field(default=None, min_length=1, max_length=10)
 
 
class Experiment(ExperimentIn):
    id: int
    status: Literal["created", "finished"]
    created_at: datetime
    updated_at: datetime
 
 
class RunResult(BaseModel):
    seed: int
    steps: int
    targets_found: int
    targets_total: int
    success_rate: float
    depleted_drones: int
 
 
class RunSummary(BaseModel):
    experiment_id: int
    runs: list[RunResult]
    avg_steps: float
    avg_success_rate: float
```

Лістинг 6 — Ендпоінти API (api/main.py)

```
"""Experiments API of the UAV swarm model — story UAVS-30 (series of runs with several seeds).
 
Run: uvicorn api.main:app --port 8000. Interactive description: http://127.0.0.1:8000/docs
Data is kept in memory; the token is a random bearer token valid for one hour.
"""
import secrets
import threading
import time
from datetime import datetime, timezone
 
from fastapi import Depends, FastAPI, HTTPException, Query, Response, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
 
from api.schemas import (Credentials, Experiment, ExperimentIn, ExperimentPatch, RunResult,
                         RunSummary, Strategy, Token)
from uav_swarm.energy import State
from uav_swarm.model import SwarmModel
 
API_VERSION = "1.0"
TOKEN_TTL = 3600
USERS = {"researcher": "swarm-2026"}
 
app = FastAPI(title="UAV Swarm Experiments API", version=API_VERSION,
              description="Серії експериментів моделі рою БПЛА (історія UAVS-30)")
bearer = HTTPBearer(auto_error=False)
lock = threading.Lock()
tokens: dict[str, float] = {}
experiments: dict[int, Experiment] = {}
runs: dict[int, RunSummary] = {}
next_id = 1
 
 
@app.middleware("http")
async def version_header(request, call_next):
    response = await call_next(request)
    response.headers["X-API-Version"] = API_VERSION
    return response
 
 
def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> None:
    expires = tokens.get(credentials.credentials) if credentials else None
    if expires is None or expires < time.time():
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "missing or invalid token",
                            headers={"WWW-Authenticate": "Bearer"})
 
 
def find(experiment_id: int) -> Experiment:
    if experiment_id not in experiments:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"experiment {experiment_id} not found")
    return experiments[experiment_id]
 
 
def check_unique(name: str, own_id: int | None = None) -> None:
    if any(e.name == name and e.id != own_id for e in experiments.values()):
        raise HTTPException(status.HTTP_409_CONFLICT, f"experiment '{name}' already exists")
 
 
def now() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)
 
 
@app.get("/health")
def health() -> dict:
    return {"status": "ok", "version": API_VERSION}
 
 
@app.post("/auth/token", response_model=Token)
def login(body: Credentials) -> Token:
    if USERS.get(body.username) != body.password:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "wrong username or password")
    token = secrets.token_urlsafe(24)
    tokens[token] = time.time() + TOKEN_TTL
    return Token(access_token=token, expires_in=TOKEN_TTL)
 
 
@app.get("/experiments", response_model=list[Experiment], dependencies=[Depends(current_user)])
def list_experiments(strategy: Strategy | None = None,
                     limit: int = Query(default=50, ge=1, le=100)) -> list[Experiment]:
    found = [e for e in experiments.values() if strategy is None or e.strategy == strategy]
    return found[:limit]
 
 
@app.post("/experiments", response_model=Experiment, status_code=status.HTTP_201_CREATED,
          dependencies=[Depends(current_user)])
def create_experiment(body: ExperimentIn, response: Response) -> Experiment:
    global next_id
    with lock:
        check_unique(body.name)
        experiment = Experiment(**body.model_dump(), id=next_id, status="created",
                                created_at=now(), updated_at=now())
        experiments[next_id] = experiment
        next_id += 1
    response.headers["Location"] = f"/experiments/{experiment.id}"
    return experiment
 
 
@app.get("/experiments/{experiment_id}", response_model=Experiment,
         dependencies=[Depends(current_user)])
def get_experiment(experiment_id: int) -> Experiment:
    return find(experiment_id)
 
 
@app.put("/experiments/{experiment_id}", response_model=Experiment,
         dependencies=[Depends(current_user)])
def replace_experiment(experiment_id: int, body: ExperimentIn) -> Experiment:
    with lock:
        old = find(experiment_id)
        check_unique(body.name, experiment_id)
        experiments[experiment_id] = Experiment(**body.model_dump(), id=experiment_id,
                                                status="created", created_at=old.created_at,
                                                updated_at=now())
        runs.pop(experiment_id, None)            # old results no longer match the parameters
    return experiments[experiment_id]
 
 
@app.patch("/experiments/{experiment_id}", response_model=Experiment,
           dependencies=[Depends(current_user)])
def update_experiment(experiment_id: int, body: ExperimentPatch) -> Experiment:
    with lock:
        old = find(experiment_id)
        changes = body.model_dump(exclude_unset=True)
        if "name" in changes:
            check_unique(changes["name"], experiment_id)
        experiments[experiment_id] = old.model_copy(update={**changes, "status": "created",
                                                            "updated_at": now()})
        runs.pop(experiment_id, None)
    return experiments[experiment_id]
 
 
@app.delete("/experiments/{experiment_id}", status_code=status.HTTP_204_NO_CONTENT,
            dependencies=[Depends(current_user)])
def delete_experiment(experiment_id: int) -> Response:
    with lock:
        find(experiment_id)
        del experiments[experiment_id]
        runs.pop(experiment_id, None)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
 
 
@app.post("/experiments/{experiment_id}/runs", response_model=RunSummary,
          status_code=status.HTTP_201_CREATED, dependencies=[Depends(current_user)])
def run_experiment(experiment_id: int) -> RunSummary:
    """Runs the swarm model once per seed (batch run) and stores the results."""
    experiment = find(experiment_id)
    results = [simulate(experiment, seed) for seed in experiment.seeds]
    summary = RunSummary(
        experiment_id=experiment_id, runs=results,
        avg_steps=round(sum(r.steps for r in results) / len(results), 1),
        avg_success_rate=round(sum(r.success_rate for r in results) / len(results), 1))
    with lock:
        runs[experiment_id] = summary
        experiments[experiment_id] = experiment.model_copy(update={"status": "finished"})
    return summary
 
 
@app.get("/experiments/{experiment_id}/runs", response_model=RunSummary,
         dependencies=[Depends(current_user)])
def get_runs(experiment_id: int) -> RunSummary:
    find(experiment_id)
    if experiment_id not in runs:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "the experiment has not been run yet")
    return runs[experiment_id]
 
 
def simulate(experiment: Experiment, seed: int) -> RunResult:
    model = SwarmModel(n_drones=experiment.n_drones, seed=seed)
    while model.running and model.step_count < experiment.max_steps:
        model.step()
    total = len(model.targets)
    depleted = sum(d.energy.battery.is_empty and d.energy.state is State.IDLE for d in model.drones)
    return RunResult(seed=seed, steps=model.step_count, targets_found=model.found,
                     targets_total=total, success_rate=round(100 * model.found / total, 1),
                     depleted_drones=depleted)
```
