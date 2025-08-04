import os
from typing import Dict, Any, Optional
from app.handlers.base_handler import BaseHandler
from app.models.xml_models import APIResponse, FPC162Request
from app.utils.timezone import get_current_time, format_display_datetime, get_date_string
from app.utils.tdcc_naming import TDCCNamingUtils
from loguru import logger


class FPC162Handler(BaseHandler):
    def process_request(self, request_data: Dict[str, Any]) -> APIResponse:
        try:
            # 解析FPC162請求
            fpc162_request = FPC162Request(**request_data)
            
            # 模擬生成劃撥轉帳存券不足資料
            response_file = self.generate_response_file(request_data)
            
            return APIResponse(
                success=True,
                message="FPC162劃撥轉帳存券不足資料查詢處理完成",
                data={
                    "tx_cod": fpc162_request.tx_cod,
                    "brk_cod": fpc162_request.brk_cod,
                    "broker_no": fpc162_request.broker_no,
                    "market_type": fpc162_request.market_type,
                    "processed_time": get_current_time().isoformat()
                },
                file_path=response_file
            )
            
        except Exception as e:
            logger.error(f"FPC162處理失敗: {str(e)}")
            return APIResponse(
                success=False,
                message=f"FPC162處理失敗: {str(e)}"
            )
    
    def generate_response_file(self, request_data: Dict[str, Any]) -> Optional[str]:
        try:
            # 取得TDCC命名參數
            participant_code = request_data.get('brk_cod', '9800')
            transaction_code = '162'
            market_type = request_data.get('market_type', '0')
            options = [market_type]
            sequence = TDCCNamingUtils.parse_sequence_number(request_data)
            
            # 確保目錄存在
            output_dir = "./data/files"
            os.makedirs(output_dir, exist_ok=True)
            
            # 生成臨時TXT檔案
            txt_filename = TDCCNamingUtils.generate_temp_txt_filename(
                participant_code, transaction_code, options, sequence
            )
            txt_file_path = os.path.join(output_dir, txt_filename)
            
            # 生成模擬資料內容
            content = self._generate_mock_data(request_data)
            
            with open(txt_file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            # 生成ZIP檔案
            zip_filename = TDCCNamingUtils.generate_success_filename(
                participant_code, transaction_code, options, sequence
            )
            zip_file_path = os.path.join(output_dir, zip_filename)
            
            if TDCCNamingUtils.create_zip_from_txt(txt_file_path, zip_file_path):
                # 刪除臨時TXT檔案
                os.remove(txt_file_path)
                logger.info(f"FPC162回應檔案已生成: {zip_file_path}")
                return zip_file_path
            else:
                logger.error("ZIP檔案創建失敗")
                return None
            
        except Exception as e:
            logger.error(f"FPC162檔案生成失敗: {str(e)}")
            # 生成錯誤XML檔案
            return self._generate_error_file(request_data, str(e))
    
    def _generate_mock_data(self, request_data: Dict[str, Any]) -> str:
        """生成模擬的劃撥轉帳存券不足資料"""
        timestamp = format_display_datetime()
        broker_no = request_data.get('broker_no', '0000')
        market_type = request_data.get('market_type', '0')
        market_name = "集中市場" if market_type == "0" else "櫃檯市場"
        
        return f"""劃撥轉帳存券不足資料查詢結果
====================================
查詢時間: {timestamp}
證券商代號: {broker_no}
市場別: {market_name} ({market_type})

存券不足明細:
股票代號    股票名稱      不足數量    單位
2330       台積電        1000        股
2317       鴻海          500         股
2454       聯發科        300         股

總計不足筆數: 3
====================================
本報表由TDCC系統自動產生"""
    
    def _generate_error_file(self, request_data: Dict[str, Any], error_message: str) -> Optional[str]:
        """生成錯誤XML檔案"""
        try:
            # 取得TDCC命名參數
            participant_code = request_data.get('brk_cod', '9800')
            transaction_code = '162'
            market_type = request_data.get('market_type', '0')
            options = [market_type]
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
            
            with open(xml_file_path, 'w', encoding='utf-8') as f:
                f.write(xml_content)
            
            logger.error(f"FPC162錯誤檔案已生成: {xml_file_path}")
            return xml_file_path
            
        except Exception as e:
            logger.error(f"FPC162錯誤檔案生成失敗: {str(e)}")
            return None