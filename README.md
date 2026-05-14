# Coze AI Equity Research Copilot Financial API

This project is a deployable Python FastAPI backend for Coze workflows. It retrieves core financial data for selected Chinese A-share baijiu companies using AKShare as the primary data source.

## Supported Companies

| Symbol | English name | Chinese name |
| --- | --- | --- |
| 600519 | Kweichow Moutai | 贵州茅台 |
| 000858 | Wuliangye Yibin | 五粮液 |
| 000568 | Luzhou Laojiao | 泸州老窖 |
| 600809 | Shanxi Xinghuacun Fen Wine Factory | 山西汾酒 |
| 002304 | Jiangsu Yanghe Brewery | 洋河股份 |

## API Endpoints

### Health Check

```http
GET /
```

Example response:

```json
{
  "status": "ok",
  "service": "Coze AI Equity Research Copilot Financial API"
}
```

### Financial Data

```http
GET /financials/{symbol}
```

Example:

```http
GET /financials/600519
```

Example response shape:

```json
{
  "symbol": "600519",
  "company_name": "Kweichow Moutai",
  "chinese_name": "贵州茅台",
  "industry": "Chinese Baijiu",
  "data_source": "AKShare",
  "report_date": "2024-12-31",
  "core_financial_data": {
    "revenue": null,
    "net_income": null,
    "operating_cash_flow": null,
    "capex": null,
    "cash": null,
    "debt": null
  },
  "field_status": {
    "revenue": "unavailable",
    "net_income": "unavailable",
    "operating_cash_flow": "unavailable",
    "capex": "unavailable",
    "cash": "unavailable",
    "debt": "unavailable"
  },
  "notes": []
}
```

All JSON field names are English. If a value cannot be retrieved, the API returns `null` and marks the field as `"unavailable"`. The API never invents missing financial values.

## Fallback Behavior

AKShare is the primary data source. If AKShare fails or returns no usable data, the API uses a fallback sample dataset for the supported companies.

Fallback responses are clearly marked:

```json
{
  "data_source": "Fallback Sample Dataset",
  "notes": [
    "AKShare failed or returned incomplete data, so fallback sample dataset was used..."
  ]
}
```

The fallback dataset intentionally does not invent financial values. Core financial fields remain `null` unless real data is available from AKShare.

## Run Locally

1. Create and activate a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Start the API:

```bash
uvicorn main:app --reload
```

4. Open the automatic FastAPI docs:

```text
http://127.0.0.1:8000/docs
```

## Test the Endpoint

Health check:

```bash
curl http://127.0.0.1:8000/
```

Financial data:

```bash
curl http://127.0.0.1:8000/financials/600519
curl http://127.0.0.1:8000/financials/000858
curl http://127.0.0.1:8000/financials/000568
curl http://127.0.0.1:8000/financials/600809
curl http://127.0.0.1:8000/financials/002304
```

## Deploy to Render

This repository includes `render.yaml`, so Render can deploy it as a Python web service.

1. Push this project to a GitHub repository.
2. Log in to Render.
3. Choose **New +**.
4. Choose **Blueprint** if using `render.yaml`, or choose **Web Service** and connect the repository manually.
5. Use these settings if configuring manually:
   - Environment: `Python`
   - Build command: `pip install -r requirements.txt`
   - Start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`
   - Health check path: `/`
6. Deploy the service.

After deployment, your API URL will look like:

```text
https://YOUR_RENDER_APP.onrender.com
```

Test the deployed endpoint:

```bash
curl https://YOUR_RENDER_APP.onrender.com/financials/600519
```

## Connect to Coze Workflow

In the Coze workflow, add an HTTP request node with this configuration:

- Input variable: `symbol`
- HTTP method: `GET`
- URL: `https://YOUR_RENDER_APP.onrender.com/financials/{{symbol}}`
- Output variable: `financial_data`

Example Coze URL:

```text
https://YOUR_RENDER_APP.onrender.com/financials/{{symbol}}
```

Child workflows can read these fields:

```text
financial_data.core_financial_data.revenue
financial_data.core_financial_data.net_income
financial_data.core_financial_data.operating_cash_flow
financial_data.core_financial_data.capex
financial_data.core_financial_data.cash
financial_data.core_financial_data.debt
```

They can also check availability before using a value:

```text
financial_data.field_status.revenue
financial_data.field_status.net_income
financial_data.field_status.operating_cash_flow
financial_data.field_status.capex
financial_data.field_status.cash
financial_data.field_status.debt
```

## Notes

- CORS is enabled for Coze and browser-based callers.
- FastAPI automatically provides OpenAPI documentation at `/docs` and `/openapi.json`.
- The service returns clean JSON only from API endpoints.
- Raw Chinese financial statements are not returned by the API.
# baijiu-financial-api
