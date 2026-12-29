# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

import sys
from typing import List
from pathlib import Path

import fire
import numpy as np
import pandas as pd
import tushare as ts
import yaml
from loguru import logger

CUR_DIR = Path(__file__).resolve().parent
DEFAULT_CONFIG_PATH = str(CUR_DIR.parent.parent.parent.parent / "config.yaml")
sys.path.append(str(CUR_DIR.parent.parent.parent))


from data_collector.utils import generate_minutes_calendar_from_daily


def read_tushare_token(config_path: str = DEFAULT_CONFIG_PATH) -> str:
    path = Path(config_path).expanduser()
    if not path.exists():
        raise FileNotFoundError(str(path))
    with path.open() as f:
        config = yaml.safe_load(f)
    return config["tushare"]["token"]


def read_calendar_from_qlib(qlib_dir: Path) -> pd.DataFrame:
    calendar_path = qlib_dir.joinpath("calendars").joinpath("day.txt")
    if not calendar_path.exists():
        return pd.DataFrame()
    return pd.read_csv(calendar_path, header=None)


def write_calendar_to_qlib(qlib_dir: Path, date_list: List[str], freq: str = "day"):
    calendar_path = str(qlib_dir.joinpath("calendars").joinpath(f"{freq}_future.txt"))

    np.savetxt(calendar_path, date_list, fmt="%s", encoding="utf-8")
    logger.info(f"write future calendars success: {calendar_path}")


def generate_qlib_calendar(date_list: List[str], freq: str) -> List[str]:
    print(freq)
    if freq == "day":
        return date_list
    elif freq == "1min":
        date_list = generate_minutes_calendar_from_daily(date_list, freq=freq).tolist()
        return list(map(lambda x: pd.Timestamp(x).strftime("%Y-%m-%d %H:%M:%S"), date_list))
    else:
        raise ValueError(f"Unsupported freq: {freq}")


def future_calendar_collector(qlib_dir: [str, Path], freq: str = "day", config_path: str = DEFAULT_CONFIG_PATH):
    """get future calendar

    Parameters
    ----------
    qlib_dir: str or Path
        qlib data directory
    freq: str
        value from ["day", "1min"], by default day
    config_path: str
        path to the yaml config file containing the tushare token
    """
    qlib_dir = Path(qlib_dir).expanduser().resolve()
    if not qlib_dir.exists():
        raise FileNotFoundError(str(qlib_dir))

    pro = ts.pro_api(read_tushare_token(config_path))
    # read daily calendar
    daily_calendar = read_calendar_from_qlib(qlib_dir)
    end_year = pd.Timestamp.now().year
    if daily_calendar.empty:
        start_year = pd.Timestamp.now().year
    else:
        start_year = pd.Timestamp(daily_calendar.iloc[-1, 0]).year
    df = pro.trade_cal(
        exchange="SSE",
        start_date=f"{start_year}0101",
        end_date=f"{end_year}1231",
        is_open="1",
    )
    if df is None or df.empty:
        logger.error(f"tushare trade_cal returned empty result: {start_year}0101 - {end_year}1231")
        return
    data_list = sorted(pd.to_datetime(df["cal_date"]).dt.strftime("%Y-%m-%d").tolist())
    date_list = generate_qlib_calendar(data_list, freq=freq)
    date_list = sorted(set(daily_calendar.loc[:, 0].values.tolist() + date_list))
    write_calendar_to_qlib(qlib_dir, date_list, freq=freq)
    logger.info(f"get trading dates success: {start_year}-01-01 to {end_year}-12-31")


if __name__ == "__main__":
    fire.Fire(future_calendar_collector)
