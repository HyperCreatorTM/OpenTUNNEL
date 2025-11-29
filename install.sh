#!/bin/bash

# ==========================================
# OpenTUNNEL - Otomatik Kurulum Scripti
# GitHub: https://github.com/HyperCreatorTM/OpenTUNNEL
# ==========================================

GITHUB_REPO="https://github.com/HyperCreatorTM/OpenTUNNEL.git"
BRANCH="main"
TARGET_DIR="/opt/opentunnel"

# Renkler
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
NC='\033[0m'

clear
echo -e "${GREEN}=============================================${NC}"
echo -e "${GREEN}   OpenTUNNEL VPN Panel Kurulumu Başlıyor    ${NC}"
echo -e "${GREEN}=============================================${NC}"
sleep 2

# 1. Root Yetkisi Kontrolü
if [ "$EUID" -ne 0 ]; then 
  echo -e "${RED}[HATA] Lütfen bu scripti root yetkisiyle çalıştırın (sudo -i)${NC}"
  exit 1
fi

# 2. Temel Paketler (Git & Curl)
echo -e "${YELLOW}>>> Sistem güncelleniyor ve gerekli araçlar kuruluyor...${NC}"
apt-get update -q
apt-get install -y git curl netcat-openbsd

# 3. Projeyi GitHub'dan Çekme (CLONE işlemi)
echo -e "${YELLOW}>>> Proje dosyaları indiriliyor...${NC}"

if [ -d "$TARGET_DIR" ]; then
    echo ">>> Mevcut kurulum bulundu, güncelleniyor..."
    cd "$TARGET_DIR"
    # Yerel değişiklikleri ezerek güncelle
    git fetch --all
    git reset --hard origin/$BRANCH
else
    echo ">>> GitHub üzerinden indiriliyor..."
    git clone -b $BRANCH $GITHUB_REPO $TARGET_DIR
    cd "$TARGET_DIR"
fi

# Dosya izinlerini ayarla
chmod +x "$TARGET_DIR/install.sh"
chmod +x "$TARGET_DIR/agent/agent.py"

# ==========================================
# VPN & SİSTEM KURULUMU
# ==========================================

OPENVPN_DIR="/etc/openvpn"
EASYRSA_DIR="/etc/openvpn/easy-rsa"
PKI_DIR="$EASYRSA_DIR/pki"
PUBLIC_IP=$(curl -s ifconfig.me)

echo -e "${YELLOW}>>> OpenVPN ve Easy-RSA kuruluyor...${NC}"
apt-get install -y openvpn easy-rsa python3-pip python3-venv

echo -e "${YELLOW}>>> Sertifika Otoritesi (CA) oluşturuluyor...${NC}"
# Temiz kurulum için eskiyi sil
rm -rf $EASYRSA_DIR
mkdir -p $EASYRSA_DIR
cp -r /usr/share/easy-rsa/* $EASYRSA_DIR/

cd $EASYRSA_DIR
./easyrsa init-pki
# Otomatik onay için batch mod
echo "opentunnel-ca" | ./easyrsa build-ca nopass
./easyrsa build-server-full server nopass
./easyrsa gen-dh
./easyrsa gen-crl

echo -e "${YELLOW}>>> TLS Auth Key (Güvenlik) üretiliyor...${NC}"
openvpn --genkey --secret $PKI_DIR/ta.key

# İzinleri düzenle
chmod 755 $EASYRSA_DIR/pki
chmod 755 $EASYRSA_DIR/pki/issued
chmod 755 $EASYRSA_DIR/pki/private
chmod 644 $EASYRSA_DIR/pki/ca.crt
chmod 644 $EASYRSA_DIR/pki/crl.pem
chmod 644 $EASYRSA_DIR/pki/ta.key

echo -e "${YELLOW}>>> OpenVPN Server Config yazılıyor...${NC}"
cat > $OPENVPN_DIR/server.conf <<EOF
port 1194
proto udp
dev tun
ca $PKI_DIR/ca.crt
cert $PKI_DIR/issued/server.crt
key $PKI_DIR/private/server.key
dh $PKI_DIR/dh.pem
crl-verify $PKI_DIR/crl.pem
tls-auth $PKI_DIR/ta.key 0
key-direction 0

server 10.8.0.0 255.255.255.0
ifconfig-pool-persist ipp.txt
push "redirect-gateway def1 bypass-dhcp"
push "dhcp-option DNS 8.8.8.8"
push "dhcp-option DNS 1.1.1.1"

# Management Interface (Agent kontrolü için)
management 127.0.0.1 7505
management-log-cache 200

keepalive 10 120
cipher AES-256-GCM
auth SHA256
user nobody
group nogroup
persist-key
persist-tun
status /var/log/openvpn-status.log 10
verb 3
explicit-exit-notify 1
EOF

echo -e "${YELLOW}>>> IP Forwarding etkinleştiriliyor...${NC}"
echo 'net.ipv4.ip_forward=1' > /etc/sysctl.d/99-openvpn.conf
sysctl --system

echo -e "${YELLOW}>>> OpenVPN Servisi başlatılıyor...${NC}"
systemctl enable openvpn@server
systemctl restart openvpn@server

echo -e "${YELLOW}>>> Python ortamı ve kütüphaneler kuruluyor...${NC}"
if [ ! -d "$TARGET_DIR/backend/venv" ]; then
    python3 -m venv "$TARGET_DIR/backend/venv"
fi

# pip güncelle ve requirementları kur
"$TARGET_DIR/backend/venv/bin/pip" install --upgrade pip
"$TARGET_DIR/backend/venv/bin/pip" install -r "$TARGET_DIR/backend/requirements.txt"
"$TARGET_DIR/backend/venv/bin/pip" install -r "$TARGET_DIR/agent/requirements.txt"

echo -e "${YELLOW}>>> Systemd Servisleri oluşturuluyor...${NC}"

# Backend Service
cat > /etc/systemd/system/opentunnel-backend.service <<EOF
[Unit]
Description=OpenTunnel Backend Service
After=network.target

[Service]
User=root
WorkingDirectory=$TARGET_DIR/backend
# Dashboard statik dosyalarını backend'e göre bulur
ExecStart=$TARGET_DIR/backend/venv/bin/uvicorn main:app --host 0.0.0.0 --port 8080
Restart=always

[Install]
WantedBy=multi-user.target
EOF

# Agent Service
cat > /etc/systemd/system/opentunnel-agent.service <<EOF
[Unit]
Description=OpenTunnel Agent Service
After=network.target

[Service]
User=root
WorkingDirectory=$TARGET_DIR/agent
ExecStart=$TARGET_DIR/backend/venv/bin/python $TARGET_DIR/agent/agent.py
Restart=always

[Install]
WantedBy=multi-user.target
EOF

echo -e "${YELLOW}>>> Panel ve Agent başlatılıyor...${NC}"
systemctl daemon-reload
systemctl enable opentunnel-backend
systemctl enable opentunnel-agent
systemctl restart opentunnel-backend
systemctl restart opentunnel-agent

echo ""
echo -e "${GREEN}========================================================${NC}"
echo -e "${GREEN}   ✅ KURULUM BAŞARIYLA TAMAMLANDI!   ${NC}"
echo -e "${GREEN}========================================================${NC}"
echo -e "   Panel Adresi  : ${YELLOW}http://$PUBLIC_IP:8080${NC}"
echo -e "   Kullanıcı Adı : ${YELLOW}admin${NC}"
echo -e "   Şifre         : ${YELLOW}admin123${NC}"
echo -e "   VPN Portu     : 1194 (UDP)"
echo -e "${GREEN}========================================================${NC}"
