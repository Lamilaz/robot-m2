"""
Parse une capture USBPcap (.pcap) et extrait les flux serie BULK par appareil.
But: isoler ce que mBlock envoie au mBot2 (OUT) et ce que le robot repond (IN)
pendant l'upload -> pour reconstruire le protocole.

Usage:  python parse_usbpcap.py capture.pcap [device_addr]
        (device_addr optionnel : si donne, ne garde que cet appareil USB)
"""
import struct, sys, collections

LINKTYPE_USBPCAP = 249
BULK = 3  # USBPCAP_TRANSFER_BULK

def parse(path, only_dev=None):
    with open(path, "rb") as f:
        gh = f.read(24)
        magic = struct.unpack("<I", gh[:4])[0]
        if magic not in (0xa1b2c3d4, 0xd4c3b2a1):
            print("! pas un pcap classique (magic=%08x)" % magic)
        linktype = struct.unpack("<I", gh[20:24])[0]
        print("linktype:", linktype, "(attendu 249 USBPCAP)")

        streams = collections.OrderedDict()  # (dev, dir) -> bytearray
        counts = collections.Counter()
        while True:
            rec = f.read(16)
            if len(rec) < 16:
                break
            ts_s, ts_us, incl, orig = struct.unpack("<IIII", rec)
            pkt = f.read(incl)
            if len(pkt) < 27:
                continue
            headerLen = struct.unpack("<H", pkt[0:2])[0]
            device = struct.unpack("<H", pkt[19:21])[0]
            endpoint = pkt[21]
            transfer = pkt[22]
            dataLength = struct.unpack("<I", pkt[23:27])[0]
            counts[(device, transfer)] += 1
            if transfer != BULK or dataLength == 0:
                continue
            if only_dev is not None and device != only_dev:
                continue
            data = pkt[headerLen:headerLen + dataLength]
            direction = "IN(robot->host)" if (endpoint & 0x80) else "OUT(host->robot)"
            key = (device, direction)
            streams.setdefault(key, bytearray()).extend(data)

        print("\n=== Resume paquets (device, transfer) ===")
        for (dev, tr), n in counts.most_common(20):
            tname = {0:"ISO",1:"INT",2:"CTRL",3:"BULK"}.get(tr, str(tr))
            print(f"  device {dev}  {tname}: {n} paquets")

        print("\n=== Flux BULK extraits ===")
        for (dev, d), buf in streams.items():
            print(f"\n--- device {dev}  {d}  ({len(buf)} octets) ---")
            # apercu hex + ascii
            preview = bytes(buf[:400])
            print("HEX:", preview.hex(" "))
            asc = "".join(chr(b) if 32 <= b < 127 else "." for b in preview)
            print("ASC:", asc)
            out = f"C:\\mbot-sim\\sniff_dev{dev}_{'IN' if 'IN' in d else 'OUT'}.bin"
            with open(out, "wb") as o:
                o.write(buf)
            print("  -> sauve:", out)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: python parse_usbpcap.py capture.pcap [device_addr]")
    dev = int(sys.argv[2]) if len(sys.argv) > 2 else None
    parse(sys.argv[1], dev)
