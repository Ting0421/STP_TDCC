import os
import zipfile
from typing import List, Optional

from app.utils.timezone import get_date_string


class TDCCNamingUtils:
    """TDCC檔案命名工具類"""

    @staticmethod
    def generate_success_filename(
        participant_code: str,
        transaction_code: str,
        options: Optional[List[str]] = None,
        sequence: str = "999999",
        date_str: Optional[str] = None,
    ) -> str:
        """
        生成成功處理檔案名稱 (.ZIP)
        格式: 參加人代號_交易代號_YYYYMMDD_[選項1_選項2...]_序號.ZIP
        """
        if date_str is None:
            date_str = get_date_string()

        base_name = f"{participant_code}_{transaction_code}_{date_str}"

        if options:
            options_str = "_".join(options)
            base_name += f"_{options_str}"

        base_name += f"_{sequence}.ZIP"
        return base_name

    @staticmethod
    def generate_failure_filename(
        participant_code: str,
        transaction_code: str,
        options: Optional[List[str]] = None,
        sequence: str = "999999",
        date_str: Optional[str] = None,
    ) -> str:
        """
        生成失敗處理檔案名稱 (.XML)
        格式: 參加人代號_交易代號_YYYYMMDD_[選項1_選項2...]_序號.XML
        """
        if date_str is None:
            date_str = get_date_string()

        base_name = f"{participant_code}_{transaction_code}_{date_str}"

        if options:
            options_str = "_".join(options)
            base_name += f"_{options_str}"

        base_name += f"_{sequence}.XML"
        return base_name

    @staticmethod
    def generate_temp_txt_filename(
        participant_code: str,
        transaction_code: str,
        options: Optional[List[str]] = None,
        sequence: str = "999999",
        date_str: Optional[str] = None,
    ) -> str:
        """
        生成臨時TXT檔案名稱（壓縮前）
        格式: 參加人代號_交易代號_YYYYMMDD_[選項1_選項2...]_序號.TXT
        """
        if date_str is None:
            date_str = get_date_string()

        base_name = f"{participant_code}_{transaction_code}_{date_str}"

        if options:
            options_str = "_".join(options)
            base_name += f"_{options_str}"

        base_name += f"_{sequence}.TXT"
        return base_name

    @staticmethod
    def create_zip_from_txt(txt_file_path: str, zip_file_path: str) -> bool:
        """
        將TXT檔案壓縮為ZIP檔案
        """
        try:
            with zipfile.ZipFile(zip_file_path, "w", zipfile.ZIP_DEFLATED) as zipf:
                zipf.write(txt_file_path, os.path.basename(txt_file_path))
            return True
        except Exception as e:
            print(f"壓縮檔案失敗: {str(e)}")
            return False

    @staticmethod
    def generate_error_xml_content(error_message: str, transaction_code: str) -> str:
        """
        生成錯誤XML內容
        """
        return f"""<?xml version="1.0" encoding="UTF-8"?>
<BlueStar MsgName="{transaction_code}" 
         xmlns="http://www.cedar.com.tw/bluestar/" 
         Status="1">
    <STATUS>1</STATUS>
    <ERRORMSG>{error_message}</ERRORMSG>
</BlueStar>"""

    @staticmethod
    def generate_base_filename(
        participant_code: str,
        transaction_code: str,
        options: Optional[List[str]] = None,
        sequence: str = "999999",
        date_str: Optional[str] = None,
    ) -> str:
        """
        生成基礎檔案名稱 (不包含副檔名)
        格式: 參加人代號_交易代號_YYYYMMDD_[選項1_選項2...]_序號
        """
        if date_str is None:
            date_str = get_date_string()

        base_name = f"{participant_code}_{transaction_code}_{date_str}"

        if options:
            options_str = "_".join(options)
            base_name += f"_{options_str}"

        base_name += f"_{sequence}"
        return base_name

    @staticmethod
    def parse_sequence_number(request_data: dict) -> str:
        """
        解析序號，夜間靜態資料使用999999，日間動態資料使用6位數字
        """
        # 如果有指定序號則使用，否則使用999999作為預設
        file_no = request_data.get("file_no", "999999")
        if file_no and len(file_no) == 6 and file_no.isdigit():
            return file_no
        return "999999"
