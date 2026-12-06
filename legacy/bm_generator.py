"""Template-based Bahasa Melayu SMS SEED data (synthetic).

The report (3.3.2) plans to collect Malay messages manually from public Malaysian scam
alerts (MyCERT, NSRC, BNM, PDRM CCID) plus verified legitimate SMS. That collection
cannot be automated here, so this module produces a clearly-labelled synthetic seed set
modelled on those publicly described scam patterns, so the whole pipeline runs with
Malay text. Every row is tagged provenance="synthetic_template".

To use REAL messages instead, create data/raw/bahasa_melayu_manual.csv with columns
`message,label` (1 = scam, 0 = legitimate); prepare_data.py uses that file first.
"""
import random

BANKS = ["Maybank", "CIMB", "Public Bank", "RHB", "Bank Islam", "Hong Leong Bank", "AmBank", "BSN", "Affin Bank", "Bank Rakyat"]
COURIERS = ["Pos Laju", "J&T Express", "DHL", "Ninja Van", "GDex", "Flash Express", "City-Link"]
AGENCIES = ["PDRM", "LHDN", "Bank Negara", "JPJ", "Mahkamah", "SPRM", "Imigresen", "KWSP"]
TELCOS = ["Maxis", "Celcom", "Digi", "U Mobile", "Unifi", "Yes"]
EWALLETS = ["Touch 'n Go eWallet", "Boost", "GrabPay", "ShopeePay", "MAE"]
NAMES = ["Ahmad", "Siti", "Faizal", "Nurul", "Hafiz", "Aisyah", "Razak", "Farah", "Daniel", "Mei Ling", "Kumar", "Izzat"]
DOMAINS = ["bit.ly/{c}", "tinyurl.com/{c}", "{b}-secure.xyz/{c}", "{b}-verify.top/login", "www.{b}-update.info/{c}",
           "s.id/{c}", "{b}-my.link/{c}", "rb.gy/{c}", "{b}-online.cc/{c}"]
CODES = ["a8Kd2", "Xq93z", "p0LmN", "7fGhT", "Zk41b", "mN82x", "Qw7ReT", "u9Vb3", "Hj5kL", "c2Dd8"]


def _url(r, brand):
    b = brand.lower().replace(" ", "").replace("'", "").replace("&", "")
    return r.choice(DOMAINS).format(b=b, c=r.choice(CODES) + str(r.randint(1, 99)))


def _phone(r):
    return r.choice(["011", "012", "013", "014", "016", "017", "018", "019"]) + "".join(str(r.randint(0, 9)) for _ in range(7))


def _amt(r, lo, hi):
    return f"RM{r.randint(lo, hi)}" + r.choice(["", "", ".00", ".50"])


def scam_templates(r):
    bank = r.choice(BANKS); courier = r.choice(COURIERS); agency = r.choice(AGENCIES)
    wallet = r.choice(EWALLETS); telco = r.choice(TELCOS); name = r.choice(NAMES)
    u = lambda b: _url(r, b)
    hrs = r.choice([2, 6, 12, 24, 48])
    return [
        f"{bank}: Akaun anda telah {r.choice(['disekat','digantung','dikunci','dibekukan'])} kerana {r.choice(['aktiviti mencurigakan','cubaan log masuk tidak sah','maklumat tidak dikemaskini'])}. Sila {r.choice(['sahkan','kemaskini','aktifkan semula'])} maklumat anda di {u(bank)} dalam masa {hrs} jam atau akaun akan ditutup.",
        f"NOTIS {bank.upper()}: Kami mengesan transaksi tidak sah sebanyak {_amt(r,200,9000)}. Jika bukan anda, klik {u(bank)} dan masukkan nama pengguna, kata laluan serta nombor kad segera.",
        f"Sy dr bahagian keselamatan {bank}. Akaun anda x dpt digunakan, sila hantar kod TAC dan nombor PIN anda utk pengesahan segera. Hubungi {_phone(r)}.",
        f"{bank}: Kod TAC telah tersilap dihantar kepada anda. Sila balas SMS ini dengan kod {r.randint(100000,999999)} yang anda terima supaya dana anda tidak ditahan.",
        f"{courier}: Bungkusan anda tertahan kerana alamat tidak lengkap. Kemaskini alamat dan bayar caj penghantaran {_amt(r,2,9)} di {u(courier)} sebelum bungkusan dipulangkan.",
        f"{courier} NOTIS: Parcel #{r.randint(10000000,99999999)} gagal dihantar. Klik {u(courier)} dan masukkan butiran kad kredit anda untuk bayaran cukai kastam {_amt(r,3,15)}.",
        f"{agency}: Anda disyaki terlibat dalam kes pengubahan wang haram. Hubungi Inspektor {name} di {_phone(r)} dalam masa {hrs} jam atau waran tangkap akan dikeluarkan.",
        f"{agency} - Notis tuntutan cukai tertunggak {_amt(r,500,20000)}. Bayar segera melalui {u(agency)} bagi mengelakkan tindakan mahkamah dan akaun bank dibekukan.",
        f"Saman trafik {agency} atas nama anda {_amt(r,100,600)}. Bayar diskaun 50% sebelum hari ini di {u(agency)}. Jangan abaikan notis ini.",
        f"TAHNIAH! Nombor anda terpilih memenangi hadiah wang tunai {_amt(r,5000,100000)} daripada {telco}. Klik {u(telco)} dan isi maklumat bank untuk tuntut hadiah anda sekarang.",
        f"Tahniah anda menang {r.choice(['iPhone 15','motosikal','Samsung S24','baucar RM2000','TV 55 inci'])} dalam cabutan bertuah {r.choice(['Shopee','Lazada','Petronas','Tesco','Grab'])}! Hubungi {_phone(r)} dan bayar yuran pos {_amt(r,20,99)} untuk tuntutan.",
        f"{wallet}: Akaun anda akan disekat dalam masa {hrs} jam kerana had pengesahan KYC tamat. Sahkan identiti anda di {u(wallet)} sekarang.",
        f"{wallet} ada bonus {_amt(r,50,500)} untuk anda. Login di {u(wallet)} dan masukkan kata laluan serta OTP untuk terima segera.",
        f"Anda layak menerima bantuan {r.choice(['STR','BRIM','Sara','Rahmah','bantuan banjir'])} sebanyak {_amt(r,100,1500)}. Sahkan no kad pengenalan dan akaun bank di {u('bantuan')} hari ini sahaja.",
        f"TNB: Bil elektrik anda tertunggak {_amt(r,150,2500)}. Bekalan akan diputuskan hari ini jam 5 petang. Bayar segera di {u('tnb')} atau hubungi {_phone(r)}.",
        f"{telco}: Nombor anda akan ditamatkan kerana pengesahan SIM belum selesai. Klik {u(telco)} dan hantar gambar kad pengenalan anda.",
        f"Kerja sambilan dari rumah, gaji {_amt(r,200,800)} sehari, tak perlu pengalaman. Hanya like dan share video. WhatsApp {_phone(r)} sekarang, kuota terhad!",
        f"Dicari staf part time {r.choice(['Shopee','Lazada','TikTok','Grab'])}. Pendapatan {_amt(r,3000,12000)} sebulan. Mohon di {u('kerja')} dan bayar yuran pendaftaran {_amt(r,30,150)}.",
        f"Pinjaman peribadi segera tanpa semakan CCRIS, lulus 10 minit, sehingga {_amt(r,5000,50000)}. Hubungi {_phone(r)}. Bayar yuran pemprosesan {_amt(r,100,500)} dahulu.",
        f"Pelaburan emas digital pulangan {r.randint(15,60)}% seminggu dijamin, tiada risiko! Sertai kumpulan WhatsApp {u('invest')} sebelum kuota penuh. Modal bermula {_amt(r,100,500)}.",
        f"Hai sy {name}, kita pernah berjumpa. Boleh tolong pinjamkan {_amt(r,300,3000)}? Esok sy bayar balik, tolong transfer ke akaun {r.randint(1000000000,9999999999)} ya, urgent.",
        f"Ayah/ibu, ni nombor baru sy. Telefon rosak, boleh tolong bayarkan bil {_amt(r,500,3000)} dulu? Klik {u('bayar')} utk bayar. Jgn bagitau sesiapa.",
    ]


def legit_templates(r):
    bank = r.choice(BANKS); courier = r.choice(COURIERS); telco = r.choice(TELCOS)
    wallet = r.choice(EWALLETS); name = r.choice(NAMES); name2 = r.choice(NAMES)
    t = r.choice(["8.30 pagi", "9 pagi", "10.15 pagi", "2 petang", "3.30 petang", "5 petang"])
    day = r.choice(["Isnin", "Selasa", "Rabu", "Khamis", "Jumaat", "Sabtu"])
    return [
        f"{bank}: Kod TAC anda ialah {r.randint(100000,999999)}. Sah selama 5 minit. Jangan kongsi kod ini dengan sesiapa termasuk kakitangan bank.",
        f"{bank}: Transaksi {_amt(r,5,900)} dari akaun anda ke {r.choice(['Jomla Mart','Petronas','Tesco','Shopee','Grab'])} telah berjaya pada {r.randint(1,28)}/{r.randint(1,12)}/2025. Baki akaun boleh disemak di aplikasi.",
        f"{bank}: Penyata akaun anda untuk bulan ini sudah sedia. Log masuk ke aplikasi rasmi untuk melihatnya. Kami tidak akan meminta kata laluan melalui SMS.",
        f"{bank}: Kad debit anda telah dihantar. Sila terima dalam masa 5 hari bekerja dan aktifkan di mana-mana ATM.",
        f"{telco}: Bil anda untuk bulan ini ialah {_amt(r,38,180)}. Tarikh akhir bayaran ialah {r.randint(1,28)} haribulan. Terima kasih kerana setia bersama kami.",
        f"{telco}: Anda telah menggunakan {r.randint(70,95)}% daripada kuota data bulanan. Anda boleh tambah data melalui aplikasi {telco}.",
        f"{courier}: Bungkusan anda {r.choice(['MY','PL','JT'])}{r.randint(10000000,99999999)} sedang dalam perjalanan dan dijangka tiba pada hari {day}. Terima kasih.",
        f"{courier}: Pemandu kami sedang menghantar bungkusan anda hari ini. Sila pastikan ada orang di rumah. Hubungi pemandu di {_phone(r)} jika perlu.",
        f"{wallet}: Anda telah menerima {_amt(r,5,300)} daripada {name}. Baki anda dikemas kini.",
        f"Grab: Pemandu {name} akan tiba dalam {r.randint(2,9)} minit. Nombor plat WA{r.randint(1000,9999)}{r.choice('ABCDEFG')}. Selamat menikmati perjalanan.",
        f"Foodpanda: Pesanan anda sedang disediakan dan dijangka tiba dalam {r.randint(15,40)} minit. Selamat menjamu selera!",
        f"Klinik {r.choice(['Sri Murni','Famili','Mediviron','Pergigian Ceria'])}: Temu janji anda pada hari {day}, {t}. Sila hadir 10 minit lebih awal. Balas TIDAK jika ingin batalkan.",
        f"MySejahtera: Peringatan janji temu vaksin susulan anda pada hari {day}. Sila bawa kad pengenalan.",
        f"TNB: Terima kasih. Pembayaran bil elektrik anda {_amt(r,40,400)} telah diterima. Resit boleh dimuat turun melalui aplikasi myTNB.",
        f"JPJ: Lesen memandu anda akan tamat tempoh bulan depan. Pembaharuan boleh dibuat melalui aplikasi MyJPJ atau kaunter JPJ berhampiran.",
        f"Mesyuarat jabatan ditunda ke hari {day} jam {t}. Sila maklumkan kepada pasukan masing-masing. Terima kasih, {name}.",
        f"Cikgu: Peperiksaan pertengahan tahun bermula {day} ini. Sila pastikan anak-anak membawa alat tulis dan kad peperiksaan.",
        f"Mak, sy balik lewat malam ni, ada kerja lebih masa. Tak payah tunggu sy makan ya. Jgn lupa kunci pintu.",
        f"Hi {name2}, jom lunch kat kedai mamak {t}? Dpt x? Nanti sy tunggu kat depan pejabat.",
        f"Assalamualaikum, terima kasih atas bantuan semalam {name2}. Nanti sy singgah rumah bawa kuih raya. Jumpa {day} ya.",
        f"Bro, esok futsal jam {t} kat padang biasa. Bawa kasut sendiri. Sy dah booking court, bayar nanti RM{r.randint(5,15)} sorang.",
        f"Peringatan: bayaran yuran sewa rumah bulan ini sebanyak {_amt(r,300,900)} perlu dijelaskan kepada tuan rumah sebelum hari ke-{r.randint(5,25)}.",
    ]


def generate(per_class=1000, seed=42, key=None, max_tries=60_000):
    """Return [(message, label, template_id)], distinct per class under `key` (e.g. the
    masked/preprocessed text) so near-identical copies are not counted as different."""
    key = key or (lambda m: m)
    r = random.Random(seed)
    seen = {1: set(), 0: set()}
    rows = []
    for _ in range(max_tries):
        for lab, fn in ((1, scam_templates), (0, legit_templates)):
            if len(seen[lab]) >= per_class:
                continue
            tpls = fn(r)
            i = r.randrange(len(tpls))
            k = key(tpls[i])
            if k not in seen[lab]:
                seen[lab].add(k)
                rows.append((tpls[i], lab, f"bm_{'scam' if lab else 'legit'}_{i}"))
        if all(len(v) >= per_class for v in seen.values()):
            break
    r.shuffle(rows)
    return rows
