# DNS Tunnel — NerdsLab (Easy, 100)

> The network never sleeps. Requests come and go — updates, APIs, routine
> chatter. But sometimes, patterns hide in plain sight. A capture was taken
> from a restricted segment. Nothing immediately stands out… unless you start
> looking closer.

## Artefact

`capture.pcap` — 26 DNS packets captured from a restricted segment.

## Recon

Dumping the DNS layer of every packet (`scapy`) shows a mix of innocuous
queries (`s3.amazonaws.com`, `www.google.com`, `api.github.com`,
`fonts.googleapis.com`, `cdn.jquery.com`) interleaved with suspicious ones:

```
hy7tyojv.exfil.attacker.com
gqqt4ndp.exfil.attacker.com
auxc6nbu.exfil.attacker.com
h5vqkkjp.exfil.attacker.com
ha7gun3o.exfil.attacker.com
nm2akpzc.exfil.attacker.com
hrvtmbj6.exfil.attacker.com
ne4wuptj.exfil.attacker.com
hytq    .exfil.attacker.com
```

These are the hallmark of DNS tunneling: data smuggled through the
left-most label of queries to an attacker-controlled zone.

The very first packet pair in the capture is a TXT lookup for
`exfil.attacker.com` whose answer reads:

```
xorkey=0x5a
```

— the attacker pre-shared the XOR key in-band over a TXT record.

## Decoding

1. Concatenate the sub-domain labels in capture order.
2. Upper-case and pad to a multiple of 8 → base32-decode.
3. XOR every byte with `0x5A`.

```python
encoded = "HY7TYOJVGQQT4NDPAUXC6NBUH5VQKKJPHA7GUN3ONM2AKPZCHRVTMBJ6NE4WUPTJHYTQ===="
raw = base64.b32decode(encoded)
flag = bytes(b ^ 0x5A for b in raw).decode()
```

## Flag

```
defcon{dn5_tunne1_subd0m41n_exf1l_d3c0d3d}
```

## Reproduce

```bash
pip install scapy
python3 solve.py
```
