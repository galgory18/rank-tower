#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RANK TOWER — offline seed snapshot builder.

Builds data/snapshot.json from what GenRank.com *public category pages* show
(edition week 2026-52 for the Korean index, 2026-49 for the North American
index).  The seed is only what the site can show before the owner deploys with
a GenRank API v2 key: scripts/refresh_snapshot.py replaces this file with
responses fetched from https://www.genrank.com/api/v2 using a key that lives
in an environment variable / GitHub secret and never enters the repo.

Run:  python3 scripts/build_seed_snapshot.py
"""
import json, os, sys, urllib.parse, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "snapshot.json")

BASE = "https://www.genrank.com"


def q(slug):
    return urllib.parse.quote(slug, safe="-_.~")


def build(lang, locale, week, weeks, weekly, edition, cats):
    out_cats = {}
    order = []
    for c in cats:
        key = c["key"]
        root = key.split("-")[0]
        ranks = []
        for i, row in enumerate(c["tops"]):
            rank, name, score, slug = row[0], row[1], row[2], row[3]
            prev = c.get("prev", {}).get(name)
            ranks.append({
                "rank": rank,
                "name": name,
                "score": score,
                "slug": slug,
                "href": "/%s/e/%s" % (locale, q(slug)),
                "previous_rank": prev,
            })
        questions = []
        for slug, text, top in c.get("qs", []):
            questions.append({
                "slug": slug,
                "text": text,
                "top": top,
                "href": "/%s/q/%s" % (locale, q(slug)),
            })
        leaders = [[r[1], r[2]] for r in c["tops"][:3]]
        out_cats[key] = {
            "key": key,
            "name": c["name"],
            "name_en": c.get("name_en", c["name"]),
            "root": root,
            "parent_key": None,
            "brands": c["brands"],
            "questions_count": c["qcount"],
            "week": week,
            "edition": edition,
            "href": "/%s/c/%s" % (locale, key),
            "leaders": leaders,
            "rankings": ranks,
            "questions": questions,
            "trend_weeks": c.get("trend_weeks", []),
        }
        order.append(key)
    return {
        "locale": locale,
        "week": week,
        "weeks": weeks,
        "weekly": weekly,
        "edition": edition,
        "order": order,
        "categories": out_cats,
    }


# --------------------------------------------------------------------------
# Korean index — https://www.genrank.com/ko-kr/c/<key>  (week 2026-52)
# --------------------------------------------------------------------------
KO_WEEKS = ["2026-44", "2026-45", "2026-46", "2026-47", "2026-48", "2026-49", "2026-50", "2026-51", "2026-52"]

ko_cats = [
    {
        "key": "services-restaurant-brands", "name": "외식 프랜차이즈", "name_en": "Restaurant Franchises",
        "brands": 236, "qcount": 8,
        "prev": {"맘스터치": 1, "샐러디": 4, "버거킹": 2, "동대문 엽기떡볶이": 3, "BBQ": 6, "bhc": 5, "탕화쿵푸마라탕": 7, "교촌치킨": 8},
        "tops": [
            [1, "맘스터치", 111.0, "맘스터치"],
            [2, "샐러디", 92.7, "샐러디"],
            [3, "버거킹", 92.4, "버거킹"],
            [4, "동대문 엽기떡볶이", 89.4, "동대문-엽기떡볶이"],
            [5, "BBQ", 87.6, "bbq"],
            [6, "bhc", 86.1, "bhc"],
            [7, "탕화쿵푸마라탕", 85.0, "탕화쿵푸마라탕"],
            [8, "교촌치킨", 79.2, "교촌치킨"],
            [9, "신전떡볶이", 77.2, "신전떡볶이"],
            [10, "파파존스", 71.8, "파파존스"],
        ],
        "qs": [
            ["restaurant-brands-best-general", "치킨 프랜차이즈 순위 알려줘", ["BBQ", "bhc", "교촌치킨"]],
            ["restaurant-brands-best-general-3", "햄버거 프랜차이즈 중에 어디가 제일 맛있어?", ["버거킹", "맘스터치", "맥도날드"]],
            ["restaurant-brands-best-general-4", "떡볶이 프랜차이즈 추천해 줘", ["동대문 엽기떡볶이", "신전떡볶이", "청년다방 (떡볶이 프랜차이즈)"]],
            ["restaurant-brands-best-general-2", "피자 프랜차이즈 어디가 맛있어?", ["파파존스", "도미노피자", "피자스쿨"]],
        ],
    },
    {
        "key": "places-cafes", "name": "카페 및 베이커리", "name_en": "Cafes & Bakeries",
        "brands": 361, "qcount": 8,
        "prev": {"컴포즈커피": 1, "투썸": 2, "메가커피": 4, "빽다방": 3, "성심당": 5, "더벤티": 6, "스타벅스": 9, "이디야": 7},
        "tops": [
            [1, "컴포즈커피", 194.1, "컴포즈커피"],
            [2, "투썸", 170.5, "투썸"],
            [3, "메가커피", 126.3, "메가커피"],
            [4, "빽다방", 126.1, "빽다방"],
            [5, "성심당", 102.7, "성심당"],
            [6, "더벤티", 99.0, "더벤티"],
            [7, "스타벅스", 89.1, "스타벅스"],
            [8, "이디야", 87.3, "이디야"],
            [9, "뚜레쥬르", 86.1, "뚜레쥬르"],
            [10, "메가엠지씨커피", 85.5, "메가엠지씨커피"],
        ],
        "qs": [],
    },
    {
        "key": "places-dining", "name": "식당", "name_en": "Dining",
        "brands": 1149, "qcount": 20,
        "tops": [
            [1, "탕화쿵푸마라탕", 92.0, "탕화쿵푸마라탕"],
            [2, "신라호텔 – 더 파크뷰", 79.6, "신라호텔-더-파크뷰"],
            [3, "스시로", 77.2, "스시로"],
            [4, "La Seine (Lotte Hotel Seoul)", 64.4, "la-seine-lotte-hotel-seoul"],
            [5, "애슐리 퀸즈", 60.5, "애슐리-퀸즈"],
            [6, "빕스", 59.0, "빕스"],
            [7, "캐치테이블", 57.2, "캐치테이블"],
            [8, "한솥도시락", 51.7, "한솥도시락"],
            [9, "밍글스", 49.8, "밍글스"],
            [10, "본죽&비빔밥", 48.4, "본죽-비빔밥"],
        ],
        "qs": [
            ["casual-restaurants-everyday-dining-ko", "일상적으로 가기 좋은 가성비 맛집은?", ["꼬숑돈까스", "전주 삼덕식당", "청년밥상문간 정릉점"]],
            ["dining-best-buffet", "특별한 날 가기 좋은 호텔 뷔페 추천해 줘", ["신라호텔 – 더 파크뷰", "La Seine (Lotte Hotel Seoul)", "조선팰리스 – 콘스탄스"]],
            ["dining-best-family-gathering", "부모님 모시고 가기 좋은 가족 모임 식당 추천해 줘", ["수담한정식", "삼원가든", "용수산 비원점"]],
            ["dining-best-date-dining", "소개팅이나 데이트하기 좋은 레스토랑 추천해 줘", ["퉁이우 RIPE", "라망시크레", "권숙수"]],
            ["dining-best-omakase", "기념일에 가기 좋은 오마카세 추천해 줘", ["스시 결", "스시리큐", "스시이와"]],
            ["dining-best-company-dinner", "회식하기 좋은 고깃집 추천해 줘", ["유니네 고깃간", "월화식당", "도적"]],
            ["dining-best-general", "파인다이닝 레스토랑 추천해 줘", ["밍글스", "모수", "라연"]],
            ["dining-best-general-2", "웨이팅해서라도 가볼 만한 맛집 추천해 줘", ["몽탄", "캐치테이블", "런던 베이글 뮤지엄"]],
        ],
    },
    {
        "key": "services-food", "name": "음식 배달 및 밀키트", "name_en": "Food Delivery & Meal Kits",
        "brands": 199, "qcount": 6,
        "prev": {"컬리 (Kurly)": 1, "쿠팡": 2, "배달의민족": 3, "베베쿡": 4, "쿠팡이츠": 5, "SSG": 6, "요기요": 11, "쿠팡 로켓프레시": 7, "오아시스": 8, "집반찬연구소": 10},
        "tops": [
            [1, "컬리 (Kurly)", 129.6, "컬리-kurly"],
            [2, "쿠팡", 104.6, "쿠팡"],
            [3, "배달의민족", 103.0, "배달의민족"],
            [4, "베베쿡", 80.6, "베베쿡"],
            [5, "쿠팡이츠", 77.9, "쿠팡이츠"],
            [6, "SSG", 59.6, "ssg"],
            [7, "요기요", 57.1, "요기요"],
            [8, "쿠팡 로켓프레시", 54.3, "쿠팡-로켓프레시"],
            [9, "오아시스", 50.0, "오아시스"],
            [10, "집반찬연구소", 47.8, "집반찬연구소"],
        ],
        "qs": [
            ["food-delivery-services-ko", "가장 좋은 음식 배달 서비스는?", ["배달의민족", "쿠팡이츠", "요기요"]],
            ["food-best-general", "새벽배송 장보기 어디가 좋아?", ["컬리 (Kurly)", "쿠팡", "오아시스"]],
            ["food-best-general-2", "반찬 배달 서비스 추천해 줘", ["집반찬연구소", "더반찬", "컬리 (Kurly)"]],
            ["meal-kit-services-offer-value-ko", "가성비 좋은 밀키트 서비스는?", ["쿠팡 로켓프레시", "프레시지 (fresheasy)", "쿠팡"]],
            ["food-best-general-3", "식단 관리용 도시락 정기배송 추천해 줘", ["식스밀", "그리팅 (Greating - 현대이지웰/현대백화점)", "포켓샐러드"]],
            ["food-best-general-4", "이유식 배달 업체 추천해 줘", ["베베쿡", "짱죽", "푸드케어 (Foodcare)"]],
        ],
    },
    {
        "key": "services-travel", "name": "여행 및 교통", "name_en": "Travel & Transport",
        "brands": 1610, "qcount": 39,
        "tops": [
            [1, "Singapore Airlines", 368.7, "singapore-airlines-2"],
            [2, "Korean Air", 324.7, "korean-air-2"],
            [3, "Qatar Airways", 281.7, "qatar-airways-2"],
            [4, "하나투어", 275.1, "하나투어"],
            [5, "trip.com", 245.2, "trip-com-2"],
            [6, "롯데렌터카", 242.1, "롯데렌터카"],
            [7, "여기어때", 228.4, "여기어때"],
            [8, "카카오T", 217.6, "카카오t"],
            [9, "스카이스캐너", 217.0, "스카이스캐너"],
            [10, "아고다", 211.6, "아고다"],
        ],
        "qs": [
            ["travel-service-providers-ko", "가장 좋은 여행 서비스 업체는?", ["하나투어", "trip.com", "모두투어"]],
            ["travel-best-general-2", "고객만족도 높은 항공사나 여행사 어디야?", ["Korean Air", "하나투어", "제주항공"]],
        ],
    },
    {
        "key": "services-financial", "name": "금융 서비스", "name_en": "Financial Services",
        "brands": 650, "qcount": 50,
        "tops": [
            [1, "KB국민은행", 578.0, "kb국민은행"],
            [2, "카카오뱅크", 515.4, "카카오뱅크"],
            [3, "미래에셋증권", 485.8, "미래에셋증권"],
            [4, "토스뱅크", 468.8, "토스뱅크"],
            [5, "신한은행", 433.1, "신한은행"],
            [6, "삼성증권", 363.6, "삼성증권"],
            [7, "하나은행", 320.2, "하나은행"],
            [8, "현대해상", 317.2, "현대해상"],
            [9, "삼성화재", 305.5, "삼성화재"],
            [10, "토스증권", 286.3, "토스증권"],
        ],
        "qs": [
            ["financial-best-general-2", "금융지주사 순위 알려줘", ["KB금융", "신한금융", "하나금융지주"]],
            ["financial-best-general", "고객만족도 높은 금융회사 어디야?", ["신한은행", "KB국민은행", "카카오뱅크"]],
        ],
    },
    {
        "key": "services-fitness", "name": "피트니스 및 트레이닝 서비스", "name_en": "Fitness & Training",
        "brands": 1640, "qcount": 44,
        "tops": [
            [1, "스포애니", 460.0, "스포애니"],
            [2, "짐박스", 230.9, "짐박스"],
            [3, "프렌즈 스크린", 201.8, "프렌즈-스크린"],
            [4, "SG골프", 190.5, "sg골프"],
            [5, "더클라임", 181.1, "더클라임"],
            [6, "골프존", 175.3, "골프존"],
            [7, "에이블짐", 164.1, "에이블짐"],
            [8, "애니타임 피트니스", 161.2, "애니타임-피트니스"],
            [9, "골프존파크", 151.2, "골프존파크"],
            [10, "바디채널", 138.2, "바디채널"],
        ],
        "qs": [
            ["fitness-best-general-6", "운동 처음 시작하는 사람이 다니기 좋은 운동 센터 브랜드 추천해 줘", ["스포애니", "바디채널", "짐박스"]],
            ["fitness-best-general-5", "헬스장이나 필라테스 같은 운동 센터 프랜차이즈 중에 유명한 곳 알려줘", ["스포애니", "애니타임 피트니스", "리본필라테스"]],
        ],
    },
    {
        "key": "software-entertainment-videostreaming", "name": "영상 스트리밍 앱", "name_en": "Video Streaming Apps",
        "brands": 95, "qcount": 7,
        "prev": {"넷플릭스": 1, "TVING": 2},
        "tops": [
            [1, "넷플릭스", 437.0, "넷플릭스"],
            [2, "TVING", 393.4, "tving"],
            [3, "쿠팡플레이", 346.1, "쿠팡플레이"],
            [4, "디즈니+", 266.0, "디즈니"],
            [5, "Wavve", 214.0, "wavve"],
            [6, "왓챠", 102.8, "왓챠"],
            [7, "라프텔", 102.2, "라프텔"],
            [8, "SPOTV NOW", 63.7, "spotv-now"],
            [9, "YouTube", 56.1, "youtube-2"],
            [10, "유튜브 키즈", 55.2, "유튜브-키즈"],
        ],
        "qs": [
            ["entertainment-videostreaming-best-general-3", "국내 드라마랑 예능 보기 좋은 OTT는?", ["TVING", "Wavve", "쿠팡플레이"]],
            ["video-streaming-apps-ko", "가장 좋은 영상 스트리밍 앱은?", ["넷플릭스", "TVING", "쿠팡플레이"]],
            ["video-streaming-apps-offer-value-subscription-price-ko", "구독료 대비 가성비 좋은 영상 스트리밍 앱은?", ["쿠팡플레이", "TVING", "넷플릭스"]],
            ["entertainment-videostreaming-best-general", "애니 보기 좋은 OTT 추천해 줘", ["라프텔", "넷플릭스", "TVING"]],
            ["entertainment-videostreaming-best-general-4", "영화 많이 볼 수 있는 OTT 어디가 좋아?", ["넷플릭스", "왓챠", "디즈니+"]],
            ["video-streaming-apps-families-kids-ko", "아이 있는 가족에게 가장 좋은 영상 스트리밍 앱은?", ["디즈니+", "넷플릭스", "유튜브 키즈"]],
            ["entertainment-videostreaming-best-general-2", "스포츠 중계 보려면 어떤 OTT가 좋아?", ["TVING", "쿠팡플레이", "SPOTV NOW"]],
        ],
    },
    {
        "key": "services-hosting", "name": "호스팅, 클라우드 및 도메인", "name_en": "Hosting, Cloud & Domains",
        "brands": 77, "qcount": 5,
        "prev": {"Cafe24": 1, "Gabia": 2, "Hostinger": 3, "AWS": 4},
        "tops": [
            [1, "Cafe24", 167.4, "cafe24"],
            [2, "Gabia", 138.6, "gabia"],
            [3, "Hostinger", 124.2, "hostinger-2"],
            [4, "AWS", 121.5, "aws-2"],
            [5, "GCP", 88.1, "gcp"],
            [6, "호스팅케이알", 76.3, "호스팅케이알"],
            [7, "Azure", 56.2, "azure"],
            [8, "Dothome", 55.2, "dothome"],
            [9, "DigitalOcean", 54.3, "digitalocean-2"],
            [10, "Vultr", 53.1, "vultr-2"],
        ],
        "qs": [
            ["hosting-choose-general", "도메인 등록 어디서 하는 게 좋아?", ["Gabia", "호스팅케이알", "Cloudflare"]],
            ["hosting-best-general-3", "개인 개발자가 쓰기 좋은 저렴한 클라우드 서버 추천해 줘", ["Vultr", "DigitalOcean", "Oracle Cloud"]],
            ["web-hosting-providers-ko", "가장 좋은 웹 호스팅 업체는?", ["Hostinger", "Cafe24", "SiteGround"]],
            ["hosting-best-general-2", "저렴한 웹호스팅 추천해 줘", ["Cafe24", "Hostinger", "Dothome"]],
            ["hosting-best-general", "기업용 클라우드 서비스 어디가 좋아?", ["AWS", "GCP", "Azure"]],
        ],
    },
    {
        "key": "services-telecom", "name": "통신", "name_en": "Telecom",
        "brands": 174, "qcount": 16,
        "tops": [
            [1, "KT", 632.1, "kt"],
            [2, "LG유플러스", 550.8, "lg-u"],
            [3, "SK텔레콤", 488.1, "sk텔레콤"],
            [4, "KT M모바일", 255.8, "kt-m모바일"],
            [5, "SK브로드밴드", 254.3, "sk브로드밴드"],
            [6, "유모바일", 170.4, "유모바일"],
            [7, "SK 7모바일", 154.0, "sk-7모바일"],
            [8, "프리티", 98.0, "프리티-알뜰폰-브랜드"],
            [9, "KB 리브모바일", 92.8, "kb-리브모바일"],
            [10, "LG헬로모바일", 90.6, "lg헬로모바일"],
        ],
        "qs": [
            ["telecom-best-general", "휴대폰 통신사 어디가 제일 좋아?", ["SK텔레콤", "KT", "LG유플러스"]],
            ["telecom-best-general-6", "인터넷이랑 TV 결합 상품 어디가 좋아?", ["SK브로드밴드", "KT", "LG유플러스"]],
        ],
    },
]

# --------------------------------------------------------------------------
# North American / English index — https://www.genrank.com/en-us/c/<key>
# (monthly edition, week 2026-49, edition Dec 1, 2026)
# --------------------------------------------------------------------------
EN_WEEKS = ["2026-49"]

en_cats = [
    {
        "key": "software-creative-uidesign", "name": "UI & UX Design Tools", "name_en": "UI & UX Design Tools",
        "brands": 85, "qcount": 6,
        "tops": [
            [1, "Figma", 541.8, "figma"],
            [2, "Penpot", 194.3, "penpot"],
            [3, "Framer", 166.6, "framer"],
            [4, "Axure RP", 160.4, "axure-rp"],
            [5, "Balsamiq", 154.3, "balsamiq"],
            [6, "Uizard", 147.8, "uizard"],
            [7, "Sketch", 136.2, "sketch"],
            [8, "Google Stitch", 115.9, "google-stitch"],
            [9, "Figma Make", 102.3, "figma-make"],
            [10, "ProtoPie", 102.1, "protopie"],
        ],
        "qs": [
            ["ui-design-tools-offer-free-plans", "Which UI design tools offer the best free plans?", ["Figma", "Penpot", "Google Stitch"]],
            ["ux-design-tools-prototyping", "Which UX design tools are best for prototyping?", ["Figma", "ProtoPie", "Axure RP"]],
        ],
    },
    {
        "key": "content-books-scifi", "name": "Science Fiction & Fantasy", "name_en": "Science Fiction & Fantasy",
        "brands": 206, "qcount": 8,
        "tops": [
            [1, "The Lord of the Rings", 164.5, "the-lord-of-the-rings"],
            [2, "A Song of Ice and Fire", 133.9, "a-song-of-ice-and-fire"],
            [3, "1984", 123.8, "1984"],
            [4, "The Wheel of Time", 116.2, "the-wheel-of-time"],
            [5, "The Stormlight Archive", 112.7, "the-stormlight-archive"],
            [6, "Dune", 102.4, "dune"],
            [7, "A Court of Thorns and Roses (book series)", 92.0, "a-court-of-thorns-and-roses-book-series"],
            [8, "Fahrenheit 451", 88.5, "fahrenheit-451"],
            [9, "Malazan Book of the Fallen", 87.8, "malazan-book-of-the-fallen"],
            [10, "Project Hail Mary", 84.0, "project-hail-mary"],
        ],
        "qs": [],
    },
    {
        "key": "products-food-breakfast", "name": "Cereal & Breakfast Foods", "name_en": "Cereal & Breakfast Foods",
        "brands": 229, "qcount": 9,
        "tops": [
            [1, "Cheerios", 127.0, "cheerios"],
            [2, "Quaker", 89.1, "quaker"],
            [3, "Walmart Great Value", 84.2, "walmart-great-value"],
            [4, "Bob's Red Mill", 81.1, "bob-s-red-mill-2"],
            [5, "Purely Elizabeth", 73.0, "purely-elizabeth"],
            [6, "Trader Joe's Organic Silver Dollar Pancakes", 72.5, "trader-joe-s-organic-silver-dollar-pancakes"],
            [7, "King Arthur Buttermilk Pancake Mix", 72.0, "king-arthur-buttermilk-pancake-mix"],
            [8, "Honey Nut Cheerios", 66.0, "honey-nut-cheerios"],
            [9, "Kodiak", 62.7, "kodiak"],
            [10, "Jimmy Dean Sausage Egg & Cheese Croissant", 56.1, "jimmy-dean-sausage-egg-cheese-croissant"],
        ],
        "qs": [],
    },
    {
        "key": "places-travel-attractions", "name": "Tourist Attractions", "name_en": "Tourist Attractions",
        "brands": 214, "qcount": 7,
        "tops": [
            [1, "Walt Disney World Resort", 158.0, "walt-disney-world-resort"],
            [2, "Colosseum", 146.1, "colosseum"],
            [3, "Taj Mahal", 139.4, "taj-mahal"],
            [4, "Great Wall of China", 125.2, "great-wall-of-china"],
            [5, "Eiffel Tower", 125.0, "eiffel-tower"],
            [6, "Grand Canyon", 118.4, "grand-canyon-2"],
            [7, "Machu Picchu", 110.0, "machu-picchu"],
            [8, "Central Park", 89.7, "central-park"],
            [9, "Magic Kingdom", 86.7, "magic-kingdom"],
            [10, "LEGOLAND Florida", 78.4, "legoland-florida"],
        ],
        "qs": [],
    },
]

snapshot = {
    "meta": {
        "schema": 1,
        "game": "RANK TOWER",
        "generated_at": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).isoformat(timespec="seconds"),
        "source": "genrank-public-web",
        "source_label": {
            "ko": "GenRank.com 공개 지수 페이지(2026-52주)에서 추린 오프라인 시드",
            "en": "GenRank.com public index pages (edition 2026-49) — offline seed",
        },
        "refresh": "scripts/refresh_snapshot.py 가 GenRank API v2 응답으로 이 파일을 갱신합니다.",
    },
    "langs": {
        "ko": build("ko", "ko-kr", "2026-52", KO_WEEKS, True, "2026-12-20", ko_cats),
        "en": build("en", "en-us", "2026-49", EN_WEEKS, False, "2026-12-01", en_cats),
    },
}

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(snapshot, f, ensure_ascii=False, indent=1)
print("wrote", OUT, os.path.getsize(OUT), "bytes,",
      len(ko_cats), "ko categories,", len(en_cats), "en categories")
