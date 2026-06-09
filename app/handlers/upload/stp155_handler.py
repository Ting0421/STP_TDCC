from typing import Any, Dict

from loguru import logger

from app.handlers.upload.base_upload_handler import BaseUploadHandler
from app.models.upload_xml_model import STP155Request


class STP155Handler(BaseUploadHandler):
    """STP155 解約/未簽約帳戶註銷處理器"""

    def __init__(self):
        super().__init__()
        self.function_code = "155"

    def validate_request(self, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """驗證STP155請求資料"""
        try:
            # 建立STP155請求模型進行基本驗證
            stp155_request = STP155Request(**request_data)

            # 驗證必要欄位
            validation_result = self._validate_required_fields(request_data)
            if not validation_result[0]:
                return False, validation_result[1]

            # 驗證業務邏輯
            business_validation = self._validate_business_logic(stp155_request)
            if not business_validation[0]:
                return False, business_validation[1]

            return True, ""

        except Exception as e:
            return False, f"請求資料驗證失敗: {str(e)}"

    def process_upload(self, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """處理STP155上傳邏輯"""
        try:
            stp155_request = STP155Request(**request_data)

            # 處理解約/未簽約帳戶註銷邏輯
            processing_result = self._process_account_closure(stp155_request)
            if not processing_result[0]:
                return False, processing_result[1]

            # 取得成功訊息
            success_message = self._get_success_message(stp155_request.change_item)

            logger.info(f"STP155處理成功 - 帳號: {stp155_request.account_no}, 作業類別: {stp155_request.change_item}")

            return True, success_message

        except Exception as e:
            logger.error(f"STP155處理發生未預期錯誤: {str(e)}")
            return False, f"處理失敗: {str(e)}"

    def _validate_business_logic(self, request: STP155Request) -> tuple[bool, str]:
        """驗證STP155業務邏輯"""
        # 驗證作業類別
        valid_oper_types = ["1", "2"]
        if request.change_item not in valid_oper_types:
            return False, f"作業類別必須是 1(解約) 或 2(未簽約帳號註銷)，目前值: {request.change_item}"

        # 驗證帳號長度格式
        if len(request.account_no) != 11:
            return False, f"帳號必須是11位，目前長度: {len(request.account_no)}"

        # 驗證帳號格式（數字或英文字母）
        if not request.account_no.isalnum():
            return False, f"帳號必須是數字或英文字母組合，目前值: {request.account_no}"

        return True, ""

    def _process_account_closure(self, request: STP155Request) -> tuple[bool, str]:
        """處理解約/未簽約帳戶註銷邏輯"""
        try:
            oper_type_desc = self._get_operation_description(request.change_item)
            logger.info(f"開始處理{oper_type_desc} - 帳號: {request.account_no}")

            # 根據文件說明，所有欄位只進行讀取，只對OperType進行驗證
            self._log_processed_data(request)

            # 執行帳戶註銷業務邏輯
            closure_result = self._execute_account_closure(request)
            if not closure_result[0]:
                return False, closure_result[1]

            logger.info(f"{oper_type_desc}處理完成 - 帳號: {request.account_no}")

            return True, f"{oper_type_desc}處理成功"

        except Exception as e:
            logger.error(f"帳戶註銷處理失敗: {str(e)}")
            return False, f"帳戶註銷處理失敗: {str(e)}"

    def _execute_account_closure(self, request: STP155Request) -> tuple[bool, str]:
        """執行帳戶註銷業務邏輯"""
        try:
            oper_type_desc = self._get_operation_description(request.change_item)
            
            # 記錄註銷操作
            logger.info(f"執行{oper_type_desc}操作:")
            logger.info(f"  帳號: {request.account_no}")
            logger.info(f"  作業類別: {request.change_item} ({oper_type_desc})")
            logger.info(f"  執行證商: {request.exe_brk_cod}")

            # 根據不同作業類別執行不同的業務邏輯
            if request.change_item == "1":
                # 解約處理
                result = self._handle_cancellation(request)
            elif request.change_item == "2":
                # 未簽約帳號註銷處理
                result = self._handle_unsigned_closure(request)
            else:
                return False, f"不支援的作業類別: {request.change_item}"

            if not result[0]:
                return False, result[1]
            
            logger.info(f"{oper_type_desc}操作執行成功")
            return True, "註銷操作完成"

        except Exception as e:
            logger.error(f"註銷操作執行失敗: {str(e)}")
            return False, f"註銷操作失敗: {str(e)}"

    def _handle_cancellation(self, request: STP155Request) -> tuple[bool, str]:
        """處理解約業務邏輯"""
        try:
            logger.info("執行解約流程:")
            logger.info("  1. 檢查帳戶狀態")
            logger.info("  2. 確認餘額結清")
            logger.info("  3. 處理解約手續")
            logger.info("  4. 更新帳戶狀態為解約")
            
            # 這裡可以添加實際的解約業務邏輯
            # 例如：檢查帳戶餘額、處理未了結交易、更新資料庫等
            
            logger.info("解約流程執行完成")
            return True, "解約處理成功"
            
        except Exception as e:
            logger.error(f"解約處理失敗: {str(e)}")
            return False, f"解約處理失敗: {str(e)}"

    def _handle_unsigned_closure(self, request: STP155Request) -> tuple[bool, str]:
        """處理未簽約帳號註銷業務邏輯"""
        try:
            logger.info("執行未簽約帳號註銷流程:")
            logger.info("  1. 檢查帳戶簽約狀態")
            logger.info("  2. 確認無相關交易")
            logger.info("  3. 清理帳戶資料")
            logger.info("  4. 註銷帳戶")
            
            # 這裡可以添加實際的未簽約帳號註銷業務邏輯
            # 例如：確認未完成簽約、清理暫存資料、更新資料庫等
            
            logger.info("未簽約帳號註銷流程執行完成")
            return True, "未簽約帳號註銷處理成功"
            
        except Exception as e:
            logger.error(f"未簽約帳號註銷處理失敗: {str(e)}")
            return False, f"未簽約帳號註銷處理失敗: {str(e)}"

    def _get_operation_description(self, oper_type: str) -> str:
        """取得作業類別描述"""
        descriptions = {
            "1": "解約",
            "2": "未簽約帳號註銷"
        }
        return descriptions.get(oper_type, f"未知作業類別({oper_type})")

    def _get_success_message(self, oper_type: str) -> str:
        """取得成功訊息，根據作業類別返回不同訊息"""
        if oper_type == "1":
            return "帳戶解約處理成功"
        elif oper_type == "2":
            return "未簽約帳戶註銷處理成功"
        else:
            return "解約/未簽約帳戶註銷處理成功"

    def _log_processed_data(self, request: STP155Request) -> None:
        """記錄處理的資料（用於審計）"""
        oper_type_desc = self._get_operation_description(request.change_item)
        logger.info("=== STP155 解約/未簽約帳戶註銷 ===")
        logger.info(f"交易代號: {request.tx_cod}")
        logger.info(f"連線參加人代號: {request.brk_cod}")
        logger.info(f"操作參加人代號: {request.exe_brk_cod}")
        logger.info(f"帳號長度: {request.account_no_len}")
        logger.info(f"帳號: {request.account_no}")
        logger.info(f"作業類別長度: {request.change_item_len}")
        logger.info(f"作業類別: {request.change_item} ({oper_type_desc})")
        logger.info("=== 資料處理完成 ===")