"""Pack the 7a's own antenna file as ath11k's board-2.bin, for the chip found on PCIe.
Format and names after FlorencioJP's omamobile-lynx-lab board.py (wifi-baseline/native)."""
import struct, sys
from pathlib import Path

def pad(b): return b + bytes(-len(b) % 4)
def entry(tag, data): return struct.pack('<II', tag, len(data)) + pad(data)

def pack(sub_vendor, sub_device, board):
    name = (f'bus=pci,vendor=17cb,device=1103,subsystem-vendor={sub_vendor:04x}'
            f',subsystem-device={sub_device:04x},qmi-chip-id=2,qmi-board-id=255')
    out = pad(b'QCA-ATH11K-BOARD\0')
    for variant in (',variant=google,gs201-lynx', ''):
        out += entry(0, entry(0, (name + variant).encode()) + entry(1, board))
    return out

if __name__ == '__main__':
    pci, = [p for p in Path('/sys/bus/pci/devices').iterdir()
            if (p / 'vendor').read_text().strip() == '0x17cb' and (p / 'device').read_text().strip() == '0x1103']
    ids = [int((pci / k).read_text(), 16) for k in ('subsystem_vendor', 'subsystem_device')]
    Path(sys.argv[2]).write_bytes(pack(*ids, Path(sys.argv[1]).read_bytes()))
