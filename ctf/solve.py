"""
Solver for the "DNS Tunnel" challenge (NerdsLab, Easy, 100).

The provided capture.pcap contains DNS traffic from a restricted segment.
Most queries look like normal traffic (s3.amazonaws.com, www.google.com,
api.github.com, fonts.googleapis.com, cdn.jquery.com, ...), but scattered
between them are queries for sub-domains of `exfil.attacker.com`, whose
left-most label is a short alphanumeric token:

    hy7tyojv.exfil.attacker.com
    gqqt4ndp.exfil.attacker.com
    auxc6nbu.exfil.attacker.com
    h5vqkkjp.exfil.attacker.com
    ha7gun3o.exfil.attacker.com
    nm2akpzc.exfil.attacker.com
    hrvtmbj6.exfil.attacker.com
    ne4wuptj.exfil.attacker.com
    hytq     .exfil.attacker.com

The very first exchange in the capture is:

    Q: exfil.attacker.com  (TXT)
    A: "xorkey=0x5a"

So the attacker's resolver published the XOR key over a TXT record, and
the exfiltrated payload is the concatenation of the sub-domain labels,
base32-decoded, then XORed with 0x5A.
"""

import base64
from scapy.all import rdpcap, DNS


def main(path: str = "capture.pcap") -> None:
    pkts = rdpcap(path)

    xor_key = None
    labels: list[str] = []

    for p in pkts:
        if not p.haslayer(DNS):
            continue
        dns = p[DNS]

        if dns.qr == 1 and dns.ancount:
            for i in range(dns.ancount):
                rr = dns.an[i]
                rdata = getattr(rr, "rdata", b"")
                if isinstance(rdata, list):
                    rdata = b"".join(rdata)
                if isinstance(rdata, bytes):
                    rdata = rdata.decode(errors="ignore")
                if "xorkey=" in rdata:
                    xor_key = int(rdata.split("xorkey=")[1], 16)

        if dns.qr == 0 and dns.qd:
            qname = dns.qd.qname.decode().rstrip(".")
            if qname.endswith(".exfil.attacker.com"):
                labels.append(qname.split(".exfil.attacker.com")[0])

    assert xor_key is not None, "XOR key TXT record not found"

    encoded = "".join(labels).upper()
    encoded += "=" * ((8 - len(encoded) % 8) % 8)
    raw = base64.b32decode(encoded)
    flag = bytes(b ^ xor_key for b in raw).decode()

    print(f"XOR key   : 0x{xor_key:02x}")
    print(f"Labels    : {labels}")
    print(f"Base32    : {encoded}")
    print(f"Flag      : {flag}")


if __name__ == "__main__":
    main()
