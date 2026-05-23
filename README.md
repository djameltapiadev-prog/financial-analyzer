# Financial Analyzer

AI-powered financial analyzer for small businesses. Takes a CSV of company transactions, categorizes expenses with Google Gemini, and produces an interactive dashboard plus an executive advisory report with cost-cutting recommendations.

Built as a reusable pattern for any "ingest data + AI classify + analyze + advise" workflow. The same architecture can be repointed at customer support tickets, sales pipelines, inventory data, or any structured business data that needs categorization plus strategic recommendations.

## Features

- **Automatic expense categorization** — Google Gemini reads each transaction's free-form description and assigns one of 14 standardized categories (Personal, Software, Marketing, Travel, etc.)
- **Resilient batching with retries** — exponential backoff on API errors and rate limits, plus graceful handling of partial responses
- **Interactive dashboard** — Plotly-powered HTML dashboard with P&L over time, profit per month, expense breakdown by category, and top clients chart
- **AI executive report** — generates a CEO-level advisory report in Spanish with diagnosis, top areas to cut, growth opportunities, profitable vs draining sectors, and immediate action recommendations
- **Synthetic data generator** — produces 12 months of realistic transactions for a Spanish marketing agency to demo the pipeline end-to-end
- **Free tier compatible** — runs on Google Gemini's free API tier; no credit card required

## How it works

```
┌─────────────┐   ┌───────────────┐   ┌─────────────┐   ┌──────────────┐
│   CSV of    │──▶│  Gemini AI    │──▶│  Pandas     │──▶│  Dashboard   │
│ transactions│   │  categorizes  │   │  analytics  │   │  + report    │
└─────────────┘   └───────────────┘   └─────────────┘   └──────────────┘
                                            │
                                            ▼
                                     ┌─────────────┐
                                     │  Gemini AI  │
                                     │  insights & │
                                     │ advisory    │
                                     └─────────────┘
```

## Setup

1. Clone the repository:
   ```bash
   git clone https://github.com/djameltapiadev-prog/financial-analyzer.git
   cd financial-analyzer
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Get a free Gemini API key at [Google AI Studio](https://aistudio.google.com/).
4. Copy the example env file and fill in your key:
   ```bash
   cp .env.example .env
   ```
5. (Optional) Generate one year of synthetic transactions:
   ```bash
   python generate_data.py
   ```

## Usage

Process a CSV of transactions and generate the dashboard + executive report:

```bash
python analyzer.py
```

Custom paths:

```bash
python analyzer.py path/to/transactions.csv \
    --dashboard reports/dashboard.html \
    --report reports/exec_report.html
```

Skip the AI step (re-render using already-categorized data):

```bash
python analyzer.py --skip-ai
```

## Input format

The CSV should have these columns:

| Column | Type | Description |
|---|---|---|
| `fecha` | string (YYYY-MM-DD) | Transaction date |
| `concepto` | string | Free-form description |
| `tipo` | string | `Ingreso` or `Gasto` |
| `categoria` | string (optional) | If empty, AI fills it |
| `importe` | number | Positive for income, negative for expenses |

## Project structure

```
financial-analyzer/
├── analyzer.py              # CLI entry point
├── generate_data.py         # creates synthetic Spanish company data
├── lib/
│   ├── categorizer.py       # Gemini-based expense categorization
│   ├── analyzer.py          # pandas-based financial analysis
│   └── report_generator.py  # Plotly dashboard + HTML report
├── data/                    # transactions CSV input
├── output/                  # dashboard + report output (gitignored)
├── requirements.txt
└── .env.example
```

## Adapting this to other use cases

The categorization + analysis + advisory pattern works on any structured business data:

- **Customer support tickets** → categorize by issue type, identify recurring problems
- **Sales pipeline** → categorize leads by stage/quality, recommend focus
- **Inventory data** → categorize by velocity, identify slow movers
- **HR data** → categorize attrition reasons, recommend retention actions

To adapt: replace the `CATEGORIES` list and the prompts in `lib/categorizer.py` and `lib/analyzer.py`. The dashboard and report templates accept any pandas DataFrame.

## Tech stack

- Python 3.10+
- [google-genai](https://github.com/googleapis/python-genai)
- [pandas](https://pandas.pydata.org/) for analytics
- [Plotly](https://plotly.com/python/) for interactive dashboards
- [Typer](https://typer.tiangolo.com/) + [Rich](https://rich.readthedocs.io/) for CLI

## License

MIT
