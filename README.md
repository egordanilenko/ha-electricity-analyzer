# Energy Analyzer

## RU

Инструмент для анализа потребления электроэнергии на основе данных, экспортированных из Home Assistant. Позволяет определить типичный профиль потребления дома и выявить аномалии — дни и часы, когда потребление выходило за пределы нормы.

### Как это работает

1. Вы экспортируете историю показаний счётчика электроэнергии из Home Assistant в CSV-файл.
2. Выбираете «нормальный» период (дни, когда потребление было типичным) и генерируете конфигурацию — скрипт рассчитает почасовые и суточные пороги (mean +/- 2 std).
3. Запускаете анализ — скрипт сравнивает каждый час и каждый день с порогами и выводит отчёт.

### Формат CSV

CSV-файл из Home Assistant должен содержать колонки:

```
entity_id,state,last_changed
sensor.power_meter_energy,3553.89,2025-12-31T21:00:00.000Z
sensor.power_meter_energy,3554.28,2025-12-31T22:00:00.000Z
...
```

- `state` — накопительные показания счётчика в kWh
- `last_changed` — метка времени в ISO 8601

### Требования

- Python 3.8+
- Зависимости устанавливаются автоматически при запуске через `run.sh`

### Использование

#### 1. Генерация конфигурации

Выберите период, когда потребление было «нормальным», и сгенерируйте `config.json`:

```bash
./run.sh history.csv --generate-config --from 2026-01-01 --to 2026-01-20
```

Это создаст `config.json` с почасовыми и суточными порогами типичного потребления.

#### 2. Анализ всей истории

```bash
./run.sh history.csv
```

#### 3. Анализ за конкретный период

```bash
./run.sh history.csv --from 2026-01-25 --to 2026-02-05
```

Оба аргумента `--from` и `--to` опциональны — можно указать только один из них.

### Что выводит отчёт

- Сводка по референсному периоду и почасовые пороги
- Таблица по дням: потребление, количество типичных и нетипичных часов, статус дня
- Список нетипичных дней с указанием отклонения
- Сумма нетипичного потребления с разбивкой на ночь (23:00–06:59) и день (07:00–22:59)

### Файлы

| Файл | Описание |
|---|---|
| `run.sh` | Точка входа: создаёт venv, ставит зависимости, запускает анализ |
| `analyze.py` | Скрипт анализа |
| `config.json` | Пороги типичного потребления (генерируется автоматически) |
| `requirements.txt` | Python-зависимости |

---

## EN

A tool for analyzing electricity consumption based on data exported from Home Assistant. It establishes a typical consumption profile for your home and detects anomalies — days and hours when consumption exceeded normal thresholds.

### How it works

1. Export the energy meter history from Home Assistant as a CSV file.
2. Choose a "normal" reference period (days when consumption was typical) and generate the configuration — the script calculates hourly and daily thresholds (mean +/- 2 std).
3. Run the analysis — the script compares every hour and every day against the thresholds and outputs a report.

### CSV format

The CSV file from Home Assistant should contain the following columns:

```
entity_id,state,last_changed
sensor.power_meter_energy,3553.89,2025-12-31T21:00:00.000Z
sensor.power_meter_energy,3554.28,2025-12-31T22:00:00.000Z
...
```

- `state` — cumulative meter readings in kWh
- `last_changed` — timestamp in ISO 8601

### Requirements

- Python 3.8+
- Dependencies are installed automatically when using `run.sh`

### Usage

#### 1. Generate configuration

Choose a period when consumption was "normal" and generate `config.json`:

```bash
./run.sh history.csv --generate-config --from 2026-01-01 --to 2026-01-20
```

This creates `config.json` with hourly and daily typical consumption thresholds.

#### 2. Analyze full history

```bash
./run.sh history.csv
```

#### 3. Analyze a specific date range

```bash
./run.sh history.csv --from 2026-01-25 --to 2026-02-05
```

Both `--from` and `--to` are optional — you can specify just one.

### Report output

- Reference period summary and hourly thresholds
- Daily table: consumption, typical/atypical hours count, day status
- List of atypical days with deviation direction
- Total atypical consumption split by night (23:00–06:59) and day (07:00–22:59)

### Files

| File | Description |
|---|---|
| `run.sh` | Entry point: creates venv, installs dependencies, runs analysis |
| `analyze.py` | Analysis script |
| `config.json` | Typical consumption thresholds (auto-generated) |
| `requirements.txt` | Python dependencies |
