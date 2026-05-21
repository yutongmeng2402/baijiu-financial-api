from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, Iterable, Optional, Tuple

import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

try:
    import akshare as ak
except Exception:  # pragma: no cover - handled at runtime for fallback mode
    ak = None


app = FastAPI(
    title="Coze AI Equity Research Copilot Financial API",
    description="Core financial data API for Chinese A-share baijiu companies.",
    version="1.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


BAIJIU_COMPANY_MAP: Dict[str, Dict[str, str]] = {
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
        "company_name": "Shanxi Xinghuacun Fen Wine",
        "chinese_name": "山西汾酒",
        "exchange": "sh",
    },
    "002304": {
        "company_name": "Jiangsu Yanghe Brewery",
        "chinese_name": "洋河股份",
        "exchange": "sz",
    },
    "000596": {
        "company_name": "Anhui Gujing Distillery",
        "chinese_name": "古井贡酒",
        "exchange": "sz",
    },
    "603369": {
        "company_name": "Jiangsu King's Luck Brewery",
        "chinese_name": "今世缘",
        "exchange": "sh",
    },
    "000799": {
        "company_name": "Jiugui Liquor",
        "chinese_name": "酒鬼酒",
        "exchange": "sz",
    },
    "603198": {
        "company_name": "Anhui Yingjia Distillery",
        "chinese_name": "迎驾贡酒",
        "exchange": "sh",
    },
    "603589": {
        "company_name": "Anhui Kouzi Distillery",
        "chinese_name": "口子窖",
        "exchange": "sh",
    },
    "600702": {
        "company_name": "Shede Spirits",
        "chinese_name": "舍得酒业",
        "exchange": "sh",
    },
    "600559": {
        "company_name": "Hebei Hengshui Laobaigan Liquor",
        "chinese_name": "老白干酒",
        "exchange": "sh",
    },
    "600779": {
        "company_name": "Sichuan Swellfun",
        "chinese_name": "水井坊",
        "exchange": "sh",
    },
    "600199": {
        "company_name": "Anhui Golden Seed Winery",
        "chinese_name": "金种子酒",
        "exchange": "sh",
    },
    "000860": {
        "company_name": "Beijing Shunxin Agriculture",
        "chinese_name": "顺鑫农业",
        "exchange": "sz",
    },
    "600197": {
        "company_name": "Xinjiang Yilite Industry",
        "chinese_name": "伊力特",
        "exchange": "sh",
    },
    "600696": {
        "company_name": "Shanghai Guijiu",
        "chinese_name": "岩石股份",
        "exchange": "sh",
    },
    "600238": {
        "company_name": "Hainan Yedao",
        "chinese_name": "海南椰岛",
        "exchange": "sh",
    },
}

FALLBACK_SAMPLE_SYMBOLS = {"600519", "000858", "000568", "600809", "002304"}

CORE_FIELDS = (
    "revenue",
    "net_income",
    "operating_cash_flow",
    "capex",
    "cash",
    "debt",
    "equity",
    "total_assets",
    "total_liabilities",
    "current_assets",
    "current_liabilities",
    "operating_revenue",
    "total_profit",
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
    "equity": (
        "所有者权益(或股东权益)合计",
        "所有者权益（或股东权益）合计",
        "股东权益合计",
        "所有者权益合计",
        "归属于母公司股东权益合计",
        "归属于母公司所有者权益合计",
        "total_equity",
        "equity",
    ),
    "total_assets": ("资产总计", "总资产", "total_assets"),
    "total_liabilities": ("负债合计", "总负债", "total_liabilities"),
    "current_assets": ("流动资产合计", "流动资产总计", "current_assets"),
    "current_liabilities": ("流动负债合计", "流动负债总计", "current_liabilities"),
    "operating_revenue": (
        "营业收入",
        "主营业务收入",
        "operating_revenue",
    ),
    "total_profit": ("利润总额", "total_profit"),
}


@app.get("/")
def health_check() -> Dict[str, str]:
    return {
        "status": "ok",
        "service": "Coze AI Equity Research Copilot Financial API",
    }


@app.get("/companies")
def get_companies() -> Dict[str, Any]:
    companies = [
        {
            "symbol": symbol,
            "company_name": company["company_name"],
            "chinese_name": company["chinese_name"],
        }
        for symbol, company in sorted(BAIJIU_COMPANY_MAP.items())
    ]

    return {
        "industry": "Chinese Baijiu",
        "count": len(companies),
        "companies": companies,
    }


@app.get("/financials")
def get_financials_by_query(
    symbol: str = Query(..., description="Six-digit Chinese A-share stock symbol")
) -> Dict[str, Any]:
    return financials_response(symbol)


@app.get("/financials/{symbol}")
def get_financials_by_path(symbol: str) -> Dict[str, Any]:
    return financials_response(symbol)


def financials_response(symbol: str) -> Dict[str, Any]:
    clean_symbol = normalize_symbol(symbol)
    validate_baijiu_symbol(clean_symbol)

    try:
        return fetch_akshare_financials(clean_symbol)
    except Exception as exc:
        error_note = (
            "AKShare failed or returned incomplete data. "
            f"Error: {type(exc).__name__}: {str(exc)}"
        )
        if clean_symbol in FALLBACK_SAMPLE_SYMBOLS:
            return fallback_response(
                clean_symbol,
                note=f"{error_note} Fallback sample dataset was used.",
            )
        return unavailable_response(
            clean_symbol,
            note=f"{error_note} No fallback sample data is available for this symbol.",
        )


def validate_baijiu_symbol(symbol: str) -> None:
    if symbol in BAIJIU_COMPANY_MAP:
        return

    raise HTTPException(
        status_code=400,
        detail=(
            "Unsupported symbol. This API only supports the defined Chinese "
            "A-share baijiu company universe. Call /companies to view supported "
            "symbols."
        ),
    )


def normalize_symbol(symbol: str) -> str:
    digits = "".join(ch for ch in symbol.strip() if ch.isdigit())
    return digits[-6:] if len(digits) >= 6 else digits


def fetch_akshare_financials(symbol: str) -> Dict[str, Any]:
    if ak is None:
        raise RuntimeError("AKShare is not installed or could not be imported")

    company = BAIJIU_COMPANY_MAP[symbol]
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
        "equity": extract_value(balance_df, FIELD_ALIASES["equity"]),
        "total_assets": extract_value(balance_df, FIELD_ALIASES["total_assets"]),
        "total_liabilities": extract_value(
            balance_df, FIELD_ALIASES["total_liabilities"]
        ),
        "current_assets": extract_value(balance_df, FIELD_ALIASES["current_assets"]),
        "current_liabilities": extract_value(
            balance_df, FIELD_ALIASES["current_liabilities"]
        ),
        "operating_revenue": extract_value(
            income_df, FIELD_ALIASES["operating_revenue"]
        ),
        "total_profit": extract_value(income_df, FIELD_ALIASES["total_profit"]),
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
            if normalized in {"报表日期", "报告日期", "报告日", "date", "reportdate"}:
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
        financial_data=empty_financial_data(),
        notes=[note],
    )


def unavailable_response(symbol: str, note: str) -> Dict[str, Any]:
    return build_response(
        symbol=symbol,
        data_source="AKShare",
        report_date=None,
        financial_data=empty_financial_data(),
        notes=[note],
    )


def empty_financial_data() -> Dict[str, Optional[float]]:
    return {field: None for field in CORE_FIELDS}


def build_response(
    symbol: str,
    data_source: str,
    report_date: Optional[str],
    financial_data: Dict[str, Optional[float]],
    notes: list[str],
) -> Dict[str, Any]:
    company = BAIJIU_COMPANY_MAP[symbol]
    core_financial_data = {field: financial_data.get(field) for field in CORE_FIELDS}
    field_status = {
        field: "available" if core_financial_data[field] is not None else "unavailable"
        for field in CORE_FIELDS
    }
    unavailable_fields = [
        field for field, status in field_status.items() if status == "unavailable"
    ]
    response_notes = list(notes)
    if unavailable_fields:
        response_notes.append(
            "Unavailable fields: " + ", ".join(unavailable_fields) + "."
        )

    return {
        "symbol": symbol,
        "company_name": company["company_name"],
        "chinese_name": company["chinese_name"],
        "industry": "Chinese Baijiu",
        "data_source": data_source,
        "report_date": report_date,
        "core_financial_data": core_financial_data,
        "field_status": field_status,
        "notes": response_notes,
    }
