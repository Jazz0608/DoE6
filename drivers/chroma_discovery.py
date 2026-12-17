"""
自動偵測 Chroma 設備的序列埠

根據設備型號（6312 或 6312A）自動查找對應的 ttyUSB 埠
避免 ttyUSB 編號變動導致配置失效
"""
import serial
import serial.tools.list_ports
import time
import logging

logger = logging.getLogger(__name__)


def get_port_by_model(model: str, timeout: float = 1.0) -> str | None:
    """
    根據 Chroma 型號自動偵測埠號
    
    Args:
        model: 設備型號，例如 "6312" 或 "6312A"
        timeout: 查詢超時時間（秒）
    
    Returns:
        埠號（如 "/dev/ttyUSB0"），找不到則返回 None
    
    Example:
        port = get_port_by_model("6312A")
        if port:
            chroma = Chroma6312(port=port)
    """
    
    logger.info(f"Searching for Chroma {model}...")
    
    # 掃描所有 ttyUSB 埠
    ports = []
    for port_info in serial.tools.list_ports.comports():
        if "ttyUSB" in port_info.device:
            ports.append(port_info.device)
    
    if not ports:
        logger.warning(f"No ttyUSB ports found")
        return None
    
    logger.info(f"Found {len(ports)} ttyUSB ports: {ports}")
    
    # 逐一嘗試連接並查詢型號
    for port in sorted(ports):
        try:
            logger.debug(f"Trying {port}...")
            ser = serial.Serial(
                port=port,
                baudrate=9600,
                bytesize=8,
                parity="N",
                stopbits=1,
                timeout=timeout,
            )
            
            if not ser.is_open:
                continue
            
            # 清空緩衝區
            ser.reset_input_buffer()
            ser.reset_output_buffer()
            time.sleep(0.5)
            
            # 發送 *RST 重置設備
            ser.write(b"*RST\r\n")
            time.sleep(0.5)
            junk = ser.read_all()
            logger.debug(f"{port} RST response: {len(junk)} bytes")
            
            time.sleep(0.5)
            
            # 查詢型號（嘗試最多 3 次）
            response = None
            for attempt in range(3):
                ser.write(b"*IDN?\r\n")
                time.sleep(1.0)
                resp = ser.read_all().decode("utf-8", errors="ignore").strip()
                logger.debug(f"{port} attempt {attempt+1}: {resp if resp else '(empty)'}")
                if resp and "Chroma" in resp:
                    response = resp
                    break
                time.sleep(0.3)
            
            ser.close()
            
            logger.debug(f"{port}: final response={response}")
            
            # 檢查回應中是否包含型號
            if model in response:
                logger.info(f"✓ Found Chroma {model} at {port}")
                return port
            
        except Exception as e:
            logger.debug(f"{port}: {type(e).__name__}: {e}")
            try:
                ser.close()
            except:
                pass
    
    logger.warning(f"Chroma {model} not found on any ttyUSB port")
    return None


def get_all_chroma_ports() -> dict[str, str]:
    """
    掃描所有 Chroma 設備，返回型號 -> 埠號的映射
    
    Returns:
        字典，例如 {"6312": "/dev/ttyUSB1", "6312A": "/dev/ttyUSB0"}
    """
    
    logger.info("Scanning for all Chroma devices...")
    
    result = {}
    ports = []
    
    for port_info in serial.tools.list_ports.comports():
        if "ttyUSB" in port_info.device:
            ports.append(port_info.device)
    
    if not ports:
        logger.warning("No ttyUSB ports found")
        return result
    
    logger.info(f"Found {len(ports)} ttyUSB ports: {ports}")
    
    # 逐一掃描所有埠（先掃描較高編號的埠，以防止順序影響）
    for port in sorted(ports, reverse=True):
        try:
            ser = serial.Serial(
                port=port,
                baudrate=9600,
                bytesize=8,
                parity="N",
                stopbits=1,
                timeout=1.0,
            )
            
            if not ser.is_open:
                logger.debug(f"{port}: failed to open")
                continue
            
            ser.reset_input_buffer()
            ser.reset_output_buffer()
            time.sleep(0.3)
            
            # 先選擇 CH1
            ser.write(b"CHAN 1\r\n")
            time.sleep(0.3)
            junk = ser.read_all()
            logger.debug(f"{port} CHAN response: {junk}")
            
            time.sleep(0.2)
            
            # 查詢型號
            ser.write(b"*IDN?\r\n")
            time.sleep(0.8)
            
            response = ser.read_all().decode("utf-8", errors="ignore").strip()
            ser.close()
            
            logger.debug(f"{port}: response={response}")
            
            # 解析回應
            if "Chroma" in response:
                parts = response.split(",")
                if len(parts) >= 2:
                    model = parts[1].strip()
                    # 記錄此型號（即使已找到，也繼續掃描找其他型號）
                    if model not in result:
                        logger.info(f"Found Chroma {model} at {port}")
                        result[model] = port
                    else:
                        logger.debug(f"Chroma {model} already found at {result[model]}, ignoring {port}")
        
        except Exception as e:
            logger.debug(f"{port}: {type(e).__name__}: {e}")
            try:
                ser.close()
            except:
                pass
    
    logger.info(f"Scan complete: {result}")
    return result


if __name__ == "__main__":
    # 測試用
    logging.basicConfig(level=logging.INFO)
    
    print("\n=== 掃描所有 Chroma 設備 ===")
    all_devices = get_all_chroma_ports()
    for model, port in all_devices.items():
        print(f"  {model}: {port}")
    
    print("\n=== 查詢特定型號 ===")
    for model in ["6312", "6312A"]:
        port = get_port_by_model(model)
        print(f"  {model}: {port}")
