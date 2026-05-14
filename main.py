from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, Iterable, Optional, Tuple

import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

try:
    import akshare as ak
except Exception:  # pragma: no cover - handled at runtime for fallback mode
    ak = None


app = FastAPI(
    title="Coze AI Equity Research Copilot Financial API",
    description="Core financial data API for Chinese A-share baijiu companies.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


SUPPORTED_COMPANIES: Dict[str, Dict[str, str]] = {
    "600519": {
        "company_name": "Kweichow Moutai",
        "chinese_name": "贵州茅台",
        "exchange": "sh",
    },
    "000858": {
        "company_name": "Wuliangye Yibin",
        "chinese_name": "五粮液",
        "exchange": "sz",
    },
    "000568": {
        "company_name": "Luzhou Laojiao",
        "chinese_name": "泸州老窖",
        "exchange": "sz",
    },
    "600809": {
        "company_name": "Shanxi Xinghuacun Fen Wine Factory",
        "chinese_name": "山西汾酒",
        "exchange": "sh",
    },
    "002304": {
        "company_name": "Jiangsu Yanghe Brewery",
        "chinese_name": "洋河股份",
        "exchange": "sz",
    },
}

CORE_FIELDS = (
    "revenue",
    "net_income",
    "operating_cash_flow",
    "capex",
    "cash",
    "debt",
)

FIELD_ALIASES: Dict[str, Tuple[str, ...]] = {
    "revenue": ("营业总收入", "营业收入", "营收", "total_revenue", "revenue"),
    "net_income": (
        "归属于母公司所有者的净利润",
        "归母净利润",
        "净利润",
        "net_profit",
        "net_income",
    ),
    "operating_cash_flow": (
        "经营活动产生的现金流量净额",
        "经营现金流量净额",
        "经营活动现金流量净额",
        "net_operate_cash_flow",
        "operating_cash_flow",
    ),
    "capex": (
        "购建固定资产、无形资产和其他长期资产支付的现金",
        "购建固定资产无形资产和其他长期资产支付的现金",
        "资本支出",
        "capex",
    ),
    "cash": ("货币资金", "现金及现金等价物", "现金及存放中央银行款项", "cash"),
    "debt": (
        "短期借款",
        "长期借款",
        "应付债券",
        "一年内到期的非流动负债",
        "total_debt",
        "debt",
    ),
}


@app.get("/")
def health_check() -> Dict[str, str]:
    return {
        "status": "ok",
        "service": "Coze AI Equity Research Copilot Financial API",
    }


@app.get("/financials/{symbol}")
def get_financials(symbol: str) -> Dict[str, Any]:
    clean_symbol = normalize_symbol(symbol)
    if clean_symbol not in SUPPORTED_COMPANIES:
        raise HTTPException(
            status_code=404,
            detail=(
                "Unsupported symbol. Supported symbols are: "
                + ", ".join(sorted(SUPPORTED_COMPANIES))
            ),
        )

    try:
        return fetch_akshare_financials(clean_symbol)
    except Exception as exc:
        return fallback_response(
            clean_symbol,
            note=(
                "AKShare failed or returned incomplete data, so fallback sample "
                f"dataset was used. Error: {type(exc).__name__}: {str(exc)}"
            ),
        )


def normalize_symbol(symbol: str) -> str:
    digits = "".join(ch for ch in symbol.strip() if ch.isdigit())
    return digits[-6:] if len(digits) >= 6 else digits


def fetch_akshare_financials(symbol: str) -> Dict[str, Any]:
    if ak is None:
        raise RuntimeError("AKShare is not installed or could not be imported")

    company = SUPPORTED_COMPANIES[symbol]
    ak_symbol = f"{company['exchange']}{symbol}"

    income_df = load_statement(ak_symbol, "利润表")
    cashflow_df = load_statement(ak_symbol, "现金流量表")
    balance_df = load_statement(ak_symbol, "资产负债表")

    report_date = latest_report_date((income_df, cashflow_df, balance_df))

    financial_data = {
        "revenue": extract_value(income_df, FIELD_ALIASES["revenue"]),
        "net_income": extract_value(income_df, FIELD_ALIASES["net_income"]),
        "operating_cash_flow": extract_value(
            cashflow_df, FIELD_ALIASES["operating_cash_flow"]
        ),
        "capex": extract_value(cashflow_df, FIELD_ALIASES["capex"]),
        "cash": extract_value(balance_df, FIELD_ALIASES["cash"]),
        "debt": extract_debt(balance_df),
    }

    return build_response(
        symbol=symbol,
        data_source="AKShare",
        report_date=report_date,
        financial_data=financial_data,
        notes=[],
    )


def load_statement(ak_symbol: str, statement_name: str) -> pd.DataFrame:
    dataframe = ak.stock_financial_report_sina(stock=ak_symbol, symbol=statement_name)
    if dataframe is None or dataframe.empty:
        raise RuntimeError(f"AKShare returned no data for {statement_name}")
    return dataframe


def latest_report_date(dataframes: Iterable[pd.DataFrame]) -> Optional[str]:
    date_candidates = []
    for dataframe in dataframes:
        for column in dataframe.columns:
            normalized = normalize_text(column)
            if normalized in {"报表日期", "报告日期", "报告日", "date", "report_date"}:
                values = dataframe[column].dropna().astype(str).tolist()
                date_candidates.extend(values)
        for _, row in dataframe.iterrows():
            row_values = row.tolist()
            row_labels = {normalize_text(value) for value in row_values[:3]}
            if row_labels.intersection({"报表日期", "报告日期", "报告日", "date", "reportdate"}):
                date_candidates.extend(str(value) for value in row_values[1:] if value)
    if not date_candidates:
        return None
    parsed_dates = []
    for value in date_candidates:
        parsed_date = parse_date(value)
        if parsed_date:
            parsed_dates.append(parsed_date)
    parsed_dates = sorted(parsed_dates, reverse=True)
    if not parsed_dates:
        return str(date_candidates[0])
    return parsed_dates[0].strftime("%Y-%m-%d")


def extract_value(dataframe: pd.DataFrame, aliases: Tuple[str, ...]) -> Optional[float]:
    direct = extract_from_columns(dataframe, aliases)
    if direct is not None:
        return direct
    return extract_from_rows(dataframe, aliases)


def extract_from_columns(
    dataframe: pd.DataFrame, aliases: Tuple[str, ...]
) -> Optional[float]:
    normalized_aliases = {normalize_text(alias) for alias in aliases}
    for column in dataframe.columns:
        if normalize_text(column) in normalized_aliases:
            for value in dataframe[column].tolist():
                number = to_float(value)
                if number is not None:
                    return number
    return None


def extract_from_rows(dataframe: pd.DataFrame, aliases: Tuple[str, ...]) -> Optional[float]:
    normalized_aliases = {normalize_text(alias) for alias in aliases}
    for _, row in dataframe.iterrows():
        row_values = row.tolist()
        row_labels = {normalize_text(value) for value in row_values[:3]}
        if not row_labels.intersection(normalized_aliases):
            continue
        for value in reversed(row_values):
            number = to_float(value)
            if number is not None:
                return number
    return None


def extract_debt(balance_df: pd.DataFrame) -> Optional[float]:
    values = [
        extract_value(balance_df, (alias,))
        for alias in FIELD_ALIASES["debt"]
        if alias not in {"total_debt", "debt"}
    ]
    numeric_values = [value for value in values if value is not None]
    if numeric_values:
        return float(sum(numeric_values))
    return extract_value(balance_df, ("total_debt", "debt"))


def normalize_text(value: Any) -> str:
    return (
        str(value)
        .strip()
        .lower()
        .replace(" ", "")
        .replace("_", "")
        .replace("-", "")
        .replace("：", "")
        .replace(":", "")
        .replace("（", "(")
        .replace("）", ")")
    )


def to_float(value: Any) -> Optional[float]:
    if value is None or pd.isna(value):
        return None
    if isinstance(value, (int, float)):
        return float(value)

    text = str(value).strip()
    if not text or text in {"--", "-", "nan", "None", "null"}:
        return None

    multiplier = 1.0
    if text.endswith("亿"):
        multiplier = 100_000_000.0
        text = text[:-1]
    elif text.endswith("万"):
        multiplier = 10_000.0
        text = text[:-1]

    cleaned = (
        text.replace(",", "")
        .replace("，", "")
        .replace("人民币", "")
        .replace("元", "")
        .replace("(", "-")
        .replace(")", "")
        .replace("（", "-")
        .replace("）", "")
        .strip()
    )

    try:
        return float(cleaned) * multiplier
    except ValueError:
        return None


def parse_date(value: str) -> Optional[datetime]:
    clean_value = value.strip().replace("/", "-").replace(".", "-")
    date_formats = (
        ("%Y-%m-%d", 10),
        ("%Y%m%d", 8),
        ("%Y-%m", 7),
        ("%Y", 4),
    )
    for date_format, date_length in date_formats:
        try:
            return datetime.strptime(clean_value[:date_length], date_format)
        except ValueError:
            continue
    return None


def fallback_response(symbol: str, note: str) -> Dict[str, Any]:
    return build_response(
        symbol=symbol,
        data_source="Fallback Sample Dataset",
        report_date=None,
        financial_data={field: None for field in CORE_FIELDS},
        notes=[note],
    )


def build_response(
    symbol: str,
    data_source: str,
    report_date: Optional[str],
    financial_data: Dict[str, Optional[float]],
    notes: list[str],
) -> Dict[str, Any]:
    company = SUPPORTED_COMPANIES[symbol]
    core_financial_data = {
        field: financial_data.get(field) for field in CORE_FIELDS
    }

    return {
        "symbol": symbol,
        "company_name": company["company_name"],
        "chinese_name": company["chinese_name"],
        "industry": "Chinese Baijiu",
        "data_source": data_source,
        "report_date": report_date,
        "core_financial_data": core_financial_data,
        "field_status": {
            field: "available" if core_financial_data[field] is not None else "unavailable"
            for field in CORE_FIELDS
        },
        "notes": notes,
    }
