import os
from typing import Any, Dict, Optional

from loguru import logger

from app.handlers.download.base_handler import BaseHandler
from app.models.base_xml_model import APIResponse
from app.models.download_xml_model import FPCB02Request
from app.services.file_matcher import FileMatcherService
from app.utils.tdcc_naming import TDCCNamingUtils
from app.utils.timezone import get_current_time


class FPCB02Handler(BaseHandler):
    def __init__(self):
        super().__init__()
        self.file_matcher = FileMatcherService()

    def process_request(self, request_data: Dict[str, Any]) -> APIResponse:
        try:
            # 解析FPC B02請求
            fpcb02_request = FPCB02Request(**request_data)

            # 模擬生成證券商買賣交割資料
            response_file = self.generate_response_file(request_data)

            # 根據Option1和Option2決定訊息
            option1 = fpcb02_request.option1
            option2 = fpcb02_request.option2
            query_type = self._get_query_type_name(option1)
            currency_type = self._get_currency_type_name(option2)

            return APIResponse(
                success=True,
                message=f"FPC B02證券商買賣交割資料{query_type}-{currency_type}收檔處理完成",
                data={
                    "tx_cod": fpcb02_request.tx_cod,
                    "brk_cod": fpcb02_request.brk_cod,
                    "broker_no": fpcb02_request.broker_no,
                    "match_date": getattr(fpcb02_request, "match_date", "0000000"),
                    "option1": fpcb02_request.option1,
                    "option2": fpcb02_request.option2,
                    "query_type": query_type,
                    "currency_type": currency_type,
                    "send_time": getattr(fpcb02_request, "send_time", "000000"),
                    "processed_time": get_current_time().isoformat(),
                },
                file_path=response_file,
            )

        except Exception as e:
            logger.error(f"FPC B02處理失敗: {str(e)}")
            return APIResponse(success=False, message=f"FPC B02處理失敗: {str(e)}")

    def _get_query_type_name(self, option1: str) -> str:
        """根據Option1取得查詢類型名稱"""
        type_mapping = {"0": "傳送成功資料"}
        return type_mapping.get(option1, f"未知類型({option1})")

    def _get_currency_type_name(self, option2: str) -> str:
        """根據Option2取得幣別類型名稱"""
        type_mapping = {"1": "新台幣"}
        return type_mapping.get(option2, f"未知幣別({option2})")

    def _get_format_name(self, option1: str, option2: str) -> str:
        """根據Option1和Option2取得格式名稱"""
        # B02只有一種組合：傳送成功資料_新台幣
        return "success_twd"

    def generate_response_file(self, request_data: Dict[str, Any]) -> Optional[str]:
        """
        使用新的檔案處理邏輯：從 resources/dynamic 抓取預設檔案並重新命名
        FPC B02 檔案命名格式：brkid_filecode_yyyymmdd_option1_option2_SN
        """
        try:
            logger.info("開始使用新的檔案處理邏輯：從 resources/dynamic 抓取預設檔案 (FPC B02)")

            # 使用檔案匹配服務處理整個流程
            zip_file_path = self.file_matcher.process_file_request(request_data)

            if zip_file_path:
                logger.info(f"FPC B02回應檔案已生成: {zip_file_path}")
                return zip_file_path
            else:
                logger.error("檔案處理失敗，生成錯誤XML檔案")
                return self._generate_error_file(request_data, "找不到匹配的檔案或檔案處理失敗")

        except Exception as e:
            logger.error(f"FPC B02檔案生成失敗: {str(e)}")
            # 生成錯誤XML檔案
            return self._generate_error_file(request_data, str(e))

    def _generate_error_file(self, request_data: Dict[str, Any], error_message: str) -> Optional[str]:
        """生成錯誤XML檔案"""
        try:
            # 取得TDCC命名參數
            participant_code = request_data.get("brk_cod", "1480")
            transaction_code = "B02"
            option1 = request_data.get("option1", "0")
            option2 = request_data.get("option2", "1")
            # FPC B02檔名格式：參加人_交易代號_日期_option1_option2_序號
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

            logger.error(f"FPC B02錯誤檔案已生成: {xml_file_path}")
            return xml_file_path

        except Exception as e:
            logger.error(f"FPC B02錯誤檔案生成失敗: {str(e)}")
            return None
