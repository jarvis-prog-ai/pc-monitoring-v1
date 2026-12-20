# ActivityPulse

A lightweight, **local-first, time-based user activity monitor** written in pure Python. It periodically samples your active window and idle state, stores logs in a local SQLite database, and generates scheduled reports in the terminal as well as **HTML, Markdown, JSON, and CSV**.

- **Zero required dependencies** (standard library only)
- **Privacy-first:** 100% local SQLite storage, no telemetry or cloud uploads
- **Cross-platform:** Windows, macOS, and Linux support (with graceful fallbacks)
- **Configurable:** Customize sampling intervals, idle thresholds, and app categories in `config.json`

## Quick Start

```bash
# 1. Run a quick demo with sample data and generate a dark-mode HTML report
python main.py demo

# 2. Start live time-based monitoring (samples every 10s, auto-reports every 30m)
python main.py monitor

# 3. Custom intervals (sample every 5s, auto-report every 15m, export Markdown)
python main.py monitor --interval 5 --report-every 15 --format md

# 4. Generate a report on demand
python main.py report --period today --export --format html
python main.py report --period week --export --format csv
```

## Project Structure

```text
activity-pulse/
├── activity_pulse/
│   ├── __init__.py
│   ├── cli.py         # CLI commands: monitor, report, demo
│   ├── config.py      # config.json loader
│   ├── reporter.py    # Terminal, HTML, Markdown, JSON, CSV generators
│   ├── storage.py     # SQLite persistence layer
│   └── tracker.py     # Active window & idle-time detection
├── tests/
│   └── test_activity_pulse.py
├── config.json        # Customizable intervals & categories
├── main.py            # Entry point
├── requirements.txt   # Optional enhancements
├── LICENSE
└── README.md
```

## Running Tests

```bash
python -m unittest discover -s tests
```

## License

MIT License
