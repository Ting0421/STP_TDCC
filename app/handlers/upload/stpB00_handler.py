from typing import Any, Dict

from loguru import logger

from app.handlers.upload.base_upload_handler import BaseUploadHandler
from app.models.upload_xml_model import STPB00Request


class STPB00Handler(BaseUploadHandler):
    """STPB00 傳送資料清檔處理器"""

    def __init__(self):
        super().__init__()
        self.function_code = "B00"

    def validate_request(self, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """驗證STPB00請求資料"""
        try:
            # 建立STPB00請求模型進行基本驗證
            stpb00_request = STPB00Request(**request_data)

            # 驗證必要欄位
            validation_result = self._validate_required_fields(request_data)
            if not validation_result[0]:
                return False, validation_result[1]

            # 驗證業務邏輯
            business_validation = self._validate_business_logic(stpb00_request)
            if not business_validation[0]:
                return False, business_validation[1]

            return True, ""

        except Exception as e:
            return False, f"請求資料驗證失敗: {str(e)}"

    def process_upload(self, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """處理STPB00上傳邏輯"""
        try:
            stpb00_request = STPB00Request(**request_data)

            # 處理資料清檔邏輯
            processing_result = self._process_data_clearing(stpb00_request)
            if not processing_result[0]:
                return False, processing_result[1]

            # 根據OperType取得對應的成功訊息
            oper_type = stpb00_request.oper_type
            success_message = self._get_success_message(oper_type)

            logger.info(
                f"STPB00處理成功 - 證券商: {stpb00_request.sender_no}, 類型: {self._get_oper_type_description(oper_type)}"
            )

            return True, success_message

        except Exception as e:
            logger.error(f"STPB00處理發生未預期錯誤: {str(e)}")
            return False, f"處理失敗: {str(e)}"

    def _validate_business_logic(self, request: STPB00Request) -> tuple[bool, str]:
        """驗證STPB00業務邏輯"""
        # 驗證OperType
        if request.oper_type not in ["1", "2"]:
            return False, f"OperType必須是1(交割資料)或2(信用附檔資料)，目前值: {request.oper_type}"

        # 驗證RemittanceDate格式 (YYYMMDD，7位數字)
        if not request.remittance_date.isdigit() or len(request.remittance_date) != 7:
            return False, f"RemittanceDate必須是7位數字(YYYMMDD格式)，目前值: {request.remittance_date}"

        # 驗證年份範圍 (民國年，應該在合理範圍內)
        try:
            year = int(request.remittance_date[:3])
            month = int(request.remittance_date[3:5])
            day = int(request.remittance_date[5:7])

            # 檢查民國年份範圍 (90-150年)
            if year < 90 or year > 150:
                return False, f"民國年份應在90-150年範圍內，目前值: {year}年"

            # 檢查月份範圍
            if month < 1 or month > 12:
                return False, f"月份應在1-12範圍內，目前值: {month}月"

            # 檢查日期範圍
            if day < 1 or day > 31:
                return False, f"日期應在1-31範圍內，目前值: {day}日"

        except ValueError:
            return False, f"RemittanceDate格式錯誤，無法解析日期: {request.remittance_date}"

        # 驗證證券商代號
        if not request.sender_no or len(request.sender_no) < 2:
            return False, f"證券商代號不可為空且長度至少2位，目前值: {request.sender_no}"

        return True, ""

    def _process_data_clearing(self, request: STPB00Request) -> tuple[bool, str]:
        """處理資料清檔邏輯"""
        try:
            # 記錄清檔請求
            logger.info(
                f"開始處理資料清檔 - 證券商: {request.sender_no}, 日期: {request.remittance_date}, 類型: {request.oper_type}"
            )

            # 模擬清檔處理邏輯
            if request.oper_type == "1":
                # 交割資料清檔處理
                logger.info("執行交割資料清檔...")
                # 這裡會實際執行交割資料的清除邏輯

            elif request.oper_type == "2":
                # 信用附檔資料清檔處理
                logger.info("執行信用附檔資料清檔...")
                # 這裡會實際執行信用附檔資料的清除邏輯

            # 記錄清檔完成
            logger.info(
                f"資料清檔處理完成 - 證券商: {request.sender_no}, 類型: {self._get_oper_type_description(request.oper_type)}"
            )

            return True, "資料清檔處理成功"

        except Exception as e:
            logger.error(f"資料清檔處理失敗: {str(e)}")
            return False, f"資料清檔處理失敗: {str(e)}"

    def _get_oper_type_description(self, oper_type: str) -> str:
        """取得操作類型描述"""
        descriptions = {"1": "交割資料", "2": "信用附檔資料"}
        return descriptions.get(oper_type, f"未知類型({oper_type})")

    def _get_success_message(self, oper_type: str) -> str:
        """根據操作類型取得成功訊息，匹配模板中定義的訊息"""
        # 對應stpb00_template.yaml中的success messages
        messages = {"1": "交割資料清檔處理成功", "2": "信用附檔資料清檔處理成功"}
        return messages.get(oper_type, "STPB00傳送資料清檔處理成功")
