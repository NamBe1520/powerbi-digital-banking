"""
Synthetic Digital Banking Dataset Generator (Vietnam / TPBank-inspired Context)
Generates 7 interconnected raw CSV files (~620,000+ rows total) with:
- Realistic customer demographics, acquisition channels (eKYC App, LiveBank 24/7, Referral, QR Partner, Digital Ads)
- Embedded business insights (Aha! moment retention lift, voucher hunters vs high-LTV users, Q3 2026 app friction spike)
- Intentional dirty data (~0.5%) for SQL/dbt data quality & cleaning demonstration
"""

import csv
import math
import os
import random
from datetime import date, datetime, timedelta

SEED = 202612
random.seed(SEED)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(BASE_DIR, "data", "raw")
os.makedirs(RAW_DIR, exist_ok=True)

START_DATE = date(2025, 7, 1)
END_DATE = date(2026, 11, 30)
TOTAL_DAYS = (END_DATE - START_DATE).days

N_CUSTOMERS = 25_000

LAST_NAMES = [
    "Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Huỳnh", "Phan", "Vũ",
    "Võ", "Đặng", "Bùi", "Đỗ", "Hồ", "Ngô", "Dương", "Lý",
]
MIDDLE_NAMES_M = ["Văn", "Hữu", "Đức", "Minh", "Quốc", "Anh", "Hoàng", "Tuấn", "Gia"]
MIDDLE_NAMES_F = ["Thị", "Ngọc", "Thu", "Phương", "Minh", "Thanh", "Khánh", "Bảo", "Hải"]
FIRST_NAMES_M = ["An", "Bình", "Cường", "Dũng", "Đạt", "Hải", "Huy", "Khôi", "Long", "Nam", "Phong", "Quân", "Sơn", "Thành", "Trung", "Việt"]
FIRST_NAMES_F = ["Anh", "Chi", "Diệp", "Hà", "Hân", "Hương", "Linh", "Ly", "Mai", "Ngân", "Nhi", "Phương", "Quỳnh", "Thảo", "Trang", "Vy"]

CITIES = [
    ("Hà Nội", 0.30),
    ("TP.HCM", 0.34),
    ("Đà Nẵng", 0.09),
    ("Hải Phòng", 0.06),
    ("Bình Dương", 0.07),
    ("Cần Thơ", 0.05),
    ("Bắc Ninh", 0.05),
    ("Đồng Nai", 0.04),
]

ACQ_CHANNELS = [
    ("eKYC App", 0.40),
    ("Digital Ads", 0.24),
    ("Referral", 0.16),
    ("LiveBank 24/7", 0.12),
    ("Partner Merchant QR", 0.08),
]

OCCUPATIONS = [
    ("Nhân viên văn phòng", 0.42),
    ("Sinh viên", 0.22),
    ("Kinh doanh tự do", 0.18),
    ("Công nghệ / Kỹ thuật", 0.12),
    ("Khác", 0.06),
]

DEVICES = [("Android", 0.56), ("iOS", 0.41), ("LiveBank Kiosk", 0.03)]

CAMPAIGNS = [
    ("CMP_001", "Mở tài khoản eKYC nhận ngay 50K", "Acquisition", "Gen Z", "eKYC App", "2025-07-01", "2025-12-31", 1_500_000_000, 50_000),
    ("CMP_002", "Săn Deal QR Pay Hoàn Tiền 50K", "Activation", "All", "Digital Ads", "2025-08-01", "2026-03-31", 2_200_000_000, 50_000),
    ("CMP_003", "LiveBank 24/7 - Mở Thẻ Tặng 100K", "Acquisition", "Young Prof", "LiveBank 24/7", "2025-07-15", "2026-06-30", 1_200_000_000, 100_000),
    ("CMP_004", "ChatPay Chuyển Tiền Nhận Quà 30K", "Activation", "Gen Z", "In-App", "2025-10-01", "2026-05-31", 900_000_000, 30_000),
    ("CMP_005", "Thanh Toán Hóa Đơn Tự Động Hoàn 40K", "Retention", "Young Prof", "In-App", "2025-11-01", "2026-11-30", 1_100_000_000, 40_000),
    ("CMP_006", "Thẻ Tín Dụng EVO - Hoàn 10% Mua Sắm", "Cross-sell", "Young Prof", "In-App", "2026-01-01", "2026-11-30", 2_500_000_000, 150_000),
    ("CMP_007", "Tiết Kiệm Online +0.5% Lãi Suất", "Cross-sell", "Mid-career", "In-App", "2025-09-01", "2026-10-31", 1_800_000_000, 120_000),
    ("CMP_008", "Giới Thiệu Bạn Bè - Thưởng Đôi 70K", "Acquisition", "All", "Referral", "2025-07-01", "2026-11-30", 1_400_000_000, 70_000),
    ("CMP_009", "Siêu Hội QR Merchant Cuối Tuần", "Activation", "All", "Partner Merchant QR", "2026-02-01", "2026-09-30", 1_600_000_000, 25_000),
    ("CMP_010", "Vay Tiêu Dùng Số - Giải Ngân Trong 5 Phút", "Cross-sell", "Mid-career", "In-App", "2026-03-01", "2026-11-30", 2_000_000_000, 200_000),
    ("CMP_011", "Tết 2026 Lì Xì Số May Mắn", "Retention", "All", "In-App", "2026-01-15", "2026-02-28", 1_300_000_000, 35_000),
    ("CMP_012", "Khởi Động Back-to-School Sinh Viên", "Acquisition", "Gen Z", "Digital Ads", "2026-08-15", "2026-10-15", 800_000_000, 40_000),
]

MERCHANT_BY_TXN = {
    "QR_PAYMENT": [("F&B", 0.42), ("Supermarket", 0.25), ("E-commerce", 0.18), ("Entertainment", 0.10), ("Travel", 0.05)],
    "BILL_PAYMENT": [("Utilities", 0.72), ("Telecom", 0.28)],
    "TOPUP_MOBILE": [("Telecom", 1.0)],
    "CARD_SPEND": [("E-commerce", 0.38), ("F&B", 0.24), ("Supermarket", 0.18), ("Travel", 0.12), ("Entertainment", 0.08)],
    "TRANSFER_P2P": [("P2P", 1.0)],
    "CHATPAY_TRANSFER": [("P2P", 1.0)],
    "CASH_IN_LIVEBANK": [("None", 1.0)],
    "ATM_WITHDRAWAL": [("None", 1.0)],
}


def weighted_choice(options):
    r = random.random()
    upto = 0.0
    for val, w in options:
        upto += w
        if r <= upto:
            return val
    return options[-1][0]


def random_name(gender):
    ln = random.choice(LAST_NAMES)
    if gender == "M":
        return f"{ln} {random.choice(MIDDLE_NAMES_M)} {random.choice(FIRST_NAMES_M)}"
    return f"{ln} {random.choice(MIDDLE_NAMES_F)} {random.choice(FIRST_NAMES_F)}"


def age_group_from_year(byear):
    age = 2026 - byear
    if age <= 25:
        return "Gen Z (18-25)"
    if age <= 34:
        return "Young Prof (26-34)"
    if age <= 45:
        return "Mid-career (35-45)"
    return "Mature (46+)"


def write_csv(filename, headers, rows):
    path = os.path.join(RAW_DIR, filename)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)
    return path, len(rows)


def main():
    print("Generating synthetic TPBank-inspired Digital Banking datasets...")

    # 1. Campaigns
    write_csv(
        "raw_campaigns.csv",
        [
            "campaign_id", "campaign_name", "campaign_type", "target_segment",
            "channel", "start_date", "end_date", "budget_vnd", "reward_per_user_vnd"
        ],
        CAMPAIGNS,
    )

    # 2. Customers + internal behavioral persona (not exported to CSV)
    customer_rows = []
    profiles = []  # store metadata for coherent event/txn/product simulation

    for idx in range(1, N_CUSTOMERS + 1):
        cid = f"CUST_{idx:06d}"
        gender = "M" if random.random() < 0.49 else "F"
        full_name = random_name(gender)

        acq_channel = weighted_choice(ACQ_CHANNELS)
        city = weighted_choice(CITIES)

        # Channel-correlated age & occupation
        if acq_channel in ("Digital Ads", "Partner Merchant QR"):
            birth_year = random.randint(1998, 2007)
        elif acq_channel == "LiveBank 24/7":
            birth_year = random.randint(1982, 2001)
        else:
            birth_year = random.randint(1980, 2006)

        age_grp = age_group_from_year(birth_year)
        if 2026 - birth_year <= 22:
            occupation = "Sinh viên" if random.random() < 0.78 else "Kinh doanh tự do"
        else:
            occupation = weighted_choice(OCCUPATIONS)
            if occupation == "Sinh viên" and 2026 - birth_year > 25:
                occupation = "Nhân viên văn phòng"

        # Income tier correlated with age, occupation, and LiveBank channel
        if occupation == "Sinh viên":
            income_tier = weighted_choice([("<10M", 0.78), ("10-20M", 0.20), ("20-40M", 0.02)])
        elif occupation == "Công nghệ / Kỹ thuật" or acq_channel == "LiveBank 24/7":
            income_tier = weighted_choice([("<10M", 0.12), ("10-20M", 0.36), ("20-40M", 0.36), (">40M", 0.16)])
        else:
            income_tier = weighted_choice([("<10M", 0.28), ("10-20M", 0.42), ("20-40M", 0.22), (">40M", 0.08)])

        # Onboarding date (slight growth trend in 2026 + seasonal spikes)
        day_offset = int((random.random() ** 0.88) * TOTAL_DAYS)
        onboard_date = START_DATE + timedelta(days=day_offset)

        # KYC status
        r_kyc = random.random()
        if acq_channel == "LiveBank 24/7":
            kyc_status = "Verified" if r_kyc < 0.97 else "Pending"
        else:
            kyc_status = "Verified" if r_kyc < 0.90 else ("Pending" if r_kyc < 0.96 else "Rejected")

        ref_code = f"REF{random.randint(1000, 9999)}" if acq_channel == "Referral" else ""

        # Assign underlying behavioral persona (latent ground truth)
        # Personas:
        # - 'high_value': engaged digital native, high retention, likely cross-sell
        # - 'regular': steady P2P + occasional QR/bill pay
        # - 'voucher_hunter': joins via Digital Ads / CMP_002, grabs cashback, churns fast
        # - 'dormant': drops off right after KYC or 1st login
        if kyc_status != "Verified":
            persona = "dormant"
        elif acq_channel == "LiveBank 24/7":
            persona = weighted_choice([("high_value", 0.44), ("regular", 0.40), ("dormant", 0.12), ("voucher_hunter", 0.04)])
        elif acq_channel == "Referral":
            persona = weighted_choice([("high_value", 0.34), ("regular", 0.44), ("voucher_hunter", 0.10), ("dormant", 0.12)])
        elif acq_channel == "Digital Ads":
            persona = weighted_choice([("high_value", 0.14), ("regular", 0.28), ("voucher_hunter", 0.36), ("dormant", 0.22)])
        else:
            persona = weighted_choice([("high_value", 0.26), ("regular", 0.42), ("voucher_hunter", 0.14), ("dormant", 0.18)])

        device_os = "LiveBank Kiosk" if (acq_channel == "LiveBank 24/7" and random.random() < 0.25) else weighted_choice([("Android", 0.57), ("iOS", 0.43)])

        # Deliberate dirty data (~0.5%) for SQL cleaning & verification demonstration
        csv_city = city
        csv_income = income_tier
        csv_birth_year = birth_year
        if idx % 211 == 0:
            csv_city = f" {city} "  # trailing/leading whitespace
        elif idx % 317 == 0 and city == "TP.HCM":
            csv_city = "TP HCM"  # inconsistent naming
        if idx % 251 == 0:
            csv_income = ""  # missing income tier
        if idx % 997 == 0:
            csv_birth_year = 1890  # outlier age

        row = [
            cid, full_name, gender, csv_birth_year, age_grp, csv_city,
            occupation, csv_income, acq_channel, onboard_date.isoformat(),
            kyc_status, ref_code,
        ]
        customer_rows.append(row)

        # Deliberate duplicate rows (~0.15%) to test deduplication
        if idx % 650 == 0:
            customer_rows.append(row)

        profiles.append({
            "cid": cid,
            "onboard_date": onboard_date,
            "kyc_status": kyc_status,
            "acq_channel": acq_channel,
            "income_tier": income_tier,
            "age_grp": age_grp,
            "city": city,
            "persona": persona,
            "device_os": device_os,
        })

    write_csv(
        "raw_customers.csv",
        [
            "customer_id", "full_name", "gender", "birth_year", "age_group",
            "city", "occupation_segment", "monthly_income_tier",
            "acquisition_channel", "onboarding_date", "kyc_status", "referral_code_used",
        ],
        customer_rows,
    )
    print(f"  -> raw_customers.csv: {len(customer_rows):,} rows")

    # 3. Campaign Touches
    touch_rows = []
    touch_idx = 1
    voucher_hunter_cids = set()

    for p in profiles:
        if p["kyc_status"] == "Rejected":
            continue
        # Number of campaign touches based on persona
        n_touches = (
            random.randint(1, 4) if p["persona"] in ("high_value", "voucher_hunter")
            else (random.randint(0, 2) if p["persona"] == "regular" else random.randint(0, 1))
        )
        chosen_cmps = random.sample(CAMPAIGNS, k=min(n_touches, len(CAMPAIGNS)))
        for cmp in chosen_cmps:
            cmp_id, _, cmp_type, _, _, c_start, c_end, _, reward_std = cmp
            s_d = max(p["onboard_date"], date.fromisoformat(c_start))
            e_d = min(END_DATE, date.fromisoformat(c_end))
            if s_d > e_d:
                continue
            t_date = s_d + timedelta(days=random.randint(0, (e_d - s_d).days))

            if p["persona"] == "voucher_hunter":
                status = weighted_choice([("Rewarded", 0.72), ("Claimed", 0.18), ("Viewed", 0.10)])
                if cmp_id in ("CMP_002", "CMP_001"):
                    voucher_hunter_cids.add(p["cid"])
            elif p["persona"] == "high_value":
                status = weighted_choice([("Rewarded", 0.55), ("Claimed", 0.25), ("Viewed", 0.15), ("Sent", 0.05)])
            else:
                status = weighted_choice([("Rewarded", 0.30), ("Claimed", 0.25), ("Viewed", 0.25), ("Sent", 0.20)])

            reward_amt = reward_std if status == "Rewarded" else 0
            touch_rows.append([
                f"TCH_{touch_idx:07d}", p["cid"], cmp_id, t_date.isoformat(), status, reward_amt
            ])
            touch_idx += 1

    write_csv(
        "raw_campaign_touches.csv",
        ["touch_id", "customer_id", "campaign_id", "touch_date", "status", "reward_amount_vnd"],
        touch_rows,
    )
    print(f"  -> raw_campaign_touches.csv: {len(touch_rows):,} rows")

    # 4. App Events + Transactions + Product Holdings + Support Tickets
    event_rows = []
    txn_rows = []
    holding_rows = []
    ticket_rows = []

    evt_idx = 1
    txn_idx = 1
    hold_idx = 1
    tkt_idx = 1

    # Operational friction window: 2026-08-10 to 2026-08-24 on Android app v4.2.1 (bill payment spike in failures)
    bug_start = date(2026, 8, 10)
    bug_end = date(2026, 8, 24)

    for p in profiles:
        cid = p["cid"]
        onboard = p["onboard_date"]
        max_active_days = (END_DATE - onboard).days
        if max_active_days < 1:
            max_active_days = 1

        # Onboarding funnel events
        ts0 = datetime.combine(onboard, datetime.min.time()) + timedelta(hours=random.randint(7, 22), minutes=random.randint(0, 59))
        dev = "Android" if p["device_os"] == "LiveBank Kiosk" else p["device_os"]
        app_ver = "4.2.1" if (date(2026, 7, 15) <= onboard <= date(2026, 9, 1) and dev == "Android") else random.choice(["4.1.8", "4.2.0", "4.3.0"])

        event_rows.append([f"EVT_{evt_idx:08d}", cid, ts0.strftime("%Y-%m-%d %H:%M:%S"), "app_open", p["device_os"], app_ver, random.randint(25, 180)])
        evt_idx += 1
        event_rows.append([f"EVT_{evt_idx:08d}", cid, (ts0 + timedelta(minutes=2)).strftime("%Y-%m-%d %H:%M:%S"), "ekyc_start", p["device_os"], app_ver, random.randint(40, 240)])
        evt_idx += 1

        if p["kyc_status"] == "Rejected":
            if random.random() < 0.45:
                ticket_rows.append([
                    f"TKT_{tkt_idx:06d}", cid, (ts0 + timedelta(hours=1)).strftime("%Y-%m-%d %H:%M:%S"),
                    "eKYC_Error", "In-app Chat", round(random.uniform(1.5, 18.0), 1), random.choice([1, 2, 3])
                ])
                tkt_idx += 1
            continue

        if p["kyc_status"] == "Pending":
            continue

        # Verified KYC
        event_rows.append([f"EVT_{evt_idx:08d}", cid, (ts0 + timedelta(minutes=5)).strftime("%Y-%m-%d %H:%M:%S"), "ekyc_complete", p["device_os"], app_ver, random.randint(30, 120)])
        evt_idx += 1
        event_rows.append([f"EVT_{evt_idx:08d}", cid, (ts0 + timedelta(minutes=8)).strftime("%Y-%m-%d %H:%M:%S"), "first_login", dev, app_ver, random.randint(60, 300)])
        evt_idx += 1

        # Determine active lifespan and transaction cadence by persona
        persona = p["persona"]
        if persona == "dormant":
            active_days = min(max_active_days, random.randint(1, 5))
            n_txns = random.choice([0, 0, 1])
            n_extra_events = random.randint(0, 2)
        elif persona == "voucher_hunter":
            # Active for first 7-20 days to collect promo, then almost zero
            active_days = min(max_active_days, random.randint(5, 25))
            n_txns = random.randint(2, 6)
            n_extra_events = random.randint(3, 8)
        elif persona == "regular":
            # Retain 60% long-term, 40% drop after 2-5 months
            if random.random() < 0.60:
                active_days = max_active_days
            else:
                active_days = min(max_active_days, random.randint(45, 160))
            n_txns = max(2, int((active_days / 30.0) * random.uniform(2.5, 5.5)))
            n_extra_events = max(3, int(n_txns * 0.6))
        else:  # high_value
            active_days = max_active_days if random.random() < 0.90 else min(max_active_days, random.randint(120, 260))
            n_txns = max(5, int((active_days / 30.0) * random.uniform(6.0, 13.0)))
            n_extra_events = max(6, int(n_txns * 0.5))

        # Clamp max transactions per user so total stays fast & balanced (~320-380k rows)
        n_txns = min(n_txns, 85)
        n_extra_events = min(n_extra_events, 35)

        # Extra app events (includes early Aha! signals for high_value)
        early_window = min(14, active_days)
        for e_i in range(n_extra_events):
            if persona == "high_value" and e_i < 3:
                d_off = random.randint(0, early_window)
                ename = random.choice(["qr_scan", "bill_pay_view", "chatpay_open"])
            else:
                d_off = random.randint(0, active_days)
                ename = weighted_choice([
                    ("app_open", 0.35), ("qr_scan", 0.25), ("chatpay_open", 0.14),
                    ("bill_pay_view", 0.10), ("card_apply_view", 0.08),
                    ("savings_calc_view", 0.05), ("livebank_visit", 0.03),
                ])
            e_dt = datetime.combine(onboard + timedelta(days=d_off), datetime.min.time()) + timedelta(
                hours=random.randint(6, 23), minutes=random.randint(0, 59), seconds=random.randint(0, 59)
            )
            e_ver = "4.2.1" if (bug_start <= e_dt.date() <= bug_end and dev == "Android") else app_ver
            event_rows.append([
                f"EVT_{evt_idx:08d}", cid, e_dt.strftime("%Y-%m-%d %H:%M:%S"),
                ename, dev, e_ver, random.randint(15, 420)
            ])
            evt_idx += 1

        # Transactions
        income_mult = {"<10M": 0.65, "10-20M": 1.0, "20-40M": 1.65, ">40M": 2.6}[p["income_tier"]]
        has_credit_card = (persona == "high_value" and random.random() < 0.55) or (persona == "regular" and random.random() < 0.18)

        for t_i in range(n_txns):
            # High-value users establish Aha! habit (>=3 QR/Bill txns in first 14 days)
            if persona == "high_value" and t_i < 4:
                d_off = random.randint(0, early_window)
                t_type = weighted_choice([("QR_PAYMENT", 0.68), ("BILL_PAYMENT", 0.32)])
            elif persona == "voucher_hunter":
                d_off = random.randint(0, min(14, active_days))
                t_type = weighted_choice([("QR_PAYMENT", 0.72), ("TOPUP_MOBILE", 0.18), ("TRANSFER_P2P", 0.10)])
            else:
                d_off = random.randint(0, active_days)
                if has_credit_card:
                    t_type = weighted_choice([
                        ("QR_PAYMENT", 0.28), ("TRANSFER_P2P", 0.22), ("CARD_SPEND", 0.20),
                        ("CHATPAY_TRANSFER", 0.10), ("BILL_PAYMENT", 0.10),
                        ("TOPUP_MOBILE", 0.05), ("CASH_IN_LIVEBANK", 0.03), ("ATM_WITHDRAWAL", 0.02),
                    ])
                else:
                    t_type = weighted_choice([
                        ("QR_PAYMENT", 0.32), ("TRANSFER_P2P", 0.30), ("CHATPAY_TRANSFER", 0.14),
                        ("BILL_PAYMENT", 0.10), ("TOPUP_MOBILE", 0.07),
                        ("CASH_IN_LIVEBANK", 0.04), ("ATM_WITHDRAWAL", 0.03),
                    ])

            t_date = onboard + timedelta(days=d_off)
            t_dt = datetime.combine(t_date, datetime.min.time()) + timedelta(
                hours=random.randint(6, 23), minutes=random.randint(0, 59), seconds=random.randint(0, 59)
            )
            merchant = weighted_choice(MERCHANT_BY_TXN[t_type])

            # Realistic VND amounts
            if t_type == "QR_PAYMENT":
                amt = int(round(random.lognormvariate(11.6, 0.75) * income_mult, -3))
                amt = max(15_000, min(amt, 15_000_000))
                channel = "Mobile App"
                fee = 0
                cb = int(amt * 0.05) if (persona == "voucher_hunter" and amt <= 500_000) else (int(amt * 0.01) if random.random() < 0.18 else 0)
            elif t_type == "CARD_SPEND":
                amt = int(round(random.lognormvariate(13.1, 0.85) * income_mult, -3))
                amt = max(50_000, min(amt, 45_000_000))
                channel = "POS/Card"
                fee = int(amt * 0.015)  # merchant interchange proxy revenue
                cb = int(amt * 0.01) if random.random() < 0.35 else 0
            elif t_type in ("TRANSFER_P2P", "CHATPAY_TRANSFER"):
                amt = int(round(random.lognormvariate(13.5, 1.0) * income_mult, -3))
                amt = max(20_000, min(amt, 80_000_000))
                channel = "Mobile App"
                fee = 0
                cb = 0
            elif t_type == "BILL_PAYMENT":
                amt = int(round(random.uniform(150_000, 2_500_000) * (0.7 + 0.3 * income_mult), -3))
                channel = "Mobile App"
                fee = 2_200 if random.random() < 0.3 else 0
                cb = 10_000 if (persona != "dormant" and random.random() < 0.12) else 0
            elif t_type == "TOPUP_MOBILE":
                amt = random.choice([20_000, 50_000, 100_000, 200_000, 500_000])
                channel = "Mobile App"
                fee = 0
                cb = 0
            elif t_type == "CASH_IN_LIVEBANK":
                amt = random.choice([1_000_000, 2_000_000, 5_000_000, 10_000_000, 20_000_000])
                channel = "LiveBank 24/7"
                fee = 0
                cb = 0
            else:  # ATM_WITHDRAWAL
                amt = random.choice([500_000, 1_000_000, 2_000_000, 3_000_000, 5_000_000])
                channel = "LiveBank 24/7" if random.random() < 0.55 else "POS/Card"
                fee = 1_100 if channel == "POS/Card" else 0
                cb = 0

            # Status + Q3 2026 Android BILL_PAYMENT operational bug
            if t_type == "BILL_PAYMENT" and dev == "Android" and (bug_start <= t_date <= bug_end):
                status = weighted_choice([("SUCCESS", 0.62), ("FAILED", 0.35), ("REVERSED", 0.03)])
            else:
                status = weighted_choice([("SUCCESS", 0.965), ("FAILED", 0.025), ("REVERSED", 0.010)])

            if status != "SUCCESS":
                cb = 0
                fee = 0

            # Small fraction of dirty negative/zero anomaly (~0.05%) for data quality checks
            if txn_idx % 2300 == 0:
                amt = -abs(amt)

            txn_rows.append([
                f"TXN_{txn_idx:08d}", cid, t_dt.strftime("%Y-%m-%d %H:%M:%S"),
                t_type, merchant, amt, fee, cb, channel, status,
            ])
            txn_idx += 1

            # Ticket on failure
            if status == "FAILED" and random.random() < 0.14:
                cat = "QR_Failed" if t_type == "QR_PAYMENT" else ("LiveBank_Issue" if channel == "LiveBank 24/7" else "App_Bug")
                ticket_rows.append([
                    f"TKT_{tkt_idx:06d}", cid, (t_dt + timedelta(minutes=12)).strftime("%Y-%m-%d %H:%M:%S"),
                    cat, weighted_choice([("In-app Chat", 0.65), ("Call Center", 0.28), ("LiveBank", 0.07)]),
                    round(random.uniform(0.5, 24.0), 1),
                    random.choice([1, 2, 2, 3]) if (bug_start <= t_date <= bug_end) else random.choice([2, 3, 4, 5]),
                ])
                tkt_idx += 1

        # Product holdings (CASA for almost all verified, plus cross-sell)
        casa_bal = (
            int(round(random.uniform(8_000_000, 120_000_000) * income_mult, -4)) if persona == "high_value"
            else (int(round(random.uniform(1_000_000, 25_000_000) * income_mult, -4)) if persona == "regular"
                  else int(round(random.uniform(0, 500_000), -3)))
        )
        casa_status = "DORMANT" if (persona in ("dormant", "voucher_hunter") and active_days < 30) else "ACTIVE"
        holding_rows.append([
            f"HLD_{hold_idx:07d}", cid, "CASA", onboard.isoformat(), "", casa_status, casa_bal, 0, 2.8
        ])
        hold_idx += 1

        # Online Savings cross-sell
        if (persona == "high_value" and random.random() < 0.48) or (persona == "regular" and random.random() < 0.15):
            open_d = onboard + timedelta(days=random.randint(7, max(7, min(90, max_active_days))))
            sav_bal = int(round(random.uniform(15_000_000, 350_000_000) * income_mult, -5))
            holding_rows.append([
                f"HLD_{hold_idx:07d}", cid, "ONLINE_SAVINGS", open_d.isoformat(), "", "ACTIVE", sav_bal, 0, 1.9
            ])
            hold_idx += 1

        # Credit Card cross-sell
        if has_credit_card:
            open_d = onboard + timedelta(days=random.randint(10, max(10, min(120, max_active_days))))
            limit_amt = random.choice([15_000_000, 30_000_000, 50_000_000, 80_000_000, 120_000_000])
            used_bal = int(limit_amt * random.uniform(0.15, 0.65))
            holding_rows.append([
                f"HLD_{hold_idx:07d}", cid, "CREDIT_CARD", open_d.isoformat(), "", "ACTIVE", used_bal, limit_amt, 4.5
            ])
            hold_idx += 1

        # Consumer Loan or eGold Invest
        if persona == "high_value" and random.random() < 0.14:
            open_d = onboard + timedelta(days=random.randint(20, max(20, min(180, max_active_days))))
            ptype = "EGOLD_INVEST" if random.random() < 0.55 else "CONSUMER_LOAN"
            bal = int(round(random.uniform(10_000_000, 90_000_000), -5))
            spread = 1.5 if ptype == "EGOLD_INVEST" else 6.2
            holding_rows.append([
                f"HLD_{hold_idx:07d}", cid, ptype, open_d.isoformat(), "", "ACTIVE", bal, bal if ptype == "CONSUMER_LOAN" else 0, spread
            ])
            hold_idx += 1

        # Additional general support tickets
        if random.random() < 0.08:
            t_d = onboard + timedelta(days=random.randint(1, max(1, active_days)))
            t_dt = datetime.combine(t_d, datetime.min.time()) + timedelta(hours=random.randint(8, 21))
            ticket_rows.append([
                f"TKT_{tkt_idx:06d}", cid, t_dt.strftime("%Y-%m-%d %H:%M:%S"),
                weighted_choice([("Card_Activation", 0.30), ("Cashback_Missing", 0.35), ("LiveBank_Issue", 0.15), ("App_Bug", 0.20)]),
                weighted_choice([("In-app Chat", 0.60), ("Call Center", 0.30), ("LiveBank", 0.10)]),
                round(random.uniform(0.3, 12.0), 1),
                random.choice([3, 4, 4, 5, 5]),
            ])
            tkt_idx += 1

    write_csv(
        "raw_app_events.csv",
        ["event_id", "customer_id", "event_timestamp", "event_name", "device_os", "app_version", "session_duration_sec"],
        event_rows,
    )
    print(f"  -> raw_app_events.csv: {len(event_rows):,} rows")

    write_csv(
        "raw_transactions.csv",
        ["transaction_id", "customer_id", "transaction_timestamp", "transaction_type", "merchant_category", "amount_vnd", "fee_vnd", "cashback_vnd", "channel", "status"],
        txn_rows,
    )
    print(f"  -> raw_transactions.csv: {len(txn_rows):,} rows")

    write_csv(
        "raw_products_holdings.csv",
        ["holding_id", "customer_id", "product_type", "open_date", "close_date", "status", "current_balance_vnd", "credit_limit_vnd", "interest_spread_annual_pct"],
        holding_rows,
    )
    print(f"  -> raw_products_holdings.csv: {len(holding_rows):,} rows")

    write_csv(
        "raw_customer_support_tickets.csv",
        ["ticket_id", "customer_id", "created_at", "category", "channel", "resolution_hours", "csat_score"],
        ticket_rows,
    )
    print(f"  -> raw_customer_support_tickets.csv: {len(ticket_rows):,} rows")

    total = len(CAMPAIGNS) + len(customer_rows) + len(touch_rows) + len(event_rows) + len(txn_rows) + len(holding_rows) + len(ticket_rows)
    print(f"\nDONE! Generated 7 CSV files in {RAW_DIR} with {total:,} total rows.")


if __name__ == "__main__":
    main()
