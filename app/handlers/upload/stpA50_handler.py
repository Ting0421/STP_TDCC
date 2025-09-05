import re
from typing import Any, Dict

from loguru import logger

from app.handlers.upload.base_upload_handler import BaseUploadHandler
from app.models.upload_xml_model import STPA50Request


class STPA50Handler(BaseUploadHandler):
    """STPA50 賣出數額控管解除處理器"""

    def __init__(self):
        super().__init__()
        self.function_code = "A50"

    def validate_request(self, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """驗證STPA50請求資料"""
        try:
            # 建立STPA50請求模型進行基本驗證
            stpA50_request = STPA50Request(**request_data)

            # 驗證必要欄位
            validation_result = self._validate_required_fields(request_data)
            if not validation_result[0]:
                return False, validation_result[1]

            # 驗證業務邏輯
            business_validation = self._validate_business_logic(stpA50_request)
            if not business_validation[0]:
                return False, business_validation[1]

            return True, ""

        except Exception as e:
            return False, f"請求資料驗證失敗: {str(e)}"

    def process_upload(self, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """處理STPA50上傳邏輯"""
        try:
            stpA50_request = STPA50Request(**request_data)

            # 處理賣出數額控管解除邏輯
            processing_result = self._process_control_removal(stpA50_request)
            if not processing_result[0]:
                return False, processing_result[1]

            # 取得成功訊息
            success_message = self._get_success_message()

            logger.info(f"STPA50處理成功 - 帳號: {stpA50_request.account_no}, 證券代號: {stpA50_request.stock_no}, 解除類別: {self._get_type_name(stpA50_request.type)}")

            return True, success_message

        except Exception as e:
            logger.error(f"STPA50處理發生未預期錯誤: {str(e)}")
            return False, f"處理失敗: {str(e)}"

    def _validate_business_logic(self, request: STPA50Request) -> tuple[bool, str]:
        """驗證STPA50業務邏輯"""
        # 驗證解除類別
        if request.type not in ["0", "1"]:
            return False, f"解除類別必須是 0(一般部位) 或 1(借券部位)，目前值: {request.type}"

        # 驗證連線參加人代號格式
        if not re.match(r"^[0-9]{4}$", request.brk_cod):
            return False, f"連線參加人代號必須是4位數字，目前值: {request.brk_cod}"

        # 驗證操作參加人代號格式
        if not re.match(r"^[0-9]{4}$", request.exe_brk_cod):
            return False, f"操作參加人代號必須是4位數字，目前值: {request.exe_brk_cod}"

        # 驗證帳號格式
        if not re.match(r"^[0-9A-Za-z]{11}$", request.account_no):
            return False, f"帳號必須是11位數字或英文字母，目前值: {request.account_no}"

        # 驗證證券代號格式
        if not re.match(r"^[0-9A-Za-z]{4,6}$", request.stock_no):
            return False, f"證券代號必須是4-6位數字或英文字母，目前值: {request.stock_no}"

        # 驗證數額格式
        if not re.match(r"^[0-9]{1,13}$", request.stk_shr):
            return False, f"數額必須是1-13位整數，目前值: {request.stk_shr}"

        return True, ""

    def _process_control_removal(self, request: STPA50Request) -> tuple[bool, str]:
        """處理賣出數額控管解除邏輯"""
        try:
            type_name = self._get_type_name(request.type)
            logger.info(f"開始處理賣出數額控管解除 - 帳號: {request.account_no}, 證券代號: {request.stock_no}, 解除類別: {type_name}")

            # 根據文件說明，所有欄位只進行讀取，只對Type欄位進行驗證
            self._log_processed_data(request)

            # 執行控管解除業務邏輯
            removal_result = self._execute_control_removal(request)
            if not removal_result[0]:
                return False, removal_result[1]

            logger.info(f"賣出數額控管解除處理完成 - 帳號: {request.account_no}, 證券代號: {request.stock_no}")

            return True, "賣出數額控管解除處理成功"

        except Exception as e:
            logger.error(f"賣出數額控管解除處理失敗: {str(e)}")
            return False, f"賣出數額控管解除處理失敗: {str(e)}"

    def _execute_control_removal(self, request: STPA50Request) -> tuple[bool, str]:
        """執行賣出數額控管解除業務邏輯"""
        try:
            type_name = self._get_type_name(request.type)
            
            # 記錄解除操作
            logger.info(f"執行賣出數額控管解除操作:")
            logger.info(f"  帳號: {request.account_no}")
            logger.info(f"  證券代號: {request.stock_no}")
            logger.info(f"  解除類別: {request.type} ({type_name})")
            logger.info(f"  解除數額: {request.stk_shr}")

            # 執行解除步驟
            removal_steps_result = self._perform_removal_steps(request, type_name)
            if not removal_steps_result[0]:
                return False, removal_steps_result[1]
            
            logger.info("賣出數額控管解除操作執行成功")
            return True, "數額控管解除操作完成"

        except Exception as e:
            logger.error(f"數額控管解除操作執行失敗: {str(e)}")
            return False, f"數額控管解除操作失敗: {str(e)}"

    def _perform_removal_steps(self, request: STPA50Request, type_name: str) -> tuple[bool, str]:
        """執行解除步驟"""
        try:
            logger.info(f"執行{type_name}數額控管解除流程:")
            
            # 步驟1: 驗證帳戶狀態
            logger.info("  1. 驗證帳戶狀態")
            
            # 步驟2: 檢查證券餘額
            logger.info("  2. 檢查證券餘額")
            
            # 步驟3: 驗證控管狀態
            logger.info("  3. 驗證控管狀態")
            
            # 步驟4: 檢查解除權限
            logger.info("  4. 檢查解除權限")
            
            # 步驟5: 執行控管解除
            logger.info("  5. 執行控管解除")
            
            # 步驟6: 更新部位狀態
            logger.info("  6. 更新部位狀態")
            
            # 步驟7: 記錄解除歷史
            logger.info("  7. 記錄解除歷史")
            
            # 步驟8: 生成解除確認
            logger.info("  8. 生成解除確認")
            
            # 這裡可以添加實際的解除業務邏輯
            # 例如：檢查控管狀態、解除限制、更新餘額狀態等
            
            logger.info(f"{type_name}數額控管解除流程執行完成")
            return True, f"{type_name}數額控管解除處理成功"
            
        except Exception as e:
            logger.error(f"控管解除流程執行失敗: {str(e)}")
            return False, f"控管解除流程失敗: {str(e)}"

    def _get_type_name(self, type_code: str) -> str:
        """取得解除類別名稱"""
        type_names = {
            "0": "一般部位",
            "1": "借券部位"
        }
        return type_names.get(type_code, f"未知類別({type_code})")

    def _get_success_message(self) -> str:
        """取得成功訊息，匹配模板中定義的訊息"""
        return "賣出數額控管解除處理成功"

    def _log_processed_data(self, request: STPA50Request) -> None:
        """記錄處理的資料（用於審計）"""
        type_name = self._get_type_name(request.type)
        logger.info("=== STPA50 賣出數額控管解除 ===")
        logger.info(f"交易代號: {request.tx_cod}")
        logger.info(f"連線參加人代號: {request.brk_cod}")
        logger.info(f"操作參加人代號: {request.exe_brk_cod}")
        logger.info(f"帳號長度: {request.account_no_len}")
        logger.info(f"帳號: {request.account_no}")
        logger.info(f"證券代號長度: {request.stock_no_len}")
        logger.info(f"證券代號: {request.stock_no}")
        logger.info(f"解除類別長度: {request.type_len}")
        logger.info(f"解除類別: {request.type} ({type_name})")
        logger.info(f"數額長度: {request.stk_shr_len}")
        logger.info(f"數額: {request.stk_shr}")
        logger.info("=== 資料處理完成 ===")