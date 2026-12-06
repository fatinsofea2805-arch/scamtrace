"""Synthetic, category-labelled SMS generator (English, Bahasa Melayu and code-mixed).

IMPORTANT (be honest in the report): every message is assembled from hand-written
building blocks  [opener] + [situation] + [call-to-action] + [tail]  with random
brands, names, amounts and links. It gives the model many *combinations*, but only the
variety of the ~20-30 hand-written situations per class - it is NOT real-world traffic.
Held-out evaluation therefore keeps whole situation AND call-to-action blocks unseen
(index % 3 == 2), and a separate hand-written external test file is provided.
"""
import random
import re

SCAM_TYPES = [
    "Job / Part-Time Job Scam", "Banking / Account Scam", "Parcel / Delivery Scam", "Prize / Lottery Scam",
    "Investment Scam", "Loan Scam", "Government / Authority Impersonation", "Payment / Refund Scam",
    "Online Shopping Scam", "Account / Identity Verification Scam", "Family / Friend Impersonation",
    "Charity / Donation Scam", "Mobile / Telco Scam", "Debt / Fine Scam",
]
CLASS_NAMES = ["Legitimate"] + SCAM_TYPES

BANKS = ["Maybank", "CIMB", "Public Bank", "RHB", "Bank Islam", "AmBank", "Hong Leong Bank", "BSN", "Affin Bank", "Bank Rakyat", "UOB", "HSBC"]
COURIERS = ["Pos Laju", "J&T Express", "DHL", "GDex", "Ninja Van", "FedEx", "City-Link", "Flash Express", "Shopee Express", "PosMalaysia"]
TELCOS = ["Maxis", "Celcom", "Digi", "U Mobile", "Unifi Mobile", "Yes 5G", "Hotlink", "redONE"]
WALLETS = ["Touch 'n Go eWallet", "GrabPay", "Boost", "ShopeePay", "MAE", "PayPal", "Visa", "Mastercard"]
GOV = ["PDRM", "LHDN", "JPJ", "Bank Negara", "KWSP", "SPRM", "Mahkamah", "Kastam", "JPN", "PTPTN", "SOCSO"]
SHOPS = ["Watsons", "Guardian", "MR DIY", "Mydin", "AEON", "Lotus's", "Uniqlo", "Popular", "Padini", "Senheng", "Harvey Norman", "KFC",
         "McDonald's", "Starbucks", "Tealive", "Zus Coffee", "Sephora", "Decathlon"]
PLATFORMS = ["Shopee", "Lazada", "TikTok Shop", "Carousell", "Facebook Marketplace", "Mudah"]
ACCOUNTS = ["Apple ID", "Google", "Facebook", "Instagram", "Microsoft", "WhatsApp", "MySejahtera", "Netflix", "TikTok"]
JOBS = PLATFORMS + ["HR Department", "Talent Hub", "Career Link", "Global Recruit"]
PRIZES = ["Shopee Lucky Draw", "Tesco", "Maxis Rewards", "Lazada", "Petronas Mesra", "AEON", "McDonald's", "Grab", "Watsons"]
INVEST = ["Bitcoin Trading Club", "Forex Pro", "CryptoMY", "Gold Invest", "Alpha Fund", "Smart Wealth"]
LOANS = ["Easy Cash", "Fast Loan", "QuickPinjam", "Pinjaman Segera", "Cash Now", "CreditPlus", "Rapid Credit"]
CHARITY = ["Palestine Relief", "Flood Victims Fund", "Children Cancer Fund", "Orphan Care Home", "Masjid Building Fund", "Rumah Anak Yatim"]
FINES = ["JPJ", "PDRM", "DBKL", "MBPJ", "Mahkamah Majistret", "Legal Department", "Collection Agency"]
NAMES = ["Aisha", "Daniel", "Mei Ling", "Farid", "Priya", "Hakim", "Sarah", "Kumar", "Nurul", "Jason", "Amir", "Siti", "Wei Jie", "Zul", "Lina"]
MERCHANTS = ["Giant", "Jaya Grocer", "Petronas", "Watsons", "Grab", "Mr DIY", "Guardian", "KFC", "Tesco", "Lotus's"]
TLDS = ["xyz", "top", "info", "link", "cc", "my", "com", "net", "online", "site"]
WORDS = ["secure", "verify", "login", "update", "claim", "portal", "support", "service", "online", "check"]

# ---- scam blocks: (EN situations, BM situations, EN calls-to-action, BM calls-to-action, brand pool)
S = {}
S[1] = (["We are hiring part-time online staff. Earn RM{amt} daily working from your phone, no experience needed.",
         "{brand} is recruiting freelancers to like and rate products. You can earn RM{amt} per task.",
         "Congratulations, your resume was shortlisted for a remote data-entry job paying RM{amt} per week.",
         "Urgent vacancy: product review assistant. Daily salary RM{amt}, paid within 30 minutes of each task.",
         "Looking for home-based workers. Work 1-2 hours a day and receive RM{amt} commission every day.",
         "Our company needs app promoters. Complete simple tasks and withdraw your earnings instantly."],
        ["Kami mencari pekerja sambilan atas talian. Pendapatan RM{amt} sehari, tiada pengalaman diperlukan.",
         "Anda terpilih untuk jawatan kosong kerja dari rumah dengan gaji RM{amt} seminggu.",
         "{brand} sedang mengambil pekerja untuk menilai produk. Komisen RM{amt} bagi setiap tugasan."],
        ["Message us on WhatsApp {phone} to start today.", "Register here: {link} and pay a small RM{n} registration deposit.", "Reply YES now, limited slots only."],
        ["Hubungi WhatsApp {phone} untuk mula hari ini.", "Daftar di {link} dan bayar deposit pendaftaran RM{n}.", "Balas YA sekarang, slot terhad."], JOBS)
S[2] = (["Your {brand} account has been suspended due to unusual activity.",
         "A suspicious transaction of RM{amt} was detected on your {brand} account.",
         "{brand} Security: your online banking access will be deactivated because your details are outdated.",
         "Your {brand} debit card has been blocked after multiple failed login attempts.",
         "We noticed a login to your {brand} account from a new device in another country.",
         "Your {brand} account is restricted until you complete the mandatory security update."],
        ["Akaun {brand} anda telah digantung kerana aktiviti yang mencurigakan.",
         "Transaksi mencurigakan RM{amt} dikesan pada akaun {brand} anda.",
         "Akses perbankan internet {brand} anda akan dinyahaktifkan kerana maklumat tidak dikemas kini."],
        ["Update your banking details now at {link}.", "Confirm your identity at {link} within 24 hours to avoid closure.", "Log in via {link} to restore access."],
        ["Kemas kini maklumat perbankan anda di {link} sekarang.", "Sahkan identiti anda di {link} dalam masa 24 jam.", "Log masuk di {link} untuk memulihkan akses."], BANKS)
S[3] = (["{brand}: your parcel {ref} could not be delivered because the address is incomplete.",
         "Delivery attempt failed for parcel {ref}. A shipping fee of RM{amt} is outstanding.",
         "Your package from {brand} is held at the warehouse pending customs clearance.",
         "We tried to deliver your parcel today but nobody was home.",
         "Your parcel {ref} is on hold. Please reschedule your delivery.",
         "Tracking update: parcel {ref} is delayed due to an unpaid handling charge."],
        ["{brand}: bungkusan anda {ref} gagal dihantar kerana alamat tidak lengkap.",
         "Percubaan penghantaran gagal. Caj penghantaran RM{amt} masih belum dijelaskan.",
         "Bungkusan anda ditahan di gudang menunggu kelulusan kastam."],
        ["Confirm your address at {link}.", "Pay the fee at {link} to release the parcel.", "Reschedule delivery here: {link}, otherwise it will be returned."],
        ["Sahkan alamat anda di {link}.", "Jelaskan bayaran di {link} untuk melepaskan bungkusan.", "Jadualkan semula penghantaran di {link}, jika tidak ia akan dipulangkan."], COURIERS)
S[4] = (["Congratulations! You have won RM{amt} in the {brand} lucky draw.",
         "You are today's lucky winner of a brand new iPhone from {brand}.",
         "Your mobile number was selected in our monthly lottery and you have won RM{amt}.",
         "Dear winner, you have been awarded a free holiday voucher worth RM{amt}.",
         "Your number has won first prize in the {brand} anniversary contest.",
         "You have been chosen to receive a RM{amt} gift card as a loyal customer reward."],
        ["Tahniah! Anda telah memenangi RM{amt} dalam cabutan bertuah {brand}.",
         "Nombor telefon anda terpilih sebagai pemenang hadiah utama {brand}.",
         "Anda berjaya memenangi baucar percutian bernilai RM{amt}."],
        ["Claim your prize at {link}.", "Call {phone} and quote reference {ref} to collect.", "Pay RM{n} processing fee to release your winnings."],
        ["Tuntut hadiah anda di {link}.", "Hubungi {phone} dan sebut rujukan {ref} untuk menuntut.", "Bayar yuran pemprosesan RM{n} untuk mengeluarkan hadiah anda."], PRIZES)
S[5] = (["Invest RM{amt} today and receive guaranteed 30% profit in 7 days.",
         "Our crypto trading expert has a signal with 200% returns. Join the {brand} VIP group.",
         "Turn RM{amt} into RM{n} in one week with our risk-free forex program.",
         "Exclusive pre-launch token sale: early investors double their money within days.",
         "Our AI trading bot made members RM{amt} last week. Limited seats available.",
         "Gold investment scheme with fixed daily returns and no risk."],
        ["Labur RM{amt} hari ini dan dapatkan untung terjamin 30% dalam 7 hari.",
         "Pakar kripto kami ada isyarat pulangan 200%. Sertai kumpulan VIP {brand}.",
         "Skim pelaburan emas dengan pulangan harian tetap dan tanpa risiko."],
        ["Join the Telegram group at {link}.", "WhatsApp {phone} to open your investment account.", "Deposit now at {link} before the offer ends."],
        ["Sertai kumpulan Telegram di {link}.", "WhatsApp {phone} untuk buka akaun pelaburan anda.", "Buat deposit di {link} sebelum tawaran tamat."], INVEST)
S[6] = (["Your personal loan of RM{amt} is pre-approved with no credit check.",
         "Guaranteed loan approval within 10 minutes, even if you are blacklisted.",
         "{brand}: you qualify for an instant loan up to RM{amt} at 0% interest.",
         "Need cash urgently? Get a RM{amt} loan today with minimal documents.",
         "Your loan application has been approved, but disbursement is pending.",
         "Debt consolidation loan approved for you. No collateral required."],
        ["Pinjaman peribadi RM{amt} anda telah diluluskan tanpa semakan kredit.",
         "Kelulusan pinjaman dijamin dalam 10 minit, walaupun anda disenaraihitam.",
         "Perlukan wang segera? Dapatkan pinjaman RM{amt} hari ini dengan dokumen minimum."],
        ["Pay RM{n} processing fee first to release the funds.", "Apply at {link} now.", "WhatsApp {phone} with your IC photo to proceed."],
        ["Bayar yuran pemprosesan RM{n} dahulu untuk mengeluarkan dana.", "Mohon sekarang di {link}.", "WhatsApp {phone} dengan gambar IC anda untuk teruskan."], LOANS)
S[7] = (["{brand} NOTICE: an arrest warrant has been issued under your name.",
         "{brand}: your tax refund of RM{amt} is pending verification.",
         "This is an official message from {brand}. Your identity has been linked to a money laundering case.",
         "{brand}: you have an unclaimed government subsidy of RM{amt}.",
         "Your MyKad has been flagged in an ongoing investigation by {brand}.",
         "{brand} final warning: legal action will be taken against you for non-compliance."],
        ["NOTIS {brand}: waran tangkap telah dikeluarkan atas nama anda.",
         "{brand}: bantuan kerajaan RM{amt} anda belum dituntut.",
         "Identiti anda dikaitkan dengan kes pengubahan wang haram oleh {brand}."],
        ["Call officer {name} at {phone} immediately.", "Verify your details at {link} to clear your record.", "Transfer RM{n} to the safe account provided to avoid arrest."],
        ["Hubungi pegawai {name} di {phone} segera.", "Sahkan butiran anda di {link} untuk membersihkan rekod.", "Pindahkan RM{n} ke akaun selamat yang diberikan untuk mengelak ditangkap."], GOV)
S[8] = (["Your payment of RM{amt} to {brand} failed. Please update your payment method.",
         "You are eligible for a refund of RM{amt} from {brand} due to a billing error.",
         "An additional charge of RM{amt} is required to complete your recent order.",
         "Your subscription renewal of RM{amt} was declined and the service will stop.",
         "We overcharged you on your last transaction and want to refund RM{amt}.",
         "Payment pending: your {brand} wallet has an unsettled balance of RM{amt}."],
        ["Pembayaran RM{amt} anda kepada {brand} gagal. Sila kemas kini kaedah bayaran.",
         "Anda layak menerima bayaran balik RM{amt} daripada {brand} kerana kesilapan bil.",
         "Caj tambahan RM{amt} diperlukan untuk melengkapkan pesanan anda."],
        ["Claim your refund at {link}.", "Re-enter your card details at {link}.", "Pay now via {link} to avoid cancellation."],
        ["Tuntut bayaran balik anda di {link}.", "Masukkan semula butiran kad anda di {link}.", "Bayar sekarang melalui {link} untuk elak pembatalan."], WALLETS)
S[9] = (["Hi, I saw you are interested in the item on {brand}. It is still available at RM{amt}.",
         "Hot deal! Original branded bags at 90% off, only RM{amt} today.",
         "Your {brand} order was cancelled by the seller. We can complete the purchase directly with you.",
         "Seller here: I can give an extra discount if you pay by bank transfer outside the app.",
         "Flash sale: iPhone for RM{amt} only, stock almost sold out.",
         "Your {brand} voucher worth RM{amt} is ready, use it on our partner store."],
        ["Hai, barang di {brand} masih ada pada harga RM{amt}.",
         "Jualan kilat! Beg berjenama asli diskaun 90%, hanya RM{amt} hari ini.",
         "Penjual di sini: boleh beri diskaun tambahan jika bayar melalui pindahan bank di luar aplikasi."],
        ["Order at {link} and pay by direct transfer.", "Chat with me on WhatsApp {phone} to arrange payment.", "Pay a deposit of RM{n} to reserve it."],
        ["Pesan di {link} dan bayar melalui pindahan terus.", "WhatsApp saya di {phone} untuk atur pembayaran.", "Bayar deposit RM{n} untuk tempah."], PLATFORMS)
S[10] = (["Your {brand} account needs identity verification to stay active.",
          "We have detected a login to your {brand} account. Confirm it was you.",
          "Your {brand} password will expire today.",
          "To protect your account, {brand} requires you to confirm your personal information.",
          "Your {brand} account will be deleted unless you verify your phone number.",
          "Security check: {brand} could not verify your identity."],
         ["Akaun {brand} anda memerlukan pengesahan identiti untuk kekal aktif.",
          "Kami mengesan log masuk ke akaun {brand} anda. Sahkan ia adalah anda.",
          "Kata laluan {brand} anda akan tamat tempoh hari ini."],
         ["Reply with your password and the OTP code you receive.", "Send us your IC number, full name and date of birth.", "Enter the 6-digit code at {link}."],
         ["Balas dengan kata laluan dan kod OTP yang anda terima.", "Hantar nombor IC, nama penuh dan tarikh lahir anda.", "Masukkan kod 6 digit di {link}."], ACCOUNTS)
S[11] = (["Hi mum, this is my new number. My phone fell in the water.",
          "Hello dad, I am in trouble and cannot talk. Can you help me?",
          "Hey it's {name}, I changed my number. Please save it.",
          "Hi, it's me. I'm stuck at the airport and my card is not working.",
          "Uncle, I'm in an accident and need hospital money urgently.",
          "Hi auntie, I need a favour but please don't tell mum."],
         ["Hai mak, ini nombor baru saya. Telefon lama saya rosak.",
          "Ayah, saya ada masalah dan tak boleh bercakap. Boleh tolong saya?",
          "Hai, ini {name}. Saya tukar nombor. Tolong simpan."],
         ["Can you transfer RM{amt} to this account today? I will pay you back tomorrow.", "Please pay this bill for me first: {phone}.", "Reply quickly, it is very urgent."],
         ["Boleh tolong transfer RM{amt} ke akaun ini hari ini? Esok saya bayar balik.", "Tolong bayarkan bil ini dulu: {phone}.", "Balas cepat, sangat penting."], [""])
S[12] = (["Urgent donation needed for {brand}. Every ringgit saves a life.",
          "Flood victims have lost everything. Help {brand} provide food and shelter.",
          "A child needs emergency surgery. Please donate to the {brand} today.",
          "Ramadan campaign: your donation of RM{amt} will feed 10 families.",
          "We are raising funds to build a new mosque. Contribute to {brand}.",
          "Support {brand} for the earthquake victims, all donations are tax deductible."],
         ["Derma segera diperlukan untuk {brand}. Setiap ringgit menyelamatkan nyawa.",
          "Mangsa banjir kehilangan segala-galanya. Bantu {brand} menyediakan makanan dan tempat tinggal.",
          "Sumbangan RM{amt} anda akan memberi makan 10 keluarga pada bulan Ramadan."],
         ["Donate at {link}.", "Transfer to account {phone} and send us the receipt.", "Share this message and give now."],
         ["Derma di {link}.", "Pindahkan ke akaun {phone} dan hantar resit kepada kami.", "Kongsi mesej ini dan derma sekarang."], CHARITY)
S[13] = (["{brand}: your SIM card will be suspended in 24 hours due to incomplete registration.",
          "Your {brand} reward points worth RM{amt} will expire today.",
          "Dear {brand} customer, you have won free 100GB data.",
          "{brand}: your mobile number will be blocked because your identity details are not verified.",
          "Your {brand} bill is overdue and your line will be terminated.",
          "Upgrade your {brand} plan to 5G for free before the offer expires."],
         ["{brand}: kad SIM anda akan digantung dalam 24 jam kerana pendaftaran tidak lengkap.",
          "Mata ganjaran {brand} anda bernilai RM{amt} akan tamat tempoh hari ini.",
          "Pelanggan {brand}, anda memenangi data percuma 100GB."],
         ["Verify your SIM at {link}.", "Redeem your points at {link}.", "Call {phone} to avoid disconnection."],
         ["Sahkan SIM anda di {link}.", "Tebus mata anda di {link}.", "Hubungi {phone} untuk elak pemutusan talian."], TELCOS)
S[14] = (["You have an unpaid traffic summons of RM{amt}. Pay before the deadline to avoid a higher penalty.",
          "Overdue bill notice: your outstanding balance of RM{amt} must be settled.",
          "{brand}: a fine of RM{amt} has been issued to your vehicle.",
          "Final demand: failure to settle your debt will result in legal proceedings.",
          "Your parking compound of RM{amt} is overdue and will be doubled.",
          "Your outstanding utility bill of RM{amt} will cause disconnection today."],
         ["Anda mempunyai saman trafik RM{amt} yang belum dibayar. Bayar sebelum tarikh akhir.",
          "Notis bil tertunggak: baki RM{amt} anda perlu dijelaskan.",
          "{brand}: denda RM{amt} telah dikenakan ke atas kenderaan anda."],
         ["Pay now at {link} to avoid a higher penalty.", "Settle at {link} within 48 hours.", "Call {phone} to arrange payment."],
         ["Bayar sekarang di {link} untuk elak denda lebih tinggi.", "Jelaskan di {link} dalam 48 jam.", "Hubungi {phone} untuk atur pembayaran."], FINES)


# ---- extra situations (3 EN + 3 BM per category) to widen variety
EXTRA = {
 1: (["Hello! We found your profile online. Join our team and make RM{amt} weekly doing simple online tasks.", "Need extra income? {brand} pays RM{amt} for 30 minutes of work each day.", "Work from home opportunity: package packing and data entry, salary RM{amt} per month, start immediately."],
     ["Peluang pendapatan tambahan! {brand} bayar RM{amt} untuk kerja 30 minit sehari.", "Dicari: pembantu admin atas talian, gaji RM{amt} sebulan, boleh mula serta-merta.", "Hai, profil anda dijumpai. Sertai pasukan kami dan jana RM{amt} seminggu dengan tugasan mudah."]),
 2: (["{brand} Alert: a new payee was added to your account. If this was not you, your account may be compromised.", "Your {brand} secure device registration has expired and online transfers are disabled.", "Dear {brand} customer, your account will be frozen under new bank regulations unless information is refreshed."],
     ["Amaran {brand}: penerima baharu ditambah ke akaun anda. Jika bukan anda, akaun mungkin dicerobohi.", "Pendaftaran peranti selamat {brand} anda telah tamat dan pindahan dalam talian dilumpuhkan.", "Pelanggan {brand}, akaun anda akan dibekukan mengikut peraturan bank baharu."]),
 3: (["Your international parcel {ref} arrived but requires a small customs duty.", "{brand} notice: delivery to your address was unsuccessful, the courier will return the item soon.", "A package is waiting for you at {brand}. Provide your delivery details to receive it."],
     ["Bungkusan antarabangsa {ref} anda telah tiba tetapi memerlukan duti kastam kecil.", "Notis {brand}: penghantaran ke alamat anda tidak berjaya, kurier akan memulangkan barang.", "Ada bungkusan menunggu anda di {brand}. Berikan butiran penghantaran untuk menerimanya."]),
 4: (["Winner notification: your SMS entry has been drawn and you will receive RM{amt} cash.", "{brand} is giving away free gifts to 100 lucky users today and you are one of them.", "Special reward: spin the wheel and win up to RM{amt} instantly."],
     ["Pemberitahuan pemenang: penyertaan SMS anda terpilih dan anda akan menerima wang tunai RM{amt}.", "{brand} mengagihkan hadiah percuma kepada 100 pengguna bertuah hari ini dan anda salah seorang.", "Ganjaran istimewa: putar roda dan menangi sehingga RM{amt} serta-merta."]),
 5: (["Our members earn RM{amt} daily from the {brand} platform. Start with a small deposit.", "Don't miss this once-in-a-lifetime crypto opportunity, prices are about to explode.", "Mentor {name} shares secret stock tips with 95% accuracy in a private group."],
     ["Ahli kami menjana RM{amt} sehari daripada platform {brand}. Mulakan dengan deposit kecil.", "Jangan lepaskan peluang kripto sekali seumur hidup, harga bakal melonjak.", "Mentor {name} kongsi tip saham rahsia ketepatan 95% dalam kumpulan peribadi."]),
 6: (["Low interest loan available now. Approval is guaranteed regardless of your credit score.", "Clear your credit card debt with a fast personal loan from {brand}, no guarantor needed.", "Your {brand} loan limit has been increased to RM{amt}, withdraw it today."],
     ["Pinjaman faedah rendah tersedia. Kelulusan dijamin tanpa mengira skor kredit anda.", "Langsaikan hutang kad kredit dengan pinjaman peribadi segera {brand}, tanpa penjamin.", "Had pinjaman {brand} anda dinaikkan kepada RM{amt}, keluarkan hari ini."]),
 7: (["{brand}: your bank account will be frozen pending an investigation unless you cooperate.", "Notice from {brand}: unpaid income tax detected, a court summons will follow.", "{brand} cash aid for citizens: confirm your eligibility to receive RM{amt}."],
     ["{brand}: akaun bank anda akan dibekukan sementara siasatan jika anda tidak bekerjasama.", "Notis {brand}: cukai pendapatan tertunggak dikesan, saman mahkamah akan menyusul.", "Bantuan tunai {brand} untuk rakyat: sahkan kelayakan anda untuk menerima RM{amt}."]),
 8: (["Your recent top-up to {brand} was not completed and RM{amt} is held pending.", "{brand}: we could not charge your saved card. Your service is on hold.", "Invoice {ref} for RM{amt} is awaiting your payment confirmation."],
     ["Tambah nilai {brand} anda tidak berjaya dan RM{amt} ditahan menunggu pengesahan.", "{brand}: kami tidak dapat mengenakan bayaran pada kad anda. Perkhidmatan anda ditahan.", "Invois {ref} bernilai RM{amt} menunggu pengesahan pembayaran anda."]),
 9: (["Brand new PS5 at half price, I need to sell quickly because I'm moving abroad.", "Your item is reserved. To confirm, send the payment to my personal account first.", "{brand} partner shop: 80% off today, checkout on our external website only."],
     ["PS5 baru separuh harga, saya perlu jual cepat kerana berpindah ke luar negara.", "Barang anda telah ditempah. Untuk sahkan, hantar bayaran ke akaun peribadi saya dahulu.", "Kedai rakan {brand}: diskaun 80% hari ini, bayar di laman web luar sahaja."]),
 10: (["{brand} detected suspicious activity. Confirm your date of birth and IC number to continue.", "Your {brand} two-step verification must be renewed with your recovery code.", "A verification code was requested for your {brand} account. Send it back to cancel."],
      ["{brand} mengesan aktiviti mencurigakan. Sahkan tarikh lahir dan nombor IC anda untuk teruskan.", "Pengesahan dua langkah {brand} anda perlu diperbaharui dengan kod pemulihan anda.", "Kod pengesahan diminta untuk akaun {brand} anda. Hantar semula untuk membatalkannya."]),
 11: (["Hi dear, I lost my wallet and phone, this is a temporary number. Please help me urgently.", "Mum, don't call, I'm in a meeting. I need you to settle something for me quickly.", "It's your son. I'm at the police station, please don't tell anyone and send money."],
      ["Hai sayang, dompet dan telefon saya hilang, ini nombor sementara. Tolong saya segera.", "Mak, jangan call, saya dalam mesyuarat. Saya perlu awak selesaikan sesuatu dengan cepat.", "Ini anak awak. Saya di balai polis, jangan beritahu sesiapa dan hantar duit."]),
 12: (["Our orphanage lost its roof in the storm. Help us rebuild, any amount helps.", "{brand} urgent appeal: patients need your support for treatment costs.", "Give sadaqah today and earn double rewards, donate through our account."],
      ["Rumah anak yatim kami hilang bumbung akibat ribut. Bantu kami membina semula.", "Rayuan segera {brand}: pesakit memerlukan sokongan anda untuk kos rawatan.", "Bersedekah hari ini dan dapat pahala berganda, derma melalui akaun kami."]),
 13: (["{brand}: your data plan has been paused because your account needs reverification.", "Your {brand} number was chosen for a free iPhone upgrade, limited time only.", "{brand} alert: your e-SIM must be reactivated now or it will be deleted."],
      ["{brand}: pelan data anda dijeda kerana akaun anda perlu disahkan semula.", "Nombor {brand} anda terpilih untuk naik taraf iPhone percuma, tawaran terhad.", "Amaran {brand}: e-SIM anda perlu diaktifkan semula sekarang atau akan dipadam."]),
 14: (["Your overdue loan instalment of RM{amt} will be reported to the credit bureau today.", "A summons has been issued against you for unpaid fines of RM{amt}.", "Your road tax and insurance penalty of RM{amt} is outstanding."],
      ["Ansuran pinjaman tertunggak RM{amt} anda akan dilaporkan kepada biro kredit hari ini.", "Saman telah dikeluarkan terhadap anda kerana denda tidak berbayar RM{amt}.", "Penalti cukai jalan dan insurans RM{amt} anda masih tertunggak."]),
}
for _c, (_e, _b) in EXTRA.items():
    S[_c] = (S[_c][0] + _e, S[_c][1] + _b) + S[_c][2:]

# ---- refinement v2: more situations AND calls-to-action for the four weakest categories on the
# unseen-template test (Debt/Fine 0% recall, Family 14%, Government 16%, Payment/Refund 29%).
# Format: (EN situations, BM situations, EN calls-to-action, BM calls-to-action)
EXTRA2 = {
 7: (["{brand}: you are listed as a suspect in a drug trafficking case. This matter is confidential.",
      "Officer {name} from {brand} here. A bank account opened with your IC is being used for fraud.",
      "{brand}: your passport application is on hold because of an outstanding legal issue.",
      "Notification from {brand}: you missed a court hearing and a warrant will be issued tomorrow.",
      "{brand}: you are entitled to a cost-of-living payment of RM{amt}, not yet collected.",
      "{brand} audit: your EPF withdrawal was flagged, cooperate or your savings will be frozen."],
     ["{brand}: anda disenaraikan sebagai suspek dalam kes pengedaran dadah. Perkara ini sulit.",
      "Pegawai {name} dari {brand}. Akaun bank yang dibuka dengan IC anda digunakan untuk penipuan.",
      "{brand}: anda terlepas perbicaraan mahkamah dan waran akan dikeluarkan esok."],
     ["Do not tell anyone about this call, contact officer {name} at {phone} now.",
      "Download the investigation app at {link} and follow the officer's instructions.",
      "Pay the RM{n} bail deposit through the link {link} to stop the warrant.",
      "Reply with your full name and IC number so we can update your file."],
     ["Jangan beritahu sesiapa, hubungi pegawai {name} di {phone} sekarang.",
      "Muat turun aplikasi siasatan di {link} dan ikut arahan pegawai.",
      "Bayar deposit jaminan RM{n} melalui {link} untuk hentikan waran.",
      "Balas dengan nama penuh dan nombor IC anda untuk kemas kini fail."]),
 8: (["We could not process your refund of RM{amt}. Your bank details are incomplete.",
      "{brand}: a duplicate payment of RM{amt} was detected and will be reversed after confirmation.",
      "Your auto-debit for RM{amt} failed. A late charge applies if not paid today.",
      "{brand}: your cashback of RM{amt} is waiting, confirm your card to receive it.",
      "Unusual charge of RM{amt} on your {brand} wallet. If you did not authorise it, request a refund.",
      "Your {brand} payment was declined by the bank. Re-submit to keep your order."],
     ["Bayaran balik RM{amt} anda tidak dapat diproses. Butiran bank anda tidak lengkap.",
      "{brand}: bayaran berganda RM{amt} dikesan dan akan dipulangkan selepas pengesahan.",
      "Debit automatik RM{amt} anda gagal. Caj lewat dikenakan jika tidak dibayar hari ini."],
     ["Submit your card number and CVV at {link} to receive the refund.",
      "Request the refund here: {link}.",
      "Call our billing team at {phone} to reverse the charge.",
      "Reply with your bank account number to receive the money."],
     ["Hantar nombor kad dan CVV anda di {link} untuk menerima bayaran balik.",
      "Mohon bayaran balik di sini: {link}.",
      "Hubungi pasukan bil kami di {phone} untuk membatalkan caj.",
      "Balas dengan nombor akaun bank anda untuk menerima wang."]),
 11: (["Hi mum, my phone is broken so I'm using a friend's phone. Can you help me with something?",
       "Bro, it's me {name}. Lost my phone, using this new number for now.",
       "Hi dad, I'm overseas and my bank card got blocked. I need some money for the hotel.",
       "Sis, I'm in a bit of trouble. Please don't call, just reply here.",
       "Hi uncle, it's {name}. I need to pay my university fees today but my account has a problem.",
       "Mum, I'm at the hospital with a friend, they need a deposit before treatment."],
      ["Mak, telefon saya rosak, saya guna telefon kawan. Boleh tolong sesuatu?",
       "Abang, ini {name}. Telefon hilang, guna nombor baru ni buat sementara.",
       "Ayah, saya di luar negara dan kad bank saya disekat. Perlu duit untuk hotel."],
      ["Send RM{amt} to my friend's account, I'll explain later.",
       "Please top up RM{amt} to this e-wallet number {phone}, very urgent.",
       "Don't call this number, just transfer first and I will pay back this weekend.",
       "Can you buy RM{n} of reload pins and send me the codes?"],
      ["Hantar RM{amt} ke akaun kawan saya, nanti saya terangkan.",
       "Tolong top up RM{amt} ke nombor e-wallet {phone}, sangat segera.",
       "Jangan call nombor ni, transfer dulu dan saya bayar balik hujung minggu.",
       "Boleh belikan pin tambah nilai RM{n} dan hantar kod kepada saya?"]),
 14: (["{brand}: you have {n} unpaid summonses totalling RM{amt}. Your licence will be blacklisted.",
       "Debt collection notice: your account with {brand} is 90 days overdue.",
       "{brand}: a warrant of arrest will be issued over an unsettled compound of RM{amt}.",
       "Your water bill of RM{amt} is overdue. Supply will be cut off tonight.",
       "Final reminder from {brand}: outstanding PTPTN balance of RM{amt} must be cleared now.",
       "{brand}: your vehicle has been blacklisted for unpaid fines, renewal of road tax is blocked."],
      ["{brand}: anda ada {n} saman tertunggak berjumlah RM{amt}. Lesen anda akan disenarai hitam.",
       "Notis kutipan hutang: akaun anda dengan {brand} tertunggak 90 hari.",
       "Bil air anda RM{amt} tertunggak. Bekalan akan dipotong malam ini."],
      ["Pay the fine at {link} to remove the blacklist.",
       "Settle the balance today via {link} for a 50% discount.",
       "Transfer RM{amt} to the collection account given and send the receipt.",
       "Call our recovery officer at {phone} before 5pm today."],
      ["Bayar denda di {link} untuk buang senarai hitam.",
       "Jelaskan baki hari ini melalui {link} untuk diskaun 50%.",
       "Pindahkan RM{amt} ke akaun kutipan yang diberi dan hantar resit.",
       "Hubungi pegawai kutipan kami di {phone} sebelum 5 petang hari ini."]),
}
for _c, (_se, _sb, _ce, _cb) in EXTRA2.items():
    S[_c] = (S[_c][0] + _se, S[_c][1] + _sb, S[_c][2] + _ce, S[_c][3] + _cb, S[_c][4])

# ---- word-level paraphrasing (applied to ALL classes, so it carries no class signal)
SYN = {"immediately": ["right now", "at once", "asap"], "Please": ["Kindly", "Pls"], "now": ["today", "asap"], "Congratulations": ["Congrats", "Well done"],
       "within 24 hours": ["in 24 hrs", "before tomorrow"], "account": ["acct", "profile"], "Sila": ["Tolong", "Mohon"], "segera": ["dengan segera", "sekarang juga"],
       "sekarang": ["kini", "hari ini"], "Tahniah": ["Syabas"], "anda": ["awak", "kamu"], "Terima kasih": ["Tq", "Thanks"]}


def _paraphrase(rng, text):
    for k, v in SYN.items():
        if k in text and rng.random() < 0.3:
            text = text.replace(k, rng.choice(v))
    return text

# ---- legitimate blocks (include hard negatives: real OTPs, bills, parcels, interviews, fines paid ...)
L_EN = ["Your {brand} OTP is {otp}. It is valid for 5 minutes. Do not share it with anyone.",
        "{brand}: RM{amt} has been debited from your account at {merchant}.",
        "{brand}: your salary of RM{amt} has been credited to your account.",
        "Your parcel {ref} will be delivered today between 2pm and 5pm.",
        "Reminder: your appointment is on {date} at {time}. Call the clinic to reschedule.",
        "Your monthly {brand} bill of RM{amt} is due on {date}. Pay through the official app or any counter.",
        "Hi, are we still meeting for lunch at {time}?",
        "Interview invitation: your interview for the marketing executive role is on {date} at {time} at our KL office. Please bring your IC.",
        "Your {brand} order {ref} has been shipped and is expected to arrive in 2 days.",
        "Thanks for your purchase of RM{amt} at {merchant}. Your receipt number is {ref}.",
        "Your traffic summons has been paid successfully. Receipt {ref}.",
        "Class is cancelled tomorrow because the lecturer is on leave.",
        "Your loan repayment of RM{amt} was received. Thank you.",
        "Don't forget to pick up milk on your way home.",
        "Meeting moved to {time} in room {n}. Please bring your laptop.",
        "You have used 80% of your monthly data quota.",
        "Your e-statement for {date} is ready. View it in the {brand} app or at {link}.",
        "Happy birthday {name}! Hope you have a great day.",
        "Your {brand} points balance is {n}. Points are valid until {date}.",
        "I'll transfer the RM{amt} for dinner tonight, ok?",
        "Your {brand} card ending {n} was used at {merchant}. If this was not you, call the number on the back of your card.",
        "The package is at the guardhouse, please collect it before 6pm.",
        "Reminder: your {brand} insurance policy renews on {date}. No action is needed.",
        # refinement v2: hard negatives that share vocabulary with Government / Debt / Family / Payment scams
        "LHDN: your e-Filing for year of assessment 2025 has been received. Check status in MyTax.",
        "JPJ: your road tax renewal was successful. View the digital road tax in the MyJPJ app.",
        "PDRM: your police report {ref} has been recorded. Keep this number for reference.",
        "Your {brand} refund of RM{amt} has been credited to your original payment method.",
        "Your water bill for {date} is RM{amt}. Pay before the due date via the official app or JomPAY.",
        "Mum, can you send me RM{amt} for the class trip? I'll explain when I get home.",
        "Dad, I reached the hostel safely. Will call you tonight.",
        "Your PTPTN repayment of RM{amt} has been received. Thank you.",
        "Your summons {ref} of RM{amt} was paid successfully through MyBayar.",
        "Thank you for your donation of RM{amt} to MERCY Malaysia. A receipt has been emailed to you.",
        "Your auto-debit of RM{amt} to {brand} was successful.",
        "Hi {name}, I changed my number, this is my new one. Lunch still on for Friday?",
        # refinement v3: genuine courier updates, shop promotions and service notices (fixes false alarms
        # such as "Shopee Express: your parcel is out for delivery" and "Watsons: 20% off ... Reply STOP")
        "{courier}: Your parcel {ref} is out for delivery today. Please keep your phone reachable.",
        "{courier}: Parcel {ref} has been delivered and received by the guard.",
        "{courier}: Your shipment {ref} has arrived at the local hub and will be delivered tomorrow.",
        "{courier}: Our rider will arrive at around {time} today. Track it in the app with {ref}.",
        "{courier}: We missed you today. We will attempt delivery of {ref} again on {date}.",
        "Your order {ref} has been shipped by {courier}. Estimated arrival: {date}.",
        "{shop}: Enjoy 20% off all items this weekend in store. Reply STOP to unsubscribe.",
        "{shop}: Members get double points on {date}. Show your member card at the counter. Reply STOP to opt out.",
        "{shop} year-end sale starts {date}! Up to 50% off selected items in all outlets. T&C apply.",
        "{shop}: Buy 1 free 1 every Wednesday at participating outlets. STOP to unsubscribe.",
        "{shop}: Your points balance is {n}. Points expire on 31 December.",
        "{telco}: Your 10GB data add-on has been activated successfully. Valid until {date}.",
        "{telco}: Your bill of RM{amt} for this month is ready. Pay by {date} via the official app.",
        "{telco}: Your reload of RM{n} was successful. Thank you.",
        "Your Grab ride is arriving in 3 minutes. Driver: {name}.",
        "UiTM: Course registration for the new semester opens on {date} via the student portal.",
        "Library notice: the book you borrowed is due on {date}. Renew online to avoid late fees."]
L_BM = ["Kod OTP {brand} anda ialah {otp}. Sah selama 5 minit. Jangan kongsi dengan sesiapa.",
        "{brand}: RM{amt} telah dipotong daripada akaun anda di {merchant}.",
        "Bungkusan anda {ref} akan dihantar hari ini antara 2 hingga 5 petang.",
        "Peringatan: temujanji anda pada {date} jam {time}. Sila hubungi klinik untuk tukar tarikh.",
        "Hai, jom makan tengah hari nanti?",
        "Mak, saya balik lewat malam ni. Jangan tunggu makan.",
        "Mesyuarat dipinda ke jam {time} di bilik {n}. Sila bawa komputer riba.",
        "Bil bulanan {brand} anda RM{amt} perlu dijelaskan sebelum {date} melalui aplikasi rasmi.",
        "Terima kasih atas pembelian RM{amt} di {merchant}. No resit {ref}.",
        "Penyata e-bil anda sudah sedia. Lihat di aplikasi {brand} atau {link}.",
        "Selamat hari jadi {name}! Semoga hari ini menyeronokkan.",
        "Esok kelas ditangguhkan kerana pensyarah bercuti.",
        "Nanti saya transfer RM{amt} untuk makan malam ya.",
        "Bayaran ansuran pinjaman RM{amt} anda telah diterima. Terima kasih.",
        "Kad {brand} anda berakhir {n} digunakan di {merchant}. Jika bukan anda, hubungi nombor di belakang kad.",
        "LHDN: e-Filing anda bagi tahun taksiran 2025 telah diterima. Semak status di MyTax.",
        "JPJ: pembaharuan cukai jalan anda berjaya. Lihat cukai jalan digital di aplikasi MyJPJ.",
        "Bayaran balik RM{amt} daripada {brand} telah dikreditkan ke kaedah bayaran asal anda.",
        "Mak, boleh bank in RM{amt} untuk yuran lawatan kelas? Nanti balik saya cerita.",
        "Ayah, saya dah sampai asrama. Malam nanti saya call.",
        "Bayaran balik PTPTN RM{amt} anda telah diterima. Terima kasih.",
        "Saman {ref} RM{amt} anda telah berjaya dibayar melalui MyBayar.",
        "Terima kasih atas sumbangan RM{amt} kepada MERCY Malaysia. Resit telah dihantar ke e-mel anda.",
        "Bil air anda bagi {date} ialah RM{amt}. Bayar sebelum tarikh akhir melalui aplikasi rasmi.",
        "{courier}: Bungkusan anda {ref} dalam penghantaran hari ini. Sila pastikan telefon boleh dihubungi.",
        "{courier}: Bungkusan {ref} telah dihantar dan diterima oleh pengawal.",
        "{courier}: Penghantaran {ref} akan dibuat semula pada {date} kerana tiada orang di rumah.",
        "Pesanan anda {ref} telah dihantar melalui {courier}. Anggaran tiba: {date}.",
        "{shop}: Nikmati diskaun 20% untuk semua barangan hujung minggu ini di kedai. Balas STOP untuk berhenti langganan.",
        "{shop}: Jualan akhir tahun bermula {date}! Diskaun sehingga 50% di semua cawangan. Terma & syarat dikenakan.",
        "{telco}: Langganan data 10GB anda telah berjaya diaktifkan. Sah sehingga {date}.",
        "{telco}: Tambah nilai RM{n} anda berjaya. Terima kasih.",
        "{telco}: Bil anda bulan ini RM{amt}. Sila bayar sebelum {date} melalui aplikasi rasmi.",
        "UiTM: Pendaftaran kursus semester baharu dibuka mulai {date} melalui portal pelajar.",
        "Notis kelas: kuliah esok dipindahkan ke Bilik 3 jam {time}.",
        "Peringatan: yuran asrama perlu dijelaskan sebelum {date} di kaunter bendahari atau portal pelajar."]
L_FU_EN = ["Thank you.", "Call the number on the back of your card if you have questions.", "See you then."]
L_FU_BM = ["Terima kasih.", "Sila hubungi nombor di belakang kad anda jika ada pertanyaan.", "Jumpa nanti."]
ALL_BRANDS = BANKS + COURIERS + TELCOS + WALLETS + PLATFORMS + ACCOUNTS

OPENERS = ["", "", "Hi,", "Dear customer,", "Hello {name},", "NOTICE:", "Reminder:", "Salam,", "Hi {name},", "[{brand}]",
           "FYI:", "Attention:", "Alert:", "Info:", "Hey,"]
TAILS = ["", "", "Thank you.", "Terima kasih.", "- {brand}", "Ref: {ref}", "Thanks!", "Please note.", "Sent {time}", "Tq."]


def _fill(rng, brands):
    brand = rng.choice(brands)
    slug = re.sub(r"[^a-z]", "", brand.lower()) or "info"
    scheme = rng.choice(["http://", "https://", "", "www."])
    link = f"{scheme}{slug}-{rng.choice(WORDS)}.{rng.choice(TLDS)}/{rng.randrange(10**3, 10**6):x}"
    if rng.random() < 0.15:
        link = f"bit.ly/{rng.randrange(10**4, 10**7):x}"
    n = rng.randrange(3, 999)
    # courier / telco / shop names for legitimate messages are derived from n (no extra random draws, so the
    # scam data stays identical to the previous version)
    return dict(brand=brand, link=link, amt=f"{rng.choice([20, 50, 88, 120, 300, 450, 800, 1200, 2500, 5000, 15000]):,}",
                n=n, courier=COURIERS[n % len(COURIERS)], telco=TELCOS[n % len(TELCOS)], shop=SHOPS[n % len(SHOPS)], ref=rng.choice(["MY", "EX", "PL", "RM"]) + str(rng.randrange(10**8, 10**9)),
                phone="01" + str(rng.randrange(0, 10)) + "-" + str(rng.randrange(10**6, 10**7)),
                name=rng.choice(NAMES), otp=rng.randrange(10**5, 10**6), merchant=rng.choice(MERCHANTS),
                date=rng.choice(["Monday", "15 March", "Friday", "30 June", "next Tuesday"]),
                time=rng.choice(["9am", "10.30am", "2pm", "4.15pm", "6pm", "8 malam"]))


def _held(i):          # building blocks whose index % 3 == 2 are reserved for the unseen-template test
    return i % 3 == 2


def _blocks(cid):
    """Return [(lang, idx, text)] situations and [(lang, idx, text)] calls-to-action + brand pool."""
    if cid == 0:
        sit = [("en", i, t) for i, t in enumerate(L_EN)] + [("ms", i, t) for i, t in enumerate(L_BM)]
        cta = [("en", i, t) for i, t in enumerate(L_FU_EN)] + [("ms", i, t) for i, t in enumerate(L_FU_BM)]
        return sit, cta, ALL_BRANDS
    se, sb, ce, cb, brands = S[cid]
    return ([("en", i, t) for i, t in enumerate(se)] + [("ms", i, t) for i, t in enumerate(sb)],
            [("en", i, t) for i, t in enumerate(ce)] + [("ms", i, t) for i, t in enumerate(cb)], brands)


def generate_class(cid, n, held, seed, key):
    """n distinct (after `key` cleaning) messages for class id `cid`. held=True -> unseen-template blocks only."""
    rng = random.Random(seed * 1000 + cid + (500 if held else 0))
    sit, cta, brands = _blocks(cid)
    sit = [s for s in sit if _held(s[1]) == held]
    cta = [c for c in cta if _held(c[1]) == held]
    # Bug fix (v2): classes without a brand pool (Family / Friend) used to produce "[] Hi..." and "- " because
    # the "[{brand}]" opener and "- {brand}" tail were filled with an empty string - a spurious class clue.
    has_brand = any(b.strip() for b in brands)
    openers = OPENERS if has_brand else [o for o in OPENERS if "{brand}" not in o]
    tails = TAILS if has_brand else [t for t in TAILS if "{brand}" not in t]
    seen, rows, tries = set(), [], 0
    while len(rows) < n and tries < n * 60:
        tries += 1
        s = rng.choice(sit)
        c = rng.choice([x for x in cta if x[0] == s[0]] if rng.random() < 0.8 else cta)     # ~20% code-mixed
        fields = _fill(rng, brands)
        parts = [rng.choice(openers), s[2], c[2] if rng.random() < 0.92 or cid else "", rng.choice(tails)]
        text = _paraphrase(rng, " ".join(p for p in parts if p)).format_map(fields).strip()
        k = key(text)
        if not k or k in seen:
            continue
        seen.add(k)
        lang = s[0] if s[0] == c[0] else "mixed"
        rows.append((text, int(cid > 0), CLASS_NAMES[cid], cid, lang, f"c{cid}_s{s[0]}{s[1]}_t{c[0]}{c[1]}"))
    return rows
