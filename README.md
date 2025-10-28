# Instancer-worker
Based on libvirt + QEMU + kvm

Under developing

## important
- 建議另外開一台機器來跑 worker
- **千萬不要裝 docker**
- need root
- xml 檔案都需要放在 worker 機器上
- 硬碟檔案那些的也要放在 worker 機器上
- 暫存檔案資料夾權限: others 確保有 rx
- 自己想辦法裝套件跟 libvirt
- 我以後會用 uv 的
- 應該還有別的啦但我懶的管了

## important files
```
challenge/challenge.yaml
docker-compose.yml
.env
```