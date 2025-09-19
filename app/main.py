import sys
from datetime import datetime
from typing import Optional

import uvicorn
from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI, Header, Request
from fastapi.responses import Response
from loguru import logger
from lxml import etree

from app.api import sftp
from app.core.handler_factory import HandlerFactory
from app.core.tdcc_error_handler import TDCCErrorHandler, TDCCErrorType, TDCCErrorCategory, TDCCError
from app.core.xml_field_validator import XMLFieldValidator
from app.services.daily_upload_services import DailyUploadService
from app.services.download_xml_template_manager import DownloadXMLTemplateManager
from app.services.soap_service import SOAPService
from app.services.upload_xml_template_manager import UploadXMLTemplateManager
from config.settings import settings

# 設定日誌
logger.remove()
logger.add(sys.stdout, level="INFO")
logger.add("logs/app.log", rotation="1 day", retention="30 days", level="DEBUG")

app = FastAPI(title="TDCC SFTP Service", description="TDCC 集保資訊自動化收檔服務", version="1.0.0")

xml_template_manager = DownloadXMLTemplateManager()
upload_template_manager = UploadXMLTemplateManager()
soap_service = SOAPService()
scheduler = BackgroundScheduler()


app.include_router(sftp.router)


@app.on_event("startup")
async def startup_event():
    logger.info("TDCC SFTP Service 啟動中...")

    logger.info("啟動 APScheduler 排程服務")
    scheduler.add_job(DailyUploadService().execute, "cron", hour=3, minute=0)
    scheduler.start()

    logger.info(f"支援的業務代碼: {HandlerFactory.get_supported_functions()}")


@app.get("/")
async def root():
    return {
        "service": "TDCC SFTP Service",
        "version": "1.0.0",
        "timestamp": datetime.now().isoformat(),
        "supported_functions": HandlerFactory.get_supported_functions(),
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}


@app.get("/supported-functions")
async def get_supported_functions():
    """取得所有支援的業務功能"""
    return HandlerFactory.get_supported_functions()


@app.post("/", response_class=Response)
async def soap_endpoint(request: Request, authorization: Optional[str] = Header(None)):
    """SOAP端點，處理來自.NET客戶端的請求"""
    try:
        # 讀取SOAP請求內容
        soap_content = await request.body()
        soap_str = soap_content.decode("utf-8")

        logger.info("收到SOAP請求")

        # 驗證認證
        if not soap_service.validate_credentials(authorization):
            logger.warning("認證失敗")
            # 認證失敗屬於系統級錯誤
            error = TDCCErrorHandler.handle_system_error("認證失敗", "UNKNOWN")
            error_response = error.to_response_xml()
            soap_response = TDCCErrorHandler.wrap_in_soap_envelope(error_response)
            return Response(content=soap_response, media_type="text/xml", status_code=401)

        # 解析SOAP請求
        soap_data = soap_service.parse_soap_request(soap_str)
        xml_content = soap_data["xml_content"]
        rq_uid = soap_data.get("rq_uid")

        if not xml_content:
            # 沒有XML內容屬於XML驗證錯誤
            error = TDCCErrorHandler.handle_missing_tag("XML content", "UNKNOWN", rq_uid)
            error_response = error.to_response_xml()
            soap_response = TDCCErrorHandler.wrap_in_soap_envelope(error_response)
            return Response(content=soap_response, media_type="text/xml")

        # 智能識別功能類型並解析XML內容
        try:
            function_code, parsed_data = await _parse_xml_content(xml_content, rq_uid)
            logger.info(f"SOAP請求解析到功能代碼: {function_code}")
        except ValueError as e:
            # XML 解析或驗證失敗，直接回傳錯誤
            if str(e).startswith("TDCC_ERROR:"):
                # 如果是已格式化的 TDCC 錯誤回應，直接回傳
                error_response = str(e)[11:]  # 移除 "TDCC_ERROR:" 前綴
                return Response(content=error_response, media_type="text/xml")
            else:
                # 其他錯誤統一使用交易訊息格式檢核回覆
                error = TDCCError(
                    category=TDCCErrorCategory.XML_VALIDATION_ERROR,
                    message=str(e),
                    function_code="UNKNOWN",
                    rq_uid=rq_uid
                )
                error_response = error.to_response_xml()
                soap_response = TDCCErrorHandler.wrap_in_soap_envelope(error_response)
                return Response(content=soap_response, media_type="text/xml")

        # 處理請求
        try:
            handler = HandlerFactory.get_handler(function_code)
            result = handler.handle_request(parsed_data)
        except Exception as e:
            logger.error(f"Handler 處理失敗: {str(e)}")
            # Handler處理失敗統一使用交易訊息格式檢核回覆
            error = TDCCError(
                category=TDCCErrorCategory.XML_VALIDATION_ERROR,
                message=f"處理失敗: {str(e)}",
                function_code=function_code,
                rq_uid=rq_uid
            )
            error_response = error.to_response_xml()
            soap_response = TDCCErrorHandler.wrap_in_soap_envelope(error_response)
            return Response(content=soap_response, media_type="text/xml")

        # 根據功能類型生成對應的SOAP回應
        supported_upload_functions = HandlerFactory.get_supported_functions()["upload_functions"]
        if function_code in supported_upload_functions:
            # Upload 功能：直接返回處理器生成的 XML 回應
            response_xml = result.data.get("response_xml", "") if result.data else ""
            if not response_xml:
                # 如果沒有 response_xml，生成錯誤回應
                error = TDCCError(
                    category=TDCCErrorCategory.XML_VALIDATION_ERROR,
                    message=result.message or "Upload 處理失敗",
                    function_code=function_code,
                    rq_uid=rq_uid
                )
                error_response = error.to_response_xml()
                soap_response = TDCCErrorHandler.wrap_in_soap_envelope(error_response)
                return Response(content=soap_response, media_type="text/xml")
            else:
                # 包裝 Upload XML 回應到 SOAP envelope
                soap_response = TDCCErrorHandler.wrap_in_soap_envelope(response_xml)
        else:
            # Download 功能：使用 Download Response Handler
            from app.core.download_response_handler import DownloadResponseHandler
            download_handler = DownloadResponseHandler()
            
            if result.success:
                if result.file_path:
                    # 成功且有檔案 - 使用交易訊息格式檢核回覆
                    success_message = download_handler.handle_success(result.file_path)

                    # 使用交易訊息格式檢核回覆格式
                    success_xml = f'''<BlueStar MsgName="{function_code}"
          xmlns="http://www.cedar.com.tw/bluestar/"
          RqUid="{rq_uid or ''}"
          Status="0">
    <StatusCode>0</StatusCode>
    <Response>XML validation succeeded</Response>
</BlueStar>'''
                    soap_response = TDCCErrorHandler.wrap_in_soap_envelope(success_xml)
                else:
                    # 成功但沒有檔案，使用交易訊息格式檢核回覆
                    error = TDCCError(
                        category=TDCCErrorCategory.XML_VALIDATION_ERROR,
                        message="處理成功但未產生檔案",
                        function_code=function_code,
                        rq_uid=rq_uid
                    )
                    error_response = error.to_response_xml()
                    soap_response = TDCCErrorHandler.wrap_in_soap_envelope(error_response)
                    return Response(content=soap_response, media_type="text/xml")
            else:
                # 失敗：產生錯誤 XML 並上傳
                failure_message = download_handler.handle_failure(
                    result.message or "Download 處理失敗",
                    function_code,
                    parsed_data
                )

                # 失敗也使用交易訊息格式檢核回覆格式
                success_xml = f'''<BlueStar MsgName="{function_code}"
          xmlns="http://www.cedar.com.tw/bluestar/"
          RqUid="{rq_uid or ''}"
          Status="0">
    <StatusCode>0</StatusCode>
    <Response>XML validation succeeded</Response>
</BlueStar>'''
                soap_response = TDCCErrorHandler.wrap_in_soap_envelope(success_xml)

        return Response(content=soap_response, media_type="text/xml")

    except ValueError as e:
        logger.error(f"SOAP業務邏輯錯誤: {str(e)}")
        # 業務邏輯錯誤統一使用交易訊息格式檢核回覆
        error = TDCCError(
            category=TDCCErrorCategory.XML_VALIDATION_ERROR,
            message=str(e),
            function_code=locals().get("function_code", "UNKNOWN"),
            rq_uid=locals().get("rq_uid")
        )
        error_response = error.to_response_xml()
        soap_response = TDCCErrorHandler.wrap_in_soap_envelope(error_response)
        return Response(content=soap_response, media_type="text/xml")

    except Exception as e:
        logger.error(f"SOAP處理錯誤: {str(e)}")
        # 其他未處理的錯誤統一使用交易訊息格式檢核回覆
        error = TDCCError(
            category=TDCCErrorCategory.XML_VALIDATION_ERROR,
            message=f"內部伺服器錯誤: {str(e)}",
            function_code=locals().get("function_code", "UNKNOWN"),
            rq_uid=locals().get("rq_uid")
        )
        error_response = error.to_response_xml()
        soap_response = TDCCErrorHandler.wrap_in_soap_envelope(error_response)
        return Response(content=soap_response, media_type="text/xml", status_code=500)






async def _parse_xml_content(xml_content: str, rq_uid: Optional[str] = None):
    """智能識別XML內容類型並使用對應的解析器"""
    try:
        # 先嘗試簡單解析以取得功能代碼
        root = etree.fromstring(xml_content.encode("utf-8"))

        # 檢查是否有 autoftpfun 欄位 (Download 功能)
        autoftpfun_element = None
        possible_autoftpfun_tags = [
            ".//{http://www.cedar.com.tw/bluestar/}autoftpfun",
            ".//{http://www.cedar.com.tw/bluestar/}AutoFtpFun",
            ".//{http://www.cedar.com.tw/bluestar/}AUTOFTPFUN",
            ".//autoftpfun",
            ".//AutoFtpFun",
            ".//AUTOFTPFUN",
        ]

        for tag_path in possible_autoftpfun_tags:
            autoftpfun_element = root.find(tag_path)
            if autoftpfun_element is not None and autoftpfun_element.text:
                break

        if autoftpfun_element is not None and autoftpfun_element.text:
            # 這是 Download 功能 (取得檔案)
            function_code = autoftpfun_element.text.strip()
            
            # 統一的欄位集合驗證 - 檢查缺少和多餘的欄位
            validation_error = XMLFieldValidator.validate_complete_field_set(
                xml_content, function_code, xml_template_manager, function_code, rq_uid
            )

            # 如果有驗證錯誤，根據錯誤類型處理
            if validation_error:
                # 直接使用 XMLFieldValidator 返回的 TDCCError 物件
                validation_xml = validation_error.to_response_xml()
                soap_response = TDCCErrorHandler.wrap_in_soap_envelope(validation_xml)

                # 判斷錯誤類型：缺少必要欄位 vs 未定義欄位
                is_missing_field = "Missing required tag:" in validation_error.message
                is_unknown_field = "Unknown tag:" in validation_error.message

                if is_missing_field:
                    # 缺少必要欄位：需要判斷是否影響檔案組成
                    missing_tag = validation_error.message.split("Missing required tag: ")[1]

                    # 動態讀取檔案組成必要欄位 (基於模板配置)
                    file_composition_fields = xml_template_manager._get_file_composition_fields(function_code)

                    if missing_tag in file_composition_fields:
                        # 缺少檔案組成必要欄位：只回覆SOAP訊息，不產生檔案
                        logger.info(f"缺少檔案組成必要欄位 {missing_tag}，僅回覆SOAP訊息，不產生檔案")
                    else:
                        # 缺少非檔案組成欄位：產生錯誤檔案
                        logger.info(f"缺少非檔案組成欄位 {missing_tag}，產生錯誤檔案")
                        should_generate_file = True

                elif is_unknown_field:
                    # 未定義欄位：產生錯誤檔案並上傳
                    logger.info("發現未定義欄位，產生錯誤檔案")
                    should_generate_file = True

                # 產生錯誤檔案的統一邏輯
                if locals().get('should_generate_file', False):
                    # 提取基本欄位以生成正確的錯誤檔名
                    try:
                        basic_request_data = xml_template_manager._extract_basic_fields_for_error_file(xml_content)
                    except Exception as e:
                        logger.warning(f"無法提取基本欄位，使用預設命名: {str(e)}")
                        basic_request_data = {}

                    # 產生錯誤檔案並延遲上傳
                    from app.core.download_response_handler import DownloadResponseHandler
                    import threading
                    import time

                    response_handler = DownloadResponseHandler()
                    error_file = response_handler.generate_error_xml_file_from_xml(
                        validation_error.to_response_xml(), function_code, basic_request_data
                    )

                    if error_file:
                        # 延遲2秒上傳
                        def delayed_upload():
                            time.sleep(2)
                            response_handler.upload_file_to_sftp(error_file)
                            logger.info(f"欄位驗證錯誤檔案已上傳: {error_file}")

                        threading.Thread(target=delayed_upload, daemon=True).start()

                raise ValueError(f"TDCC_ERROR:{soap_response}")

            # 解析 XML 以獲取請求資料（驗證已通過）
            parsed_data = xml_template_manager.parse_xml_with_template(xml_content, function_code)

            # 如果解析失敗，處理解析錯誤
            if parsed_data is None:
                # XML解析失敗，統一使用格式檢核回覆
                parse_error = TDCCError(
                    category=TDCCErrorCategory.XML_VALIDATION_ERROR,
                    message=f"模板解析失敗: {function_code}",
                    function_code=function_code,
                    rq_uid=rq_uid
                ).to_response_xml()
                soap_response = TDCCErrorHandler.wrap_in_soap_envelope(parse_error)
                raise ValueError(f"TDCC_ERROR:{soap_response}")
            
            logger.info(f"識別為Download功能: {function_code}")
            return function_code, parsed_data

        # 檢查 MsgName 屬性 (Upload 功能)
        msg_name = root.get("MsgName", "")
        if msg_name:
            # 檢查是否為支援的Upload功能代碼 (純數字如140、146、152，或特殊格式如B00)
            supported_upload_functions = HandlerFactory.get_supported_functions()["upload_functions"]
            if msg_name in supported_upload_functions:
                # 這是 Upload 功能 (要求檔案)
                
                # 先進行欄位驗證 - 使用新的錯誤分類
                validation_error = XMLFieldValidator.validate_xml_fields(
                    xml_content, msg_name, upload_template_manager, msg_name, rq_uid
                )

                # 如果是XML驗證錯誤(未定義欄位)，直接回覆格式檢核錯誤
                if validation_error and validation_error.category == TDCCErrorCategory.XML_VALIDATION_ERROR:
                    # Upload功能直接回覆交易訊息格式檢核回覆，不產生檔案
                    validation_response = validation_error.to_response_xml()
                    soap_response = TDCCErrorHandler.wrap_in_soap_envelope(validation_response)
                    raise ValueError(f"TDCC_ERROR:{soap_response}")

                # 解析 XML
                parsed_data = upload_template_manager.parse_xml_with_template(xml_content, msg_name)

                # 如果是其他驗證錯誤，在 parsed_data 中加入錯誤資訊
                if validation_error:
                    parsed_data = parsed_data or {}
                    parsed_data["field_validation_error"] = validation_error
                if parsed_data is None:
                    error_response = TDCCErrorHandler.create_error_response(
                        TDCCErrorType.BUSINESS_LOGIC_ERROR,
                        msg_name,
                        f"Upload模板解析失敗: {msg_name}",
                        rq_uid
                    )
                    raise ValueError(f"TDCC_ERROR:{error_response}")
                
                logger.info(f"識別為Upload功能: {msg_name}")
                return msg_name, parsed_data

        # 如果都不匹配，嘗試從XML中提取功能代碼
        logger.warning("無法識別XML功能類型，嘗試提取功能代碼")
        # 嘗試尋找任何可能的功能代碼欄位
        for element in root.iter():
            if element.text and element.text.endswith("F_FTP"):
                function_code = element.text.strip()
                parsed_data = xml_template_manager.parse_xml_with_template(xml_content, function_code)
                if parsed_data is not None:
                    logger.info(f"成功解析功能代碼: {function_code}")
                    return function_code, parsed_data

        # 無法識別功能類型 - 使用交易訊息格式檢核回覆
        error = TDCCError(
            category=TDCCErrorCategory.XML_VALIDATION_ERROR,
            message="無法識別XML功能類型，且無法提取有效的功能代碼",
            function_code="UNKNOWN",
            rq_uid=rq_uid
        )
        error_response = error.to_response_xml()
        soap_response = TDCCErrorHandler.wrap_in_soap_envelope(error_response)
        raise ValueError(f"TDCC_ERROR:{soap_response}")

    except Exception as e:
        logger.error(f"XML內容解析失敗: {str(e)}")
        # 如果已經是 TDCC 錯誤，直接傳遞
        if str(e).startswith("TDCC_ERROR:"):
            raise
        # 其他錯誤都包裝成交易訊息格式檢核回覆
        error = TDCCError(
            category=TDCCErrorCategory.XML_VALIDATION_ERROR,
            message=f"XML格式錯誤: {str(e)}",
            function_code="UNKNOWN",
            rq_uid=rq_uid
        )
        error_response = error.to_response_xml()
        soap_response = TDCCErrorHandler.wrap_in_soap_envelope(error_response)
        raise ValueError(f"TDCC_ERROR:{soap_response}")






if __name__ == "__main__":
    uvicorn.run("main:app", host=settings.api_host, port=settings.api_port, reload=settings.api_debug)
