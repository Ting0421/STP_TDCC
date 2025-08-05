from datetime import datetime


def get_current_time() -> datetime:
    """取得當前時間 (Docker已設置為台灣時區)"""
    return datetime.now()


def format_datetime(dt: datetime = None, format_str: str = "%Y%m%d_%H%M%S") -> str:
    """格式化時間為字串"""
    if dt is None:
        dt = get_current_time()
    return dt.strftime(format_str)


def format_display_datetime(dt: datetime = None) -> str:
    """格式化時間為顯示字串 (YYYY/MM/DD HH:MM:SS)"""
    return format_datetime(dt, "%Y/%m/%d %H:%M:%S")


def get_file_timestamp() -> str:
    """取得檔案時間戳記 (YYYYMMDD_HHMMSS)"""
    return format_datetime()


def get_date_string() -> str:
    """取得日期字串 (YYYYMMDD)"""
    return format_datetime(format_str="%Y%m%d")
