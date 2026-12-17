# Business Metrics Analyzer 
 
Учебный проект по дисциплине «Проектирование и разработка бизнес
ориентированного программного обеспечения». 
 
## Бизнес-задача 
 
Расчёт и визуализация ключевых показателей эффективности (KPI) 
предприятия. 

## Используемые технологии
- Python (основной язык программирования)
- Pandas (библиотека для обработки и анализа данных)
- Git и GitHub (системы контроля версий)

## Инструкция по запуску
1. Клонируйте репозиторий: `git clone https://github.com/ravaaaa1/business-metrics-analyzer.git`
2. Перейдите в папку проекта: `cd business-metrics-analyzer`
3. Создайте и активируйте виртуальное окружение: `python -m venv .venv`
4. Установите зависимости: `pip install -r requirements.txt`
5. Запустите программу: `python main.py`

## Стек 
 - Python 3.10+ - pandas - matplotlib 
 
## Автор
Студент группы Б1123-38.03.05ба(1), ФИО Ровинский Роман Олегович.

## Планируемые метрики
- Выручка по месяцам
- Рентабельность (Profitability)

## База данных (ПЗ № 5)

[Схема, запуск, проверки и презентация](docs/database/README.md).

## Практическое занятие № 6

Работу выполнили Ровинский Роман Олегович и Корякин Никита Иванович, группа б1123-38.03.05ба(1).

[Защита и запуск](docs/services/defense.md) · [Презентация](docs/services/PZ06.pptx) · [Отчёт pytest](docs/services/pytest-coverage.txt)

[Открыть демонстрацию в Google Colab](https://colab.research.google.com/github/ravaaaa1/business-metrics-analyzer/blob/166a9920fb9a1a20030c528f1b5a44d38d4bae96/docs/services/PZ06-Colab.ipynb).

Пакетный импорт за месяц доступен через `POST /sales/import/{month}`. Повтор одного пакета с теми же внешними идентификаторами возвращает уже созданные продажи. Пример запроса и порядок демонстрации KPI приведены в сценарии защиты.

```mermaid
flowchart LR
  DB["База ПЗ № 5"] --> Common["pz6/common · задания 1–8"]
  Common --> A["А · Ровинский · Celery + Redis"]
  Common --> B["Б · Корякин (nik-auri) · BackgroundTasks"]
  A --> Integrated["feature/business-logic"]
  B --> Integrated
  Integrated --> PR["PR № 7 в main"]
```

[Общая ветка](https://github.com/ravaaaa1/business-metrics-analyzer/tree/pz6/common) · [Ветка Ровинского](https://github.com/ravaaaa1/business-metrics-analyzer/tree/pz6/a-rovinskiy-celery) · [Ветка Корякина](https://github.com/ravaaaa1/business-metrics-analyzer/tree/pz6/b-koryakin-backgroundtasks) · [Pull Request](https://github.com/ravaaaa1/business-metrics-analyzer/pull/7)

