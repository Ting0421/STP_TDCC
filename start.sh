#!/bin/bash

echo "啟動TDCC SFTP服務..."

# 建立必要目錄
mkdir -p data/files data/sftp logs

# 啟動Docker Compose
docker-compose up -d

echo "服務啟動完成！"
echo "API服務: http://localhost:8000"
echo "SFTP服務: localhost:2222 (帳號: tdcc, 密碼: tdcc123)"
echo ""
echo "檢查服務狀態:"
echo "curl http://localhost:8000/health"