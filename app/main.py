from fastapi import FastAPI, HTTPException, UploadFile, File, Request, Header
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel
import uvicorn
from loguru import logger
import sys
from datetime import datetime
from typing import Optional

from config.settings import settings
from app.services.xml_parser import XMLParserService
from app.services.soap_service import SOAPService
from app.core.handler_factory import HandlerFactory
from app.models.xml_models import APIResponse

# 設定日誌
logger.remove()
logger.add(sys.stdout, level="INFO")
logger.add("logs/app.log", rotation="1 day", retention="30 days", level="DEBUG")

app = FastAPI(
    title="TDCC SFTP Service",
    description="TDCC 集保資訊自動化收檔服務",
    version="1.0.0"
)

xml_parser = XMLParserService()
soap_service = SOAPService()


@app.on_event("startup")
async def startup_event():
    logger.info("TDCC SFTP Service 啟動中...")
    logger.info(f"支援的業務代碼: {HandlerFactory.get_supported_functions()}")


@app.get("/")
async def root():
    return {
        "service": "TDCC SFTP Service",
        "version": "1.0.0",
        "timestamp": datetime.now().isoformat(),
        "supported_functions": HandlerFactory.get_supported_functions()
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}


@app.post("/process-xml", response_model=APIResponse)
async def process_xml_message(file: UploadFile = File(...)):
    """處理XML訊息並返回對應檔案"""
    try:
        # 檢查檔案類型
        if not file.filename.endswith('.xml'):
            raise HTTPException(status_code=400, detail="只接受XML檔案")
        
        # 讀取XML內容
        xml_content = await file.read()
        xml_str = xml_content.decode('utf-8')
        
        logger.info(f"收到XML檔案: {file.filename}")
        
        # 解析XML
        parsed_data = xml_parser.parse_xml(xml_str)
        autoftpfun = parsed_data.get('autoftpfun')
        
        logger.info(f"解析到業務訊息代碼: {autoftpfun}")
        
        # 取得對應的處理器並處理請求
        handler = HandlerFactory.get_handler(autoftpfun)
        response = handler.handle_request(parsed_data)
        
        return response
        
    except ValueError as e:
        logger.error(f"業務邏輯錯誤: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"處理XML時發生錯誤: {str(e)}")
        raise HTTPException(status_code=500, detail=f"內部伺服器錯誤: {str(e)}")


class XMLTextRequest(BaseModel):
    xml_content: str

@app.post("/process-xml-text")
async def process_xml_text(request: XMLTextRequest):
    """直接處理XML文字內容"""
    try:
        logger.info("收到XML文字內容")
        
        # 解析XML
        parsed_data = xml_parser.parse_xml(request.xml_content)
        autoftpfun = parsed_data.get('autoftpfun')
        
        logger.info(f"解析到業務訊息代碼: {autoftpfun}")
        
        # 取得對應的處理器並處理請求
        handler = HandlerFactory.get_handler(autoftpfun)
        response = handler.handle_request(parsed_data)
        
        return response
        
    except ValueError as e:
        logger.error(f"業務邏輯錯誤: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"處理XML時發生錯誤: {str(e)}")
        raise HTTPException(status_code=500, detail=f"內部伺服器錯誤: {str(e)}")


@app.get("/supported-functions")
async def get_supported_functions():
    """取得所有支援的業務功能"""
    return {
        "supported_functions": HandlerFactory.get_supported_functions(),
        "descriptions": {
            "162F_FTP": "劃撥轉帳存券不足資料查詢",
            "165F_FTP": "存券交易日結資料收檔",
            "167F_FTP": "匯撥轉帳交易明細收檔",
            "180F_FTP": "證券轉撥收檔"
        }
    }


@app.post("/", response_class=Response)
async def soap_endpoint(request: Request, authorization: Optional[str] = Header(None)):
    """SOAP端點，處理來自.NET客戶端的請求"""
    try:
        # 讀取SOAP請求內容
        soap_content = await request.body()
        soap_str = soap_content.decode('utf-8')
        
        logger.info("收到SOAP請求")
        
        # 驗證認證
        if not soap_service.validate_credentials(authorization):
            logger.warning("認證失敗")
            error_response = soap_service.generate_soap_response(
                success=False,
                message="認證失敗"
            )
            return Response(
                content=error_response,
                media_type="text/xml",
                status_code=401
            )
        
        # 解析SOAP請求
        soap_data = soap_service.parse_soap_request(soap_str)
        xml_content = soap_data["xml_content"]
        rq_uid = soap_data.get("rq_uid")
        
        if not xml_content:
            error_response = soap_service.generate_soap_response(
                success=False,
                message="未找到有效的XML內容",
                rq_uid=rq_uid
            )
            return Response(content=error_response, media_type="text/xml")
        
        # 解析XML內容
        parsed_data = xml_parser.parse_xml(xml_content)
        autoftpfun = parsed_data.get('autoftpfun')
        
        logger.info(f"SOAP請求解析到業務訊息代碼: {autoftpfun}")
        
        # 處理請求
        handler = HandlerFactory.get_handler(autoftpfun)
        result = handler.handle_request(parsed_data)
        
        # 生成符合TDCC規範的SOAP回應
        soap_response = soap_service.generate_soap_response(
            success=result.success,
            message=result.message,
            rq_uid=rq_uid
        )
        
        return Response(content=soap_response, media_type="text/xml")
        
    except ValueError as e:
        logger.error(f"SOAP業務邏輯錯誤: {str(e)}")
        error_response = soap_service.generate_soap_response(
            success=False,
            message=str(e),
            rq_uid=locals().get('rq_uid')
        )
        return Response(content=error_response, media_type="text/xml")
        
    except Exception as e:
        logger.error(f"SOAP處理錯誤: {str(e)}")
        error_response = soap_service.generate_soap_response(
            success=False,
            message=f"內部伺服器錯誤: {str(e)}",
            rq_uid=locals().get('rq_uid')
        )
        return Response(content=error_response, media_type="text/xml", status_code=500)


@app.post("/BlueStarService", response_class=Response)
async def bluestar_service(request: Request, authorization: Optional[str] = Header(None)):
    """相容TDCC BlueStarService的SOAP端點"""
    return await soap_endpoint(request, authorization)


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.api_debug
    )