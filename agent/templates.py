def get_config_content(protocol, port, password):
    if protocol == "tcp":
        return {
            "server": {
                "addr": f"0.0.0.0:{port}",
                "password": password,
                "mode": "tcp"
            }
        }
    elif protocol == "ws":
        return {
            "server": {
                "addr": f"0.0.0.0:{port}",
                "password": password,
                "mode": "ws",
                "ws_path": "/tunnel"
            }
        }
    elif protocol == "udp":
         return {
            "server": {
                "addr": f"0.0.0.0:{port}",
                "password": password,
                "mode": "udp"
            }
        }
    # Fallback default
    return {
            "server": {
                "addr": f"0.0.0.0:{port}",
                "password": password
            }
        }
