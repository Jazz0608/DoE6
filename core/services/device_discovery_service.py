import usb.core
import usb.util


class DeviceDiscoveryService:

    VID = 0x0483

    VALID_PIDS = {
        0xFFFF,
        0xFFFE,
        0x374B,
    }

    def scan(self):
        """掃描 USB 匯流排，回傳所有已連線 KT002 的資訊列表。

        get_string() 是 USB 控制傳輸，若裝置剛完成 close() 或 PD 操作
        後馬上掃描可能失敗。這裡捕捉個別裝置的錯誤，不影響其他裝置的掃描。
        """

        found = []

        devices = list(
            usb.core.find(
                find_all=True
            )
        )

        for index, dev in enumerate(
            devices
        ):

            if (
                dev.idVendor
                != self.VID
            ):
                continue

            if (
                dev.idProduct
                not in self.VALID_PIDS
            ):
                continue

            serial = ""
            serial_error = None

            try:
                serial = usb.util.get_string(
                    dev,
                    dev.iSerialNumber,
                )
            except Exception as exc:
                serial_error = str(exc)

            entry = {
                "index": len(found),
                "vendor_id":
                    f"{dev.idVendor:04X}",
                "product_id":
                    f"{dev.idProduct:04X}",
                "bus": dev.bus,
                "address":
                    dev.address,
                "serial":
                    serial,
            }

            if serial_error is not None:
                entry["serial_error"] = serial_error

            found.append(entry)

        return found