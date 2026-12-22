# University Repository

Навчальні роботи з [КПІ ім. Ігоря Сікорського](https://kpi.ua/): лабораторні,
практичні, комп'ютерні практикуми та РГР, упорядковані за роками й семестрами.

*Coursework from Igor Sikorsky Kyiv Polytechnic Institute: tasks and answers by year and semester.*

> [!NOTE]
> Роботи викладено як портфоліо. Не здавайте їх як власні: це порушення академічної доброчесності.

## Зміст

| Рік · сем. | Дисципліна | Стек | Роботи |
|:---:|:---|:---|:---|
| 1 · 1 | [ООП](#ооп) | C, C++ | ЛР1–ЛР14, СР |
| 1 · 1–2 | [Кросплатформне програмування](#кросплатформне-програмування) | Java | ЛР, РГР, ДЗ1–ДЗ7 |
| 2 · 2 | [АСПЗ](#аспз) | C, Linux | ЛР1–ЛР11 |
| 2 · 2 | [Основи веб-програмування](#основи-веб-програмування) | HTML, CSS, JS, Node.js | ПР1–ПР6 |
| 2 · 2 | [ООА та конструювання ПС](#ооа-та-конструювання-пс) | C#, .NET | ЛР1–ЛР4 |
| 3 · 1 | [Основи розробки трансляторів](#основи-розробки-трансляторів) | Python, ANTLR4, CIL | РГР1, КП1–КП6 |
| 3 · 1 | [Технології DevOps](#технології-devops) | Docker, Terraform, GitHub Actions | ЛР1–ЛР2 |
| 3 · 1 | [Якість та тестування ПЗ](#якість-та-тестування-пз) | Jira, Python, SQL, Postman, JMeter | ПР1–ПР9 |

---

## Рік 1 · 2024–2025

### ООП

Об'єктно-орієнтоване програмування · **C, C++** · семестр 1

| Роботи | Папка |
|:---|:---|
| ЛР1–ЛР14 (C++) | [OOP/Cpp/LR](Year-1/Semester-1/OOP/Cpp/LR) |
| Самостійна робота (C++) | [OOP/Cpp/IW](Year-1/Semester-1/OOP/Cpp/IW) |
| ЛР1, ЛР12–ЛР14 (C) | [OOP/C/LR](Year-1/Semester-1/OOP/C/LR) |

### Кросплатформне програмування

**Java** · семестри 1–2

| Роботи | Папка |
|:---|:---|
| ЛР1–ЛР4, РГР (семестр 1) | [Semester-1/CrossplatformProgramming](Year-1/Semester-1/CrossplatformProgramming) |
| ЛР1–ЛР4, ДЗ1–ДЗ7 (семестр 2) | [Semester-2/CrossplatformProgramming](Year-1/Semester-2/CrossplatformProgramming) |

---

## Рік 2 · 2025–2026

### АСПЗ

Архітектура системного програмного забезпечення · **C, Linux** · семестр 2.
У кожній ЛР є `README.md` зі скріншотами та `Makefile` (`make` у папці ЛР збирає всі задачі).

| ЛР | Тема |
|:---|:---|
| [ЛР1](Year-2/Semester-2/SSA/LR/LR1) | Основи C у Linux: компілятори, бібліотеки, збирання |
| [ЛР2](Year-2/Semester-2/SSA/LR/LR2) | Структура ELF і сегменти пам'яті процесу |
| [ЛР3](Year-2/Semester-2/SSA/LR/LR3) | Обмеження ресурсів процесів |
| [ЛР4](Year-2/Semester-2/SSA/LR/LR4) | Динамічне виділення пам'яті |
| [ЛР5](Year-2/Semester-2/SSA/LR/LR5) | Типові помилки роботи з пам'яттю |
| [ЛР6](Year-2/Semester-2/SSA/LR/LR6) | Налагодження пам'яті, власний простий налагоджувач |
| [ЛР7](Year-2/Semester-2/SSA/LR/LR7) | Процеси й файлова система |
| [ЛР8](Year-2/Semester-2/SSA/LR/LR8) | Системні виклики: файли, `fork()`, `lseek()` |
| [ЛР9](Year-2/Semester-2/SSA/LR/LR9) | Користувачі, групи, права доступу |
| [ЛР10](Year-2/Semester-2/SSA/LR/LR10) | Процеси: `fork()`, `exec*()`, `wait()` |
| [ЛР11](Year-2/Semester-2/SSA/LR/LR11) | POSIX-сигнали |

### Основи веб-програмування

**HTML, CSS, JavaScript, Node.js** · семестр 2.
ПР3–ПР6 запускаються командами `npm install` і `npm start`.

| ПР | Тема |
|:---|:---|
| [ПР1](Year-2/Semester-2/Web/PR/PR1) | HTML та CSS |
| [ПР2](Year-2/Semester-2/Web/PR/PR2) | JavaScript: динамічний контент |
| [ПР3](Year-2/Semester-2/Web/PR/PR3) | HTML-форми та серверна обробка (Express) |
| [ПР4](Year-2/Semester-2/Web/PR/PR4) | REST API (Express) |
| [ПР5](Year-2/Semester-2/Web/PR/PR5) | Моніторинг у реальному часі (REST + WebSocket) |
| [ПР6](Year-2/Semester-2/Web/PR/PR6) | Захищений портал: автентифікація, ролі, CSRF |

### ООА та конструювання ПС

Об'єктно-орієнтований аналіз та конструювання програмних систем · **C#, .NET** · семестр 2.
Кожне завдання — окремий проєкт: `dotnet run --project <папка завдання>`.

| ЛР | Тема |
|:---|:---|
| [ЛР1](Year-2/Semester-2/OOA/LR/LR1) | Принципи SOLID |
| [ЛР2](Year-2/Semester-2/OOA/LR/LR2) | Породжувальні патерни |
| [ЛР3](Year-2/Semester-2/OOA/LR/LR3) | Структурні патерни |
| [ЛР4](Year-2/Semester-2/OOA/LR/LR4) | Поведінкові патерни |

---

## Рік 3 · 2026–2027

### Основи розробки трансляторів

**Python** · семестр 1. Спільна мова **Krok** (мова-прототип — Go), від специфікації до трансляції.
Щоб виконати код КП4, потрібна стекова машина `PSM.py` з матеріалів курсу.

| Робота | Тема |
|:---|:---|
| [РГР1](Year-3/Semester-1/Compilers/RGR/RGR1) | Специфікація мови Krok: граматика (РБНФ), діаграми Вірта, приклади |
| [КП1](Year-3/Semester-1/Compilers/KP/KP1) | Лексичний аналізатор |
| [КП2](Year-3/Semester-1/Compilers/KP/KP2) | Синтаксичний аналізатор |
| [КП3](Year-3/Semester-1/Compilers/KP/KP3) | Семантичний аналізатор |
| [КП4](Year-3/Semester-1/Compilers/KP/KP4) | Трансляція у ПОЛІЗ для стекової машини PSM |
| [КП5](Year-3/Semester-1/Compilers/KP/KP5) | Трансляція у CIL для CLR |
| [КП6](Year-3/Semester-1/Compilers/KP/KP6) | Транслятор засобами ANTLR4 |

### Технології DevOps

**Git, Docker, Terraform, GitHub Actions** · семестр 1. Опис і команди запуску — у
[README лабораторних](Year-3/Semester-1/DevOps/README.md).

| ЛР | Тема |
|:---|:---|
| [ЛР1](Year-3/Semester-1/DevOps) | Git (конфлікт злиття), Docker, Terraform, GitHub Actions |
| [ЛР2](Year-3/Semester-1/DevOps/lab2-docker) | Багатоетапний Docker-образ, Compose, публікація в GHCR |

### Якість та тестування ПЗ

Компоненти програмної інженерії, ч. 4 · **Jira, Python, pytest, SQL** · семестр 1.
Командний проєкт у Jira. Тести ПР5–ПР6: `pip install -r requirements-dev.txt`, потім `pytest`.

| ПР | Тема |
|:---|:---|
| [ПР1](Year-3/Semester-1/SoftwareEngineering/QA/PR1) | Система управління розробкою як інструмент управління якістю |
| [ПР2](Year-3/Semester-1/SoftwareEngineering/QA/PR2) | Тест-план |
| [ПР3](Year-3/Semester-1/SoftwareEngineering/QA/PR3) | Тест-кейси та чек-листи |
| [ПР4](Year-3/Semester-1/SoftwareEngineering/QA/PR4) | Звіт про дефект (Bug Report) |
| [ПР5](Year-3/Semester-1/SoftwareEngineering/QA/PR5) | Модульне тестування |
| [ПР6](Year-3/Semester-1/SoftwareEngineering/QA/PR6) | Інтеграційне тестування та тестування бази даних |
| [ПР7](Year-3/Semester-1/SoftwareEngineering/QA/PR7) | Тестування Web UI (Playwright) |
| [ПР8](Year-3/Semester-1/SoftwareEngineering/QA/PR8) | Тестування API вебсервісу (Postman) |
| [ПР9](Year-3/Semester-1/SoftwareEngineering/QA/PR9) | Нефункціональне тестування вебдодатку (JMeter) |

---

## Структура

```
University-Repository/
├── Year-1/
│   ├── Semester-1/
│   │   ├── OOP/                        C, C++
│   │   └── CrossplatformProgramming/   Java
│   └── Semester-2/
│       └── CrossplatformProgramming/   Java
├── Year-2/
│   ├── Semester-1/
│   └── Semester-2/
│       ├── SSA/LR/                     C, Linux
│       ├── Web/PR/                     HTML, CSS, JS, Node.js
│       └── OOA/LR/                     C#
├── Year-3/
│   ├── Semester-1/
│   │   ├── Compilers/                  Python
│   │   ├── DevOps/                     Docker, Terraform, CI
│   │   └── SoftwareEngineering/QA/     Jira, pytest, SQL
│   └── Semester-2/
└── Year-4/
```

Кожна робота — окрема папка (`LR1/`, `PR1/`, `KP1/` …): завдання в `README.md` і відповідь (код або текст).

## Скорочення

| Скорочення | Папка | Повна назва |
|:---:|:---:|:---|
| ЛР | `LR` | Лабораторна робота |
| ПР | `PR` | Практична робота |
| КП | `KP` | Комп'ютерний практикум |
| РГР | `RGR` | Розрахунково-графічна робота |
| ДЗ | `HW` | Домашнє завдання |
| СР | `IW` | Самостійна робота |

## Інші репозиторії

| Репозиторій | Що там |
|:---|:---|
| [Course-work](https://github.com/d3Par1/Course-work) | Курсова робота, 1 курс (C++) |
| [CourseworkBD](https://github.com/d3Par1/CourseworkBD) | Курсова робота з баз даних (Python) |
| [Coursework_Web](https://github.com/d3Par1/Coursework_Web) | Курсова з веб-програмування: менеджер особистих фінансів |
| [ssa-mini-project](https://github.com/d3Par1/ssa-mini-project) | Мініпроєкт з АСПЗ |
| [devops-lab1](https://github.com/d3Par1/devops-lab1) | Лабораторні з DevOps із робочим CI |

## Що сюди не потрапляє

Див. [.gitignore](.gitignore): скомпільовані файли, залежності (`node_modules/`, `.venv/`), налаштування IDE,
секрети (`.env`), звіти Word/PDF/Excel, локальні допоміжні скрипти та матеріали викладачів.
