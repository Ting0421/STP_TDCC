import shutil
import zipfile
from datetime import datetime
from pathlib import Path

from loguru import logger

from app.services.sftp_service import SFTPService


class DailyUploadService:
    """
    每日自動處理檔案上傳 SFTP 的服務：
    1. 清空 daily 資料夾
    2. 從 static 複製檔案並更名為當日日期
    3. 壓縮為 zip 檔
    4. 上傳至 SFTP
    """

    def __init__(self):
        # 原始檔案所在資料夾
        self.static_dir = Path("./resources/static_file")
        # 每日處理暫存資料夾
        self.daily_dir = Path("./data/daily")
        # SFTP 操作服務
        self.sftp = SFTPService()

    def prepare_daily_files(self):
        """
        清空 `./data/daily` 資料夾，將 `static_dir` 中所有符合命名規則的 `.txt` 檔案複製並改名為當日日期格式。
        原始命名格式：
            {BROKERID}_{FILECODE}_{YYYYMMDD}_[option1_option2_..._option5]_{SN(6碼)}.txt
        更名規則：
            只更新日期（YYYYMMDD）為執行當日。
        """
        logger.info("清空 daily 資料夾")
        shutil.rmtree(self.daily_dir, ignore_errors=True)
        self.daily_dir.mkdir(parents=True, exist_ok=True)

        today_str = datetime.now().strftime("%Y%m%d")

        logger.info("複製 static 檔案並重新命名")

        # 檢查 static 目錄是否存在
        if not self.static_dir.exists():
            logger.error(f"Static 目錄不存在: {self.static_dir}")
            return

        txt_files = list(self.static_dir.glob("*.txt"))
        logger.info(f"找到 {len(txt_files)} 個 txt 檔案")

        for file in txt_files:
            parts = file.stem.split("_")
            if len(parts) < 4:
                logger.warning(f"忽略檔名格式不符: {file.name}")
                continue

            parts[2] = today_str
            new_name = "_".join(parts) + ".txt"

            new_path = self.daily_dir / new_name
            shutil.copy(file, new_path)
            logger.info(f"檔案複製: {file.name} -> {new_name}")

    def zip_daily_files(self) -> list[Path]:
        """
        將 `daily_dir` 下每個 `.txt` 檔案個別壓縮為同名 `.zip` 檔案。

        Returns:
            list[Path]: 所有產生的 zip 檔案路徑列表。
        """
        zip_paths = []

        for txt_file in self.daily_dir.glob("*.txt"):
            zip_path = txt_file.with_suffix(".zip")
            logger.info(f"壓縮 {txt_file.name} 為 {zip_path.name}")

            with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zipf:
                zipf.write(txt_file, arcname=txt_file.name)
                logger.debug(f"加入壓縮: {txt_file.name}")

            zip_paths.append(zip_path)

        return zip_paths

    def upload_zip_to_sftp(self, zip_path: Path) -> bool:
        """
        將指定的壓縮檔上傳至 SFTP。

        Args:
            zip_path (Path): 要上傳的 ZIP 檔案路徑。

        Returns:
            bool: 成功與否。
        """
        remote_path = f"{self.sftp.base_path}/{zip_path.name}"
        logger.info(f"準備上傳至 SFTP: {zip_path} -> {remote_path}")
        return self.sftp.upload_file(str(zip_path), remote_path)

    def clean_sftp_directory(self, remote_path: str = "files") -> bool:
        """
        清除 SFTP 指定目錄下所有檔案。

        Args:
            remote_path: SFTP 遠端目錄路徑，預設為 "files"

        Returns:
            bool: 清除是否成功
        """
        logger.info(f"清除 SFTP 目錄: {remote_path}")
        success = self.sftp.delete_all_files(remote_path)
        if success:
            logger.info(f"✓ SFTP 目錄清除完成: {remote_path}")
        else:
            logger.error(f"✗ SFTP 目錄清除失敗: {remote_path}")
        return success

    def execute(self) -> bool:
        """
        執行完整流程：
        0. 清除 SFTP 目錄檔案
        1. 複製檔案至 daily 並重新命名
        2. 將每個 .txt 個別壓縮成 .zip
        3. 每個 zip 上傳至 SFTP

        Returns:
            bool: 是否全部成功上傳。
        """
        logger.info("開始執行每日檔案上傳流程")

        try:
            # 步驟0: 清除 SFTP 目錄
            clean_success = self.clean_sftp_directory("files")
            if not clean_success:
                logger.warning("SFTP 目錄清除失敗，但繼續執行上傳流程")

            # 步驟1: 準備檔案
            self.prepare_daily_files()

            # 檢查是否有檔案被複製
            txt_files = list(self.daily_dir.glob("*.txt"))
            if not txt_files:
                logger.warning("沒有找到任何檔案進行處理")
                return False

            logger.info(f"準備壓縮 {len(txt_files)} 個檔案")

            # 步驟2: 壓縮檔案
            zip_paths = self.zip_daily_files()

            if not zip_paths:
                logger.warning("沒有產生任何 zip 檔案")
                return False

            logger.info(f"準備上傳 {len(zip_paths)} 個 zip 檔案至 SFTP")

            # 步驟3: 上傳至 SFTP
            all_success = True
            for zip_path in zip_paths:
                remote_path = f"files/{zip_path.name}"
                logger.info(f"上傳檔案: {zip_path.name} -> {remote_path}")
                success = self.sftp.upload_file(str(zip_path), remote_path)
                if success:
                    logger.info(f"✓ 上傳成功: {zip_path.name}")
                else:
                    logger.error(f"✗ 上傳失敗: {zip_path.name}")
                all_success = all_success and success

            if all_success:
                logger.info("所有檔案上傳完成")
            else:
                logger.warning("部分檔案上傳失敗")

            return all_success

        except Exception as e:
            logger.error(f"執行每日上傳流程時發生錯誤: {str(e)}")
            return False
