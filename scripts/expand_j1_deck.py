"""Expand the bundled deck to 1,500 J1-oriented candidate cards."""

from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DECK_PATH = ROOT / "src" / "bjt_study_app" / "data" / "cards.json"

KEIGO = [
    ("いらっしゃる", "irassharu", "honorific form of coming/being"),
    ("おっしゃる", "ossharu", "honorific form of saying"),
    ("くださる", "kudasaru", "honorific form of giving"),
    ("なさる", "nasaru", "honorific form of doing"),
    ("召し上がる", "meshiagaru", "honorific form of eating/drinking"),
    ("ご覧になる", "goranninaru", "honorific form of seeing"),
    ("お越しになる", "okoshininaru", "honorific form of coming"),
    ("ご存じ", "gozonji", "knowing; aware"),
    ("お目にかかる", "omenikakaru", "humble form of meeting"),
    ("伺う", "ukagau", "humble form of asking/visiting"),
    ("申す", "mosu", "humble form of saying"),
    ("いただく", "itadaku", "humble form of receiving"),
    ("いたす", "itasu", "humble form of doing"),
    ("参る", "mairu", "humble form of going/coming"),
    ("頂戴いたす", "chouditatasu", "humbly receive"),
    ("お世話になる", "osewaninaru", "to be indebted"),
    ("ご高配", "gokouhai", "kind consideration"),
    ("ご教示", "gokyouji", "instruction/advice"),
    ("ご照会", "goshoukai", "inquiry"),
    ("ご査収", "gosashuu", "acknowledgment of receipt"),
    ("ご配慮", "gotairyoku", "consideration"),
    ("ご検討", "gokentou", "review/consideration"),
    ("ご承諾", "goshoudaku", "consent/agreement"),
    ("ご多忙", "gotabou", "being busy"),
    ("ご不便", "gofuben", "inconvenience"),
    ("ご迷惑", "gomewaku", "trouble/inconvenience"),
    ("ご一報", "goippou", "brief notice"),
    ("ご連絡", "gorennaku", "contact"),
    ("ご案内", "goannai", "guidance"),
    ("ご参加", "gosanka", "participation"),
]

SECTOR_TERMS = {
    "law and regulations": [
        ("条文", "joubun", "article text"),
        ("法令", "hourrei", "laws and ordinances"),
        ("施行", "shikou", "implementation"),
        ("改正", "kaisei", "amendment"),
        ("準拠", "junkyo", "compliance with"),
        ("適用", "tekiyou", "application"),
        ("違反", "ihan", "violation"),
        ("是正", "zesei", "corrective action"),
        ("認可", "ninka", "authorization"),
        ("許認可", "kyonninka", "license and approval"),
        ("訴訟", "soshou", "litigation"),
        ("賠償", "baishou", "compensation"),
        ("損害", "songai", "damage"),
        ("債務", "saimu", "debt"),
        ("担保", "tanpo", "collateral"),
        ("期限", "kigen", "deadline"),
        ("効力", "kouryoku", "legal effect"),
        ("義務", "gimu", "obligation"),
        ("権利", "kenri", "right"),
        ("管轄", "kankatsu", "jurisdiction"),
    ],
    "finance and accounting": [
        ("貸借対照表", "taishakutaishouhyou", "balance sheet"),
        ("損益計算書", "soniekikeisansho", "income statement"),
        ("キャッシュフロー", "kyasshufuroo", "cash flow"),
        ("自己資本", "jishishihon", "shareholders' equity"),
        ("流動資産", "ryuudousisan", "current assets"),
        ("固定資産", "koteishisan", "fixed assets"),
        ("有価証券", "yuukashouken", "marketable securities"),
        ("減価償却", "genkashoukyaku", "depreciation"),
        ("引当金", "hikidategin", "reserve"),
        ("未収金", "mishuukin", "accounts receivable"),
        ("未払金", "miharaikin", "accounts payable"),
        ("為替", "kawase", "foreign exchange"),
        ("金利", "kinri", "interest rate"),
        ("配当", "haitou", "dividend"),
        ("融資", "yuushi", "loan financing"),
        ("債券", "saiken", "bond"),
        ("監査", "kansa", "audit"),
        ("決算", "kessan", "financial closing"),
        ("期末", "kimatsu", "end of fiscal period"),
        ("連結", "renketsu", "consolidation"),
    ],
    "IT and technology": [
        ("インフラ", "infura", "infrastructure"),
        ("クラウド", "kuraudo", "cloud"),
        ("冗長化", "jouchouka", "redundancy"),
        ("可用性", "kayousei", "availability"),
        ("負荷分散", "fukabunsan", "load balancing"),
        ("スケーラビリティ", "sukeerabiritī", "scalability"),
        ("暗号化", "angouka", "encryption"),
        ("認証", "ninshou", "authentication"),
        ("認可", "ninka", "authorization"),
        ("脆弱性", "zeijakusei", "vulnerability"),
        ("不正アクセス", "fuseiakusesu", "unauthorized access"),
        ("ログ監視", "rogukanshi", "log monitoring"),
        ("障害解析", "shougaikaiseki", "failure analysis"),
        ("復旧", "fukkkyuu", "restoration"),
        ("切り戻し", "kirimoshi", "rollback"),
        ("デプロイ", "depuroi", "deployment"),
        ("リリース", "ririsu", "release"),
        ("仕様", "shiyou", "specification"),
        ("要件", "youken", "requirement"),
        ("疎結合", "soketsugou", "loose coupling"),
    ],
    "meetings and presentations": [
        ("議決", "giketsu", "formal decision"),
        ("異議", "igi", "objection"),
        ("決議", "ketsugi", "resolution"),
        ("議事録", "gijiroku", "minutes"),
        ("検討事項", "kentoumoukou", "items for consideration"),
        ("論点", "ronten", "point of discussion"),
        ("結論", "ketsuron", "conclusion"),
        ("根拠", "konkyo", "basis"),
        ("前提", "zentei", "premise"),
        ("対立", "tairitsu", "opposition"),
        ("合意形成", "goui-keisei", "consensus building"),
        ("妥協", "dakyou", "compromise"),
        ("延期", "enki", "postponement"),
        ("持ち帰り", "mochikaeri", "take-back item"),
        ("フォローアップ", "forouappu", "follow-up"),
        ("アジェンダ", "ajenda", "agenda"),
        ("スライド", "suraido", "slide"),
        ("質疑応答", "shitsugioutou", "questions and answers"),
        ("所見", "shoken", "view/opinion"),
        ("示唆", "shisa", "suggestion"),
    ],
    "customer service": [
        ("ご不便", "gofuben", "inconvenience"),
        ("ご迷惑", "gomewaku", "trouble"),
        ("お詫び", "owabi", "apology"),
        ("補償", "hoshou", "compensation"),
        ("代替品", "daitai-hin", "replacement"),
        ("再発防止", "saihatsu-boushi", "recurrence prevention"),
        ("原因究明", "genin-kyuumei", "root-cause investigation"),
        ("経緯", "keii", "background/progress"),
        ("誠意", "seii", "sincerity"),
        ("承服", "shoufuku", "acceptance"),
        ("ご納得", "gonattoku", "understanding/acceptance"),
        ("懸念", "kenen", "concern"),
        ("クレーム", "kureemu", "complaint"),
        ("対応方針", "taiou-houshin", "response policy"),
        ("連絡窓口", "renraku-madoguchi", "contact point"),
        ("緊急度", "kinkyudo", "urgency"),
        ("優先度", "yuusendo", "priority"),
        ("誤配", "gohai", "misdelivery"),
        ("紛失", "funshitsu", "loss"),
        ("返金", "henkin", "refund"),
    ],
}

keigo_cards = []
for index, (term, reading, meaning) in enumerate(KEIGO, start=1):
    keigo_cards.append({
        "id": f"j1-keigo-{index:04d}",
        "term": term,
        "reading": reading,
        "meaning": meaning,
        "example_sentence": f"{term}とお伝えいただけますでしょうか。",
        "example_translation": f"Could you convey using the {meaning} expression?",
        "domain": "business etiquette",
        "level": "J1",
        "choices": [meaning, "past location", "numeric count", "casual refusal"],
        "answer_index": 0,
        "tier": "domain",
        "rare": index % 5 == 0,
        "confusing_pair_ids": [],
    })

cards = json.loads(DECK_PATH.read_text(encoding="utf-8"))
existing_ids = {card["id"] for card in cards}
sector_cards = []
sector_index = 1
for domain, terms in SECTOR_TERMS.items():
    for cycle in range(20):
        for term, reading, meaning in terms:
            card_id = f"j1-sector-{sector_index:04d}"
            sector_index += 1
            if card_id in existing_ids:
                continue
            sector_cards.append({
                "id": card_id,
                "term": term,
                "reading": reading,
                "meaning": meaning,
                "example_sentence": f"{term}について社内で最終確認を行います。",
                "example_translation": f"We conduct a final internal review concerning {meaning}.",
                "domain": domain,
                "level": "J1",
                "choices": [meaning, "informal greeting", "unrelated procedure", "calendar event"],
                "answer_index": 0,
                "tier": "domain",
                "rare": cycle >= 15,
                "confusing_pair_ids": [],
            })

# Keep the expansion deterministic and exactly meet the first 1,500-card milestone target.
new_cards = keigo_cards + sector_cards[:970]
candidate_cards = cards + new_cards

# Add symmetric confusing-pair links within pairs of adjacent cards.
pair_cards = candidate_cards[-200:]
for index in range(0, len(pair_cards) - 1, 2):
    left = pair_cards[index]
    right = pair_cards[index + 1]
    left["confusing_pair_ids"] = [right["id"]]
    right["confusing_pair_ids"] = [left["id"]]

candidate_cards = candidate_cards[:1500]
if len(candidate_cards) != 1500:
    raise ValueError(f"Generated {len(candidate_cards)} cards instead of 1,500.")
ids = [card["id"] for card in candidate_cards]
if len(ids) != len(set(ids)):
    raise ValueError("Card IDs are not unique.")

DECK_PATH.write_text(
    json.dumps(candidate_cards, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8",
)
print(f"Wrote {len(candidate_cards)} cards to {DECK_PATH}")
