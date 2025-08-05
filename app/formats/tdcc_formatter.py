from typing import Union, List
from abc import ABC, abstractmethod


class TDCCFormatter:
    """TDCC固定長度格式化工具"""
    
    @staticmethod
    def format_field(value: Union[str, int], length: int, field_type: str) -> str:
        """
        格式化欄位
        
        Args:
            value: 欄位值
            length: 欄位長度
            field_type: 欄位性質 ('X'=文字, '9'=數字)
        
        Returns:
            格式化後的字串
        """
        str_value = str(value) if value is not None else ""
        
        if field_type == "X":
            # 文字欄位：左對齊，右補空格
            return str_value.ljust(length)[:length]
        elif field_type == "9":
            # 數字欄位：右對齊，左補零
            return str_value.zfill(length)[-length:]
        else:
            raise ValueError(f"未知的欄位性質: {field_type}")
    
    @staticmethod
    def format_amount(amount: Union[int, float], length: int = 13) -> str:
        """格式化金額欄位（整數13位）"""
        return TDCCFormatter.format_field(int(amount), length, "9")
    
    @staticmethod
    def format_count(count: Union[int], length: int = 4) -> str:
        """格式化筆數欄位"""
        return TDCCFormatter.format_field(count, length, "9")
    
    @staticmethod
    def format_text(text: str, length: int) -> str:
        """格式化文字欄位"""
        return TDCCFormatter.format_field(text, length, "X")


class TDCCRecordFormatter(ABC):
    """TDCC記錄格式化基礎類"""
    
    def __init__(self, record_length: int):
        self.record_length = record_length
        self.formatter = TDCCFormatter()
    
    @abstractmethod
    def format_header(self, data: dict) -> str:
        """格式化首筆記錄"""
        pass
    
    @abstractmethod
    def format_detail(self, data: dict) -> str:
        """格式化明細記錄"""
        pass
    
    @abstractmethod
    def format_trailer(self) -> str:
        """格式化末筆記錄"""
        pass
    
    def generate_file_content(self, header_data: dict, detail_records: List[dict]) -> str:
        """生成完整檔案內容"""
        lines = []
        
        # 首筆
        lines.append(self.format_header(header_data))
        
        # 明細
        for detail in detail_records:
            lines.append(self.format_detail(detail))
        
        # 末筆
        lines.append(self.format_trailer())
        
        return "\n".join(lines)
    
    def validate_record_length(self, record: str) -> bool:
        """驗證記錄長度"""
        return len(record) == self.record_length