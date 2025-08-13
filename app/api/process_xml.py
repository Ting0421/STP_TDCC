from fastapi import APIRouter, File, HTTPException, UploadFile
from loguru import logger
from lxml import etree
from pydantic import BaseModel

from app.core.handler_factory import HandlerFactory
from app.models.base_xml_model import APIResponse
from app.services.download_xml_template_manager import DownloadXMLTemplateManager
from app.services.soap_service import SOAPService
from app.services.upload_xml_template_manager import UploadXMLTemplateManager

xml_template_manager = DownloadXMLTemplateManager()
upload_template_manager = UploadXMLTemplateManager()
soap_service = SOAPService()

router = APIRouter(prefix="/process-xml", tags=["xml 解析"])


class XMLTextRequest(BaseModel):
    xml_content: str


@router.post("/download-xml", response_model=APIResponse)
async def process_download_xml_message(file: UploadFile = File(...)):
    """處理XML訊息並返回對應檔案"""
    try:
        # 檢查檔案類型
        if not file.filename.endswith(".xml"):
            raise HTTPException(status_code=400, detail="只接受XML檔案")

        # 讀取XML內容
        xml_content = await file.read()
        xml_str = xml_content.decode("utf-8")

        logger.info(f"收到XML檔案: {file.filename}")

        # 使用智能解析來識別功能類型
        function_code, parsed_data = await _parse_xml_content(xml_str)

        logger.info(f"解析到業務訊息代碼: {function_code}")

        # 取得對應的處理器並處理請求
        handler = HandlerFactory.get_handler(function_code)
        response = handler.handle_request(parsed_data)

        return response

    except ValueError as e:
        logger.error(f"業務邏輯錯誤: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"處理XML時發生錯誤: {str(e)}")
        raise HTTPException(status_code=500, detail=f"內部伺服器錯誤: {str(e)}")


@router.post("/download-text")
async def process_download_xml_text(request: XMLTextRequest):
    """直接處理XML文字內容"""
    try:
        logger.info("收到XML文字內容")

        # 使用智能解析來識別功能類型
        function_code, parsed_data = await _parse_xml_content(request.xml_content)

        logger.info(f"解析到業務訊息代碼: {function_code}")

        # 取得對應的處理器並處理請求
        handler = HandlerFactory.get_handler(function_code)
        response = handler.handle_request(parsed_data)

        return response

    except ValueError as e:
        logger.error(f"業務邏輯錯誤: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"處理XML時發生錯誤: {str(e)}")
        raise HTTPException(status_code=500, detail=f"內部伺服器錯誤: {str(e)}")


@router.post("/upload-xml", response_model=APIResponse)
async def process_upload_xml_message(file: UploadFile = File(...)):
    """處理Upload功能的XML訊息"""
    try:
        # 檢查檔案類型
        if not file.filename.endswith(".xml"):
            raise HTTPException(status_code=400, detail="只接受XML檔案")

        # 讀取XML內容
        xml_content = await file.read()
        xml_str = xml_content.decode("utf-8")

        logger.info(f"收到Upload XML檔案: {file.filename}")

        # 使用智能解析來識別功能類型
        function_code, parsed_data = await _parse_xml_content(xml_str)

        logger.info(f"解析到Upload功能代碼: {function_code}")

        # 取得對應的處理器並處理請求
        handler = HandlerFactory.get_handler(function_code)
        response = handler.handle_request(parsed_data)

        return response

    except ValueError as e:
        logger.error(f"Upload業務邏輯錯誤: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"處理Upload XML時發生錯誤: {str(e)}")
        raise HTTPException(status_code=500, detail=f"內部伺服器錯誤: {str(e)}")


@router.post("/upload-xml-text")
async def process_upload_xml_text(request: XMLTextRequest):
    """直接處理Upload功能的XML文字內容"""
    try:
        logger.info("收到Upload XML文字內容")

        # 使用智能解析來識別功能類型
        function_code, parsed_data = await _parse_xml_content(request.xml_content)

        logger.info(f"解析到Upload功能代碼: {function_code}")

        # 取得對應的處理器並處理請求
        handler = HandlerFactory.get_handler(function_code)
        response = handler.handle_request(parsed_data)

        return response

    except ValueError as e:
        logger.error(f"Upload業務邏輯錯誤: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"處理Upload XML時發生錯誤: {str(e)}")
        raise HTTPException(status_code=500, detail=f"內部伺服器錯誤: {str(e)}")


async def _parse_xml_content(xml_content: str):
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
            parsed_data = xml_template_manager.parse_xml_with_template(xml_content, function_code)
            if parsed_data is None:
                raise ValueError(f"模板解析失敗: {function_code}")
            logger.info(f"識別為Download功能: {function_code}")
            return function_code, parsed_data

        # 檢查 MsgName 屬性 (Upload 功能)
        msg_name = root.get("MsgName", "")
        if msg_name:
            # 檢查是否為支援的Upload功能代碼 (純數字如140、146、152，或特殊格式如B00)
            supported_upload_functions = HandlerFactory.get_supported_functions()["upload_functions"]
            if msg_name in supported_upload_functions:
                # 這是 Upload 功能 (要求檔案)
                parsed_data = upload_template_manager.parse_xml_with_template(xml_content, msg_name)
                if parsed_data is None:
                    raise ValueError(f"Upload模板解析失敗: {msg_name}")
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

        raise ValueError("無法識別XML功能類型，且無法提取有效的功能代碼")

    except Exception as e:
        logger.error(f"XML內容解析失敗: {str(e)}")
        raise ValueError(f"XML格式錯誤: {str(e)}")
