import os
from typing import Any, Dict, Optional

from loguru import logger

from app.formats.config_driven_formatter import ConfigDrivenFormatter
from app.handlers.base_handler import BaseHandler
from app.models.xml_models import APIResponse, FPC374Request
from app.utils.tdcc_naming import TDCCNamingUtils
from app.utils.timezone import format_display_datetime, get_current_time, get_date_string


class FPC374Handler(BaseHandler):
    def __init__(self):
        super().__init__()
        config_path = "./config/formats/fpc374_formats.yaml"
        self.formatter = ConfigDrivenFormatter(config_path)

    def process_request(self, request_data: Dict[str, Any]) -> APIResponse:
        try:
            # 解析FPC374請求
            fpc374_request = FPC374Request(**request_data)

            # 驗證借出期間格式
            if not self._validate_take_borrow_date(fpc374_request.take_borrow_date):
                return APIResponse(
                    success=False, message=f"FPC374處理失敗: 借出期間格式錯誤 ({fpc374_request.take_borrow_date})"
                )

            # 模擬生成借券查詢資料
            response_file = self.generate_response_file(request_data)

            # 根據Option1決定訊息
            option1 = fpc374_request.option1
            query_type = self._get_query_type_name(option1)

            # 格式化借出期間顯示
            take_borrow_date_display = self._format_take_borrow_date_display(fpc374_request.take_borrow_date)

            return APIResponse(
                success=True,
                message=f"FPC374{query_type}收檔處理完成",
                data={
                    "tx_cod": fpc374_request.tx_cod,
                    "brk_cod": fpc374_request.brk_cod,
                    "broker_no": fpc374_request.broker_no,
                    "stock_no": fpc374_request.stock_no,
                    "take_borrow_date": fpc374_request.take_borrow_date,
                    "take_borrow_date_display": take_borrow_date_display,
                    "option1": fpc374_request.option1,
                    "query_type": query_type,
                    "processed_time": get_current_time().isoformat(),
                },
                file_path=response_file,
            )

        except Exception as e:
            logger.error(f"FPC374處理失敗: {str(e)}")
            return APIResponse(success=False, message=f"FPC374處理失敗: {str(e)}")

    def _get_query_type_name(self, option1: str) -> str:
        """根據Option1取得查詢類型名稱"""
        type_mapping = {"1": "借券查詢", "2": "借出查詢", "5": "借貸證券借出查詢", "6": "借貸證券借入查詢"}
        return type_mapping.get(option1, f"未知類型({option1})")

    def _get_format_name(self, option1: str) -> str:
        """根據Option1取得格式名稱"""
        format_mapping = {
            "1": "borrow_inquiry",  # 借券查詢
            "2": "lend_inquiry",  # 借出查詢
            "5": "securities_lend",  # 借貸證券借出查詢
            "6": "securities_borrow",  # 借貸證券借入查詢
        }
        return format_mapping.get(option1, "borrow_inquiry")

    def _validate_take_borrow_date(self, take_borrow_date: str) -> bool:
        """驗證借出期間格式"""
        if take_borrow_date == "00000000":
            return True  # 空白表示不限制

        # 驗證日期格式 YYYYMMDD
        if len(take_borrow_date) != 8:
            return False

        try:
            year = int(take_borrow_date[:4])
            month = int(take_borrow_date[4:6])
            day = int(take_borrow_date[6:8])

            # 基本日期範圍驗證
            if year < 1900 or year > 2100:
                return False
            if month < 1 or month > 12:
                return False
            if day < 1 or day > 31:
                return False

            return True
        except ValueError:
            return False

    def _format_take_borrow_date_display(self, take_borrow_date: str) -> str:
        """格式化借出期間顯示"""
        if take_borrow_date == "00000000":
            return "不限制"

        if self._validate_take_borrow_date(take_borrow_date):
            return f"{take_borrow_date[:4]}/{take_borrow_date[4:6]}/{take_borrow_date[6:8]}"
        else:
            return take_borrow_date

    def generate_response_file(self, request_data: Dict[str, Any]) -> Optional[str]:
        try:
            # 取得TDCC命名參數
            participant_code = request_data.get("brk_cod", "9800")
            transaction_code = "374"
            option1 = request_data.get("option1", "1")
            # FPC374檔名格式：參加人_交易代號_日期_option1_序號
            options = [option1]
            sequence = TDCCNamingUtils.parse_sequence_number(request_data)

            # 確保目錄存在
            output_dir = "./data/files"
            os.makedirs(output_dir, exist_ok=True)

            # 生成臨時TXT檔案
            txt_filename = TDCCNamingUtils.generate_temp_txt_filename(
                participant_code, transaction_code, options, sequence
            )
            txt_file_path = os.path.join(output_dir, txt_filename)

            # 生成TDCC格式內容
            content = self._generate_tdcc_format(request_data)

            with open(txt_file_path, "w", encoding="utf-8") as f:
                f.write(content)

            # 生成ZIP檔案
            zip_filename = TDCCNamingUtils.generate_success_filename(
                participant_code, transaction_code, options, sequence
            )
            zip_file_path = os.path.join(output_dir, zip_filename)

            if TDCCNamingUtils.create_zip_from_txt(txt_file_path, zip_file_path):
                # 刪除臨時TXT檔案
                os.remove(txt_file_path)
                logger.info(f"FPC374回應檔案已生成: {zip_file_path}")
                return zip_file_path
            else:
                logger.error("ZIP檔案創建失敗")
                return None

        except Exception as e:
            logger.error(f"FPC374檔案生成失敗: {str(e)}")
            # 生成錯誤XML檔案
            return self._generate_error_file(request_data, str(e))

    def _generate_tdcc_format(self, request_data: Dict[str, Any]) -> str:
        """使用配置驅動格式化器生成檔案內容"""

        # 根據Option1決定格式
        option1 = request_data.get("option1", "1")
        format_name = self._get_format_name(option1)

        # 準備首筆記錄資料
        header_data = {}

        # 生成模擬明細資料
        detail_records = self.formatter.get_mock_data(format_name, request_data)

        # 生成完整檔案內容
        return self.formatter.generate_file_content(format_name, header_data, detail_records, request_data)

    def _generate_error_file(self, request_data: Dict[str, Any], error_message: str) -> Optional[str]:
        """生成錯誤XML檔案"""
        try:
            # 取得TDCC命名參數
            participant_code = request_data.get("brk_cod", "9800")
            transaction_code = "374"
            option1 = request_data.get("option1", "1")
            # FPC374檔名格式：參加人_交易代號_日期_option1_序號
            options = [option1]
            sequence = TDCCNamingUtils.parse_sequence_number(request_data)

            # 確保目錄存在
            output_dir = "./data/files"
            os.makedirs(output_dir, exist_ok=True)

            # 生成錯誤XML檔案
            xml_filename = TDCCNamingUtils.generate_failure_filename(
                participant_code, transaction_code, options, sequence
            )
            xml_file_path = os.path.join(output_dir, xml_filename)

            # 生成錯誤XML內容
            xml_content = TDCCNamingUtils.generate_error_xml_content(error_message, transaction_code)

            with open(xml_file_path, "w", encoding="utf-8") as f:
                f.write(xml_content)

            logger.error(f"FPC374錯誤檔案已生成: {xml_file_path}")
            return xml_file_path

        except Exception as e:
            logger.error(f"FPC374錯誤檔案生成失敗: {str(e)}")
            return None
