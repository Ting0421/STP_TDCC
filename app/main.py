import sys
from datetime import datetime

import uvicorn
from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI
from loguru import logger

from app.api import sftp, soap
from app.core.handler_factory import HandlerFactory
from app.services.daily_upload_services import DailyUploadService
from config.settings import settings

# 設定日誌
logger.remove()
logger.add(sys.stdout, level="INFO")
logger.add("logs/app.log", rotation="1 day", retention="30 days", level="DEBUG")

app = FastAPI(title="TDCC SFTP Service", description="TDCC 集保資訊自動化收檔服務", version="1.0.0")

scheduler = BackgroundScheduler()


app.include_router(sftp.router)
app.include_router(soap.router)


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














if __name__ == "__main__":
    uvicorn.run("main:app", host=settings.api_host, port=settings.api_port, reload=settings.api_debug)
