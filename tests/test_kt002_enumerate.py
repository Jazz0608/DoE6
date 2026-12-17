import usb.core

VID = 0x0483
PIDS = (
    0xFFFF,
    0xFFFE,
    0x374B,
)

for pid in PIDS:

    devices = list(
        usb.core.find(
            idVendor=VID,
            idProduct=pid,
            find_all=True,
        )
        or []
    )

    if not devices:
        continue

    print(f"PID={pid:04X}")

    for idx, dev in enumerate(
        devices,
        start=1,
    ):

        print(
            f"[{idx}] "
            f"bus={getattr(dev,'bus',None)} "
            f"addr={getattr(dev,'address',None)}"
        )