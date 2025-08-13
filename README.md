# XBOS2_SFTP_TDCC

docker-compose build --no-cache
docker-compose up -d
docker-compose down -v

docker-compose down -v; docker-compose build --no-cache; docker-compose up -d
podman-compose down -v && podman-compose build --no-cache && podman-compose up -d

佈署

## 複製到 server pwd: kway;;hts

scp -r ./XBOS2_SFTP_TDCC root@172.16.53.159:/opt/xinray
rsync -avz --exclude 'docs/' --exclude '.git/' ./ user@remote:/path/to/project/

## server

## 清除

podman-compose down -v

## 建置

podman-compose build --no-cache

## 啟動

podman-compose up -d

## 查看

podman-compose ps
podman-compose logs -f

## 手動更新本日資料

```cmd
curl -X POST http://172.16.53.159:8000/upload-daily-files
```
