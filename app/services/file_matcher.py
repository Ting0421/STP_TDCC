import os
import glob
from typing import Optional, Dict, Any
from loguru import logger


class FileMatcherService:
    """檔案匹配服務，用於從預設檔案中找到匹配的檔案"""
    
    def __init__(self, dynamic_files_path: str = "./resources/dynamic"):
        self.dynamic_files_path = dynamic_files_path
    
    def find_matching_file(self, target_filename: str) -> Optional[str]:
        """
        根據目標檔名找到匹配的檔案
        新的檔案命名規則: brkid_filecode_yyyymmdd_[option1_....option5]_SN
        
        Args:
            target_filename: 目標檔名，例如 "1480_165_20250806_1_1_000001" 或 "1480_167_20250806_4_000001"
            
        Returns:
            匹配的檔案路徑，如果找不到則返回 None
        """
        try:
            # 解析目標檔名: brkid_filecode_yyyymmdd_[option1_....option5]_SN
            parts = target_filename.split('_')
            if len(parts) < 4:
                logger.error(f"無效的檔名格式 (至少需要4個部分: brkid_filecode_date_sequence): {target_filename}")
                return None
            
            brkid = parts[0]            # 1480
            filecode = parts[1]         # 165, 167, B02 等
            date = parts[2]             # 20250806 (將被忽略，使用 * 匹配)
            sequence = parts[-1]        # 000001 (最後一個部分，將被替換為999999)
            
            # 提取中間的option參數 (從第3個到倒數第2個)
            # 如果只有4個部分 (brkid_filecode_date_sequence)，則沒有option
            # 如果有5個部分 (brkid_filecode_date_option1_sequence)，則有1個option
            # 依此類推...
            if len(parts) == 4:
                options = []  # 沒有option: brkid_filecode_date_sequence
            else:
                options = parts[3:-1]  # 有option: brkid_filecode_date_[options...]_sequence
            
            logger.info(f"解析檔名: brkid={brkid}, filecode={filecode}, date={date}, options={options}, sequence={sequence}")
            
            # 建立萬用字元匹配模式
            if options:
                # 有option: {brkid}_{filecode}_*_{options}_999999.*
                options_str = "_".join(options)
                pattern = f"{brkid}_{filecode}_*_{options_str}_999999.*"
            else:
                # 沒有option: {brkid}_{filecode}_*_999999.*
                pattern = f"{brkid}_{filecode}_*_999999.*"
            
            search_pattern = os.path.join(self.dynamic_files_path, pattern)
            
            logger.info(f"搜尋模式: {search_pattern}")
            
            # 搜尋匹配的檔案
            matching_files = glob.glob(search_pattern)
            
            if not matching_files:
                logger.warning(f"找不到匹配的檔案: {search_pattern}")
                return None
            
            if len(matching_files) > 1:
                logger.warning(f"找到多個匹配檔案: {matching_files}，使用第一個")
            
            matched_file = matching_files[0]
            logger.info(f"找到匹配檔案: {matched_file}")
            
            return matched_file
            
        except Exception as e:
            logger.error(f"檔案匹配失敗: {str(e)}")
            return None
    
    def copy_and_rename_file(self, source_file: str, target_filename: str, output_dir: str = "./data/files") -> Optional[str]:
        """
        複製並重新命名檔案
        
        Args:
            source_file: 來源檔案路徑
            target_filename: 目標檔名 (不包含副檔名)
            output_dir: 輸出目錄
            
        Returns:
            新檔案的完整路徑，失敗則返回 None
        """
        try:
            # 確保輸出目錄存在
            os.makedirs(output_dir, exist_ok=True)
            
            # 建立目標檔案路徑
            target_file_path = os.path.join(output_dir, f"{target_filename}.txt")
            
            # 複製檔案
            with open(source_file, 'r', encoding='utf-8') as src:
                content = src.read()
            
            with open(target_file_path, 'w', encoding='utf-8') as dst:
                dst.write(content)
            
            logger.info(f"檔案已複製並重新命名: {source_file} -> {target_file_path}")
            return target_file_path
            
        except Exception as e:
            logger.error(f"檔案複製失敗: {str(e)}")
            return None
    
    def create_zip_file(self, txt_file_path: str, zip_filename: str, output_dir: str = "./data/files") -> Optional[str]:
        """
        建立ZIP檔案
        
        Args:
            txt_file_path: TXT檔案路徑
            zip_filename: ZIP檔名 (不包含副檔名)
            output_dir: 輸出目錄
            
        Returns:
            ZIP檔案路徑，失敗則返回 None
        """
        try:
            import zipfile
            
            zip_file_path = os.path.join(output_dir, f"{zip_filename}.zip")
            
            with zipfile.ZipFile(zip_file_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                # 取得檔案名稱 (不含路徑)
                txt_filename = os.path.basename(txt_file_path)
                zipf.write(txt_file_path, txt_filename)
            
            logger.info(f"ZIP檔案已建立: {zip_file_path}")
            return zip_file_path
            
        except Exception as e:
            logger.error(f"ZIP檔案建立失敗: {str(e)}")
            return None
    
    def process_file_request(self, request_data: Dict[str, Any]) -> Optional[str]:
        """
        處理檔案請求的完整流程
        支援動態 0~5個 option 參數
        
        Args:
            request_data: 請求資料
            
        Returns:
            最終ZIP檔案路徑，失敗則返回 None
        """
        try:
            from app.utils.tdcc_naming import TDCCNamingUtils
            
            # 產生目標檔名
            participant_code = request_data.get("brk_cod", "1480")
            transaction_code = request_data.get("tx_cod", "165")
            sequence = TDCCNamingUtils.parse_sequence_number(request_data)
            
            # 動態提取所有存在的option參數 (option1~option5)
            options = []
            for i in range(1, 6):  # option1 到 option5
                option_key = f"option{i}"
                if option_key in request_data and request_data[option_key] is not None:
                    options.append(request_data[option_key])
                else:
                    # 如果某個option不存在，停止搜尋後續option (保持順序性)
                    break
            
            logger.info(f"動態提取option參數: {options}")
            
            # 生成檔名 (不包含副檔名)
            # 如果沒有option，則傳入空列表
            target_filename = TDCCNamingUtils.generate_base_filename(
                participant_code, transaction_code, options if options else [], sequence
            )
            
            logger.info(f"目標檔名: {target_filename}")
            
            # 1. 找到匹配的檔案
            matched_file = self.find_matching_file(target_filename)
            if not matched_file:
                return None
            
            # 2. 複製並重新命名檔案
            txt_file_path = self.copy_and_rename_file(matched_file, target_filename)
            if not txt_file_path:
                return None
            
            # 3. 建立ZIP檔案
            zip_file_path = self.create_zip_file(txt_file_path, target_filename)
            if not zip_file_path:
                return None
            
            # 4. 清理臨時TXT檔案
            try:
                os.remove(txt_file_path)
                logger.info(f"臨時檔案已刪除: {txt_file_path}")
            except Exception as e:
                logger.warning(f"臨時檔案刪除失敗: {str(e)}")
            
            return zip_file_path
            
        except Exception as e:
            logger.error(f"檔案處理流程失敗: {str(e)}")
            return None