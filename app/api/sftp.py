"""
SFTP 相關端點
"""

from fastapi import APIRouter, HTTPException
from loguru import logger

from app.services.daily_upload_services import DailyUploadService
from app.services.sftp_service import SFTPService

router = APIRouter(prefix="/sftp", tags=["SFTP 管理"])


@router.post("/update-daily-files")
def manual_update_daily_files():
    """手動端點: 更新靜態檔案到 SFTP 路徑"""
    try:
        service = DailyUploadService()
        success = service.execute()
        if success:
            return {"status": "success", "message": "檔案成功上傳至 SFTP"}

        raise HTTPException(status_code=500, detail="SFTP 上傳失敗")

    except Exception as e:
        logger.error(f"每日檔案上傳失敗: {str(e)}")
        raise HTTPException(status_code=500, detail=f"處理失敗: {str(e)}")


@router.delete("/delete-all-files")
async def clean_sftp_directory(remote_path: str = "/files"):
    """
    清除 SFTP 指定目錄下所有檔案。
    - 預設路徑: `/files`
    """
    try:
        sftp_service = SFTPService()
        success = sftp_service.delete_all_files(remote_path)
        if success:
            return {"status": "success", "message": f"{remote_path} 檔案已清除"}

        raise HTTPException(status_code=500, detail="SFTP 檔案清除失敗")

    except Exception as e:
        logger.error(f"檔案清除失敗: {str(e)}")
        raise HTTPException(status_code=500, detail=f"處理失敗: {str(e)}")
