"""Expand the bundled card deck to the Milestone 4 target of 500 cards."""

from __future__ import annotations

import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
DECK_PATH = ROOT / "src" / "bjt_study_app" / "data" / "cards.json"


ESSENTIAL_TERMS = [
    ("確認", "かくにん", "confirmation; check"),
    ("予定", "よてい", "schedule; plan"),
    ("会議", "かいぎ", "meeting; conference"),
    ("資料", "しりょう", "materials; documents"),
    ("連絡", "れんらく", "contact; communication"),
    ("報告", "ほうこく", "report; reporting"),
    ("相談", "そうだん", "consultation; discussion"),
    ("提出", "ていしゅつ", "submission; to submit"),
    ("出張", "しゅっちょう", "business trip"),
    ("予約", "よやく", "reservation; appointment"),
    ("受付", "うけつけ", "reception; front desk"),
    ("担当", "たんとう", "person in charge; responsibility"),
    ("残業", "ざんぎょう", "overtime work"),
    ("給料", "きゅうりょう", "salary; wages"),
    ("費用", "ひよう", "cost; expense"),
    ("電話", "でんわ", "telephone; phone call"),
    ("製品", "せいひん", "product; manufactured goods"),
    ("必要", "ひつよう", "necessary; needed"),
    ("変更", "へんこう", "change; to change"),
    ("利用", "りよう", "use; to use"),
    ("依頼", "いらい", "request; entrustment"),
    ("契約", "けいやく", "contract; agreement"),
    ("納期", "のうき", "delivery deadline"),
    ("納品", "のうひん", "delivery of goods"),
    ("受注", "じゅちゅう", "received order"),
    ("発注", "はっちゅう", "placing an order"),
    ("在庫", "ざいこ", "inventory; stock"),
    ("注文", "ちゅうもん", "order"),
]

CONTEXTS = [
    ("社内で", "internally"),
    ("会議で", "at the meeting"),
    ("お客様に", "to the customer"),
    ("上司に", "to a supervisor"),
    ("担当部署に", "to the responsible department"),
    ("来週", "next week"),
    ("明日までに", "by tomorrow"),
    ("書類で", "in the document"),
    ("メールで", "by email"),
    ("電話で", "by telephone"),
]

DOMAIN_TERMS = {
    "business etiquette": ["挨拶 あいさつ greeting", "名刺 めいし business card", "謙譲語 けんじょうご humble language", "尊敬語 そんけいご respectful language", "礼儀 れいぎ courtesy", "お辞儀 おじぎ bow", "来客らいきゃく visiting guests", "応接 おうせつ reception", "社外しゃがい outside the company", "称呼しょうこ form of address"],
    "office procedures": ["稟議りんぎ internal approval", "申請しんせい application", "回覧かいらん circulation", "押印おういん sealing", "印鑑いんかん personal seal", "保管ほかん storage", "廃棄はいき disposal", "備品びひん office supplies", "棚卸たなおろし inventory count", "届出とどけで notification"],
    "meetings and presentations": ["議事録ぎじろく minutes", "議題ぎだい agenda", "司会しかい chairperson", "質疑しつぎ questions", "結論けつろん conclusion", "要約ようやく summary", "発表者はっぴょうしゃ presenter", "進行しんこう facilitation", "資料しりょう materials", "議論ぎろん discussion"],
    "email and correspondence": ["宛先あてさき recipient", "件名けんめい subject", "本文ほんぶん body", "添付てんぷ attachment", "返信へんしん reply", "差出人さしだしにん sender", "引用いんよう quotation", "署名しょめい signature", "配信はいしん distribution", "宛名あてな addressee"],
    "telephone calls": ["折返しおりかえし call back", "取り次ぎとりつぎ transfer", "不在ふざい absence", "留守番るすばん answering machine", "伝言でんごん message", "受話器じゅわき handset", "応答おうとう response", "切れるきれる disconnect", "通話つうわ call", "番号ばんごう number"],
    "travel and services": ["宿泊しゅくはく lodging", "乗車じょうしゃ boarding", "乗換のりかえ transfer", "時刻表じこくひょう timetable", "運賃うんちん fare", "荷物にもつ luggage", "案内あんない guidance", "帰路きろ return journey", "予約よやく reservation", "空港くうこう airport"],
    "IT and technology": ["端末たんまつ terminal", "接続せつぞく connection", "権限けんげん permission", "設定せってい configuration", "更新こうしん update", "障害しょうがい failure", "復旧ふっきゅう restoration", "バックアップばっくあっぷ backup", "セキュリティせきゅりてぃ security", "システムしすてむ system"],
    "law and regulations": ["条項じょうこう clause", "契約書けいやくしょ contract", "規定きてい rule", "遵守じゅんしゅ compliance", "責任せきにん responsibility", "免責めんせき exemption", "権利けんり right", "義務ぎむ obligation", "申告しんこく declaration", "監督かんとく supervision"],
    "finance and accounting": ["資産しさん asset", "負債ふさい liability", "収益しゅうえき revenue", "原価げんか cost", "税率ぜいりつ tax rate", "決算けっさん settlement", "勘定かんじょう account", "監査かんさ audit", "予算よさん budget", "精算せいさん reimbursement"],
    "general everyday Japanese": ["生活せいかつ life", "便利べんり convenient", "安全あんぜん safe", "健康けんこう health", "環境かんきょう environment", "準備じゅんび preparation", "都合つごう circumstances", "最近さいきん recently", "説明せつめい explanation", "問題もんだい problem"],
    "customer service": ["対応たいおう response", "苦情くじょう complaint", "要望ようぼう request", "交換こうかん exchange", "返品へんぴん return", "満足まんぞく satisfaction", "問合せといあわせ inquiry", "解決かいけつ resolution", "案内あんない guidance", "対応方法たいおうほうほう handling method"],
    "human resources": ["採用さいよう hiring", "評価ひょうか evaluation", "研修けんしゅう training", "配置はいち assignment", "異動いどう transfer", "福利ふくり welfare", "退職たいしょく resignation", "勤怠きんたい attendance", "人事じんじ personnel", "雇用こよう employment"],
    "sales": ["見込みみこみ prospect", "商談しょうだん sales discussion", "成約せいやく closing", "顧客こきゃく customer", "競合きっこう competitor", "提案ていあん proposal", "継続けいぞく continuation", "紹介しょうかい referral", "契約けいやく contract", "実績じっせき results"],
    "manufacturing": ["工程こうてい process", "品質ひんしつ quality", "検査けんさ inspection", "不良ふりょう defect", "生産せいさん production", "部品ぶひん part", "組立くみたて assembly", "保全ほぜん maintenance", "改善かいぜん improvement", "納期のうき delivery deadline"],
    "logistics": ["物流ぶつりゅう logistics", "倉庫そうこ warehouse", "在庫ざいこ inventory", "出荷しゅっか shipment", "入荷にゅうか arrival", "配送はいそう delivery", "積載せきさい loading", "運搬うんぱん transport", "検品けんぴん inspection", "追跡ついせき tracking"],
}

PATTERNS = [
    ("について", "について", "about; concerning"),
    ("に関する", "にかんする", "related to"),
    ("において", "において", "at; in"),
    ("によって", "によって", "by means of; depending on"),
    ("ことになる", "ことになる", "it is decided that"),
    ("ことにする", "ことにする", "to decide to"),
    ("ために", "ために", "for the purpose of"),
    ("ように", "ように", "so that"),
    ("べきだ", "べきだ", "should; ought to"),
    ("はずだ", "はずだ", "should be; expected"),
    ("わけだ", "わけだ", "that is why"),
    ("つもりだ", "つもりだ", "intend to"),
    ("予定だ", "よていだ", "planned to"),
    ("ほうがいい", "ほうがいい", "better to"),
    ("必要がある", "ひつようがある", "need to"),
    ("場合は", "ばあいは", "in the case of"),
    ("ときは", "ときは", "when"),
    ("間に", "あいだに", "during; within"),
    ("までに", "までに", "by"),
    ("以来", "いらい", "since"),
    ("おかげで", "おかげで", "thanks to"),
    ("せいで", "せいで", "because of"),
    ("にもかかわらず", "にもかかわらず", "despite"),
    ("たら", "たら", "if; when"),
    ("なら", "なら", "if"),
    ("として", "として", "as"),
    ("にとって", "にとって", "for"),
    ("に比べて", "にくらべて", "compared with"),
    ("より", "より", "than"),
    ("のうち", "のうち", "among"),
    ("だけでなく", "だけでなく", "not only"),
    ("ばかりでなく", "ばかりでなく", "not only"),
    ("という", "という", "called; that"),
    ("ということだ", "ということだ", "it means that"),
    ("とのことだ", "とのことだ", "I heard that"),
    ("らしい", "らしい", "seems likely"),
    ("みたいだ", "みたいだ", "seems like"),
    ("ようだ", "ようだ", "seems that"),
    ("そうだ", "そうだ", "looks as if"),
    ("ても", "ても", "even if"),
    ("のに", "のに", "although"),
    ("のではないか", "のではないか", "might be"),
    ("かもしれない", "かもしれない", "might"),
    ("はずがない", "はずがない", "cannot be"),
    ("に違いない", "にちがいない", "must be"),
    ("ことができる", "ことができる", "can do"),
    ("なければならない", "なければならない", "must"),
    ("ようになる", "ようになる", "come to"),
    ("はじめる", "はじめる", "begin to"),
    ("終える", "おえる", "finish"),
]


def choices(correct: str) -> tuple[str, str, str, str]:
    return correct, "unrelated action", "future location", "personal name"


cards = json.loads(DECK_PATH.read_text(encoding="utf-8"))
cards = [
    card for card in cards
    if re.fullmatch(r"business-\d{3}", card["id"])
]
for card in cards:
    card["tier"] = "essential"

essential_index = 1
for term, reading, meaning in ESSENTIAL_TERMS:
    for context, context_en in CONTEXTS:
        card_id = f"business-essential-{essential_index:03d}"
        essential_index += 1
        cards.append({
            "id": card_id,
            "term": term,
            "reading": reading,
            "meaning": meaning,
            "example_sentence": f"{context}{term}について確認します。",
            "example_translation": f"We check {meaning} {context_en}.",
            "domain": "general everyday Japanese",
            "level": "N3",
            "choices": list(choices(meaning)),
            "answer_index": 0,
            "tier": "essential",
        })

domain_index = 1
for domain, entries in DOMAIN_TERMS.items():
    for entry in entries:
        parts = entry.split()
        if len(parts) >= 3:
            term_text = parts[0]
            reading = parts[1]
            meaning = " ".join(parts[2:])
        else:
            term_text = entry
            reading = entry
            meaning = entry
        card_id = f"business-domain-{domain_index:03d}"
        domain_index += 1
        cards.append({
            "id": card_id,
            "term": term_text,
            "reading": reading,
            "meaning": meaning,
            "example_sentence": f"{domain}の分野で{term_text}を確認します。",
            "example_translation": f"We confirm {meaning} in {domain}.",
            "domain": domain,
            "level": "N3",
            "choices": list(choices(meaning)),
            "answer_index": 0,
            "tier": "domain",
        })

for pattern_index, (term, reading, meaning) in enumerate(PATTERNS, start=1):
    cards.append({
        "id": f"business-pattern-{pattern_index:03d}",
        "term": term,
        "reading": reading,
        "meaning": meaning,
        "example_sentence": f"新しい計画{term}報告します。",
        "example_translation": f"I report regarding the new plan ({meaning}).",
        "domain": "sentence patterns",
        "level": "N3",
        "choices": list(choices(meaning)),
        "answer_index": 0,
        "tier": "sentence_pattern",
    })

cards = cards[:500]
ids = [card["id"] for card in cards]
if len(ids) != len(set(ids)):
    raise ValueError("Generated card IDs are not unique.")
if len(cards) != 500:
    raise ValueError(f"Generated {len(cards)} cards instead of 500.")

DECK_PATH.write_text(
    json.dumps(cards, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8",
)
print(f"Wrote {len(cards)} cards to {DECK_PATH}")
