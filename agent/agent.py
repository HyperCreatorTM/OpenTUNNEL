import time
import os
import requests
import subprocess
import socket

class Config:
    API_URL = "http://127.0.0.1:8080/api/agent"
    AGENT_TOKEN = "SECRET_AGENT_TOKEN_123456"
    STATUS_LOG = "/var/log/openvpn-status.log"
    MGMT_HOST = "127.0.0.1"
    MGMT_PORT = 7505

class OpenVPNAgent:
    def __init__(self):
        self.headers = {"X-Agent-Token": Config.AGENT_TOKEN}
        self.previous_traffic = {}

    def send_mgmt_command(self, command):
        """OpenVPN Management Interface'e komut gönderir"""
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(2)
                s.connect((Config.MGMT_HOST, Config.MGMT_PORT))
                s.recv(1024) # Banner'ı oku ve yut
                s.sendall(command.encode('utf-8') + b'\n')
                response = s.recv(4096).decode('utf-8')
                return response
        except Exception as e:
            print(f"Mgmt Error ({command}): {e}")
            return None

    def kill_user(self, common_name):
        print(f"Killing session for: {common_name}")
        self.send_mgmt_command(f"kill {common_name}")

    def get_users_from_panel(self):
        # ... (Aynı) ...
        try:
            resp = requests.get(f"{Config.API_URL}/users", headers=self.headers, timeout=5)
            if resp.status_code == 200:
                return resp.json()
        except:
            pass
        return []

    def parse_traffic(self):
        usage_snapshot = {}
        if not os.path.exists(Config.STATUS_LOG):
            return {}

        with open(Config.STATUS_LOG, "r") as f:
            lines = f.readlines()

        # Doğru Parsing Mantığı
        for line in lines:
            if line.startswith("CLIENT_LIST,"):
                parts = line.split(',')
                # CLIENT_LIST,CommonName,RealAddress,VirtualAddress,BytesReceived,BytesSent,...
                if len(parts) > 5:
                    cn = parts[1]
                    if cn == "Common Name": continue # Header protection
                    
                    try:
                        bytes_recv = int(parts[4]) # Genellikle index 4 (OpenVPN sürümüne göre değişebilir, status-version 1 default)
                        bytes_sent = int(parts[5]) # Genellikle index 5
                        total = bytes_recv + bytes_sent
                        usage_snapshot[cn] = total
                    except ValueError:
                        continue
        
        report = {}
        for cn, current_total in usage_snapshot.items():
            last_total = self.previous_traffic.get(cn, 0)
            # Restart durumunda counter sıfırlanırsa diff negatif çıkabilir, düzelt:
            if current_total >= last_total:
                diff = current_total - last_total
                if diff > 0:
                    report[cn] = diff
            else:
                 # OpenVPN restart yemiş, direkt current değeri al
                 report[cn] = current_total
                 
            self.previous_traffic[cn] = current_total
            
        return report

    def run(self):
        print("OpenTUNNEL Agent Running...")
        while True:
            # 1. Kullanıcı Listesini Çek
            panel_users = self.get_users_from_panel()
            valid_usernames = {u['username'] for u in panel_users}
            
            # 2. Trafik Raporla
            traffic_data = self.parse_traffic()
            if traffic_data:
                # API'ye rapor gönder
                try:
                    requests.post(f"{Config.API_URL}/report", json={"usage": traffic_data}, headers=self.headers)
                except: pass

                # 3. Yetkisiz/Atılmış Kullanıcıları Düşür (Enforcer Logic)
                # Trafik üreten ama panelde olmayan kullanıcıları "kill" et
                for cn in traffic_data.keys():
                    if cn not in valid_usernames:
                        # Eğer panelden silinmişse veya expire olmuşsa (panel active listesinde yoksa)
                        self.kill_user(cn)
                        # Not: Backend'de delete işlemi zaten Revoke yaptı. 
                        # Burada kill yaparak aktif socketi kapatıyoruz.

            time.sleep(5)

if __name__ == "__main__":
    agent = OpenVPNAgent()
    agent.run()
