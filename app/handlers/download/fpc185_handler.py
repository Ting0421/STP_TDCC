import os
from typing import Any, Dict, Optional

from loguru import logger

from app.handlers.download.base_handler import BaseHandler
from app.models.base_xml_model import APIResponse
from app.models.download_xml_model import FPC185Request
from app.services.file_matcher import FileMatcherService
from app.utils.tdcc_naming import TDCCNamingUtils
from app.utils.timezone import get_current_time


class FPC185Handler(BaseHandler):
    def __init__(self):
        super().__init__()
        self.file_matcher = FileMatcherService()

    def process_request(self, request_data: Dict[str, Any]) -> APIResponse:
        try:
            # 解析FPC185請求
            fpc185_request = FPC185Request(**request_data)

            # 模擬生成交割清單/給付結算清單資料
            response_file = self.generate_response_file(request_data)

            # 根據Option1和Option2決定訊息
            option1 = fpc185_request.option1
            option2 = fpc185_request.option2
            transaction_type = self._get_transaction_type_name(option1)
            market_type = self._get_market_type_name(option2)

            return APIResponse(
                success=True,
                message=f"FPC185{transaction_type}{market_type}交割清單/給付結算清單資料收檔處理完成",
                data={
                    "tx_cod": fpc185_request.tx_cod,
                    "brk_cod": fpc185_request.brk_cod,
                    "broker_no": fpc185_request.broker_no,
                    "match_date": getattr(fpc185_request, "match_date", "0000000"),
                    "option1": fpc185_request.option1,
                    "option2": fpc185_request.option2,
                    "transaction_type": transaction_type,
                    "market_type": market_type,
                    "processed_time": get_current_time().isoformat(),
                },
                file_path=response_file,
            )

        except Exception as e:
            logger.error(f"FPC185處理失敗: {str(e)}")
            return APIResponse(success=False, message=f"FPC185處理失敗: {str(e)}")

    def _get_transaction_type_name(self, option1: str) -> str:
        """根據Option1取得交易類型名稱"""
        type_mapping = {"1": "一般-新台幣", "2": "一般-外幣", "4": "證金/天然災害標購"}
        return type_mapping.get(option1, f"未知類型({option1})")

    def _get_market_type_name(self, option2: str) -> str:
        """根據Option2取得市場類型名稱"""
        type_mapping = {"0": "集中", "1": "櫃檯", "2": "興櫃", "9": "集中+櫃檯"}
        return type_mapping.get(option2, f"未知市場({option2})")

    def _get_format_name(self, option1: str, option2: str) -> str:
        """根據Option1和Option2取得格式名稱"""
        # 使用組合方式命名格式
        option1_map = {"1": "twd", "2": "foreign", "4": "special"}  # 新台幣  # 外幣  # 證金/天然災害
        option2_map = {"0": "listed", "1": "otc", "2": "emerging", "9": "combined"}  # 集中  # 櫃檯  # 興櫃  # 集中+櫃檯

        format_prefix = option1_map.get(option1, "twd")
        format_suffix = option2_map.get(option2, "listed")
        return f"{format_prefix}_{format_suffix}"

    def generate_response_file(self, request_data: Dict[str, Any]) -> Optional[str]:
        """
        使用新的檔案處理邏輯：從 resources/dynamic 抓取預設檔案並重新命名
        FPC185 檔案命名格式：brkid_filecode_yyyymmdd_option1_option2_SN
        """
        try:
            logger.info("開始使用新的檔案處理邏輯：從 resources/dynamic 抓取預設檔案 (FPC185)")

            # 使用檔案匹配服務處理整個流程
            zip_file_path = self.file_matcher.process_file_request(request_data)

            if zip_file_path:
                logger.info(f"FPC185回應檔案已生成: {zip_file_path}")
                return zip_file_path
            else:
                logger.error("檔案處理失敗，生成錯誤XML檔案")
                return self._generate_error_file(request_data, "找不到匹配的檔案或檔案處理失敗")

        except Exception as e:
            logger.error(f"FPC185檔案生成失敗: {str(e)}")
            # 生成錯誤XML檔案
            return self._generate_error_file(request_data, str(e))

    def _generate_error_file(self, request_data: Dict[str, Any], error_message: str) -> Optional[str]:
        """生成錯誤XML檔案"""
        try:
            # 取得TDCC命名參數
            participant_code = request_data.get("brk_cod", "1480")
            transaction_code = "185"
            option1 = request_data.get("option1", "1")
            option2 = request_data.get("option2", "0")
            # FPC185檔名格式：參加人_交易代號_日期_option1_option2_序號
            options = [option1, option2]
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

            logger.error(f"FPC185錯誤檔案已生成: {xml_file_path}")
            return xml_file_path

        except Exception as e:
            logger.error(f"FPC185錯誤檔案生成失敗: {str(e)}")
            return None
