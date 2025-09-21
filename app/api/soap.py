"""
SOAP 相關端點
"""

import threading
import time
from typing import Optional

from fastapi import APIRouter, Header, Request
from fastapi.responses import Response
from loguru import logger
from lxml import etree

from app.core.handler_factory import HandlerFactory
from app.core.tdcc_error_handler import TDCCError, TDCCErrorHandler, TDCCErrorCategory
from app.core.xml_field_validator import XMLFieldValidator
from app.services.download_xml_template_manager import DownloadXMLTemplateManager
from app.services.soap_service import SOAPService
from app.services.upload_xml_template_manager import UploadXMLTemplateManager

router = APIRouter(prefix="/soap", tags=["SOAP 處理"])

soap_service = SOAPService()
xml_template_manager = DownloadXMLTemplateManager()
upload_template_manager = UploadXMLTemplateManager()


@router.post("/download", response_class=Response)
async def soap_download_endpoint(request: Request, authorization: Optional[str] = Header(None)):
    """SOAP下載端點，專門處理Download功能（取得檔案）"""
    try:
        # 讀取SOAP請求內容
        soap_content = await request.body()
        soap_str = soap_content.decode("utf-8")

        logger.info("收到SOAP Download請求")

        # 驗證認證
        if not soap_service.validate_credentials(authorization):
            logger.warning("認證失敗")
            error = TDCCErrorHandler.handle_system_error("認證失敗", "UNKNOWN")
            error_response = error.to_response_xml()
            soap_response = TDCCErrorHandler.wrap_in_soap_envelope(error_response)
            return Response(content=soap_response, media_type="text/xml", status_code=401)

        # 解析SOAP請求
        soap_data = soap_service.parse_soap_request(soap_str)
        xml_content = soap_data["xml_content"]
        rq_uid = soap_data.get("rq_uid")

        if not xml_content:
            error = TDCCErrorHandler.handle_missing_tag("XML content", "UNKNOWN", rq_uid)
            error_response = error.to_response_xml()
            soap_response = TDCCErrorHandler.wrap_in_soap_envelope(error_response)
            return Response(content=soap_response, media_type="text/xml")

        # 解析Download XML內容
        try:
            function_code, parsed_data = await _parse_download_xml_content(xml_content, rq_uid)
            logger.info(f"SOAP Download請求解析到功能代碼: {function_code}")
        except ValueError as e:
            if str(e).startswith("TDCC_ERROR:"):
                error_response = str(e)[11:]
                return Response(content=error_response, media_type="text/xml")
            else:
                error = TDCCError(
                    category=TDCCErrorCategory.XML_VALIDATION_ERROR,
                    message=str(e),
                    function_code="UNKNOWN",
                    rq_uid=rq_uid
                )
                error_response = error.to_response_xml()
                soap_response = TDCCErrorHandler.wrap_in_soap_envelope(error_response)
                return Response(content=soap_response, media_type="text/xml")

        # 處理Download請求
        try:
            handler = HandlerFactory.get_handler(function_code)
            result = handler.handle_request(parsed_data)
        except Exception as e:
            logger.error(f"Download Handler 處理失敗: {str(e)}")
            error = TDCCError(
                category=TDCCErrorCategory.XML_VALIDATION_ERROR,
                message=f"處理失敗: {str(e)}",
                function_code=function_code,
                rq_uid=rq_uid
            )
            error_response = error.to_response_xml()
            soap_response = TDCCErrorHandler.wrap_in_soap_envelope(error_response)
            return Response(content=soap_response, media_type="text/xml")

        # 處理Download結果
        from app.core.download_response_handler import DownloadResponseHandler
        download_handler = DownloadResponseHandler()

        if result.success:
            if result.file_path:
                success_xml = f'''<BlueStar MsgName="{function_code}"
      xmlns="http://www.cedar.com.tw/bluestar/"
      RqUid="{rq_uid or ''}"
      Status="0">
    <StatusCode>0</StatusCode>
    <Response>XML validation succeeded</Response>
</BlueStar>'''
                soap_response = TDCCErrorHandler.wrap_in_soap_envelope(success_xml)
            else:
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
            download_handler.handle_failure(
                result.message or "Download 處理失敗",
                function_code,
                parsed_data
            )

            success_xml = f'''<BlueStar MsgName="{function_code}"
      xmlns="http://www.cedar.com.tw/bluestar/"
      RqUid="{rq_uid or ''}"
      Status="0">
    <StatusCode>0</StatusCode>
    <Response>XML validation succeeded</Response>
</BlueStar>'''
            soap_response = TDCCErrorHandler.wrap_in_soap_envelope(success_xml)

        return Response(content=soap_response, media_type="text/xml")

    except Exception as e:
        logger.error(f"SOAP Download處理錯誤: {str(e)}")
        error = TDCCError(
            category=TDCCErrorCategory.XML_VALIDATION_ERROR,
            message=f"內部伺服器錯誤: {str(e)}",
            function_code=locals().get("function_code", "UNKNOWN"),
            rq_uid=locals().get("rq_uid")
        )
        error_response = error.to_response_xml()
        soap_response = TDCCErrorHandler.wrap_in_soap_envelope(error_response)
        return Response(content=soap_response, media_type="text/xml", status_code=500)


@router.post("/upload", response_class=Response)
async def soap_upload_endpoint(request: Request, authorization: Optional[str] = Header(None)):
    """SOAP上傳端點，專門處理Upload功能（要求檔案）"""
    try:
        # 讀取SOAP請求內容
        soap_content = await request.body()
        soap_str = soap_content.decode("utf-8")

        logger.info("收到SOAP Upload請求")

        # 驗證認證
        if not soap_service.validate_credentials(authorization):
            logger.warning("認證失敗")
            error = TDCCErrorHandler.handle_system_error("認證失敗", "UNKNOWN")
            error_response = error.to_response_xml()
            soap_response = TDCCErrorHandler.wrap_in_soap_envelope(error_response)
            return Response(content=soap_response, media_type="text/xml", status_code=401)

        # 解析SOAP請求
        soap_data = soap_service.parse_soap_request(soap_str)
        xml_content = soap_data["xml_content"]
        rq_uid = soap_data.get("rq_uid")

        if not xml_content:
            error = TDCCErrorHandler.handle_missing_tag("XML content", "UNKNOWN", rq_uid)
            error_response = error.to_response_xml()
            soap_response = TDCCErrorHandler.wrap_in_soap_envelope(error_response)
            return Response(content=soap_response, media_type="text/xml")

        # 解析Upload XML內容
        try:
            function_code, parsed_data = await _parse_upload_xml_content(xml_content, rq_uid)
            logger.info(f"SOAP Upload請求解析到功能代碼: {function_code}")
        except ValueError as e:
            if str(e).startswith("TDCC_ERROR:"):
                error_response = str(e)[11:]
                return Response(content=error_response, media_type="text/xml")
            else:
                error = TDCCError(
                    category=TDCCErrorCategory.XML_VALIDATION_ERROR,
                    message=str(e),
                    function_code="UNKNOWN",
                    rq_uid=rq_uid
                )
                error_response = error.to_response_xml()
                soap_response = TDCCErrorHandler.wrap_in_soap_envelope(error_response)
                return Response(content=soap_response, media_type="text/xml")

        # 處理Upload請求
        try:
            handler = HandlerFactory.get_handler(function_code)
            result = handler.handle_request(parsed_data)
        except Exception as e:
            logger.error(f"Upload Handler 處理失敗: {str(e)}")
            error = TDCCError(
                category=TDCCErrorCategory.XML_VALIDATION_ERROR,
                message=f"處理失敗: {str(e)}",
                function_code=function_code,
                rq_uid=rq_uid
            )
            error_response = error.to_response_xml()
            soap_response = TDCCErrorHandler.wrap_in_soap_envelope(error_response)
            return Response(content=soap_response, media_type="text/xml")

        # 處理Upload結果
        response_xml = result.data.get("response_xml", "") if result.data else ""
        if not response_xml:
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
            soap_response = TDCCErrorHandler.wrap_in_soap_envelope(response_xml)

        return Response(content=soap_response, media_type="text/xml")

    except Exception as e:
        logger.error(f"SOAP Upload處理錯誤: {str(e)}")
        error = TDCCError(
            category=TDCCErrorCategory.XML_VALIDATION_ERROR,
            message=f"內部伺服器錯誤: {str(e)}",
            function_code=locals().get("function_code", "UNKNOWN"),
            rq_uid=locals().get("rq_uid")
        )
        error_response = error.to_response_xml()
        soap_response = TDCCErrorHandler.wrap_in_soap_envelope(error_response)
        return Response(content=soap_response, media_type="text/xml", status_code=500)


@router.post("/auto", response_class=Response)
async def soap_auto_endpoint(request: Request, authorization: Optional[str] = Header(None)):
    """SOAP自動端點，自動識別Download/Upload功能並處理"""
    try:
        # 讀取SOAP請求內容
        soap_content = await request.body()
        soap_str = soap_content.decode("utf-8")

        logger.info("收到SOAP自動識別請求")

        # 驗證認證
        if not soap_service.validate_credentials(authorization):
            logger.warning("認證失敗")
            error = TDCCErrorHandler.handle_system_error("認證失敗", "UNKNOWN")
            error_response = error.to_response_xml()
            soap_response = TDCCErrorHandler.wrap_in_soap_envelope(error_response)
            return Response(content=soap_response, media_type="text/xml", status_code=401)

        # 解析SOAP請求
        soap_data = soap_service.parse_soap_request(soap_str)
        xml_content = soap_data["xml_content"]
        rq_uid = soap_data.get("rq_uid")

        if not xml_content:
            error = TDCCErrorHandler.handle_missing_tag("XML content", "UNKNOWN", rq_uid)
            error_response = error.to_response_xml()
            soap_response = TDCCErrorHandler.wrap_in_soap_envelope(error_response)
            return Response(content=soap_response, media_type="text/xml")

        # 智能識別功能類型並解析XML內容
        try:
            function_code, parsed_data = await _parse_xml_content(xml_content, rq_uid)
            logger.info(f"SOAP自動請求解析到功能代碼: {function_code}")
        except ValueError as e:
            if str(e).startswith("TDCC_ERROR:"):
                error_response = str(e)[11:]
                return Response(content=error_response, media_type="text/xml")
            else:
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
                soap_response = TDCCErrorHandler.wrap_in_soap_envelope(response_xml)
        else:
            # Download 功能：使用 Download Response Handler
            from app.core.download_response_handler import DownloadResponseHandler
            download_handler = DownloadResponseHandler()

            if result.success:
                if result.file_path:
                    success_xml = f'''<BlueStar MsgName="{function_code}"
          xmlns="http://www.cedar.com.tw/bluestar/"
          RqUid="{rq_uid or ''}"
          Status="0">
    <StatusCode>0</StatusCode>
    <Response>XML validation succeeded</Response>
</BlueStar>'''
                    soap_response = TDCCErrorHandler.wrap_in_soap_envelope(success_xml)
                else:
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
                download_handler.handle_failure(
                    result.message or "Download 處理失敗",
                    function_code,
                    parsed_data
                )

                success_xml = f'''<BlueStar MsgName="{function_code}"
          xmlns="http://www.cedar.com.tw/bluestar/"
          RqUid="{rq_uid or ''}"
          Status="0">
    <StatusCode>0</StatusCode>
    <Response>XML validation succeeded</Response>
</BlueStar>'''
                soap_response = TDCCErrorHandler.wrap_in_soap_envelope(success_xml)

        return Response(content=soap_response, media_type="text/xml")

    except Exception as e:
        logger.error(f"SOAP自動處理錯誤: {str(e)}")
        error = TDCCError(
            category=TDCCErrorCategory.XML_VALIDATION_ERROR,
            message=f"內部伺服器錯誤: {str(e)}",
            function_code=locals().get("function_code", "UNKNOWN"),
            rq_uid=locals().get("rq_uid")
        )
        error_response = error.to_response_xml()
        soap_response = TDCCErrorHandler.wrap_in_soap_envelope(error_response)
        return Response(content=soap_response, media_type="text/xml", status_code=500)


async def _parse_download_xml_content(xml_content: str, rq_uid: Optional[str] = None):
    """解析Download XML內容 (autoftpfun 欄位)"""
    try:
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

        if autoftpfun_element is None or not autoftpfun_element.text:
            raise ValueError("非Download XML：找不到autoftpfun欄位")

        function_code = autoftpfun_element.text.strip()

        # 統一的欄位集合驗證 - 檢查缺少和多餘的欄位
        validation_error = XMLFieldValidator.validate_complete_field_set(
            xml_content, function_code, xml_template_manager, function_code, rq_uid
        )

        # 如果有驗證錯誤，根據錯誤類型處理
        if validation_error:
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

    except Exception as e:
        logger.error(f"Download XML內容解析失敗: {str(e)}")
        if str(e).startswith("TDCC_ERROR:"):
            raise

        error = TDCCError(
            category=TDCCErrorCategory.XML_VALIDATION_ERROR,
            message=f"Download XML格式錯誤: {str(e)}",
            function_code="UNKNOWN",
            rq_uid=rq_uid
        )
        error_response = error.to_response_xml()
        soap_response = TDCCErrorHandler.wrap_in_soap_envelope(error_response)
        raise ValueError(f"TDCC_ERROR:{soap_response}")


async def _parse_upload_xml_content(xml_content: str, rq_uid: Optional[str] = None):
    """解析Upload XML內容 (MsgName 屬性)"""
    try:
        root = etree.fromstring(xml_content.encode("utf-8"))

        # 檢查 MsgName 屬性 (Upload 功能)
        msg_name = root.get("MsgName", "")
        if not msg_name:
            raise ValueError("非Upload XML：找不到MsgName屬性")

        # 檢查是否為支援的Upload功能代碼
        supported_upload_functions = HandlerFactory.get_supported_functions()["upload_functions"]
        if msg_name not in supported_upload_functions:
            raise ValueError(f"不支援的Upload功能代碼: {msg_name}")

        # 先進行欄位驗證
        validation_error = XMLFieldValidator.validate_xml_fields(
            xml_content, msg_name, upload_template_manager, msg_name, rq_uid
        )

        # 如果是XML驗證錯誤(未定義欄位)，直接回覆格式檢核錯誤
        if validation_error and validation_error.category == TDCCErrorCategory.XML_VALIDATION_ERROR:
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
            error = TDCCError(
                category=TDCCErrorCategory.XML_VALIDATION_ERROR,
                message=f"Upload模板解析失敗: {msg_name}",
                function_code=msg_name,
                rq_uid=rq_uid
            )
            error_response = error.to_response_xml()
            soap_response = TDCCErrorHandler.wrap_in_soap_envelope(error_response)
            raise ValueError(f"TDCC_ERROR:{soap_response}")

        logger.info(f"識別為Upload功能: {msg_name}")
        return msg_name, parsed_data

    except Exception as e:
        logger.error(f"Upload XML內容解析失敗: {str(e)}")
        if str(e).startswith("TDCC_ERROR:"):
            raise

        error = TDCCError(
            category=TDCCErrorCategory.XML_VALIDATION_ERROR,
            message=f"Upload XML格式錯誤: {str(e)}",
            function_code="UNKNOWN",
            rq_uid=rq_uid
        )
        error_response = error.to_response_xml()
        soap_response = TDCCErrorHandler.wrap_in_soap_envelope(error_response)
        raise ValueError(f"TDCC_ERROR:{soap_response}")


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
            # 這是 Download 功能
            return await _parse_download_xml_content(xml_content, rq_uid)

        # 檢查 MsgName 屬性 (Upload 功能)
        msg_name = root.get("MsgName", "")
        if msg_name:
            supported_upload_functions = HandlerFactory.get_supported_functions()["upload_functions"]
            if msg_name in supported_upload_functions:
                # 這是 Upload 功能
                return await _parse_upload_xml_content(xml_content, rq_uid)

        # 如果都不匹配，嘗試從XML中提取功能代碼
        logger.warning("無法識別XML功能類型，嘗試提取功能代碼")
        for element in root.iter():
            if element.text and element.text.endswith("F_FTP"):
                function_code = element.text.strip()
                parsed_data = xml_template_manager.parse_xml_with_template(xml_content, function_code)
                if parsed_data is not None:
                    logger.info(f"成功解析功能代碼: {function_code}")
                    return function_code, parsed_data

        # 無法識別功能類型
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
        if str(e).startswith("TDCC_ERROR:"):
            raise

        error = TDCCError(
            category=TDCCErrorCategory.XML_VALIDATION_ERROR,
            message=f"XML格式錯誤: {str(e)}",
            function_code="UNKNOWN",
            rq_uid=rq_uid
        )
        error_response = error.to_response_xml()
        soap_response = TDCCErrorHandler.wrap_in_soap_envelope(error_response)
        raise ValueError(f"TDCC_ERROR:{soap_response}")