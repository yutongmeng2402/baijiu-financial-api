# Coze AI Equity Research Copilot Financial API

This project is a deployable Python FastAPI backend for Coze workflows. It retrieves core financial data for a defined Chinese A-share baijiu company universe using AKShare as the primary data source.

The API returns clean JSON only. It does not return raw Chinese financial statements.

## Baijiu Company Universe

The service supports a defined A-share baijiu universe, not arbitrary stock symbols. Unsupported non-baijiu symbols return HTTP `400`.

Current supported companies:

| Symbol | English name | Chinese name |
| --- | --- | --- |
| 600519 | Kweichow Moutai | 贵州茅台 |
| 000858 | Wuliangye Yibin | 五粮液 |
| 000568 | Luzhou Laojiao | 泸州老窖 |
| 600809 | Shanxi Xinghuacun Fen Wine | 山西汾酒 |
| 002304 | Jiangsu Yanghe Brewery | 洋河股份 |
| 000596 | Anhui Gujing Distillery | 古井贡酒 |
| 603369 | Jiangsu King's Luck Brewery | 今世缘 |
| 000799 | Jiugui Liquor | 酒鬼酒 |
| 603198 | Anhui Yingjia Distillery | 迎驾贡酒 |
| 603589 | Anhui Kouzi Distillery | 口子窖 |
| 600702 | Shede Spirits | 舍得酒业 |
| 600559 | Hebei Hengshui Laobaigan Liquor | 老白干酒 |
| 600779 | Sichuan Swellfun | 水井坊 |
| 600199 | Anhui Golden Seed Winery | 金种子酒 |
| 000860 | Beijing Shunxin Agriculture | 顺鑫农业 |
| 600197 | Xinjiang Yilite Industry | 伊力特 |
| 600696 | Shanghai Guijiu | 岩石股份 |
| 600238 | Hainan Yedao | 海南椰岛 |

`600365 ST通葡` is not included because it is primarily wine-related rather than a core baijiu company.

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

### Companies

```http
GET /companies
```

Example response:

```json
{
  "industry": "Chinese Baijiu",
  "count": 18,
  "companies": [
    {
      "symbol": "600519",
      "company_name": "Kweichow Moutai",
      "chinese_name": "贵州茅台"
    }
  ]
}
```

Coze can call `/companies` first if it needs to show or validate the supported baijiu stock universe before requesting financial data.

### Financial Data by Path

```http
GET /financials/{symbol}
```

Example:

```http
GET /financials/600519
```

### Financial Data by Query Parameter

```http
GET /financials?symbol=600519
```

Both forms return the same Coze-compatible JSON structure.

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
    "debt": null,
    "equity": null,
    "total_assets": null,
    "total_liabilities": null,
    "current_assets": null,
    "current_liabilities": null,
    "operating_revenue": null,
    "total_profit": null
  },
  "field_status": {
    "revenue": "unavailable",
    "net_income": "unavailable",
    "operating_cash_flow": "unavailable",
    "capex": "unavailable",
    "cash": "unavailable",
    "debt": "unavailable",
    "equity": "unavailable",
    "total_assets": "unavailable",
    "total_liabilities": "unavailable",
    "current_assets": "unavailable",
    "current_liabilities": "unavailable",
    "operating_revenue": "unavailable",
    "total_profit": "unavailable"
  },
  "notes": [
    "Unavailable fields: revenue, net_income, operating_cash_flow, capex, cash, debt, equity, total_assets, total_liabilities, current_assets, current_liabilities, operating_revenue, total_profit."
  ]
}
```

All JSON field names are English. If a value cannot be retrieved, the API returns `null`, marks the field as `"unavailable"`, and lists unavailable fields in `notes`. The API never invents missing financial values.

## Fallback Behavior

AKShare is the primary financial data source.

Fallback sample data is only enabled for these major demo companies:

```text
600519, 000858, 000568, 600809, 002304
```

If AKShare fails for one of those demo symbols, the response is clearly marked:

```json
{
  "data_source": "Fallback Sample Dataset",
  "notes": [
    "AKShare failed or returned incomplete data. Error: ... Fallback sample dataset was used."
  ]
}
```

If AKShare fails for another supported baijiu company, the API still returns the same JSON structure with all core fields as `null`, all field statuses as `"unavailable"`, and a note explaining that AKShare failed and no fallback sample data is available. It does not return `404` just because fallback data is unavailable.

Unsupported non-baijiu symbols return HTTP `400`.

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

## Test the Endpoints

Health check:

```bash
curl http://127.0.0.1:8000/
```

Company universe:

```bash
curl http://127.0.0.1:8000/companies
```

Financial data by path:

```bash
curl http://127.0.0.1:8000/financials/600519
curl http://127.0.0.1:8000/financials/000596
curl http://127.0.0.1:8000/financials/603369
```

Financial data by query parameter:

```bash
curl "http://127.0.0.1:8000/financials?symbol=600519"
```

Unsupported non-baijiu symbol:

```bash
curl http://127.0.0.1:8000/financials/000001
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
curl https://YOUR_RENDER_APP.onrender.com/companies
curl https://YOUR_RENDER_APP.onrender.com/financials/600519
curl "https://YOUR_RENDER_APP.onrender.com/financials?symbol=600519"
```

## Connect to Coze Workflow

In the Coze workflow, you can optionally call `/companies` first to retrieve the supported baijiu stock universe, then call `/financials/{symbol}` or `/financials?symbol={{symbol}}`.

HTTP request node for financial data:

- Input variable: `symbol`
- HTTP method: `GET`
- URL: `https://YOUR_RENDER_APP.onrender.com/financials/{{symbol}}`
- Output variable: `financial_data`

Example Coze URL:

```text
https://YOUR_RENDER_APP.onrender.com/financials/{{symbol}}
```

Alternative query-parameter URL:

```text
https://YOUR_RENDER_APP.onrender.com/financials?symbol={{symbol}}
```

Child workflows can read these fields:

```text
financial_data.core_financial_data.revenue
financial_data.core_financial_data.net_income
financial_data.core_financial_data.operating_cash_flow
financial_data.core_financial_data.capex
financial_data.core_financial_data.cash
financial_data.core_financial_data.debt
financial_data.core_financial_data.equity
financial_data.core_financial_data.total_assets
financial_data.core_financial_data.total_liabilities
financial_data.core_financial_data.current_assets
financial_data.core_financial_data.current_liabilities
financial_data.core_financial_data.operating_revenue
financial_data.core_financial_data.total_profit
```

They can also check availability before using a value:

```text
financial_data.field_status.revenue
financial_data.field_status.net_income
financial_data.field_status.operating_cash_flow
financial_data.field_status.capex
financial_data.field_status.cash
financial_data.field_status.debt
financial_data.field_status.equity
financial_data.field_status.total_assets
financial_data.field_status.total_liabilities
financial_data.field_status.current_assets
financial_data.field_status.current_liabilities
financial_data.field_status.operating_revenue
financial_data.field_status.total_profit
```

## Notes

- CORS is enabled for Coze and browser-based callers.
- FastAPI automatically provides OpenAPI documentation at `/docs` and `/openapi.json`.
- The service returns clean JSON only from API endpoints.
- Raw Chinese financial statements are not returned by the API.
