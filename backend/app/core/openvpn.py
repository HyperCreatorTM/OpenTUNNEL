import os
import subprocess
from app.core.config import settings

class OpenVPNManager:
    def __init__(self):
        self.easyrsa_path = settings.EASYRSA_PATH
        self.pki_path = os.path.join(self.easyrsa_path, "pki")

    def generate_certificates(self, username):
        # ... (Sertifika üretme kısmı aynı, değişiklik yok) ...
        try:
            cmd = ["./easyrsa", "build-client-full", username, "nopass"]
            subprocess.run(cmd, cwd=self.easyrsa_path, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
            
            crt_path = os.path.join(self.pki_path, "issued", f"{username}.crt")
            key_path = os.path.join(self.pki_path, "private", f"{username}.key")
            ca_path = settings.OPENVPN_CA_PATH
            ta_path = os.path.join(self.pki_path, "ta.key") # TA Key Yolu

            with open(crt_path, "r") as f:
                client_cert = f.read()
                if "-----BEGIN CERTIFICATE-----" in client_cert:
                    start = client_cert.find("-----BEGIN CERTIFICATE-----")
                    client_cert = client_cert[start:]

            with open(key_path, "r") as f: client_key = f.read()
            with open(ca_path, "r") as f: ca_cert = f.read()
            with open(ta_path, "r") as f: ta_key = f.read() # TA Key oku

            return client_cert, client_key, ca_cert, ta_key

        except Exception as e:
            raise RuntimeError(f"Certificate generation failed: {str(e)}")

    def create_ovpn_config(self, username, server_ip, port, protocol, ca_cert, client_cert, client_key, ta_key):
        # Config şablonu güncellendi: tls-auth ve key-direction 1 eklendi
        config = f"""client
dev tun
proto {protocol}
remote {server_ip} {port}
resolv-retry infinite
nobind
persist-key
persist-tun
remote-cert-tls server
cipher AES-256-GCM
auth SHA256
key-direction 1
verb 3
<ca>
{ca_cert}
</ca>
<cert>
{client_cert}
</cert>
<key>
{client_key}
</key>
<tls-auth>
{ta_key}
</tls-auth>
"""
        return config

    def revoke_user(self, username):
        # Revoke işlemi backend'e de eklenebilir veya sadece agent yapabilir.
        # Tam temizlik için buraya ekliyoruz.
        try:
            subprocess.run(["./easyrsa", "revoke", username], cwd=self.easyrsa_path, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run(["./easyrsa", "gen-crl"], cwd=self.easyrsa_path, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            # CRL dosyasını OpenVPN'in okuduğu yere kopyala
            subprocess.run(["cp", os.path.join(self.pki_path, "crl.pem"), "/etc/openvpn/crl.pem"])
        except Exception as e:
            print(f"Error revoking {username}: {e}")

manager = OpenVPNManager()
