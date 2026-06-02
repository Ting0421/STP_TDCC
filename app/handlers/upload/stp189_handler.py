import re
from typing import Any, Dict

from loguru import logger

from app.handlers.upload.base_upload_handler import BaseUploadHandler
from app.models.upload_xml_model import STP189Request


class STP189Handler(BaseUploadHandler):
    """STP189 交割清單資料總結重開處理器"""

    # 合法 Market / Currency 值（189 不接受 9 = 不允許組合值）
    _ALLOWED_MARKETS = {"0", "1", "2"}
    _ALLOWED_CURRENCIES = {"0", "1"}

    def __init__(self):
        super().__init__()
        self.function_code = "189"

    def validate_request(self, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """驗證STP189請求資料"""
        try:
            # 建立STP189請求模型進行基本驗證
            stp189_request = STP189Request(**request_data)

            # 驗證必要欄位
            validation_result = self._validate_required_fields(request_data)
            if not validation_result[0]:
                return False, validation_result[1]

            # 驗證業務邏輯
            business_validation = self._validate_business_logic(stp189_request)
            if not business_validation[0]:
                return False, business_validation[1]

            return True, ""

        except Exception as e:
            return False, f"請求資料驗證失敗: {str(e)}"

    def process_upload(self, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """處理STP189上傳邏輯"""
        try:
            stp189_request = STP189Request(**request_data)

            # 處理交割清單資料總結重開邏輯
            processing_result = self._process_summary_reopen(stp189_request)
            if not processing_result[0]:
                return False, processing_result[1]

            # 取得成功訊息
            success_message = self._get_success_message()

            logger.info(
                f"STP189處理成功 - 證券商代號: {stp189_request.broker_no}, "
                f"市場別: {stp189_request.market}, 幣別: {stp189_request.currency}"
            )

            return True, success_message

        except Exception as e:
            logger.error(f"STP189處理發生未預期錯誤: {str(e)}")
            return False, f"處理失敗: {str(e)}"

    def _validate_business_logic(self, request: STP189Request) -> tuple[bool, str]:
        """驗證STP189業務邏輯"""
        # 驗證證券商代號格式
        if not re.match(r"^[0-9]{4}$", request.broker_no):
            return False, f"證券商代號必須是4位數字，目前值: {request.broker_no}"

        # 驗證連線參加人代號格式
        if not re.match(r"^[0-9]{4}$", request.brk_cod):
            return False, f"連線參加人代號必須是4位數字，目前值: {request.brk_cod}"

        # 驗證操作參加人代號格式
        if not re.match(r"^[0-9]{4}$", request.exe_brk_cod):
            return False, f"操作參加人代號必須是4位數字，目前值: {request.exe_brk_cod}"

        # 驗證市場別（189 接受 0=集中 / 1=櫃檯 / 2=興櫃；不接受 9 組合值）
        if request.market not in self._ALLOWED_MARKETS:
            return False, f"市場別必須是 0/1/2，目前值: {request.market}"

        # 驗證幣別（189 接受 0=新台幣 / 1=外幣；不接受 9 組合值）
        if request.currency not in self._ALLOWED_CURRENCIES:
            return False, f"幣別必須是 0/1，目前值: {request.currency}"

        return True, ""

    def _process_summary_reopen(self, request: STP189Request) -> tuple[bool, str]:
        """處理交割清單資料總結重開邏輯"""
        try:
            logger.info(f"開始處理交割清單資料總結重開 - 證券商代號: {request.broker_no}")

            # 根據文件說明，所有欄位只進行讀取
            self._log_processed_data(request)

            # 執行交割清單重開業務邏輯
            reopen_result = self._execute_summary_reopen(request)
            if not reopen_result[0]:
                return False, reopen_result[1]

            logger.info(f"交割清單資料總結重開處理完成 - 證券商代號: {request.broker_no}")

            return True, "交割清單資料總結重開處理成功"

        except Exception as e:
            logger.error(f"交割清單資料總結重開處理失敗: {str(e)}")
            return False, f"交割清單資料總結重開處理失敗: {str(e)}"

    def _execute_summary_reopen(self, request: STP189Request) -> tuple[bool, str]:
        """執行交割清單資料總結重開業務邏輯"""
        try:
            logger.info("執行交割清單資料總結重開操作:")
            logger.info(f"  證券商代號: {request.broker_no}")
            logger.info(f"  連線參加人代號: {request.brk_cod}")
            logger.info(f"  操作參加人代號: {request.exe_brk_cod}")
            logger.info(f"  市場別: {request.market}")
            logger.info(f"  幣別: {request.currency}")
            logger.info("  重開原因: 重新處理已完成的交割清單總結作業")

            # 執行重開步驟
            reopen_steps_result = self._perform_reopen_steps(request)
            if not reopen_steps_result[0]:
                return False, reopen_steps_result[1]

            logger.info("交割清單資料總結重開操作執行成功")
            return True, "交割清單資料總結重開操作完成"

        except Exception as e:
            logger.error(f"交割清單資料總結重開操作執行失敗: {str(e)}")
            return False, f"交割清單資料總結重開操作失敗: {str(e)}"

    def _perform_reopen_steps(self, request: STP189Request) -> tuple[bool, str]:
        """執行重開步驟"""
        try:
            logger.info("執行交割清單資料總結重開流程:")

            # 步驟1: 檢查原始總結狀態
            logger.info("  1. 檢查原始總結狀態")

            # 步驟2: 備份現有總結資料
            logger.info("  2. 備份現有總結資料")

            # 步驟3: 清除已完成標記
            logger.info("  3. 清除已完成標記")

            # 步驟4: 依市場別/幣別重新初始化
            logger.info("  4. 依市場別/幣別重新初始化")

            # 步驟5: 重新收集交割清單資料
            logger.info("  5. 重新收集交割清單資料")

            # 步驟6: 重新執行總結計算
            logger.info("  6. 重新執行總結計算")

            # 步驟7: 更新總結結果
            logger.info("  7. 更新總結結果")

            # 步驟8: 記錄重開歷史
            logger.info("  8. 記錄重開歷史")

            logger.info("交割清單資料總結重開流程執行完成")
            return True, "交割清單資料總結重開處理成功"

        except Exception as e:
            logger.error(f"總結重開流程執行失敗: {str(e)}")
            return False, f"總結重開流程失敗: {str(e)}"

    def _get_success_message(self) -> str:
        """取得成功訊息，匹配模板中定義的訊息"""
        return "交割清單資料總結重開處理成功"

    def _log_processed_data(self, request: STP189Request) -> None:
        """記錄處理的資料（用於審計）"""
        logger.info("=== STP189 交割清單資料總結重開 ===")
        logger.info(f"交易代號: {request.tx_cod}")
        logger.info(f"連線參加人代號: {request.brk_cod}")
        logger.info(f"操作參加人代號: {request.exe_brk_cod}")
        logger.info(f"證券商代號長度: {request.broker_no_len}")
        logger.info(f"證券商代號: {request.broker_no}")
        logger.info(f"市場別長度: {request.market_len}")
        logger.info(f"市場別: {request.market}")
        logger.info(f"幣別長度: {request.currency_len}")
        logger.info(f"幣別: {request.currency}")
        logger.info("操作類型: 交割清單資料總結重開")
        logger.info("關聯功能: STP186 (交割清單資料總結)")
        logger.info("=== 資料處理完成 ===")
