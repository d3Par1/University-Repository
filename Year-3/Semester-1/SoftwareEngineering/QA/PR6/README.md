# ПР6. Інтеграційне тестування та тестування бази даних

## 1. Об'єкт тестування

Об'єкт тестування — реляційна база даних результатів експериментів командного проєкту «Мультиагентна програмна система моделювання та координації групи БПЛА на основі Mesa». База потрібна для історії UAVS-30, яку розробляю я: модель запускається серіями з різними значеннями seed, а результати зводяться в таблицю порівняння двох стратегій розподілу цілей — аукціону та жадібного розподілу. У цю ж базу записується журнал подій модуля керування енергією (історія UAVS-19), протестованого в практичній роботі № 5.

СУБД — PostgreSQL 17. База містить чотири таблиці, з'єднані ланцюжком «головна — підлегла»: серія експериментів, запуск, БПЛА, подія журналу. Це три зв'язки master-detail поспіль (рисунок 1, таблиця 1.1).

![](diagrams/er-diagram.png)

Рисунок 1 — Схема бази даних: experiment — run — uav — uav_event

Таблиця 1.1 — Таблиці бази даних

| Таблиця | Що зберігає | Головна таблиця | Видалення головного запису |
|---|---|---|---|
| experiment | Серія експериментів: назва, стратегія, кількість БПЛА, ліміт кроків | — | — |
| run | Запуск моделі в серії: seed, стан, кількість кроків, знайдені цілі | experiment | RESTRICT: серію із запусками видалити не можна |
| uav | БПЛА в запуску: номер агента, заряд, кількість зарядок, ознака розрядження | run | CASCADE: видаляється разом із запуском |
| uav_event | Подія журналу БПЛА: крок, тип події, рівень заряду | uav | CASCADE: видаляється разом із БПЛА |

Бізнес-логіку системи закладено в обмеження полів, тригери, функції та збережені процедури (таблиця 1.2). Саме ці правила перевіряють тести.

Таблиця 1.2 — Бізнес-правила та компоненти БД

| № | Бізнес-правило | Компонент БД |
|---|---|---|
| 1 | Стратегія серії — лише auction або greedy; у серії від 1 до 50 БПЛА | CHECK у таблиці experiment |
| 2 | У межах серії seed не повторюється, тому запуск можна відтворити | UNIQUE run_seed_unique |
| 3 | Знайдених цілей не більше, ніж їх було; заряд у межах 0–100 % | CHECK run_found_le_total, uav_battery_level_check |
| 4 | Подія low_battery обов'язково містить рівень заряду | CHECK uav_event_low_battery_level |
| 5 | Завершений або аварійний запуск змінювати не можна; час завершення фіксується автоматично | Тригер run_status_guard |
| 6 | У запуску не більше БПЛА, ніж задано серією | Тригер uav_limit |
| 7 | Журнал приймає події лише активного запуску, у межах ліміту кроків і в хронологічному порядку | Тригер uav_event_guard |
| 8 | Подія змінює стан свого БПЛА: заряд, лічильник зарядок, ознаку розрядження | Тригер uav_event_apply |
| 9 | Успішність запуску — частка знайдених цілей у відсотках | Функція run_success_rate |
| 10 | Зведена таблиця стратегій рахується лише за завершеними запусками | Функція strategy_summary |
| 11 | Запуск створюється разом зі своїми БПЛА з повним зарядом | Процедура start_run |
| 12 | Запуск завершується із записом результату; кроків не більше за ліміт серії | Процедура finish_run |

## 2. Інструменти та організація тестування

Таблиця 2.1 — Інструменти тестування

| Інструмент | Версія | Призначення |
|---|---|---|
| PostgreSQL | 17.11 | СУБД, що тестується (образ postgres:17-alpine) |
| Docker Engine | 29.9.3 | Запуск контейнера з СУБД |
| Testcontainers for Python | 4.15.0 | Створює контейнер PostgreSQL на час тестів і видаляє його після них |
| pytest | 9.2.0 | Фреймворк тестування: фікстури, параметризація, перевірки assert |
| psycopg | 3.3.8 | Драйвер PostgreSQL: виконання SQL, класи помилок за кодами SQLSTATE |
| Python | 3.12.10 | Мова тестів і модуля журналу |

Тести працюють зі справжньою СУБД, а не з її замінником: тригери, функції та процедури написано мовою PL/pgSQL, і виконати їх може лише PostgreSQL. Testcontainers створює контейнер на початку тестової сесії та видаляє після неї, тому сервер не треба встановлювати окремо, а кожен запуск починається з порожньої бази.

Фікстура database_url (лістинг 1) запускає контейнер один раз на сесію та виконує скрипти з каталогу db за порядком імен. Фікстура db дає кожному тесту з'єднання з відкритою транзакцією, яка наприкінці тесту завжди відкочується. Тому всі тести бачать однакові початкові дані й не залежать від порядку виконання. Функція rejects (лістинг 2) виконує оператор, який база має відхилити, у точці збереження і повертає відомості про помилку: тест перевіряє не лише сам факт відмови, а й назву порушеного обмеження або текст повідомлення тригера.

Лістинг 1 — Фікстури: контейнер PostgreSQL і транзакція тесту (tests/conftest.py)

```
"""Fixtures: a real PostgreSQL 17 in a Docker container started by Testcontainers.
 
The container lives for the whole test session. The scripts from db/ create the tables, the
business logic and the minimal data once. Every test then works in its own transaction that is
always rolled back, so each test starts from exactly the seed data and cannot affect the others.
"""
from pathlib import Path
 
import psycopg
import pytest
from testcontainers.community.postgres import PostgresContainer
 
DB_SCRIPTS = Path(__file__).parent.parent / "db"
 
 
@pytest.fixture(scope="session")
def database_url():
    with PostgresContainer("postgres:17-alpine", driver=None) as container:
        url = container.get_connection_url()
        with psycopg.connect(url, autocommit=True) as connection:
            for script in sorted(DB_SCRIPTS.glob("*.sql")):
                connection.execute(script.read_text(encoding="utf-8"))
        yield url
 
 
@pytest.fixture
def db(database_url):
    with psycopg.connect(database_url) as connection:
        with connection.transaction(force_rollback=True):
            yield connection
```

Лістинг 2 — Допоміжні функції та ідентифікатори початкових даних (tests/helpers.py)

```
"""Query helpers and the identifiers of the seed data (db/03_seed.sql)."""
import pytest
 
AUCTION, GREEDY = 1, 2              # experiments, 3 UAVs and 200 steps each
RUN_FINISHED = 1                    # auction, seed 1: finished, 5 of 5 targets
RUN_OPEN = 4                        # greedy, seed 2: still running, no events yet
UAV_OPEN = 10                       # the first UAV of RUN_OPEN
 
NEW_EVENT = ("INSERT INTO uav_event (uav_id, step, event_type, battery_level)"
             " VALUES (%s, %s, %s, %s)")
 
 
def rows(db, query, params=None):
    return db.execute(query, params).fetchall()
 
 
def scalar(db, query, params=None):
    return db.execute(query, params).fetchone()[0]
 
 
def rejects(db, error, query, params=None, match=None):
    """Runs a statement the database must refuse and returns the error details.
 
    Inside the transaction of the db fixture this block is a savepoint: it undoes the failed
    statement only, so the test can go on.
    """
    with pytest.raises(error, match=match) as caught:
        with db.transaction():
            db.execute(query, params)
    return caught.value.diag
```

## 3. SQL-скрипт створення та наповнення бази даних

Скрипт складається з трьох частин, які виконуються послідовно: таблиці з обмеженнями (лістинг 3), функції, тригери та збережені процедури (лістинг 4), початкові дані (лістинг 5).

Лістинг 3 — Таблиці та обмеження (db/01_schema.sql)

```
-- Database of experiment series of the UAV swarm model (story UAVS-30), PostgreSQL 17.
-- Part 1: tables. Master-detail chain: experiment -> run -> uav -> uav_event.
 
CREATE TABLE experiment (
    experiment_id integer      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name          varchar(100) NOT NULL UNIQUE,
    strategy      varchar(10)  NOT NULL CHECK (strategy IN ('auction', 'greedy')),
    uav_count     smallint     NOT NULL CHECK (uav_count BETWEEN 1 AND 50),
    max_steps     integer      NOT NULL DEFAULT 1000 CHECK (max_steps > 0),
    created_at    timestamptz  NOT NULL DEFAULT now()
);
 
CREATE TABLE run (
    run_id        integer      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    experiment_id integer      NOT NULL REFERENCES experiment ON DELETE RESTRICT,
    seed          integer      NOT NULL CHECK (seed >= 0),
    status        varchar(10)  NOT NULL DEFAULT 'running'
                               CHECK (status IN ('running', 'finished', 'failed')),
    steps         integer      NOT NULL DEFAULT 0 CHECK (steps >= 0),
    targets_total smallint     NOT NULL CHECK (targets_total > 0),
    targets_found smallint     NOT NULL DEFAULT 0 CHECK (targets_found >= 0),
    started_at    timestamptz  NOT NULL DEFAULT now(),
    finished_at   timestamptz,
    CONSTRAINT run_seed_unique     UNIQUE (experiment_id, seed),
    CONSTRAINT run_found_le_total  CHECK (targets_found <= targets_total),
    CONSTRAINT run_finished_at_set CHECK ((status = 'running') = (finished_at IS NULL))
);
 
CREATE TABLE uav (
    uav_id        integer      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_id        integer      NOT NULL REFERENCES run ON DELETE CASCADE,
    agent_no      smallint     NOT NULL CHECK (agent_no >= 1),
    battery_level numeric(5,2) NOT NULL DEFAULT 100 CHECK (battery_level BETWEEN 0 AND 100),
    recharges     smallint     NOT NULL DEFAULT 0 CHECK (recharges >= 0),
    depleted      boolean      NOT NULL DEFAULT false,
    CONSTRAINT uav_agent_unique UNIQUE (run_id, agent_no)
);
 
CREATE TABLE uav_event (
    event_id      bigint       GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    uav_id        integer      NOT NULL REFERENCES uav ON DELETE CASCADE,
    step          integer      NOT NULL CHECK (step >= 1),
    event_type    varchar(20)  NOT NULL CHECK (event_type IN ('low_battery', 'arrived_at_base',
                               'charged', 'target_reached', 'battery_depleted')),
    battery_level numeric(5,2) CHECK (battery_level BETWEEN 0 AND 100),
    CONSTRAINT uav_event_low_battery_level
        CHECK (event_type <> 'low_battery' OR battery_level IS NOT NULL)
);
 
CREATE INDEX uav_event_uav_step_idx ON uav_event (uav_id, step);
```

Лістинг 4 — Функції, тригери та збережені процедури (db/02_logic.sql)

```
-- Part 2: functions, triggers and stored procedures that hold the business rules.
 
-- Share of found targets of a run, in percent.
CREATE FUNCTION run_success_rate(p_run_id integer) RETURNS numeric
LANGUAGE plpgsql STABLE AS $$
DECLARE
    v_rate numeric;
BEGIN
    SELECT round(100.0 * targets_found / targets_total, 2) INTO v_rate
      FROM run WHERE run_id = p_run_id;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'run % not found', p_run_id;
    END IF;
    RETURN v_rate;
END $$;
 
-- Summary table "auction vs greedy" (UAVS-30): finished runs only.
CREATE FUNCTION strategy_summary()
RETURNS TABLE (strategy varchar, runs bigint, avg_steps numeric, avg_success numeric,
               depleted_uavs bigint)
LANGUAGE sql STABLE AS $$
    SELECT e.strategy,
           count(*),
           round(avg(r.steps), 1),
           round(avg(run_success_rate(r.run_id)), 2),
           sum((SELECT count(*) FROM uav u WHERE u.run_id = r.run_id AND u.depleted))::bigint
      FROM run r JOIN experiment e USING (experiment_id)
     WHERE r.status = 'finished'
     GROUP BY e.strategy
     ORDER BY e.strategy;
$$;
 
-- A finished or failed run is immutable; the finish time is set automatically.
CREATE FUNCTION run_status_guard() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    IF OLD.status <> 'running' THEN
        RAISE EXCEPTION 'run % is % and cannot be changed', OLD.run_id, OLD.status;
    END IF;
    IF NEW.status <> 'running' THEN
        NEW.finished_at := clock_timestamp();
    END IF;
    RETURN NEW;
END $$;
 
CREATE TRIGGER run_status_guard BEFORE UPDATE ON run
    FOR EACH ROW EXECUTE FUNCTION run_status_guard();
 
-- A run cannot have more UAVs than its experiment defines.
CREATE FUNCTION uav_limit() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE
    v_limit smallint;
    v_count integer;
BEGIN
    SELECT e.uav_count INTO v_limit
      FROM run r JOIN experiment e USING (experiment_id)
     WHERE r.run_id = NEW.run_id;
    SELECT count(*) INTO v_count FROM uav WHERE run_id = NEW.run_id;
    IF v_count >= v_limit THEN
        RAISE EXCEPTION 'run % already has % UAVs, the limit of its experiment',
                        NEW.run_id, v_count;
    END IF;
    RETURN NEW;
END $$;
 
CREATE TRIGGER uav_limit BEFORE INSERT ON uav
    FOR EACH ROW EXECUTE FUNCTION uav_limit();
 
-- Journal rules: only a running run accepts events, steps stay within the experiment limit
-- and never go back.
CREATE FUNCTION uav_event_guard() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE
    v_status    varchar;
    v_max_steps integer;
    v_last_step integer;
BEGIN
    SELECT r.status, e.max_steps INTO v_status, v_max_steps
      FROM uav u JOIN run r USING (run_id) JOIN experiment e USING (experiment_id)
     WHERE u.uav_id = NEW.uav_id;
    IF v_status <> 'running' THEN
        RAISE EXCEPTION 'run is %, its journal is closed', v_status;
    END IF;
    IF NEW.step > v_max_steps THEN
        RAISE EXCEPTION 'step % exceeds the limit % of the experiment', NEW.step, v_max_steps;
    END IF;
    SELECT max(step) INTO v_last_step FROM uav_event WHERE uav_id = NEW.uav_id;
    IF NEW.step < v_last_step THEN
        RAISE EXCEPTION 'step % is earlier than the last recorded step %', NEW.step, v_last_step;
    END IF;
    RETURN NEW;
END $$;
 
CREATE TRIGGER uav_event_guard BEFORE INSERT ON uav_event
    FOR EACH ROW EXECUTE FUNCTION uav_event_guard();
 
-- Every stored event updates the state of its UAV.
CREATE FUNCTION uav_event_apply() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    UPDATE uav
       SET battery_level = CASE NEW.event_type
                               WHEN 'low_battery'      THEN NEW.battery_level
                               WHEN 'charged'          THEN 100
                               WHEN 'battery_depleted' THEN 0
                               ELSE battery_level
                           END,
           recharges = recharges + (NEW.event_type = 'charged')::int,
           depleted  = depleted OR NEW.event_type = 'battery_depleted'
     WHERE uav_id = NEW.uav_id;
    RETURN NULL;
END $$;
 
CREATE TRIGGER uav_event_apply AFTER INSERT ON uav_event
    FOR EACH ROW EXECUTE FUNCTION uav_event_apply();
 
-- Starts a run of an experiment: creates the run and its UAVs with a full battery.
CREATE PROCEDURE start_run(p_experiment_id integer, p_seed integer, p_targets_total integer,
                           INOUT p_run_id integer DEFAULT NULL)
LANGUAGE plpgsql AS $$
DECLARE
    v_uav_count smallint;
BEGIN
    SELECT uav_count INTO v_uav_count FROM experiment WHERE experiment_id = p_experiment_id;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'experiment % not found', p_experiment_id;
    END IF;
    INSERT INTO run (experiment_id, seed, targets_total)
    VALUES (p_experiment_id, p_seed, p_targets_total)
    RETURNING run_id INTO p_run_id;
    INSERT INTO uav (run_id, agent_no)
    SELECT p_run_id, n FROM generate_series(1, v_uav_count) AS n;
END $$;
 
-- Finishes a run and stores its result.
CREATE PROCEDURE finish_run(p_run_id integer, p_steps integer, p_targets_found integer)
LANGUAGE plpgsql AS $$
DECLARE
    v_max_steps integer;
BEGIN
    SELECT e.max_steps INTO v_max_steps
      FROM run r JOIN experiment e USING (experiment_id)
     WHERE r.run_id = p_run_id;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'run % not found', p_run_id;
    END IF;
    IF p_steps > v_max_steps THEN
        RAISE EXCEPTION 'steps % exceed the limit % of the experiment', p_steps, v_max_steps;
    END IF;
    UPDATE run
       SET status = 'finished', steps = p_steps, targets_found = p_targets_found
     WHERE run_id = p_run_id;
END $$;
```

Лістинг 5 — Початкові дані (db/03_seed.sql)

```
-- Part 3: the minimal data the tests need - two experiment series, four runs, two journals.
 
INSERT INTO experiment (name, strategy, uav_count, max_steps) VALUES
    ('Пошук цілей: аукціон', 'auction', 3, 200),              -- experiment 1
    ('Пошук цілей: жадібний розподіл', 'greedy', 3, 200);     -- experiment 2
 
CALL start_run(1, 1, 5);    -- run 1: auction, seed 1, UAVs 1-3
CALL start_run(1, 2, 5);    -- run 2: auction, seed 2, UAVs 4-6
CALL start_run(2, 1, 5);    -- run 3: greedy,  seed 1, UAVs 7-9
CALL start_run(2, 2, 5);    -- run 4: greedy,  seed 2, UAVs 10-12, stays running
 
INSERT INTO uav_event (uav_id, step, event_type, battery_level) VALUES
    (1, 40, 'low_battery', 19.50),      -- UAV 1 returns, charges and continues
    (1, 46, 'arrived_at_base', NULL),
    (1, 54, 'charged', NULL),
    (2, 90, 'target_reached', NULL),
    (7, 60, 'low_battery', 19.00),      -- UAV 7 does not reach the base
    (7, 98, 'battery_depleted', NULL);
 
CALL finish_run(1, 120, 5);     -- 100 % of targets
CALL finish_run(2, 160, 4);     --  80 %
CALL finish_run(3, 180, 3);     --  60 %
```

Початкових даних рівно стільки, скільки потрібно тестам (таблиця 3.1). Запуски створено процедурою start_run і завершено процедурою finish_run, тож початкові дані проходять ті самі перевірки, що й робочі.

Таблиця 3.1 — Початкові дані та їх призначення

| Дані | Навіщо потрібні тестам |
|---|---|
| Дві серії — «аукціон» і «жадібний розподіл», по 3 БПЛА, ліміт 200 кроків | Порівняння двох стратегій; невеликі межі для граничних значень (четвертий БПЛА, кроки 200 і 201) |
| Запуски 1 і 2 (аукціон), завершені: 120 кроків і 5 цілей з 5; 160 кроків і 4 з 5 | Середні значення у зведеній таблиці; незмінність завершеного запуску |
| Запуск 3 (жадібний), завершений: 180 кроків, 3 цілі з 5 | Другий рядок зведеної таблиці |
| Запуск 4 (жадібний), активний, без подій | Тести, що змінюють дані: події, завершення запуску, обмеження полів |
| Журнал БПЛА 1: low_battery, arrived_at_base, charged | Повний цикл повернення і зарядки |
| Журнал БПЛА 7: low_battery, battery_depleted | Розряджений БПЛА у зведеній таблиці |
| Подія target_reached БПЛА 2 | Подія, що не змінює стан БПЛА; каскадне видалення |

## 4. Тести бази даних

Тести згруповано за видами компонентів бази (таблиця 4.1). Разом із параметризованими варіантами виконується 99 тестів бази даних.

Таблиця 4.1 — Групи тестів бази даних

| Файл | Що перевіряється | Тестів |
|---|---|---|
| test_schema.py | Склад таблиць, типи й обов'язковість полів, первинні ключі, ланцюжок зовнішніх ключів і дії при видаленні, наявність функцій, процедур і тригерів, значення за замовчуванням, початкові дані | 10 |
| test_constraints.py | Обмеження CHECK, UNIQUE, NOT NULL і зовнішні ключі з граничними значеннями; заборона видалення серії та каскадне видалення запуску | 25 |
| test_constraint_coverage.py | Негативний тест для кожного обмеження CHECK і FOREIGN KEY та звірка їх переліку із системним каталогом | 22 |
| test_triggers.py | Чотири тригери: незмінність завершеного запуску, ліміт БПЛА, правила журналу, оновлення стану БПЛА подією | 20 |
| test_functions.py | Функції run_success_rate і strategy_summary: значення, округлення, невідомий запуск, порожній результат | 11 |
| test_procedures.py | Процедури start_run і finish_run, їх відмови та повний життєвий цикл запуску, де процедури, тригери й функції працюють разом | 11 |

У тестах поєднано позитивні й негативні перевірки. Для числових правил узято значення по обидва боки межі: 0, 1, 50 і 51 БПЛА; заряд −0,01, 0, 100 і 100,01 %; кроки 200 і 201 за ліміту 200; 5 і 6 знайдених цілей із 5. Негативний тест очікує конкретний клас помилки драйвера (CheckViolation, UniqueViolation, ForeignKeyViolation, NotNullViolation, RaiseException) і звіряє назву обмеження або текст повідомлення. Так видно, що спрацювало саме те правило, яке перевіряється.

Лістинг 6 — Тести структури: таблиці, поля, ключі (tests/test_schema.py)

```
"""Structure of the database: tables, fields, keys and the master-detail chain."""
from decimal import Decimal
 
import pytest
 
from tests.helpers import AUCTION, rows, scalar
 
COLUMNS = {
    "experiment": [
        ("experiment_id", "integer", "NO"), ("name", "character varying", "NO"),
        ("strategy", "character varying", "NO"), ("uav_count", "smallint", "NO"),
        ("max_steps", "integer", "NO"), ("created_at", "timestamp with time zone", "NO"),
    ],
    "run": [
        ("run_id", "integer", "NO"), ("experiment_id", "integer", "NO"), ("seed", "integer", "NO"),
        ("status", "character varying", "NO"), ("steps", "integer", "NO"),
        ("targets_total", "smallint", "NO"), ("targets_found", "smallint", "NO"),
        ("started_at", "timestamp with time zone", "NO"),
        ("finished_at", "timestamp with time zone", "YES"),
    ],
    "uav": [
        ("uav_id", "integer", "NO"), ("run_id", "integer", "NO"), ("agent_no", "smallint", "NO"),
        ("battery_level", "numeric", "NO"), ("recharges", "smallint", "NO"),
        ("depleted", "boolean", "NO"),
    ],
    "uav_event": [
        ("event_id", "bigint", "NO"), ("uav_id", "integer", "NO"), ("step", "integer", "NO"),
        ("event_type", "character varying", "NO"), ("battery_level", "numeric", "YES"),
    ],
}
 
 
def test_database_contains_the_four_tables(db):
    tables = rows(db, "SELECT table_name FROM information_schema.tables"
                      " WHERE table_schema = 'public' ORDER BY table_name")
    assert [name for (name,) in tables] == list(COLUMNS)
 
 
@pytest.mark.parametrize("table", COLUMNS)
def test_fields_have_expected_types_and_nullability(db, table):
    actual = rows(db, "SELECT column_name, data_type, is_nullable FROM information_schema.columns"
                      " WHERE table_schema = 'public' AND table_name = %s"
                      " ORDER BY ordinal_position", (table,))
    assert actual == COLUMNS[table]
 
 
def test_every_table_has_a_single_column_primary_key(db):
    keys = rows(db, """
        SELECT tc.table_name, kcu.column_name
          FROM information_schema.table_constraints tc
          JOIN information_schema.key_column_usage kcu USING (constraint_schema, constraint_name)
         WHERE tc.table_schema = 'public' AND tc.constraint_type = 'PRIMARY KEY'
         ORDER BY tc.table_name""")
    assert keys == [("experiment", "experiment_id"), ("run", "run_id"), ("uav", "uav_id"),
                    ("uav_event", "event_id")]
 
 
def test_tables_form_the_master_detail_chain(db):
    # experiment <- run <- uav <- uav_event: three "master-detail" links in a row
    links = rows(db, """
        SELECT tc.table_name, ccu.table_name, rc.delete_rule
          FROM information_schema.table_constraints tc
          JOIN information_schema.referential_constraints rc
               USING (constraint_schema, constraint_name)
          JOIN information_schema.constraint_column_usage ccu
               USING (constraint_schema, constraint_name)
         WHERE tc.table_schema = 'public' AND tc.constraint_type = 'FOREIGN KEY'
         ORDER BY ccu.table_name""")
    assert links == [("run", "experiment", "RESTRICT"), ("uav", "run", "CASCADE"),
                     ("uav_event", "uav", "CASCADE")]
 
 
def test_functions_procedures_and_triggers_are_installed(db):
    routines = rows(db, "SELECT routine_name, routine_type FROM information_schema.routines"
                        " WHERE routine_schema = 'public' ORDER BY routine_name")
    assert routines == [
        ("finish_run", "PROCEDURE"), ("run_status_guard", "FUNCTION"),
        ("run_success_rate", "FUNCTION"), ("start_run", "PROCEDURE"),
        ("strategy_summary", "FUNCTION"), ("uav_event_apply", "FUNCTION"),
        ("uav_event_guard", "FUNCTION"), ("uav_limit", "FUNCTION"),
    ]
    triggers = rows(db, "SELECT trigger_name, event_object_table, action_timing, event_manipulation"
                        " FROM information_schema.triggers WHERE trigger_schema = 'public'"
                        " ORDER BY trigger_name")
    assert triggers == [
        ("run_status_guard", "run", "BEFORE", "UPDATE"),
        ("uav_event_apply", "uav_event", "AFTER", "INSERT"),
        ("uav_event_guard", "uav_event", "BEFORE", "INSERT"),
        ("uav_limit", "uav", "BEFORE", "INSERT"),
    ]
 
 
def test_new_rows_get_default_values(db):
    assert scalar(db, "INSERT INTO experiment (name, strategy, uav_count)"
                      " VALUES ('нова серія', 'auction', 1) RETURNING max_steps") == 1000
    run = rows(db, "INSERT INTO run (experiment_id, seed, targets_total) VALUES (%s, 99, 5)"
                   " RETURNING run_id, status, steps, targets_found, finished_at", (AUCTION,))
    assert run[0][1:] == ("running", 0, 0, None)
    uav = rows(db, "INSERT INTO uav (run_id, agent_no) VALUES (%s, 1)"
                   " RETURNING battery_level, recharges, depleted", (run[0][0],))
    assert uav == [(Decimal("100.00"), 0, False)]
 
 
def test_seed_data_is_loaded(db):
    counts = rows(db, "SELECT (SELECT count(*) FROM experiment), (SELECT count(*) FROM run),"
                      " (SELECT count(*) FROM uav), (SELECT count(*) FROM uav_event)")
    assert counts == [(2, 4, 12, 6)]
    assert rows(db, "SELECT run_id, experiment_id, seed, status FROM run ORDER BY run_id") == [
        (1, 1, 1, "finished"), (2, 1, 2, "finished"), (3, 2, 1, "finished"), (4, 2, 2, "running")]
```

Лістинг 7 — Тести обмежень полів (tests/test_constraints.py)

```
"""Field rules: CHECK, UNIQUE, NOT NULL and foreign keys, including boundary values."""
from decimal import Decimal
 
import pytest
from psycopg.errors import CheckViolation, ForeignKeyViolation, NotNullViolation, UniqueViolation
 
from tests.helpers import (AUCTION, GREEDY, NEW_EVENT, RUN_FINISHED, RUN_OPEN, UAV_OPEN, rejects,
                           rows, scalar)
 
NEW_EXPERIMENT = "INSERT INTO experiment (name, strategy, uav_count) VALUES (%s, %s, %s)"
NEW_RUN = "INSERT INTO run (experiment_id, seed, targets_total) VALUES (%s, %s, %s)"
 
 
# ------------------------------------------------------------------ experiment
@pytest.mark.parametrize("strategy", ["auction", "greedy"])
def test_known_strategies_are_accepted(db, strategy):
    db.execute(NEW_EXPERIMENT, ("нова серія", strategy, 5))
    assert scalar(db, "SELECT strategy FROM experiment WHERE name = 'нова серія'") == strategy
 
 
def test_unknown_strategy_is_rejected(db):
    error = rejects(db, CheckViolation, NEW_EXPERIMENT, ("нова серія", "random", 5))
    assert error.constraint_name == "experiment_strategy_check"
 
 
@pytest.mark.parametrize("uav_count", [1, 50])
def test_uav_count_boundaries_are_accepted(db, uav_count):
    db.execute(NEW_EXPERIMENT, ("нова серія", "auction", uav_count))
 
 
@pytest.mark.parametrize("uav_count", [0, 51])
def test_uav_count_outside_the_range_is_rejected(db, uav_count):
    error = rejects(db, CheckViolation, NEW_EXPERIMENT, ("нова серія", "auction", uav_count))
    assert error.constraint_name == "experiment_uav_count_check"
 
 
def test_experiment_name_is_unique(db):
    error = rejects(db, UniqueViolation, NEW_EXPERIMENT, ("Пошук цілей: аукціон", "greedy", 3))
    assert error.constraint_name == "experiment_name_key"
 
 
def test_experiment_name_is_required(db):
    error = rejects(db, NotNullViolation, NEW_EXPERIMENT, (None, "greedy", 3))
    assert error.column_name == "name"
 
 
# ------------------------------------------------------------------ run
def test_seed_is_unique_within_an_experiment(db):
    error = rejects(db, UniqueViolation, NEW_RUN, (AUCTION, 1, 5))
    assert error.constraint_name == "run_seed_unique"
 
 
def test_same_seed_is_allowed_in_another_experiment(db):
    db.execute(NEW_RUN, (AUCTION, 7, 5))
    db.execute(NEW_RUN, (GREEDY, 7, 5))
    assert scalar(db, "SELECT count(*) FROM run WHERE seed = 7") == 2
 
 
def test_run_requires_an_existing_experiment(db):
    error = rejects(db, ForeignKeyViolation, NEW_RUN, (999, 1, 5))
    assert error.constraint_name == "run_experiment_id_fkey"
 
 
@pytest.mark.parametrize("found, accepted", [(5, True), (6, False)])
def test_found_targets_cannot_exceed_the_total(db, found, accepted):
    update = "UPDATE run SET targets_found = %s WHERE run_id = %s"
    if accepted:
        db.execute(update, (found, RUN_OPEN))
    else:
        error = rejects(db, CheckViolation, update, (found, RUN_OPEN))
        assert error.constraint_name == "run_found_le_total"
 
 
# ------------------------------------------------------------------ uav
@pytest.mark.parametrize("level", [Decimal("0"), Decimal("100")])
def test_battery_level_boundaries_are_accepted(db, level):
    db.execute("UPDATE uav SET battery_level = %s WHERE uav_id = %s", (level, UAV_OPEN))
    assert scalar(db, "SELECT battery_level FROM uav WHERE uav_id = %s", (UAV_OPEN,)) == level
 
 
@pytest.mark.parametrize("level", [Decimal("-0.01"), Decimal("100.01")])
def test_battery_level_outside_0_100_is_rejected(db, level):
    error = rejects(db, CheckViolation, "UPDATE uav SET battery_level = %s WHERE uav_id = %s",
                    (level, UAV_OPEN))
    assert error.constraint_name == "uav_battery_level_check"
 
 
def test_agent_number_is_unique_within_a_run(db):
    error = rejects(db, UniqueViolation, "UPDATE uav SET agent_no = 2 WHERE uav_id = %s",
                    (UAV_OPEN,))
    assert error.constraint_name == "uav_agent_unique"
 
 
# ------------------------------------------------------------------ uav_event
def test_unknown_event_type_is_rejected(db):
    error = rejects(db, CheckViolation, NEW_EVENT, (UAV_OPEN, 5, "landed", None))
    assert error.constraint_name == "uav_event_event_type_check"
 
 
@pytest.mark.parametrize("step, accepted", [(1, True), (0, False)])
def test_steps_are_numbered_from_one(db, step, accepted):
    if accepted:
        db.execute(NEW_EVENT, (UAV_OPEN, step, "target_reached", None))
    else:
        error = rejects(db, CheckViolation, NEW_EVENT, (UAV_OPEN, step, "target_reached", None))
        assert error.constraint_name == "uav_event_step_check"
 
 
def test_low_battery_event_requires_the_level(db):
    error = rejects(db, CheckViolation, NEW_EVENT, (UAV_OPEN, 5, "low_battery", None))
    assert error.constraint_name == "uav_event_low_battery_level"
    assert scalar(db, "SELECT battery_level FROM uav WHERE uav_id = %s", (UAV_OPEN,)) == 100
 
 
# ------------------------------------------------------------------ referential actions
def test_experiment_with_runs_cannot_be_deleted(db):
    error = rejects(db, ForeignKeyViolation, "DELETE FROM experiment WHERE experiment_id = %s",
                    (AUCTION,))
    assert error.constraint_name == "run_experiment_id_fkey"
 
 
def test_deleting_a_run_removes_its_uavs_and_events(db):
    db.execute("DELETE FROM run WHERE run_id = %s", (RUN_FINISHED,))
    left = rows(db, "SELECT (SELECT count(*) FROM uav WHERE uav_id IN (1, 2, 3)),"
                    " (SELECT count(*) FROM uav_event WHERE uav_id IN (1, 2, 3)),"
                    " (SELECT count(*) FROM uav), (SELECT count(*) FROM uav_event)")
    assert left == [(0, 0, 9, 2)]
```

Лістинг 8 — Тести тригерів (tests/test_triggers.py)

```
"""Triggers: the run status guard, the UAV limit of a run and the journal rules."""
from decimal import Decimal
 
import pytest
from psycopg.errors import RaiseException
 
from tests.helpers import NEW_EVENT, RUN_FINISHED, RUN_OPEN, UAV_OPEN, rejects, rows, scalar
 
UAV_STATE = "SELECT battery_level, recharges, depleted FROM uav WHERE uav_id = %s"
 
 
# ------------------------------------------------------------------ run_status_guard
@pytest.mark.parametrize("status", ["finished", "failed"])
def test_closing_a_run_sets_the_finish_time(db, status):
    db.execute("UPDATE run SET status = %s WHERE run_id = %s", (status, RUN_OPEN))
    started, finished = rows(db, "SELECT started_at, finished_at FROM run WHERE run_id = %s",
                             (RUN_OPEN,))[0]
    assert finished is not None
    assert finished >= started
 
 
def test_running_run_can_be_updated(db):
    db.execute("UPDATE run SET steps = 10 WHERE run_id = %s", (RUN_OPEN,))
    run = rows(db, "SELECT steps, status, finished_at FROM run WHERE run_id = %s", (RUN_OPEN,))
    assert run == [(10, "running", None)]
 
 
@pytest.mark.parametrize("change", ["steps = 1", "targets_found = 0", "status = 'running'"])
def test_finished_run_cannot_be_changed(db, change):
    rejects(db, RaiseException, f"UPDATE run SET {change} WHERE run_id = %s", (RUN_FINISHED,),
            match="run 1 is finished and cannot be changed")
 
 
# ------------------------------------------------------------------ uav_limit
def test_run_cannot_exceed_its_uav_limit(db):
    rejects(db, RaiseException, "INSERT INTO uav (run_id, agent_no) VALUES (%s, 4)", (RUN_OPEN,),
            match="run 4 already has 3 UAVs")
 
 
def test_uav_can_be_replaced_within_the_limit(db):
    db.execute("DELETE FROM uav WHERE uav_id = %s", (UAV_OPEN,))
    db.execute("INSERT INTO uav (run_id, agent_no) VALUES (%s, 4)", (RUN_OPEN,))
    assert scalar(db, "SELECT count(*) FROM uav WHERE run_id = %s", (RUN_OPEN,)) == 3
 
 
# ------------------------------------------------------------------ uav_event_guard
def test_closed_run_rejects_new_events(db):
    rejects(db, RaiseException, NEW_EVENT, (1, 130, "target_reached", None),
            match="run is finished, its journal is closed")
 
 
@pytest.mark.parametrize("step, accepted", [(200, True), (201, False)])
def test_event_step_is_limited_by_the_experiment(db, step, accepted):
    event = (UAV_OPEN, step, "target_reached", None)
    if accepted:
        db.execute(NEW_EVENT, event)
    else:
        rejects(db, RaiseException, NEW_EVENT, event, match="step 201 exceeds the limit 200")
 
 
def test_events_cannot_go_back_in_time(db):
    db.execute(NEW_EVENT, (UAV_OPEN, 30, "low_battery", Decimal("18")))
    db.execute(NEW_EVENT, (UAV_OPEN, 30, "arrived_at_base", None))        # the same step is allowed
    rejects(db, RaiseException, NEW_EVENT, (UAV_OPEN, 29, "charged", None),
            match="step 29 is earlier than the last recorded step 30")
    assert scalar(db, "SELECT count(*) FROM uav_event WHERE uav_id = %s", (UAV_OPEN,)) == 2
 
 
def test_journals_of_different_uavs_are_independent(db):
    db.execute(NEW_EVENT, (UAV_OPEN, 30, "target_reached", None))
    db.execute(NEW_EVENT, (UAV_OPEN + 1, 5, "target_reached", None))    # earlier step, another UAV
    assert scalar(db, "SELECT count(*) FROM uav_event WHERE uav_id IN (%s, %s)",
                  (UAV_OPEN, UAV_OPEN + 1)) == 2
 
 
# ------------------------------------------------------------------ uav_event_apply
@pytest.mark.parametrize("event, level, expected", [
    ("low_battery", Decimal("19.5"), (Decimal("19.50"), 0, False)),
    ("charged", None, (Decimal("100.00"), 1, False)),
    ("battery_depleted", None, (Decimal("0.00"), 0, True)),
    ("arrived_at_base", None, (Decimal("55.00"), 0, False)),      # these two events
    ("target_reached", None, (Decimal("55.00"), 0, False)),       # leave the UAV as it was
])
def test_stored_event_updates_its_uav(db, event, level, expected):
    db.execute("UPDATE uav SET battery_level = 55 WHERE uav_id = %s", (UAV_OPEN,))
    db.execute(NEW_EVENT, (UAV_OPEN, 10, event, level))
    assert rows(db, UAV_STATE, (UAV_OPEN,)) == [expected]
 
 
def test_event_changes_only_its_own_uav(db):
    db.execute(NEW_EVENT, (UAV_OPEN, 10, "battery_depleted", None))
    assert rows(db, UAV_STATE, (UAV_OPEN + 1,)) == [(Decimal("100.00"), 0, False)]
 
 
def test_recharges_are_counted(db):
    for step in (20, 60, 110):
        db.execute(NEW_EVENT, (UAV_OPEN, step, "charged", None))
    assert scalar(db, "SELECT recharges FROM uav WHERE uav_id = %s", (UAV_OPEN,)) == 3
```

Лістинг 9 — Тести функцій (tests/test_functions.py)

```
"""Functions: success rate of a run and the summary table "auction vs greedy" (UAVS-30)."""
from decimal import Decimal
 
import pytest
from psycopg.errors import RaiseException
 
from tests.helpers import AUCTION, RUN_OPEN, rejects, rows, scalar
 
SUMMARY = "SELECT * FROM strategy_summary()"
 
 
@pytest.mark.parametrize("run_id, rate", [(1, "100.00"), (2, "80.00"), (3, "60.00"), (4, "0.00")])
def test_success_rate_of_the_seed_runs(db, run_id, rate):
    value = scalar(db, "SELECT run_success_rate(%s)", (run_id,))
    assert isinstance(value, Decimal)
    assert value == Decimal(rate)
 
 
def test_success_rate_is_rounded_to_two_digits(db):
    run_id = scalar(db, "INSERT INTO run (experiment_id, seed, targets_total, targets_found)"
                        " VALUES (%s, 50, 3, 1) RETURNING run_id", (AUCTION,))
    assert str(scalar(db, "SELECT run_success_rate(%s)", (run_id,))) == "33.33"
 
 
def test_success_rate_of_an_unknown_run_is_an_error(db):
    rejects(db, RaiseException, "SELECT run_success_rate(999)", match="run 999 not found")
 
 
def test_summary_compares_the_strategies(db):
    # auction: runs 1 and 2 (120 and 160 steps, 100 % and 80 %); greedy: run 3, UAV 7 depleted
    assert rows(db, SUMMARY) == [
        ("auction", 2, Decimal("140.0"), Decimal("90.00"), 0),
        ("greedy", 1, Decimal("180.0"), Decimal("60.00"), 1),
    ]
 
 
@pytest.mark.parametrize("status", ["running", "failed"])
def test_summary_counts_finished_runs_only(db, status):
    before = rows(db, SUMMARY)
    db.execute("UPDATE run SET steps = 50, targets_found = 5, status = %s WHERE run_id = %s",
               (status, RUN_OPEN))
    assert rows(db, SUMMARY) == before
 
 
def test_summary_includes_a_run_once_it_is_finished(db):
    db.execute("CALL finish_run(%s, 100, 5)", (RUN_OPEN,))
    assert rows(db, SUMMARY + " WHERE strategy = 'greedy'") == [
        ("greedy", 2, Decimal("140.0"), Decimal("80.00"), 1)]
 
 
def test_summary_is_empty_without_finished_runs(db):
    db.execute("DELETE FROM run WHERE status = 'finished'")
    assert rows(db, SUMMARY) == []
```

Лістинг 10 — Тести збережених процедур (tests/test_procedures.py)

```
"""Stored procedures start_run and finish_run, alone and together with the triggers."""
from decimal import Decimal
 
import pytest
from psycopg.errors import CheckViolation, RaiseException, UniqueViolation
 
from tests.helpers import AUCTION, NEW_EVENT, RUN_FINISHED, RUN_OPEN, rejects, rows, scalar
 
RUN_RESULT = "SELECT status, steps, targets_found FROM run WHERE run_id = %s"
 
 
# ------------------------------------------------------------------ start_run
def test_start_run_creates_the_run_and_its_uavs(db):
    run_id = scalar(db, "CALL start_run(%s, %s, %s)", (AUCTION, 3, 5))      # INOUT p_run_id
    assert rows(db, "SELECT experiment_id, seed, status, steps, targets_total, targets_found"
                    " FROM run WHERE run_id = %s", (run_id,)) == [(AUCTION, 3, "running", 0, 5, 0)]
    uavs = rows(db, "SELECT agent_no, battery_level, recharges, depleted FROM uav"
                    " WHERE run_id = %s ORDER BY agent_no", (run_id,))
    assert uavs == [(n, Decimal("100.00"), 0, False) for n in (1, 2, 3)]
 
 
def test_start_run_for_an_unknown_experiment_is_an_error(db):
    rejects(db, RaiseException, "CALL start_run(999, 1, 5)", match="experiment 999 not found")
 
 
def test_start_run_with_a_repeated_seed_creates_nothing(db):
    error = rejects(db, UniqueViolation, "CALL start_run(%s, 1, 5)", (AUCTION,))
    assert error.constraint_name == "run_seed_unique"
    assert rows(db, "SELECT (SELECT count(*) FROM run), (SELECT count(*) FROM uav)") == [(4, 12)]
 
 
def test_start_run_requires_at_least_one_target(db):
    error = rejects(db, CheckViolation, "CALL start_run(%s, 3, 0)", (AUCTION,))
    assert error.constraint_name == "run_targets_total_check"
 
 
# ------------------------------------------------------------------ finish_run
def test_finish_run_stores_the_result(db):
    db.execute("CALL finish_run(%s, 150, 4)", (RUN_OPEN,))
    assert rows(db, RUN_RESULT, (RUN_OPEN,)) == [("finished", 150, 4)]
    assert scalar(db, "SELECT finished_at FROM run WHERE run_id = %s", (RUN_OPEN,)) is not None
 
 
@pytest.mark.parametrize("steps, accepted", [(200, True), (201, False)])
def test_finish_run_checks_the_step_limit(db, steps, accepted):
    if accepted:
        db.execute("CALL finish_run(%s, %s, 5)", (RUN_OPEN, steps))
        assert scalar(db, "SELECT steps FROM run WHERE run_id = %s", (RUN_OPEN,)) == 200
    else:
        rejects(db, RaiseException, "CALL finish_run(%s, %s, 5)", (RUN_OPEN, steps),
                match="steps 201 exceed the limit 200")
 
 
def test_finish_run_with_too_many_found_targets_changes_nothing(db):
    error = rejects(db, CheckViolation, "CALL finish_run(%s, 100, 6)", (RUN_OPEN,))
    assert error.constraint_name == "run_found_le_total"
    assert rows(db, RUN_RESULT, (RUN_OPEN,)) == [("running", 0, 0)]
 
 
def test_finish_run_for_an_unknown_run_is_an_error(db):
    rejects(db, RaiseException, "CALL finish_run(999, 10, 1)", match="run 999 not found")
 
 
def test_run_cannot_be_finished_twice(db):
    rejects(db, RaiseException, "CALL finish_run(%s, 100, 5)", (RUN_FINISHED,),
            match="run 1 is finished and cannot be changed")
    assert rows(db, RUN_RESULT, (RUN_FINISHED,)) == [("finished", 120, 5)]
 
 
# ------------------------------------------------------------------ the components together
def test_whole_life_cycle_of_a_run(db):
    run_id = scalar(db, "CALL start_run(%s, %s, %s)", (AUCTION, 3, 4))
    uav_id = scalar(db, "SELECT uav_id FROM uav WHERE run_id = %s AND agent_no = 2", (run_id,))
    for step, event, level in [(35, "low_battery", Decimal("19.2")), (41, "arrived_at_base", None),
                               (50, "charged", None), (77, "target_reached", None)]:
        db.execute(NEW_EVENT, (uav_id, step, event, level))
    db.execute("CALL finish_run(%s, 90, 3)", (run_id,))
 
    assert scalar(db, "SELECT run_success_rate(%s)", (run_id,)) == Decimal("75.00")
    assert rows(db, "SELECT battery_level, recharges FROM uav WHERE uav_id = %s", (uav_id,)) == [
        (Decimal("100.00"), 1)]
    assert rows(db, "SELECT runs, avg_steps, avg_success FROM strategy_summary()"
                    " WHERE strategy = 'auction'") == [(3, Decimal("123.3"), Decimal("85.00"))]
    rejects(db, RaiseException, NEW_EVENT, (uav_id, 95, "target_reached", None),
            match="journal is closed")
```

## 5. Інтеграційне тестування модуля енергії з базою даних

У практичній роботі № 5 модуль EnergyManager тестувався ізольовано: журнал подій замінював двійник FakeEventLog. Тепер журнал реалізовано класом PostgresEventLog (лістинг 11), який записує події в таблицю uav_event. Інтеграційні тести (лістинг 12) перевіряють спільну роботу коду моделі, SQL-запиту адаптера, обмежень і тригерів бази.

Інтеграцію виконано знизу вгору: спочатку протестовано компоненти бази (розділ 4), потім модуль разом із базою. Рух агента (історія UAVS-18, яку розробляє інший учасник команди) ще не реалізовано, тому навігатор лишається заглушкою StubNavigator із практичної роботи № 5.

Сценарій TC-AG-07 з практичної роботи № 3 (повернення з 15 % заряду, зарядка, продовження місії) дає в журналі три події на кроках 1, 2 і 11, а тригер uav_event_apply виставляє БПЛА заряд 100 % і одну зарядку. Окремо перевірено розрядження в польоті, подію від незареєстрованого агента та відмову бази приймати події завершеного запуску.

Лістинг 11 — Журнал подій у PostgreSQL (uav_swarm/journal.py)

```
"""Event journal in PostgreSQL — the real implementation of the EventLog interface.
 
EnergyManager reports its events through EventLog.record(); this adapter stores them in table
uav_event of the experiment results database (db/01_schema.sql).
"""
from __future__ import annotations
 
import psycopg
 
 
class PostgresEventLog:
    """Writes the events of one run; an agent is addressed by its number within the run."""
 
    def __init__(self, connection: psycopg.Connection, run_id: int) -> None:
        self.connection = connection
        self.run_id = run_id
 
    def record(self, event: str, **data: object) -> None:
        cursor = self.connection.execute(
            """
            INSERT INTO uav_event (uav_id, step, event_type, battery_level)
            SELECT uav_id, %(step)s::integer, %(event)s::varchar, %(level)s::numeric
              FROM uav
             WHERE run_id = %(run)s AND agent_no = %(agent)s
            """,
            {"run": self.run_id, "agent": data["agent"], "step": data["step"],
             "event": event, "level": data.get("level")},
        )
        if cursor.rowcount == 0:
            raise LookupError(f"agent {data['agent']} is not registered in run {self.run_id}")
```

Лістинг 12 — Інтеграційні тести модуля енергії з базою (tests/test_energy_journal.py)

```
"""Integration tests: EnergyManager (story UAVS-19) writes its events to the real database.
 
In the unit tests the journal was a FakeEventLog. Here it is PostgresEventLog, so one test goes
through the model code, the SQL of the adapter, the constraints and the triggers. Movement
(story UAVS-18) is still not implemented, therefore the navigator remains a stub.
"""
from decimal import Decimal
 
import pytest
from psycopg.errors import RaiseException
 
from tests.doubles import StubNavigator
from tests.helpers import AUCTION, rows, scalar
from uav_swarm.energy import Battery, EnergyManager, State
from uav_swarm.journal import PostgresEventLog
 
BASE, TARGET = (5.0, 5.0), (50.0, 5.0)
JOURNAL = ("SELECT e.step, e.event_type, e.battery_level FROM uav_event e JOIN uav u USING (uav_id)"
           " WHERE u.run_id = %s AND u.agent_no = %s ORDER BY e.event_id")
UAV_STATE = "SELECT battery_level, recharges, depleted FROM uav WHERE run_id = %s AND agent_no = %s"
 
 
@pytest.fixture
def run_id(db):
    return scalar(db, "CALL start_run(%s, %s, %s)", (AUCTION, 10, 5))
 
 
def make_manager(db, run_id, agent, level, navigator):
    return EnergyManager(agent, Battery(level), navigator, PostgresEventLog(db, run_id), base=BASE)
 
 
def test_return_and_charge_cycle_is_journaled(db, run_id):
    # TC-AG-07: (9; 5), 15 %, target (50; 5), base (5; 5)
    navigator = StubNavigator(start=(9.0, 5.0),
                              route=[((7.0, 5.0), 2.0), (BASE, 2.0), ((7.0, 5.0), 2.0)])
    manager = make_manager(db, run_id, 1, 15.0, navigator)
    manager.assign_target(TARGET)
    for step in range(1, 13):
        manager.step(step)
 
    assert manager.state is State.FLYING
    assert rows(db, JOURNAL, (run_id, 1)) == [
        (1, "low_battery", Decimal("15.00")), (2, "arrived_at_base", None), (11, "charged", None)]
    assert rows(db, UAV_STATE, (run_id, 1)) == [(Decimal("100.00"), 1, False)]
 
 
def test_depleted_battery_is_journaled(db, run_id):
    navigator = StubNavigator(start=(50.0, 50.0), route=[((50.0, 48.0), 2.0)])
    manager = make_manager(db, run_id, 2, 0.5, navigator)
    manager.assign_target(TARGET)
    manager.step(1)
 
    events = [event for _, event, _ in rows(db, JOURNAL, (run_id, 2))]
    assert events == ["low_battery", "battery_depleted"]
    assert rows(db, UAV_STATE, (run_id, 2)) == [(Decimal("0.00"), 0, True)]
    assert rows(db, UAV_STATE, (run_id, 1)) == [(Decimal("100.00"), 0, False)]    # others untouched
 
 
def test_event_of_an_unregistered_agent_is_an_error(db, run_id):
    log = PostgresEventLog(db, run_id)
    with pytest.raises(LookupError, match=f"agent 9 is not registered in run {run_id}"):
        log.record("charged", agent=9, step=1)
 
 
def test_finished_run_rejects_events_from_the_model(db, run_id):
    manager = make_manager(db, run_id, 1, 19.0, StubNavigator(start=(50.0, 50.0)))
    manager.assign_target(TARGET)
    db.execute("CALL finish_run(%s, 5, 0)", (run_id,))
    with pytest.raises(RaiseException, match="run is finished, its journal is closed"):
        with db.transaction():
            manager.step(6)
    assert rows(db, JOURNAL, (run_id, 1)) == []
```

## 6. Результати тестування

Тести запускаються командою «python -m pytest» з каталогу роботи за запущеного Docker. Усі 103 тестів пройдено (лістинг 13, таблиця 6.1).

Лістинг 13 — Результат запуску тестів

```
============================= test session starts =============================
platform win32 -- Python 3.12.10, pytest-9.2.0, pluggy-1.7.0
cachedir: .pytest_cache
rootdir: University-Repository\Year-3\Semester-1\SoftwareEngineering\QA\PR6
configfile: pyproject.toml
testpaths: tests
collecting ... collected 103 items
 
tests/test_constraint_coverage.py::test_check_constraint_rejects_a_wrong_value[experiment_strategy_check] PASSED [  0%]
tests/test_constraint_coverage.py::test_check_constraint_rejects_a_wrong_value[experiment_uav_count_check] PASSED [  1%]
tests/test_constraint_coverage.py::test_check_constraint_rejects_a_wrong_value[experiment_max_steps_check] PASSED [  2%]
tests/test_constraint_coverage.py::test_check_constraint_rejects_a_wrong_value[run_seed_check] PASSED [  3%]
tests/test_constraint_coverage.py::test_check_constraint_rejects_a_wrong_value[run_status_check] PASSED [  4%]
tests/test_constraint_coverage.py::test_check_constraint_rejects_a_wrong_value[run_steps_check] PASSED [  5%]
tests/test_constraint_coverage.py::test_check_constraint_rejects_a_wrong_value[run_targets_total_check] PASSED [  6%]
tests/test_constraint_coverage.py::test_check_constraint_rejects_a_wrong_value[run_targets_found_check] PASSED [  7%]
tests/test_constraint_coverage.py::test_check_constraint_rejects_a_wrong_value[run_found_le_total] PASSED [  8%]
tests/test_constraint_coverage.py::test_check_constraint_rejects_a_wrong_value[run_finished_at_set] PASSED [  9%]
tests/test_constraint_coverage.py::test_check_constraint_rejects_a_wrong_value[uav_agent_no_check] PASSED [ 10%]
tests/test_constraint_coverage.py::test_check_constraint_rejects_a_wrong_value[uav_battery_level_check] PASSED [ 11%]
tests/test_constraint_coverage.py::test_check_constraint_rejects_a_wrong_value[uav_recharges_check] PASSED [ 12%]
tests/test_constraint_coverage.py::test_check_constraint_rejects_a_wrong_value[uav_event_step_check] PASSED [ 13%]
tests/test_constraint_coverage.py::test_check_constraint_rejects_a_wrong_value[uav_event_event_type_check] PASSED [ 14%]
tests/test_constraint_coverage.py::test_check_constraint_rejects_a_wrong_value[uav_event_battery_level_check] PASSED [ 15%]
tests/test_constraint_coverage.py::test_check_constraint_rejects_a_wrong_value[uav_event_low_battery_level] PASSED [ 16%]
tests/test_constraint_coverage.py::test_foreign_key_rejects_an_unknown_master_row[run_experiment_id_fkey] PASSED [ 17%]
tests/test_constraint_coverage.py::test_foreign_key_rejects_an_unknown_master_row[uav_run_id_fkey] PASSED [ 18%]
tests/test_constraint_coverage.py::test_foreign_key_rejects_an_unknown_master_row[uav_event_uav_id_fkey] PASSED [ 19%]
tests/test_constraint_coverage.py::test_every_constraint_has_a_negative_test[check] PASSED [ 20%]
tests/test_constraint_coverage.py::test_every_constraint_has_a_negative_test[fkey] PASSED [ 21%]
tests/test_constraints.py::test_known_strategies_are_accepted[auction] PASSED [ 22%]
tests/test_constraints.py::test_known_strategies_are_accepted[greedy] PASSED [ 23%]
tests/test_constraints.py::test_unknown_strategy_is_rejected PASSED      [ 24%]
tests/test_constraints.py::test_uav_count_boundaries_are_accepted[1] PASSED [ 25%]
tests/test_constraints.py::test_uav_count_boundaries_are_accepted[50] PASSED [ 26%]
tests/test_constraints.py::test_uav_count_outside_the_range_is_rejected[0] PASSED [ 27%]
tests/test_constraints.py::test_uav_count_outside_the_range_is_rejected[51] PASSED [ 28%]
tests/test_constraints.py::test_experiment_name_is_unique PASSED         [ 29%]
tests/test_constraints.py::test_experiment_name_is_required PASSED       [ 30%]
tests/test_constraints.py::test_seed_is_unique_within_an_experiment PASSED [ 31%]
tests/test_constraints.py::test_same_seed_is_allowed_in_another_experiment PASSED [ 32%]
tests/test_constraints.py::test_run_requires_an_existing_experiment PASSED [ 33%]
tests/test_constraints.py::test_found_targets_cannot_exceed_the_total[5-True] PASSED [ 33%]
tests/test_constraints.py::test_found_targets_cannot_exceed_the_total[6-False] PASSED [ 34%]
tests/test_constraints.py::test_battery_level_boundaries_are_accepted[level0] PASSED [ 35%]
tests/test_constraints.py::test_battery_level_boundaries_are_accepted[level1] PASSED [ 36%]
tests/test_constraints.py::test_battery_level_outside_0_100_is_rejected[level0] PASSED [ 37%]
tests/test_constraints.py::test_battery_level_outside_0_100_is_rejected[level1] PASSED [ 38%]
tests/test_constraints.py::test_agent_number_is_unique_within_a_run PASSED [ 39%]
tests/test_constraints.py::test_unknown_event_type_is_rejected PASSED    [ 40%]
tests/test_constraints.py::test_steps_are_numbered_from_one[1-True] PASSED [ 41%]
tests/test_constraints.py::test_steps_are_numbered_from_one[0-False] PASSED [ 42%]
tests/test_constraints.py::test_low_battery_event_requires_the_level PASSED [ 43%]
tests/test_constraints.py::test_experiment_with_runs_cannot_be_deleted PASSED [ 44%]
tests/test_constraints.py::test_deleting_a_run_removes_its_uavs_and_events PASSED [ 45%]
tests/test_energy_journal.py::test_return_and_charge_cycle_is_journaled PASSED [ 46%]
tests/test_energy_journal.py::test_depleted_battery_is_journaled PASSED  [ 47%]
tests/test_energy_journal.py::test_event_of_an_unregistered_agent_is_an_error PASSED [ 48%]
tests/test_energy_journal.py::test_finished_run_rejects_events_from_the_model PASSED [ 49%]
tests/test_functions.py::test_success_rate_of_the_seed_runs[1-100.00] PASSED [ 50%]
tests/test_functions.py::test_success_rate_of_the_seed_runs[2-80.00] PASSED [ 51%]
tests/test_functions.py::test_success_rate_of_the_seed_runs[3-60.00] PASSED [ 52%]
tests/test_functions.py::test_success_rate_of_the_seed_runs[4-0.00] PASSED [ 53%]
tests/test_functions.py::test_success_rate_is_rounded_to_two_digits PASSED [ 54%]
tests/test_functions.py::test_success_rate_of_an_unknown_run_is_an_error PASSED [ 55%]
tests/test_functions.py::test_summary_compares_the_strategies PASSED     [ 56%]
tests/test_functions.py::test_summary_counts_finished_runs_only[running] PASSED [ 57%]
tests/test_functions.py::test_summary_counts_finished_runs_only[failed] PASSED [ 58%]
tests/test_functions.py::test_summary_includes_a_run_once_it_is_finished PASSED [ 59%]
tests/test_functions.py::test_summary_is_empty_without_finished_runs PASSED [ 60%]
tests/test_procedures.py::test_start_run_creates_the_run_and_its_uavs PASSED [ 61%]
tests/test_procedures.py::test_start_run_for_an_unknown_experiment_is_an_error PASSED [ 62%]
tests/test_procedures.py::test_start_run_with_a_repeated_seed_creates_nothing PASSED [ 63%]
tests/test_procedures.py::test_start_run_requires_at_least_one_target PASSED [ 64%]
tests/test_procedures.py::test_finish_run_stores_the_result PASSED       [ 65%]
tests/test_procedures.py::test_finish_run_checks_the_step_limit[200-True] PASSED [ 66%]
tests/test_procedures.py::test_finish_run_checks_the_step_limit[201-False] PASSED [ 66%]
tests/test_procedures.py::test_finish_run_with_too_many_found_targets_changes_nothing PASSED [ 67%]
tests/test_procedures.py::test_finish_run_for_an_unknown_run_is_an_error PASSED [ 68%]
tests/test_procedures.py::test_run_cannot_be_finished_twice PASSED       [ 69%]
tests/test_procedures.py::test_whole_life_cycle_of_a_run PASSED          [ 70%]
tests/test_schema.py::test_database_contains_the_four_tables PASSED      [ 71%]
tests/test_schema.py::test_fields_have_expected_types_and_nullability[experiment] PASSED [ 72%]
tests/test_schema.py::test_fields_have_expected_types_and_nullability[run] PASSED [ 73%]
tests/test_schema.py::test_fields_have_expected_types_and_nullability[uav] PASSED [ 74%]
tests/test_schema.py::test_fields_have_expected_types_and_nullability[uav_event] PASSED [ 75%]
tests/test_schema.py::test_every_table_has_a_single_column_primary_key PASSED [ 76%]
tests/test_schema.py::test_tables_form_the_master_detail_chain PASSED    [ 77%]
tests/test_schema.py::test_functions_procedures_and_triggers_are_installed PASSED [ 78%]
tests/test_schema.py::test_new_rows_get_default_values PASSED            [ 79%]
tests/test_schema.py::test_seed_data_is_loaded PASSED                    [ 80%]
tests/test_triggers.py::test_closing_a_run_sets_the_finish_time[finished] PASSED [ 81%]
tests/test_triggers.py::test_closing_a_run_sets_the_finish_time[failed] PASSED [ 82%]
tests/test_triggers.py::test_running_run_can_be_updated PASSED           [ 83%]
tests/test_triggers.py::test_finished_run_cannot_be_changed[steps = 1] PASSED [ 84%]
tests/test_triggers.py::test_finished_run_cannot_be_changed[targets_found = 0] PASSED [ 85%]
tests/test_triggers.py::test_finished_run_cannot_be_changed[status = 'running'] PASSED [ 86%]
tests/test_triggers.py::test_run_cannot_exceed_its_uav_limit PASSED      [ 87%]
tests/test_triggers.py::test_uav_can_be_replaced_within_the_limit PASSED [ 88%]
tests/test_triggers.py::test_closed_run_rejects_new_events PASSED        [ 89%]
tests/test_triggers.py::test_event_step_is_limited_by_the_experiment[200-True] PASSED [ 90%]
tests/test_triggers.py::test_event_step_is_limited_by_the_experiment[201-False] PASSED [ 91%]
tests/test_triggers.py::test_events_cannot_go_back_in_time PASSED        [ 92%]
tests/test_triggers.py::test_journals_of_different_uavs_are_independent PASSED [ 93%]
tests/test_triggers.py::test_stored_event_updates_its_uav[low_battery-level0-expected0] PASSED [ 94%]
tests/test_triggers.py::test_stored_event_updates_its_uav[charged-None-expected1] PASSED [ 95%]
tests/test_triggers.py::test_stored_event_updates_its_uav[battery_depleted-None-expected2] PASSED [ 96%]
tests/test_triggers.py::test_stored_event_updates_its_uav[arrived_at_base-None-expected3] PASSED [ 97%]
tests/test_triggers.py::test_stored_event_updates_its_uav[target_reached-None-expected4] PASSED [ 98%]
tests/test_triggers.py::test_event_changes_only_its_own_uav PASSED       [ 99%]
tests/test_triggers.py::test_recharges_are_counted PASSED                [100%]
 
============================= 103 passed in 4.41s =============================
```

Таблиця 6.1 — Підсумок тестування

| Показник | Значення |
|---|---|
| Тестів виконано / пройдено | 103 / 103 |
| Тести бази даних (структура, обмеження, тригери, функції, процедури) | 99 |
| Інтеграційні тести модуля енергії з базою | 4 |
| Навмисних дефектів виявлено тестами | 12 з 12 |

### 6.1. Перевірка чутливості тестів

Те, що тести проходять на правильному скрипті, ще не доводить, що вони помітять помилку. Тому в SQL-скрипт по черзі внесено 12 навмисних дефектів: зсув межі на одиницю, прибране обмеження, змінену умову тригера. Після кожного дефекту тести запускалися заново. Усі дефекти виявлено (таблиця 6.2).

Таблиця 6.2 — Навмисні дефекти та тести, що їх виявили

| № | Навмисний дефект | Тести, що його виявили |
|---|---|---|
| 1 | У серії дозволено 0 БПЛА | test_uav_count_outside_the_range_is_rejected |
| 2 | Seed може повторюватися в межах серії | test_seed_is_unique_within_an_experiment<br>test_start_run_with_a_repeated_seed_creates_nothing |
| 3 | БПЛА не видаляються разом із запуском | test_deleting_a_run_removes_its_uavs_and_events<br>test_summary_is_empty_without_finished_runs<br>test_tables_form_the_master_detail_chain |
| 4 | Приймається від'ємний заряд БПЛА | test_battery_level_outside_0_100_is_rejected |
| 5 | Успішність рахується цілочисельним діленням | test_success_rate_is_rounded_to_two_digits |
| 6 | Зведена таблиця враховує аварійні запуски | test_summary_counts_finished_runs_only |
| 7 | Завершений запуск можна змінити | test_finished_run_cannot_be_changed<br>test_run_cannot_be_finished_twice |
| 8 | Приймається один БПЛА понад ліміт | test_run_cannot_exceed_its_uav_limit |
| 9 | Відхиляються дві події на одному кроці | test_depleted_battery_is_journaled<br>test_events_cannot_go_back_in_time |
| 10 | Відхиляється подія на останньому дозволеному кроці | test_event_step_is_limited_by_the_experiment |
| 11 | Зарядка не відновлює рівень заряду | test_return_and_charge_cycle_is_journaled<br>test_stored_event_updates_its_uav<br>test_whole_life_cycle_of_a_run |
| 12 | Запуск можна завершити на крок пізніше ліміту | test_finish_run_checks_the_step_limit |

Перший прогін цієї перевірки виявив дефект у самих тестах. Коли оператор, який база мала відхилити, виконувався успішно, блок transaction() драйвера виявлявся зовнішньою транзакцією і фіксував зміни. Дані потрапляли в наступні тести, і через один дефект падало 11 тестів замість одного. Фікстуру db виправлено: тест завжди працює всередині транзакції з примусовим відкатом (force_rollback), і тепер кожен дефект виявляють лише тести відповідного правила.

Ще один дефект знайдено під час розробки тесту на подію low_battery без рівня заряду. У першій версії скрипта стан БПЛА оновлював тригер BEFORE INSERT, тому подія low_battery без рівня заряду відхилялася помилкою NOT NULL таблиці uav, а не власним обмеженням події. Тригер розділено на два: uav_event_guard перевіряє правила до вставки, uav_event_apply оновлює БПЛА після неї.

Дефект № 9 виявив також інтеграційний тест: модуль енергії записує дві події на одному кроці (low_battery і battery_depleted), тому правило журналу дозволяє однакові номери кроків і забороняє лише менші.

### 6.2. Зміни після перевірки

Зауваження викладача (08.12.2026): не всі обмеження CHECK та FOREIGN KEY мають негативні тести. Без негативного тесту лишалися дев'ять обмежень CHECK (зокрема max_steps, seed, status, steps, recharges, agent_no) і зовнішні ключі таблиць uav та uav_event.

Додано файл test_constraint_coverage.py (лістинг 14). Для кожного з 17 обмежень CHECK і 3 зовнішніх ключів він виконує оператор, що порушує лише це обмеження, і звіряє назву обмеження в помилці. Окремий тест порівнює перелік перевірених обмежень із системним каталогом pg_constraint: якщо в схемі з'явиться обмеження без негативного тесту, набір не пройде.

Лістинг 14 — Негативні тести всіх обмежень (tests/test_constraint_coverage.py)

```
"""A negative test for every CHECK and FOREIGN KEY constraint of the database.
 
The statement of each constraint breaks only that constraint. The last test compares the list
with the system catalogue, so a new constraint without a negative test fails the suite.
"""
import pytest
from psycopg.errors import CheckViolation, ForeignKeyViolation
 
from tests.helpers import RUN_OPEN, UAV_OPEN, rejects, rows
 
EXPERIMENT = "INSERT INTO experiment (name, strategy, uav_count, max_steps) VALUES ('нова', {})"
RUN = f"UPDATE run SET {{}} WHERE run_id = {RUN_OPEN}"
UAV = f"UPDATE uav SET {{}} WHERE uav_id = {UAV_OPEN}"
EVENT = "INSERT INTO uav_event (uav_id, step, event_type, battery_level) VALUES ({})"
 
CHECKS = {
    "experiment_strategy_check": EXPERIMENT.format("'random', 3, 100"),
    "experiment_uav_count_check": EXPERIMENT.format("'auction', 51, 100"),
    "experiment_max_steps_check": EXPERIMENT.format("'auction', 3, 0"),
    "run_seed_check": RUN.format("seed = -1"),
    "run_status_check": RUN.format("status = 'paused'"),
    "run_steps_check": RUN.format("steps = -1"),
    "run_targets_total_check": RUN.format("targets_total = 0"),
    "run_targets_found_check": RUN.format("targets_found = -1"),
    "run_found_le_total": RUN.format("targets_found = 6"),
    "run_finished_at_set": RUN.format("finished_at = now()"),
    "uav_agent_no_check": UAV.format("agent_no = 0"),
    "uav_battery_level_check": UAV.format("battery_level = 100.01"),
    "uav_recharges_check": UAV.format("recharges = -1"),
    "uav_event_step_check": EVENT.format(f"{UAV_OPEN}, 0, 'charged', NULL"),
    "uav_event_event_type_check": EVENT.format(f"{UAV_OPEN}, 5, 'landed', NULL"),
    "uav_event_battery_level_check": EVENT.format(f"{UAV_OPEN}, 5, 'charged', 100.01"),
    "uav_event_low_battery_level": EVENT.format(f"{UAV_OPEN}, 5, 'low_battery', NULL"),
}
FOREIGN_KEYS = {
    "run_experiment_id_fkey": "INSERT INTO run (experiment_id, seed, targets_total) VALUES (999, 1, 5)",
    "uav_run_id_fkey": "INSERT INTO uav (run_id, agent_no) VALUES (999, 1)",
    "uav_event_uav_id_fkey": EVENT.format("999, 5, 'charged', NULL"),
}
 
 
@pytest.mark.parametrize("constraint", CHECKS)
def test_check_constraint_rejects_a_wrong_value(db, constraint):
    assert rejects(db, CheckViolation, CHECKS[constraint]).constraint_name == constraint
 
 
@pytest.mark.parametrize("constraint", FOREIGN_KEYS)
def test_foreign_key_rejects_an_unknown_master_row(db, constraint):
    assert rejects(db, ForeignKeyViolation, FOREIGN_KEYS[constraint]).constraint_name == constraint
 
 
@pytest.mark.parametrize("kind, tested", [("c", CHECKS), ("f", FOREIGN_KEYS)], ids=["check", "fkey"])
def test_every_constraint_has_a_negative_test(db, kind, tested):
    declared = rows(db, "SELECT conname FROM pg_constraint"
                        " WHERE contype = %s AND connamespace = 'public'::regnamespace", (kind,))
    assert {name for (name,) in declared} == set(tested)
```

## Висновки

Для бази даних результатів експериментів моделі рою БПЛА підготовлено SQL-скрипт створення та наповнення і протестовано її компоненти: чотири таблиці з трьома зв'язками master-detail поспіль, поля та їх обмеження, чотири тригери, дві функції та дві збережені процедури. Тести написано на pytest і виконано на справжньому PostgreSQL 17 у контейнері Testcontainers; усі 103 тестів пройдено.

Модуль керування енергією з практичної роботи № 5 інтегровано з базою через журнал PostgresEventLog і перевірено чотирма інтеграційними тестами: події моделі проходять обмеження і тригери бази та змінюють стан БПЛА.

Перевірка чутливості показала, що тести виявляють усі 12 навмисно внесених дефектів. Вона ж допомогла знайти й усунути помилку ізоляції тестів: відкат транзакції після кожного тесту має бути безумовним, інакше одна помилка маскується під кілька.
