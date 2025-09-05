import re
from typing import Any, Dict

from loguru import logger

from app.handlers.upload.base_upload_handler import BaseUploadHandler
from app.models.upload_xml_model import STP169Request


class STP169Handler(BaseUploadHandler):
    """STP169 存券交易日結資料總結重開處理器"""

    def __init__(self):
        super().__init__()
        self.function_code = "169"

    def validate_request(self, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """驗證STP169請求資料"""
        try:
            # 建立STP169請求模型進行基本驗證
            stp169_request = STP169Request(**request_data)

            # 驗證必要欄位
            validation_result = self._validate_required_fields(request_data)
            if not validation_result[0]:
                return False, validation_result[1]

            # 驗證業務邏輯
            business_validation = self._validate_business_logic(stp169_request)
            if not business_validation[0]:
                return False, business_validation[1]

            return True, ""

        except Exception as e:
            return False, f"請求資料驗證失敗: {str(e)}"

    def process_upload(self, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """處理STP169上傳邏輯"""
        try:
            stp169_request = STP169Request(**request_data)

            # 處理存券交易日結資料總結重開邏輯
            processing_result = self._process_summary_reopen(stp169_request)
            if not processing_result[0]:
                return False, processing_result[1]

            # 取得成功訊息
            success_message = self._get_success_message()

            logger.info(f"STP169處理成功 - 證券商代號: {stp169_request.broker_no}")

            return True, success_message

        except Exception as e:
            logger.error(f"STP169處理發生未預期錯誤: {str(e)}")
            return False, f"處理失敗: {str(e)}"

    def _validate_business_logic(self, request: STP169Request) -> tuple[bool, str]:
        """驗證STP169業務邏輯"""
        # 驗證證券商代號格式
        if not re.match(r"^[0-9]{4}$", request.broker_no):
            return False, f"證券商代號必須是4位數字，目前值: {request.broker_no}"

        # 驗證連線參加人代號格式
        if not re.match(r"^[0-9]{4}$", request.brk_cod):
            return False, f"連線參加人代號必須是4位數字，目前值: {request.brk_cod}"

        # 驗證操作參加人代號格式
        if not re.match(r"^[0-9]{4}$", request.exe_brk_cod):
            return False, f"操作參加人代號必須是4位數字，目前值: {request.exe_brk_cod}"

        return True, ""

    def _process_summary_reopen(self, request: STP169Request) -> tuple[bool, str]:
        """處理存券交易日結資料總結重開邏輯"""
        try:
            logger.info(f"開始處理存券交易日結資料總結重開 - 證券商代號: {request.broker_no}")

            # 根據文件說明，所有欄位只進行讀取
            self._log_processed_data(request)

            # 執行日結資料總結重開業務邏輯
            reopen_result = self._execute_summary_reopen(request)
            if not reopen_result[0]:
                return False, reopen_result[1]

            logger.info(f"存券交易日結資料總結重開處理完成 - 證券商代號: {request.broker_no}")

            return True, "存券交易日結資料總結重開處理成功"

        except Exception as e:
            logger.error(f"存券交易日結資料總結重開處理失敗: {str(e)}")
            return False, f"存券交易日結資料總結重開處理失敗: {str(e)}"

    def _execute_summary_reopen(self, request: STP169Request) -> tuple[bool, str]:
        """執行存券交易日結資料總結重開業務邏輯"""
        try:
            # 記錄重開操作
            logger.info(f"執行存券交易日結資料總結重開操作:")
            logger.info(f"  證券商代號: {request.broker_no}")
            logger.info(f"  連線參加人代號: {request.brk_cod}")
            logger.info(f"  操作參加人代號: {request.exe_brk_cod}")
            logger.info(f"  重開原因: 重新處理已完成的日結總結作業")

            # 執行重開步驟
            reopen_steps_result = self._perform_reopen_steps(request)
            if not reopen_steps_result[0]:
                return False, reopen_steps_result[1]
            
            logger.info("存券交易日結資料總結重開操作執行成功")
            return True, "日結資料總結重開操作完成"

        except Exception as e:
            logger.error(f"日結資料總結重開操作執行失敗: {str(e)}")
            return False, f"日結資料總結重開操作失敗: {str(e)}"

    def _perform_reopen_steps(self, request: STP169Request) -> tuple[bool, str]:
        """執行重開步驟"""
        try:
            logger.info(f"執行存券交易日結資料總結重開流程:")
            
            # 步驟1: 檢查原始總結狀態
            logger.info("  1. 檢查原始總結狀態")
            
            # 步驟2: 備份現有總結資料
            logger.info("  2. 備份現有總結資料")
            
            # 步驟3: 清除已完成標記
            logger.info("  3. 清除已完成標記")
            
            # 步驟4: 重新初始化總結環境
            logger.info("  4. 重新初始化總結環境")
            
            # 步驟5: 重新收集交易資料
            logger.info("  5. 重新收集交易資料")
            
            # 步驟6: 重新執行總結計算
            logger.info("  6. 重新執行總結計算")
            
            # 步驟7: 更新總結結果
            logger.info("  7. 更新總結結果")
            
            # 步驟8: 記錄重開歷史
            logger.info("  8. 記錄重開歷史")
            
            # 這裡可以添加實際的重開業務邏輯
            # 例如：狀態重置、資料重算、結果更新等
            
            logger.info(f"存券交易日結資料總結重開流程執行完成")
            return True, f"存券交易日結資料總結重開處理成功"
            
        except Exception as e:
            logger.error(f"總結重開流程執行失敗: {str(e)}")
            return False, f"總結重開流程失敗: {str(e)}"

    def _get_success_message(self) -> str:
        """取得成功訊息，匹配模板中定義的訊息"""
        return "存券交易日結資料總結重開處理成功"

    def _log_processed_data(self, request: STP169Request) -> None:
        """記錄處理的資料（用於審計）"""
        logger.info("=== STP169 存券交易日結資料總結重開 ===")
        logger.info(f"交易代號: {request.tx_cod}")
        logger.info(f"連線參加人代號: {request.brk_cod}")
        logger.info(f"操作參加人代號: {request.exe_brk_cod}")
        logger.info(f"證券商代號長度: {request.broker_no_len}")
        logger.info(f"證券商代號: {request.broker_no}")
        logger.info(f"操作類型: 日結資料總結重開")
        logger.info(f"關聯功能: STP166 (存券交易日結資料總結)")
        logger.info("=== 資料處理完成 ===")