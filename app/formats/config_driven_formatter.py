import yaml
import os
from typing import Dict, List, Any, Optional
from app.formats.tdcc_formatter import TDCCFormatter
from app.utils.timezone import get_date_string, format_display_datetime


class ConfigDrivenFormatter:
    """配置驅動的TDCC格式化器"""
    
    def __init__(self, config_path: str):
        """
        初始化配置驅動格式化器
        
        Args:
            config_path: YAML配置檔案路徑
        """
        self.config_path = config_path
        self.config = self._load_config()
        self.formatter = TDCCFormatter()
    
    def _load_config(self) -> Dict[str, Any]:
        """載入YAML配置檔案"""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        except Exception as e:
            raise ValueError(f"無法載入配置檔案 {self.config_path}: {str(e)}")
    
    def get_format_config(self, format_name: str) -> Dict[str, Any]:
        """取得指定格式的配置"""
        # 自動偵測FPC類型
        fpc_type = None
        for key in self.config.keys():
            if key.startswith('fpc'):
                fpc_type = key
                break
        
        if not fpc_type:
            raise ValueError("找不到任何FPC配置")
        
        fpc_config = self.config.get(fpc_type, {})
        format_config = fpc_config.get(format_name)
        if not format_config:
            available_formats = [k for k in fpc_config.keys() if isinstance(fpc_config[k], dict)]
            raise ValueError(f"找不到格式 '{format_name}'，可用格式: {available_formats}")
        return format_config
    
    def format_record(self, section_config: Dict[str, Any], data: Dict[str, Any], 
                     request_data: Dict[str, Any] = None) -> str:
        """
        根據配置格式化記錄
        
        Args:
            section_config: 記錄段落配置 (header/detail/trailer)
            data: 資料字典
            request_data: 請求資料
        
        Returns:
            格式化後的記錄字串
        """
        fields = []
        
        for field_config in section_config.get('fields', []):
            value = self._get_field_value(field_config, data, request_data)
            formatted_value = self._format_field_value(field_config, value)
            fields.append(formatted_value)
        
        return "".join(fields)
    
    def _get_field_value(self, field_config: Dict[str, Any], data: Dict[str, Any], 
                        request_data: Dict[str, Any] = None) -> str:
        """取得欄位值"""
        source = field_config.get('source', 'value')
        field_name = field_config.get('name', '')
        
        if source == 'value' or 'value' in field_config:
            # 固定值
            value = field_config.get('value', '')
        elif source == 'dynamic':
            # 動態值
            value = self._get_dynamic_value(field_config, request_data)
        elif source == 'request':
            # 來自請求資料
            value = request_data.get(field_name, '') if request_data else ''
        elif source == 'detail':
            # 來自明細資料
            value = data.get(field_name, '')
        else:
            value = ''
        
        return str(value)
    
    def _get_dynamic_value(self, field_config: Dict[str, Any], 
                          request_data: Dict[str, Any] = None) -> str:
        """取得動態值"""
        field_name = field_config.get('name', '')
        format_type = field_config.get('format', '')
        
        if field_name == 'query_date':
            date_str = get_date_string()
            if format_type == 'roc_date':
                # 轉換為民國年
                if len(date_str) == 8:
                    year = int(date_str[:4]) - 1911
                    return f"{year:03d}{date_str[4:]}"
                return date_str
            # 對於FPC180，使用西元年格式
            return date_str
        elif field_name == 'query_time':
            return format_display_datetime().split()[1].replace(":", "")
        elif field_name == 'sequence':
            return request_data.get('file_no', '000000001') if request_data else '000000001'
        elif field_name == 'broker_code':
            return request_data.get('brk_cod', '') if request_data else ''
        
        return ''
    
    def _format_field_value(self, field_config: Dict[str, Any], value: str) -> str:
        """格式化欄位值"""
        field_type = field_config.get('type', 'X')
        length = field_config.get('length', 1)
        repeat = field_config.get('repeat', False)
        
        if repeat and value:
            # 重複字元填滿長度
            return value * length
        else:
            return self.formatter.format_field(value, length, field_type)
    
    def generate_file_content(self, format_name: str, header_data: Dict[str, Any], 
                            detail_records: List[Dict[str, Any]], 
                            request_data: Dict[str, Any] = None) -> str:
        """
        生成完整檔案內容
        
        Args:
            format_name: 格式名稱 (如 'daily_settlement' 或 'transaction_details')
            header_data: 首筆記錄資料
            detail_records: 明細記錄列表
            request_data: 請求資料
        
        Returns:
            完整檔案內容
        """
        format_config = self.get_format_config(format_name)
        lines = []
        
        # 首筆記錄
        if 'header' in format_config:
            header_record = self.format_record(
                format_config['header'], header_data, request_data
            )
            lines.append(header_record)
        
        # 明細記錄
        if 'detail' in format_config and detail_records:
            for detail_data in detail_records:
                detail_record = self.format_record(
                    format_config['detail'], detail_data, request_data
                )
                lines.append(detail_record)
        
        # 末筆記錄
        if 'trailer' in format_config:
            trailer_record = self.format_record(
                format_config['trailer'], {}, request_data
            )
            lines.append(trailer_record)
        
        return "\n".join(lines)
    
    def get_record_length(self, format_name: str) -> int:
        """取得記錄長度"""
        format_config = self.get_format_config(format_name)
        return format_config.get('record_length', 0)
    
    def get_format_description(self, format_name: str) -> str:
        """取得格式描述"""
        format_config = self.get_format_config(format_name)
        return format_config.get('description', '')
    
    def validate_record_length(self, record: str, format_name: str) -> bool:
        """驗證記錄長度"""
        expected_length = self.get_record_length(format_name)
        return len(record) == expected_length
    
    def get_mock_data(self, format_name: str, request_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """生成模擬資料"""
        broker_code = request_data.get('brk_cod', '1480')
        stocks = self.config.get('mock_data', {}).get('stocks', [])
        
        # 檢查是否為不同的FPC格式
        if 'fpc167' in self.config_path:
            return self._generate_fpc167_mock_data(format_name, broker_code, stocks)
        elif 'fpc180' in self.config_path:
            return self._generate_fpc180_mock_data(format_name, broker_code, stocks)
        else:
            return self._generate_fpc165_mock_data(broker_code, stocks)
    
    def _generate_fpc165_mock_data(self, broker_code: str, stocks: List[Dict]) -> List[Dict[str, Any]]:
        """生成FPC165模擬資料"""
        mock_records = []
        for i, stock in enumerate(stocks[:3]):  # 限制3筆資料
            base_amount = 10000000 * (i + 1)
            
            record = {
                'broker_code': broker_code,
                'stock_code': stock['code'],
                'prev_balance': base_amount * 5,
                'current_balance': base_amount * 6,
                'deposit_count': 5 - i,
                'deposit_amount': base_amount,
                'withdraw_count': 2 if i == 0 else 1,
                'withdraw_amount': base_amount // 5,
                'transfer_in_count': 1 if i == 0 else 0,
                'transfer_in_amount': base_amount // 2 if i == 0 else 0,
                'next_deposit_count': 0,
                'next_deposit_amount': 0,
                'next_withdraw_count': 1 if i < 2 else 0,
                'next_withdraw_amount': base_amount // 10 if i < 2 else 0,
                'prev_balance_sign': '+',
                'current_balance_sign': '+',
                'prev_balance_value': '+',
            }
            mock_records.append(record)
        
        return mock_records
    
    def _generate_fpc167_mock_data(self, format_name: str, broker_code: str, stocks: List[Dict]) -> List[Dict[str, Any]]:
        """生成FPC167模擬資料"""
        from app.utils.timezone import get_date_string
        import datetime
        
        mock_records = []
        today = get_date_string()
        current_time = datetime.datetime.now().strftime("%H%M%S")
        
        for i, stock in enumerate(stocks[:3]):  # 限制3筆資料
            base_amount = 5000000 * (i + 1)
            
            if format_name == "broker_relay":  # Option1=0
                record = {
                    'broker_code': broker_code,
                    'stock_code': stock['code'],
                    'transfer_out_account': f'ACC{1000 + i:04d}',
                    'transfer_in_account': f'ACC{2000 + i:04d}',
                    'transfer_amount': base_amount,
                    'transfer_date': today,
                    'transfer_time': current_time,
                    'reference_no': f'REF{1000 + i:06d}',
                    'status': '1'
                }
            elif format_name == "tdcc_transfer":  # Option1=1
                record = {
                    'broker_code': broker_code,
                    'stock_code': stock['code'],
                    'transfer_date': today[:7],  # YYYYMMD format
                    'transfer_amount': base_amount,
                    'transfer_in_broker': f'{int(broker_code) + 1:04d}',
                    'transfer_out_broker': broker_code,
                    'transfer_type_detail': '1',
                    'reference_no': f'TDC{1000 + i:06d}'
                }
            elif format_name == "securities_transfer_out":  # Option1=2
                record = {
                    'broker_code': broker_code,
                    'stock_code': stock['code'],
                    'transfer_date': today[:7],
                    'transfer_amount': base_amount,
                    'transfer_account': f'OUT{1000 + i:04d}',
                    'transfer_reason': '01',
                    'reference_no': f'OUT{1000 + i:06d}',
                    'transfer_institution': f'INST{i+1:03d}'
                }
            elif format_name == "acquisition_transfer":  # Option1=3
                record = {
                    'broker_code': broker_code,
                    'stock_code': stock['code'],
                    'transfer_date': today[:7],
                    'transfer_amount': base_amount,
                    'acquisition_account': f'ACQ{1000 + i:04d}',
                    'acquisition_price': 50000 + (i * 1000),
                    'reference_no': f'ACQ{1000 + i:06d}'
                }
            elif format_name == "loan_restriction_release":  # Option1=7
                record = {
                    'broker_code': broker_code,
                    'stock_code': stock['code'],
                    'release_date': today[:7],
                    'release_amount': base_amount,
                    'restriction_account': f'RES{1000 + i:04d}',
                    'restriction_type': '01',
                    'loan_contract_no': f'LOAN{1000 + i:010d}',
                    'reference_no': f'REL{1000 + i:06d}'
                }
            else:
                # 預設使用證商轉播格式
                record = {
                    'broker_code': broker_code,
                    'stock_code': stock['code'],
                    'transfer_out_account': f'DEF{1000 + i:04d}',
                    'transfer_in_account': f'DEF{2000 + i:04d}',
                    'transfer_amount': base_amount,
                    'transfer_date': today,
                    'transfer_time': current_time,
                    'reference_no': f'DEF{1000 + i:06d}',
                    'status': '1'
                }
            
            mock_records.append(record)
        
        return mock_records
    
    def _generate_fpc180_mock_data(self, format_name: str, broker_code: str, stocks: List[Dict]) -> List[Dict[str, Any]]:
        """生成FPC180模擬資料 - 集中市場/櫃檯市場交易明細"""
        from app.utils.timezone import get_date_string
        import datetime
        
        mock_records = []
        today = get_date_string()
        current_time = datetime.datetime.now().strftime("%H%M%S")
        orders = self.config.get('mock_data', {}).get('orders', [])
        
        for i, stock in enumerate(stocks[:3]):  # 限制3筆資料
            base_quantity = 1000 * (i + 1)
            base_amount = 50000000 + (i * 10000000)  # 含二位小數的金額格式
            order_info = orders[i % len(orders)] if orders else {'order_no': f'ORD{i+1:03d}', 'order_type': '1'}
            
            # FPC180交易明細格式
            record = {
                'stock_code': stock['code'],
                'broker_code': broker_code,
                'account_seq': f'{1000000 + i:07d}',  # 帳號流水號
                'order_no': order_info['order_no'],  # 委託書編號
                'trade_side': '0' if i % 2 == 0 else '1',  # 0=買, 1=賣
                'trade_date': today,  # 西元年格式
                'trade_quantity': base_quantity,  # 成交股數
                'trade_amount': base_amount,  # 成交金額(含二位小數)
                'order_type': order_info['order_type'],  # 委託類別
                'agent_finance_code': f'{int(broker_code) + 10:04d}',  # 代理之證金代號
                'accrued_interest': 0 if i == 0 else 50000 + (i * 10000),  # 應計利息
                'interest_tax': 0 if i == 0 else 5000 + (i * 1000),  # 利息累計稅款
                'error_code': ''  # 無錯誤
            }
            mock_records.append(record)
        
        return mock_records