#!/usr/bin/env python3
"""Erzeugt katalog.js neu: alle Kryptos und Aktien, die Binance und Kraken gerade anbieten."""
import json, urllib.request
from pathlib import Path

BINANCE, KRAKEN = "https://data-api.binance.vision/api/v3", "https://api.kraken.com/0/public"
# Stablecoins, Währungen und verpackte Doppelgänger: Trendhandel ergibt hier keinen Sinn
RAUS = set("""USDT USDC FDUSD TUSD BFUSD RWUSD USD1 USDE USDS XUSD RLUSD FRAX EUR EURI EURC EURCV EUROP EURQ EURR KGST U DAI USDD PYUSD
USDG USDQ USDR USDP USTC WBTC WBETH BNSOL TBTC MSOL JITOSOL LSSOL AEUR GBP AUD CAD CHF JPY USD XBT XDG NANO BTT PAX MIM ZUSD TGBP AUDX""".split())
KRYPTO = dict(x.split("=") for x in """BTC=Bitcoin|ETH=Ethereum|SOL=Solana|BNB=BNB|XRP=XRP|ADA=Cardano|DOGE=Dogecoin|TRX=Tron|AVAX=Avalanche|LINK=Chainlink|DOT=Polkadot|LTC=Litecoin|BCH=Bitcoin Cash|SHIB=Shiba Inu|PEPE=Pepe|XLM=Stellar|HBAR=Hedera|SUI=Sui|TON=Toncoin|XMR=Monero|ZEC=Zcash|DASH=Dash|ETC=Ethereum Classic|ATOM=Cosmos|NEAR=Near|APT=Aptos|ARB=Arbitrum|OP=Optimism|POL=Polygon|UNI=Uniswap|AAVE=Aave|ICP=Internet Computer|FIL=Filecoin|VET=VeChain|ALGO=Algorand|INJ=Injective|RENDER=Render|FET=Fetch.ai|TAO=Bittensor|HYPE=Hyperliquid|WLD=Worldcoin|TIA=Celestia|SEI=Sei|STX=Stacks|IMX=Immutable|GRT=The Graph|SAND=The Sandbox|MANA=Decentraland|AXS=Axie Infinity|GALA=Gala|CHZ=Chiliz|FLOKI=Floki|BONK=Bonk|WIF=dogwifhat|TRUMP=Official Trump|MELANIA=Melania|PENGU=Pudgy Penguins|FARTCOIN=Fartcoin|CRO=Cronos|MNT=Mantle|KAS=Kaspa|ONDO=Ondo|ENA=Ethena|JUP=Jupiter|PYTH=Pyth|RAY=Raydium|CRV=Curve|LDO=Lido|SNX=Synthetix|COMP=Compound|SUSHI=SushiSwap|CAKE=PancakeSwap|RUNE=THORChain|XTZ=Tezos|IOTA=IOTA|NEO=Neo|QTUM=Qtum|KSM=Kusama|FLOW=Flow|EGLD=MultiversX|THETA=Theta|ZIL=Zilliqa|ENS=Ethereum Name Service|APE=ApeCoin|LUNA=Terra|LUNC=Terra Classic|PAXG=PAX Gold|XAUT=Tether Gold|QNT=Quant|STRK=Starknet|ZK=ZKsync|ZRO=LayerZero|PNUT=Peanut|POPCAT=Popcat|MEW=cat in a dogs world|TURBO=Turbo|BOME=Book of Meme|NOT=Notcoin|DYDX=dYdX|GMX=GMX|PENDLE=Pendle|EIGEN=EigenLayer|ETHFI=ether.fi|JTO=Jito|VIRTUAL=Virtuals|AR=Arweave|ROSE=Oasis|MINA=Mina|KAVA=Kava|CELO=Celo|ZRX=0x|BAT=Basic Attention|YFI=yearn.finance|WLFI=World Liberty|PUMP=Pump.fun|SPX=SPX6900|PI=Pi|IP=Story|MOG=Mog Coin|XDC=XDC|FLR=Flare|HNT=Helium|DCR=Decred|LPT=Livepeer|S=Sonic|SKY=Sky|MORPHO=Morpho|ASTER=Aster|TWT=Trust Wallet""".split("|"))
AKTIEN = dict(x.split("=") for x in """AAPL=Apple|MSFT=Microsoft|NVDA=Nvidia|TSLA=Tesla|AMZN=Amazon|GOOGL=Alphabet (Google)|META=Meta (Facebook)|NFLX=Netflix|AMD=AMD|INTC=Intel|AVGO=Broadcom|ORCL=Oracle|CRM=Salesforce|ADBE=Adobe|IBM=IBM|CSCO=Cisco|QCOM=Qualcomm|MU=Micron|ASML=ASML|TSM=TSMC|ARM=Arm|AMAT=Applied Materials|LRCX=Lam Research|KLAC=KLA|MRVL=Marvell|SMCI=Super Micro|DELL=Dell|ANET=Arista|PLTR=Palantir|CRWD=CrowdStrike|PANW=Palo Alto Networks|NET=Cloudflare|APP=AppLovin|UBER=Uber|PYPL=PayPal|COIN=Coinbase|HOOD=Robinhood|MSTR=Strategy|CRCL=Circle|GME=GameStop|AMC=AMC|RBLX=Roblox|RDDT=Reddit|TTWO=Take-Two (GTA)|BABA=Alibaba|PDD=PDD (Temu)|TENCENT=Tencent|TCENT=Tencent|XIAOMI=Xiaomi|BYD=BYD|BYDCO=BYD|POPMART=Pop Mart|POPMT=Pop Mart|MEITUAN=Meituan|MEIT=Meituan|KUAISHOU=Kuaishou|KUAI=Kuaishou|MELI=MercadoLibre|NOK=Nokia|KO=Coca-Cola|PEP=PepsiCo|MCD=McDonald's|WEN=Wendy's|WMT=Walmart|COST=Costco|PG=Procter & Gamble|JNJ=Johnson & Johnson|PFE=Pfizer|MRK=Merck & Co.|LLY=Eli Lilly|NVO=Novo Nordisk|AZN=AstraZeneca|ABBV=AbbVie|ABT=Abbott|MRNA=Moderna|UNH=UnitedHealth|TMO=Thermo Fisher|DHR=Danaher|MDT=Medtronic|HIMS=Hims & Hers|JPM=JPMorgan|BAC=Bank of America|GS=Goldman Sachs|V=Visa|MA=Mastercard|BRK.B=Berkshire Hathaway|BRKB=Berkshire Hathaway|XOM=ExxonMobil|CVX=Chevron|LNG=Cheniere|PM=Philip Morris|HON=Honeywell|HD=Home Depot|LIN=Linde|ACN=Accenture|CMCSA=Comcast|TMUS=T-Mobile US|WBD=Warner Bros. Discovery|GEV=GE Vernova|ETN=Eaton|VRT=Vertiv|PWR=Quanta Services|CEG=Constellation Energy|OKLO=Oklo|SMR=NuScale|BE=Bloom Energy|RKLB=Rocket Lab|ASTS=AST SpaceMobile|PL=Planet Labs|SPCE=Virgin Galactic|IREN=IREN|MARA=MARA|RIOT=Riot Platforms|CLSK=CleanSpark|HUT=Hut 8|CORZ=Core Scientific|WULF=TeraWulf|APLD=Applied Digital|CRWV=CoreWeave|NBIS=Nebius|BMNR=BitMine|SBET=SharpLink|GLXY=Galaxy Digital|DJT=Trump Media|GPRO=GoPro|SNDK=SanDisk|WDC=Western Digital|STX=Seagate|LITE=Lumentum|COHR=Coherent|GLW=Corning|CRDO=Credo|ALAB=Astera Labs|AAOI=Applied Optoelectronics|HPE=Hewlett Packard Enterprise|MDB=MongoDB|ZM=Zoom|NU=Nubank|TER=Teradyne|OPEN=Opendoor|ONDS=Ondas|RCAT=Red Cat|AMBR=Amber|USAR=USA Rare Earth|UUUU=Energy Fuels|BKR=Baker Hughes|VST=Vistra|TWST=Twist Bioscience|QURE=uniQure|SPY=S&P 500 (SPY)|VOO=S&P 500 (Vanguard)|QQQ=Nasdaq 100|TQQQ=Nasdaq 100, 3-fach Hebel|SQQQ=Nasdaq 100, 3-fach Short|IWM=Russell 2000|VTI=US-Gesamtmarkt|VT=Welt-Aktien|VXUS=Welt ohne USA|VUG=US-Wachstum|VGK=Europa-Aktien|IEMG=Schwellenländer|EWG=Deutschland-Aktien|EWQ=Frankreich-Aktien|EWU=Großbritannien-Aktien|EWJ=Japan-Aktien|EWY=Südkorea-Aktien|EWT=Taiwan-Aktien|EWZ=Brasilien-Aktien|FEZ=Euro Stoxx 50|SCHF=Industrieländer ohne USA|IJR=US-Nebenwerte|GLD=Gold|SLV=Silber|PPLT=Platin|PALL=Palladium|COPX=Kupferminen|GDX=Goldminen|URA=Uran|NLR=Atomenergie|SMH=Halbleiter (SMH)|SOXX=Halbleiter (SOXX)|SOXL=Halbleiter, 3-fach Hebel|SOXS=Halbleiter, 3-fach Short|XLE=Energie-Aktien|XOP=Öl- und Gasförderer|ITA=Rüstung & Luftfahrt|MOO=Agrar-Aktien|IBIT=Bitcoin-ETF|BITX=Bitcoin, 2-fach Hebel|NVDL=Nvidia, 2-fach Hebel|UVXY=Volatilität, Hebel|TMF=US-Anleihen, 3-fach Hebel|SGOV=US-Staatsanleihen kurz|IGV=Software-Aktien|BB=BlackBerry|SKHY=SK Hynix|KORU=Südkorea, 3-fach Hebel|EWZS=Brasilien-Nebenwerte|AXTI=AXT|FLNC=Fluence Energy|FWDI=Forward Industries|ZHIPU=Zhipu AI|MINIMAX=MiniMax|MUU=Micron, 2-fach Hebel|MVLL=Marvell, 2-fach Hebel|STRC=Strategy-Vorzugsaktie|FRHC=Freedom Holding|PENG=Penguin Solutions|CBRS=Cerebras|BTBT=Bit Digital|BTGO=BitGo|DFDV=DeFi Development""".split("|"))


def hole(url):
    with urllib.request.urlopen(url, timeout=60) as r:
        return json.load(r)


def kraken(pfad):
    d = hole(f"{KRAKEN}/{pfad}")
    if d["error"]:
        raise SystemExit(f"Kraken: {d['error']}")
    return d["result"]


def main():
    alle = [s for s in hole(f"{BINANCE}/exchangeInfo?permissions=SPOT&symbolStatus=TRADING")["symbols"]]
    volumen = {t["symbol"]: float(t["quoteVolume"]) for t in hole(f"{BINANCE}/ticker/24hr?type=MINI")}
    eur = {s["baseAsset"] for s in alle if s["quoteAsset"] == "EUR"}
    krypto, aktien = {}, {}   # Kürzel -> (Volumen, Eintrag)

    def dazu(ziel, kuerzel, vol, id_, name, quelle, usd):
        ziel[kuerzel] = (vol, [id_, kuerzel, name, "a" if ziel is aktien else "k", quelle, int(usd)])

    for s in alle:
        if s["quoteAsset"] != "USDT":
            continue
        b, vol = s["baseAsset"], volumen.get(s["symbol"], 0)
        # Aktien-Token enden bei Binance auf B und haben deutlich weniger Handelsgruppen als Kryptos
        if b.endswith("B") and len(s["permissionSets"][0]) <= 209:
            k = b[:-1]
            if k in RAUS:
                continue
            dazu(aktien, k, vol, s["symbol"], AKTIEN.get(k, k), "b", True)
        elif b not in RAUS:
            hat_eur = b in eur
            dazu(krypto, b, vol, b + ("EUR" if hat_eur else "USDT"), KRYPTO.get(b, b), "b", not hat_eur)

    paare, kurse = kraken("AssetPairs?aclass_base=tokenized_asset"), kraken("Ticker?asset_class=tokenized_asset")
    doppelt = {"TCENT": "TENCENT", "BYDCO": "BYD", "POPMT": "POPMART", "MEIT": "MEITUAN", "KUAI": "KUAISHOU", "BRK.B": "BRKB"}
    for id_, p in paare.items():
        if not p["wsname"].endswith("x/USD") or p["status"] == "cancel_only":
            continue
        k, t = p["wsname"][:-5], kurse.get(id_)
        if not t or float(t["c"][0]) <= 0:
            continue
        vol, drin = float(t["v"][1]) * float(t["p"][1]), aktien.get(doppelt.get(k, k))
        # Kraken hat meist die längere Historie, Binance bleibt bei kaum gehandelten Aktien
        if drin and (k in doppelt or t["t"][1] < 50):
            continue
        dazu(aktien, k, max(vol, drin[0] if drin else 0), id_, AKTIEN.get(k, k), "r", True)

    paare, kurse = kraken("AssetPairs"), kraken("Ticker")
    for id_, p in paare.items():
        k = p["wsname"].split("/")[0]
        if p["quote"] != "ZEUR" or p["status"] != "online" or k in krypto or k in RAUS:
            continue
        t = kurse.get(id_)
        if t and float(t["c"][0]) > 0:
            dazu(krypto, k, float(t["v"][1]) * float(t["p"][1]), p["altname"], KRYPTO.get(k, k), "r", False)

    liste = [e for z in (krypto, aktien) for _, e in sorted(z.values(), key=lambda x: -x[0])]
    ids = [e[0] for e in liste]
    assert len(ids) == len(set(ids)), "doppelte Kennung"
    text = "// Erzeugt von katalog_bauen.py. Felder: Kennung, Kürzel, Name, k = Krypto / a = Aktie, b = Binance / r = Kraken, 1 = Kurs in Dollar\n"
    text += "const KATALOG = [\n" + ",\n".join(json.dumps(e, ensure_ascii=False, separators=(",", ":")) for e in liste) + "\n];\n"
    Path(__file__).with_name("katalog.js").write_text(text, encoding="utf-8")
    print(f"{len(krypto)} Kryptos, {len(aktien)} Aktien und ETFs")
    print("Aktien ohne Namen:", " ".join(k for k, (_, e) in aktien.items() if e[2] == k))


if __name__ == "__main__":
    main()
