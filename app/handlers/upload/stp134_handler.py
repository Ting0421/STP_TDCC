from typing import Any, Dict

from loguru import logger

from app.handlers.upload.base_upload_handler import BaseUploadHandler
from app.models.upload_xml_model import STP134Request


class STP134Handler(BaseUploadHandler):
    """STP134 保管機構客戶買進撥轉處理器"""

    def __init__(self):
        super().__init__()
        self.function_code = "134"

    def validate_request(self, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """驗證STP134請求資料"""
        try:
            # 建立STP134請求模型進行基本驗證
            stp134_request = STP134Request(**request_data)

            # 驗證必要欄位
            validation_result = self._validate_required_fields(request_data)
            if not validation_result[0]:
                return False, validation_result[1]

            # 驗證業務邏輯
            business_validation = self._validate_business_logic(stp134_request)
            if not business_validation[0]:
                return False, business_validation[1]

            return True, ""

        except Exception as e:
            return False, f"請求資料驗證失敗: {str(e)}"

    def process_upload(self, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """處理STP134上傳邏輯"""
        try:
            stp134_request = STP134Request(**request_data)

            # 處理保管機構客戶買進撥轉邏輯
            processing_result = self._process_custody_transfer(stp134_request)
            if not processing_result[0]:
                return False, processing_result[1]

            # 取得成功訊息
            success_message = self._get_success_message()

            logger.info(f"STP134處理成功 - 匯出帳號: {stp134_request.out_account_no}, 匯入帳號: {stp134_request.in_account_no}")

            return True, success_message

        except Exception as e:
            logger.error(f"STP134處理發生未預期錯誤: {str(e)}")
            return False, f"處理失敗: {str(e)}"

    def _validate_business_logic(self, request: STP134Request) -> tuple[bool, str]:
        """驗證STP134業務邏輯"""
        # 驗證證券代號格式 (4-6位數字或英文字母)
        if not request.stock_no or len(request.stock_no) < 4 or len(request.stock_no) > 6:
            return False, f"證券代號必須是4-6位數字或英文字母，目前值: {request.stock_no}"

        # 驗證數額格式 (整數13位+小數2位，共15位以內)
        if not request.stk_shr.isdigit() or len(request.stk_shr) > 15:
            return False, f"數額必須是15位以內的數字(整數13位+小數2位)，目前值: {request.stk_shr}"

        # 驗證數額不能為0
        if int(request.stk_shr) <= 0:
            return False, f"數額必須大於0，目前值: {request.stk_shr}"

        # 驗證匯出帳號和匯入帳號不能相同
        if request.out_account_no == request.in_account_no:
            return False, "匯出帳號和匯入帳號不能相同"

        # 驗證帳號長度格式
        if len(request.out_account_no) != 11:
            return False, f"匯出帳號必須是11位，目前長度: {len(request.out_account_no)}"

        if len(request.in_account_no) != 11:
            return False, f"匯入帳號必須是11位，目前長度: {len(request.in_account_no)}"

        # 驗證數額長度設定是否合理 (3-15位對應的16進制)
        stk_shr_len_hex = int(request.stk_shr_len, 16)  # 轉換16進制為十進制
        if stk_shr_len_hex < 3 or stk_shr_len_hex > 15:
            return False, f"數額長度設定不合理，應為3-15位(16進制03-0F)，目前值: {request.stk_shr_len}"

        return True, ""

    def _process_custody_transfer(self, request: STP134Request) -> tuple[bool, str]:
        """處理保管機構客戶買進撥轉邏輯"""
        try:
            logger.info(f"開始處理保管機構客戶買進撥轉 - 證券: {request.stock_no}, 數額: {request.stk_shr}")

            # 根據文件說明，所有欄位只進行讀取，無特殊驗證欄位
            self._log_processed_data(request)

            # 執行撥轉業務邏輯
            transfer_result = self._execute_custody_transfer(request)
            if not transfer_result[0]:
                return False, transfer_result[1]

            logger.info(f"保管機構客戶買進撥轉處理完成 - 匯出: {request.out_account_no} -> 匯入: {request.in_account_no}")

            return True, "保管機構客戶買進撥轉處理成功"

        except Exception as e:
            logger.error(f"保管機構客戶買進撥轉處理失敗: {str(e)}")
            return False, f"保管機構客戶買進撥轉處理失敗: {str(e)}"

    def _execute_custody_transfer(self, request: STP134Request) -> tuple[bool, str]:
        """執行保管機構客戶買進撥轉業務邏輯"""
        try:
            # 記錄撥轉操作
            logger.info(f"執行保管機構客戶買進撥轉操作:")
            logger.info(f"  證券代號: {request.stock_no}")
            logger.info(f"  撥轉數額: {request.stk_shr} (整數13位+小數2位格式)")
            logger.info(f"  匯出帳號: {request.out_account_no}")
            logger.info(f"  匯入帳號: {request.in_account_no}")

            # 解析數額格式 (整數13位+小數2位，無小數補0，股票以股為單位)
            formatted_amount = self._format_amount_display(request.stk_shr)
            logger.info(f"  格式化數額: {formatted_amount}")

            # 這裡可以添加實際的撥轉業務邏輯
            # 例如：檢查保管機構權限、執行買進撥轉、更新資料庫等
            
            # 模擬撥轉成功
            logger.info("保管機構客戶買進撥轉操作執行成功")
            return True, "撥轉操作完成"

        except Exception as e:
            logger.error(f"撥轉操作執行失敗: {str(e)}")
            return False, f"撥轉操作失敗: {str(e)}"

    def _format_amount_display(self, stk_shr: str) -> str:
        """格式化數額顯示 (整數13位+小數2位格式)"""
        try:
            # 將數額轉換為浮點數進行格式化
            if len(stk_shr) <= 2:
                # 如果長度<=2，視為純小數
                amount_float = float(stk_shr) / 100
            else:
                # 否則，最後兩位為小數位
                integer_part = stk_shr[:-2] or "0"
                decimal_part = stk_shr[-2:]
                amount_float = float(f"{integer_part}.{decimal_part}")
            
            return f"{amount_float:.2f}"
        except Exception:
            # 如果格式化失敗，返回原始值
            return stk_shr

    def _get_success_message(self) -> str:
        """取得成功訊息，匹配模板中定義的訊息"""
        return "保管機構客戶買進撥轉處理成功"

    def _log_processed_data(self, request: STP134Request) -> None:
        """記錄處理的資料（用於審計）"""
        logger.info("=== STP134 保管機構客戶買進撥轉 ===")
        logger.info(f"交易代號: {request.tx_cod}")
        logger.info(f"連線參加人代號: {request.brk_cod}")
        logger.info(f"操作參加人代號: {request.exe_brk_cod}")
        logger.info(f"匯出帳號長度: {request.out_account_no_len}")
        logger.info(f"匯出帳號: {request.out_account_no}")
        logger.info(f"匯入帳號長度: {request.in_account_no_len}")
        logger.info(f"匯入帳號: {request.in_account_no}")
        logger.info(f"證券代號長度: {request.stock_no_len}")
        logger.info(f"證券代號: {request.stock_no}")
        logger.info(f"數額長度: {request.stk_shr_len}")
        logger.info(f"數額: {request.stk_shr}")
        logger.info(f"格式化數額: {self._format_amount_display(request.stk_shr)}")
        logger.info("=== 資料處理完成 ===")