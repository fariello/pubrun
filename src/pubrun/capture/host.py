import platform
import socket
import logging
from typing import Dict, Any

from pubrun.config import _section

logger = logging.getLogger("pubrun")

def get_host(config: Dict[str, Any]) -> Dict[str, Any]:
    """Capture OS-level host details (name, version, hostname).

    Args:
        config: Resolved pubrun configuration.
    """
    capture_raw = config.get("capture") if isinstance(config, dict) else None
    if capture_raw is False:
        return {"capture_state": {"status": "suppressed", "detail": "Capture explicitly disabled."}}
    capture_cfg = _section(config, "capture")
    if capture_cfg.get("host") is False:
        return {"capture_state": {"status": "suppressed", "detail": "Host profile explicitly disabled."}}
    host_config = _section(capture_cfg, "host")
    if host_config.get("enabled", True) is False:
        return {"capture_state": {"status": "suppressed", "detail": "Host profile explicitly disabled."}}
    if host_config.get("depth") == "off":
        return {"capture_state": {"status": "suppressed", "detail": "Host capture disabled (depth = \"off\")."}}

    try:
        data = {
            "os_name": platform.system(),
            "os_version": platform.release(),
            "os_release": platform.version(),
            "hostname": platform.node() or socket.gethostname(),
            "capture_state": {"status": "complete"}
        }
        return data
    except Exception as e:
        logger.debug(f"pubrun failed tracking host metrics: {e}")
        return {"capture_state": {"status": "failed", "detail": str(e)}}
