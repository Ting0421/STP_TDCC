#!/usr/bin/env python3
"""
測試XML模板系統
使用FPC165作為範例驗證模板驅動的XML解析和處理
"""

import sys
import os
sys.path.append('.')

from app.services.xml_template_manager import XMLTemplateManager
from app.services.generic_xml_parser import GenericXMLParser
from app.handlers.generic_handler import GenericHandler


def test_template_loading():
    """測試模板載入功能"""
    print("=== 測試模板載入 ===")
    
    template_manager = XMLTemplateManager()
    
    # 測試通用欄位載入
    common_fields = template_manager.load_common_fields()
    if common_fields:
        print("✓ 通用欄位定義載入成功")
        field_defs = common_fields.get('field_definitions', {})
        header_fields = len(field_defs.get('header', {}))
        body_fields = len(field_defs.get('body', {}))
        print(f"  Header欄位數量: {header_fields}")
        print(f"  Body欄位數量: {body_fields}")
        
        # 檢查BlueStar屬性
        bluestar_attrs = common_fields.get('xml_structure', {}).get('bluestar_attributes', {})
        print(f"  BlueStar xmlns: {bluestar_attrs.get('xmlns', 'N/A')}")
    else:
        print("✗ 通用欄位定義載入失敗")
        return False
    
    # 測試FPC165模板載入
    template = template_manager.load_template("165F_FTP")
    
    if template:
        print("✓ FPC165模板載入成功")
        print(f"  交易代碼: {template['metadata']['transaction_code']}")
        print(f"  功能代碼: {template['metadata']['function_code']}")
        print(f"  描述: {template['metadata']['description']}")
        print(f"  支援選項: {template['metadata']['supported_options']}")
        
        # 檢查繼承處理結果
        xml_parsing = template.get('xml_parsing', {})
        if xml_parsing:
            field_mappings = xml_parsing.get('field_mappings', {})
            header_mappings = len(field_mappings.get('header', {}))
            body_mappings = len(field_mappings.get('body', {}))
            print(f"  解析的Header欄位: {header_mappings}")
            print(f"  解析的Body欄位: {body_mappings}")
            
            default_values = xml_parsing.get('default_values', {})
            print(f"  預設值數量: {len(default_values)}")
        
        # 檢查檔案命名配置
        naming_config = template_manager.get_file_naming_config("165F_FTP")
        print(f"  檔案命名選項(全部): {naming_config.get('options_included', 'N/A')}")
        print(f"  檔案命名選項(999999): {naming_config.get('options_when_all_stocks', 'N/A')}")
        
        return True
    else:
        print("✗ FPC165模板載入失敗")
        return False


def test_xml_parsing():
    """測試XML解析功能"""
    print("\n=== 測試XML解析 ===")
    
    # 使用模板中的測試XML
    test_xml = '''<?xml version="1.0" encoding="UTF-8"?>
<Root>
    <Header>
        <version>1.0</version>
        <TX_COD>165</TX_COD>
        <BRK_COD>1480</BRK_COD>
        <BROKER_NO>001</BROKER_NO>
        <AUTOFTPFUN>165F_FTP</AUTOFTPFUN>
        <FILE_NO>000000001</FILE_NO>
    </Header>
    <Body>
        <STOCK_NO_LEN>06</STOCK_NO_LEN>
        <STOCK_NO>999999</STOCK_NO>
        <OPTION1_LEN>01</OPTION1_LEN>
        <OPTION1>0</OPTION1>
        <FILE_NO>000000001</FILE_NO>
    </Body>
</Root>'''
    
    try:
        parser = GenericXMLParser()
        result = parser.parse_xml(test_xml)
        
        print("✓ XML解析成功")
        print(f"  功能代碼: {result.get('autoftpfun')}")
        print(f"  交易代碼: {result.get('tx_cod')}")
        print(f"  證商代號: {result.get('brk_cod')}")
        print(f"  證券代號: {result.get('stock_no')}")
        print(f"  選項1: {result.get('option1')}")
        
        return result
        
    except Exception as e:
        print(f"✗ XML解析失敗: {str(e)}")
        return None


def test_message_generation():
    """測試訊息生成功能"""
    print("\n=== 測試訊息生成 ===")
    
    template_manager = XMLTemplateManager()
    
    # 測試成功訊息
    success_msg_0 = template_manager.get_response_message("165F_FTP", "0", True)
    success_msg_1 = template_manager.get_response_message("165F_FTP", "1", True)
    
    print(f"✓ Option1=0 成功訊息: {success_msg_0}")
    print(f"✓ Option1=1 成功訊息: {success_msg_1}")
    
    # 測試錯誤訊息
    error_msg = template_manager.get_response_message("165F_FTP", "0", False, "測試錯誤")
    print(f"✓ 錯誤訊息: {error_msg}")


def test_format_mapping():
    """測試格式對應功能"""
    print("\n=== 測試格式對應 ===")
    
    template_manager = XMLTemplateManager()
    
    format_0 = template_manager.get_format_mapping("165F_FTP", "0")
    format_1 = template_manager.get_format_mapping("165F_FTP", "1")
    
    print(f"✓ Option1=0 對應格式: {format_0}")
    print(f"✓ Option1=1 對應格式: {format_1}")


def test_supported_functions():
    """測試支援功能列表"""
    print("\n=== 測試支援功能列表 ===")
    
    template_manager = XMLTemplateManager()
    functions = template_manager.get_supported_functions()
    
    print("✓ 支援的功能代碼:")
    for func in functions:
        print(f"  - {func}")


def test_generic_handler():
    """測試通用處理器"""
    print("\n=== 測試通用處理器 ===")
    
    # 模擬請求資料
    request_data = {
        'autoftpfun': '165F_FTP',
        'tx_cod': '165',
        'brk_cod': '1480',
        'broker_no': '001',
        'stock_no': '999999',
        'option1': '0',
        'file_no': '000000001'
    }
    
    try:
        handler = GenericHandler("165F_FTP")
        
        # 檢查是否能正確載入配置
        if handler.formatter:
            print("✓ 格式化器載入成功")
        else:
            print("✗ 格式化器載入失敗 (可能因為格式配置檔案不存在)")
            return
        
        # 測試訊息生成
        template_manager = XMLTemplateManager()
        message = template_manager.get_response_message("165F_FTP", "0", True)
        print(f"✓ 回應訊息: {message}")
        
        # 測試檔案命名配置
        naming_config = template_manager.get_file_naming_config("165F_FTP")
        print(f"✓ 檔案命名配置: {naming_config}")
        
    except Exception as e:
        print(f"✗ 通用處理器測試失敗: {str(e)}")


def main():
    """主測試函數"""
    print("XML模板系統測試")
    print("=" * 50)
    
    # 執行各項測試
    success = True
    
    success &= test_template_loading()
    
    parsed_data = test_xml_parsing() 
    if not parsed_data:
        success = False
    
    test_message_generation()
    test_format_mapping()
    test_supported_functions()
    test_generic_handler()
    
    print("\n" + "=" * 50)
    if success:
        print("✓ 所有基本測試通過！")
        print("\n建議下一步:")
        print("1. 創建FPC167和FPC180的XML模板")
        print("2. 更新現有的XML解析器使用新的模板系統")
        print("3. 更新HandlerFactory使用GenericHandler")
        print("4. 執行完整的功能測試")
    else:
        print("✗ 部分測試失敗，請檢查配置")


if __name__ == "__main__":
    main()