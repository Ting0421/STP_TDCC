import sys
from datetime import datetime
from typing import Optional

import uvicorn
from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI, Header, Request
from fastapi.responses import Response
from loguru import logger
from lxml import etree

from app.api import process_xml, sftp
from app.core.handler_factory import HandlerFactory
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
app.include_router(process_xml.router)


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
            error_response = soap_service.generate_soap_response(success=False, message="認證失敗")
            return Response(content=error_response, media_type="text/xml", status_code=401)

        # 解析SOAP請求
        soap_data = soap_service.parse_soap_request(soap_str)
        xml_content = soap_data["xml_content"]
        rq_uid = soap_data.get("rq_uid")

        if not xml_content:
            error_response = soap_service.generate_soap_response(
                success=False, message="未找到有效的XML內容", rq_uid=rq_uid
            )
            return Response(content=error_response, media_type="text/xml")

        # 智能識別功能類型並解析XML內容
        function_code, parsed_data = await _parse_xml_content(xml_content)

        logger.info(f"SOAP請求解析到功能代碼: {function_code}")

        # 處理請求
        handler = HandlerFactory.get_handler(function_code)
        result = handler.handle_request(parsed_data)

        # 根據功能類型生成對應的SOAP回應
        # 檢查是否為Upload功能（純數字如140、146、152，或特殊格式如B00）
        supported_upload_functions = HandlerFactory.get_supported_functions()["upload_functions"]
        if function_code in supported_upload_functions:
            # Upload 功能：直接返回處理器生成的 XML 回應
            response_xml = result.data.get("response_xml", "") if result.data else ""
            if not response_xml:
                # 如果沒有 response_xml，使用標準 SOAP 回應
                soap_response = soap_service.generate_soap_response(
                    success=result.success, message=result.message, rq_uid=rq_uid
                )
            else:
                # 包裝 Upload XML 回應到 SOAP envelope
                soap_response = f"""<?xml version="1.0" encoding="utf-8"?>
<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">
    <soap:Body>
        <SubmitXmlSyncResponse xmlns="http://www.cedar.com.tw/bluestar/">
            {response_xml}
        </SubmitXmlSyncResponse>
    </soap:Body>
</soap:Envelope>"""
        else:
            # Download 功能：使用標準 SOAP 回應
            soap_response = soap_service.generate_soap_response(
                success=result.success, message=result.message, rq_uid=rq_uid
            )

        return Response(content=soap_response, media_type="text/xml")

    except ValueError as e:
        logger.error(f"SOAP業務邏輯錯誤: {str(e)}")
        error_response = soap_service.generate_soap_response(
            success=False, message=str(e), rq_uid=locals().get("rq_uid")
        )
        return Response(content=error_response, media_type="text/xml")

    except Exception as e:
        logger.error(f"SOAP處理錯誤: {str(e)}")
        error_response = soap_service.generate_soap_response(
            success=False, message=f"內部伺服器錯誤: {str(e)}", rq_uid=locals().get("rq_uid")
        )
        return Response(content=error_response, media_type="text/xml", status_code=500)


@app.post("/soap/download", response_class=Response)
async def soap_download_endpoint(request: Request, authorization: Optional[str] = Header(None)):
    """Download SOAP端點，專門處理取得檔案的請求（autoftpfun）"""
    try:
        # 讀取SOAP請求內容
        soap_content = await request.body()
        soap_str = soap_content.decode("utf-8")

        logger.info("收到 Download SOAP請求")

        # 驗證認證
        if not soap_service.validate_credentials(authorization):
            logger.warning("認證失敗")
            error_response = soap_service.generate_soap_response(success=False, message="認證失敗")
            return Response(content=error_response, media_type="text/xml", status_code=401)

        # 解析SOAP請求
        soap_data = soap_service.parse_soap_request(soap_str)
        xml_content = soap_data["xml_content"]
        rq_uid = soap_data.get("rq_uid")

        if not xml_content:
            error_response = soap_service.generate_soap_response(
                success=False, message="未找到有效的XML內容", rq_uid=rq_uid
            )
            return Response(content=error_response, media_type="text/xml")

        # 專門解析 Download 功能（必須有 autoftpfun）
        function_code, parsed_data = await _parse_download_xml(xml_content)

        logger.info(f"Download SOAP請求解析到功能代碼: {function_code}")

        # 處理請求
        handler = HandlerFactory.get_handler(function_code)
        result = handler.handle_request(parsed_data)

        # Download 功能：使用標準 SOAP 回應
        soap_response = soap_service.generate_soap_response(
            success=result.success, message=result.message, rq_uid=rq_uid
        )

        return Response(content=soap_response, media_type="text/xml")

    except ValueError as e:
        logger.error(f"Download SOAP業務邏輯錯誤: {str(e)}")
        error_response = soap_service.generate_soap_response(
            success=False, message=str(e), rq_uid=locals().get("rq_uid")
        )
        return Response(content=error_response, media_type="text/xml")

    except Exception as e:
        logger.error(f"Download SOAP處理錯誤: {str(e)}")
        error_response = soap_service.generate_soap_response(
            success=False, message=f"內部伺服器錯誤: {str(e)}", rq_uid=locals().get("rq_uid")
        )
        return Response(content=error_response, media_type="text/xml", status_code=500)


@app.post("/soap/upload", response_class=Response)
async def soap_upload_endpoint(request: Request, authorization: Optional[str] = Header(None)):
    """Upload SOAP端點，專門處理要求檔案的請求（MsgName）"""
    try:
        # 讀取SOAP請求內容
        soap_content = await request.body()
        soap_str = soap_content.decode("utf-8")

        logger.info("收到 Upload SOAP請求")

        # 驗證認證
        if not soap_service.validate_credentials(authorization):
            logger.warning("認證失敗")
            error_response = soap_service.generate_soap_response(success=False, message="認證失敗")
            return Response(content=error_response, media_type="text/xml", status_code=401)

        # 解析SOAP請求
        soap_data = soap_service.parse_soap_request(soap_str)
        xml_content = soap_data["xml_content"]
        rq_uid = soap_data.get("rq_uid")

        if not xml_content:
            error_response = soap_service.generate_soap_response(
                success=False, message="未找到有效的XML內容", rq_uid=rq_uid
            )
            return Response(content=error_response, media_type="text/xml")

        # 專門解析 Upload 功能（必須有 MsgName）
        function_code, parsed_data = await _parse_upload_xml(xml_content)

        logger.info(f"Upload SOAP請求解析到功能代碼: {function_code}")

        # 處理請求
        handler = HandlerFactory.get_handler(function_code)
        result = handler.handle_request(parsed_data)

        # Upload 功能：直接返回處理器生成的 XML 回應
        response_xml = result.data.get("response_xml", "") if result.data else ""
        if not response_xml:
            # 如果沒有 response_xml，使用標準 SOAP 回應
            soap_response = soap_service.generate_soap_response(
                success=result.success, message=result.message, rq_uid=rq_uid
            )
        else:
            # 包裝 Upload XML 回應到 SOAP envelope
            soap_response = f"""<?xml version="1.0" encoding="utf-8"?>
<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">
    <soap:Body>
        <SubmitXmlSyncResponse xmlns="http://www.cedar.com.tw/bluestar/">
            {response_xml}
        </SubmitXmlSyncResponse>
    </soap:Body>
</soap:Envelope>"""

        return Response(content=soap_response, media_type="text/xml")

    except ValueError as e:
        logger.error(f"Upload SOAP業務邏輯錯誤: {str(e)}")
        error_response = soap_service.generate_soap_response(
            success=False, message=str(e), rq_uid=locals().get("rq_uid")
        )
        return Response(content=error_response, media_type="text/xml")

    except Exception as e:
        logger.error(f"Upload SOAP處理錯誤: {str(e)}")
        error_response = soap_service.generate_soap_response(
            success=False, message=f"內部伺服器錯誤: {str(e)}", rq_uid=locals().get("rq_uid")
        )
        return Response(content=error_response, media_type="text/xml", status_code=500)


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


async def _parse_download_xml(xml_content: str):
    """專門解析 Download XML（必須有 autoftpfun 欄位）"""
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
            # 檢查是否有 MsgName（Upload 格式）誤用
            msg_name = root.get("MsgName", "")
            if msg_name:
                raise ValueError(f"錯誤：Upload格式的XML（MsgName={msg_name}）不能發送到 Download 端點。請使用 /soap/upload 端點。")
            else:
                raise ValueError("Download端點要求XML必須包含 autoftpfun 欄位，請確認XML格式或使用正確的端點。")

        function_code = autoftpfun_element.text.strip()
        
        # 驗證是否為支援的 Download 功能代碼
        supported_download_functions = HandlerFactory.get_supported_functions()["download_functions"]
        if function_code not in supported_download_functions:
            raise ValueError(f"不支援的 Download 功能代碼: {function_code}。支援的代碼: {supported_download_functions}")

        # 使用 Download 模板解析
        parsed_data = xml_template_manager.parse_xml_with_template(xml_content, function_code)
        if parsed_data is None:
            raise ValueError(f"Download模板解析失敗: {function_code}")
            
        logger.info(f"成功解析 Download 功能: {function_code}")
        return function_code, parsed_data

    except etree.XMLSyntaxError as e:
        logger.error(f"Download XML語法錯誤: {str(e)}")
        raise ValueError(f"XML格式錯誤: {str(e)}")
    except Exception as e:
        logger.error(f"Download XML解析失敗: {str(e)}")
        if "錯誤：Upload格式" in str(e) or "Download端點要求" in str(e) or "不支援的 Download 功能代碼" in str(e):
            raise  # 重新拋出我們的自定義錯誤
        raise ValueError(f"Download XML處理錯誤: {str(e)}")


async def _parse_upload_xml(xml_content: str):
    """專門解析 Upload XML（必須有 MsgName 屬性）"""
    try:
        root = etree.fromstring(xml_content.encode("utf-8"))
        
        # 檢查 MsgName 屬性 (Upload 功能)
        msg_name = root.get("MsgName", "")
        if not msg_name:
            # 檢查是否有 autoftpfun（Download 格式）誤用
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
                raise ValueError(f"錯誤：Download格式的XML（autoftpfun={autoftpfun_element.text}）不能發送到 Upload 端點。請使用 /soap/download 端點。")
            else:
                raise ValueError("Upload端點要求XML必須包含 MsgName 屬性，請確認XML格式或使用正確的端點。")

        # 驗證是否為支援的 Upload 功能代碼
        supported_upload_functions = HandlerFactory.get_supported_functions()["upload_functions"]
        if msg_name not in supported_upload_functions:
            raise ValueError(f"不支援的 Upload 功能代碼: {msg_name}。支援的代碼: {supported_upload_functions}")

        # 使用 Upload 模板解析
        parsed_data = upload_template_manager.parse_xml_with_template(xml_content, msg_name)
        if parsed_data is None:
            raise ValueError(f"Upload模板解析失敗: {msg_name}")
            
        logger.info(f"成功解析 Upload 功能: {msg_name}")
        return msg_name, parsed_data

    except etree.XMLSyntaxError as e:
        logger.error(f"Upload XML語法錯誤: {str(e)}")
        raise ValueError(f"XML格式錯誤: {str(e)}")
    except Exception as e:
        logger.error(f"Upload XML解析失敗: {str(e)}")
        if "錯誤：Download格式" in str(e) or "Upload端點要求" in str(e) or "不支援的 Upload 功能代碼" in str(e):
            raise  # 重新拋出我們的自定義錯誤
        raise ValueError(f"Upload XML處理錯誤: {str(e)}")


if __name__ == "__main__":
    uvicorn.run("main:app", host=settings.api_host, port=settings.api_port, reload=settings.api_debug)
