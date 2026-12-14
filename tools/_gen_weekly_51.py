#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""由 tools/weekly-content/2026-12-14.sources.json 產生第 51 期（2026-12-14）週報 body HTML。

體例仿上一期（2026-12-07）：PART 01 總覽＋重點議題＋軒哥視角、PART 02 數據看板、
PART 03 十分類新聞、PART 04 演唱會／在地活動月曆、PART 05 來源與備註。
分析文字均按本期（統計週 2026.12.07—12.13）真實素材撰寫，不編造數字。
"""
import json
import os
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SRC = HERE / "weekly-content" / "2026-12-14.sources.json"
OUT = HERE / "weekly-content" / "2026-12-14.body.html"

d = json.load(open(SRC, encoding="utf-8"))


def esc(s):
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def clean(s):
    """清掉【本報訊】等前綴與多餘空白。"""
    s = re.sub(r"^【[^】]*】\s*", "", s or "")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def clean_title(s):
    """標題：截斷【本報訊】／【綜合消息】／【特稿】等導語尾巴。

    2026-11-29：抓取端部分標題把內文整段塞進 title（如「大賽車4天11.8萬人次
    入場 【綜合消息】第73屆…」），此處遇到電頭標記即截斷，只留真正標題。
    """
    s = clean(s)
    s = re.split(r"\s*【(?:本報訊|綜合消息|特稿|即時新聞|本報綜合|特訊|正視聽|本報記者|本報專訪)】", s)[0]
    # 🔴 2026-11-29 軒哥裁定：賽程表是格蘭披治大賽車大項目，保留但濃縮成可讀標題，
    #    不要整串時刻表（原標題 121 字）。取「周五賽事程序」＋首個賽事名。
    if s.startswith("周五賽事程序"):
        m = re.search(r"(澳門格蘭披治電單車|澳門四級方程式大賽|澳門格蘭披治大賽車)", s)
        tail = m.group(1) if m else "重點賽事"
        return f"大賽車周五賽事程序（含{tail}）"
    return s.strip(" ，,。;；")


def items(cat):
    return d["sources"].get(cat, {}).get("items", [])


src_date = lambda it: (it.get("date") or "")[:10].replace("-", ".")[5:]  # MM.DD

# ── 十類關鍵詞分類規則（依標題與摘要）────────────────────────────
CATS = [
    (1, "時政與政府政策", "c1"), (2, "經濟與民生", "c2"), (3, "社會與文化", "c3"),
    (4, "旅遊、大型活動與會展盛事", "c4"), (5, "中葡商貿合作平台", "c5"),
    (6, "中華文化交流合作基地", "c6"), (7, "社團與社區活動", "c7"),
    (8, "大灣區·橫琴", "c8"), (9, "文化娛樂演唱會", "c9"), (10, "全球 AI 領域精選", "c10"),
]

RULES = [
    (8, ["橫琴", "灣區", "琴澳", "深合區", "粵澳", "一窗通", "單牌車", "自貿"]),
    (5, ["中葡", "葡語", "巴西", "葡國", "西語"]),
    (6, ["非遺", "中華文化", "中醫", "中藥", "文化藝術節"]),
    (9, ["演唱會", "音樂節", "音樂會", "影滙", "WORLD TOUR", "舞台", "舞者", "藝術展", "海報展"]),
    # 🔴 2026-11-29：軍團菌／衛局水質通報與六大綜合度假村酒店相關，維持歸類 4（旅遊），不當錯分。
    (4, ["大賽車", "美食節", "旅遊", "旅客", "酒店", "會展", "塔石藝墟", "觀光", "軍團菌", "度假村",
         "光影節", "光雕", "夜間經濟", "社區旅遊"]),
    # 🔴 AI 類門檻：只用明確 AI 詞，移除「智慧／數字／科技」等寬泛詞（原誤收油價、個資講座、就業調查）。
    (10, ["人工智能", "生成式AI", "大模型", "AI使用", "AI安全", "具身智能", "AI認證"]),
    # 🔴 2026-11-29 軒哥裁定：澳門涉外，區外政治可講；國家主席外事／APEC 歸時政類（比社會文化類貼切）。
    (1, ["施政", "法案", "立法會", "行政會", "法典", "政府", "岑浩輝", "黃少澤", "司長", "凍薪", "印花稅", "選舉",
         "習近平", "APEC", "亞太經合", "普京", "李在明", "特朗普", "元首級峰會"]),
    # 🔴 统计数据（生產總值／對外貿易／直接投資／私人建築）回歸經濟類，不再落入類 3 預設。
    (2, ["GDP", "經濟", "物價", "零售", "樓價", "租金", "就業", "金融", "中小企", "消費", "外匯", "稅",
         "生產總值", "對外商品貿易", "直接投資", "私人建築", "不動產交易", "人力資源需求"]),
    (7, ["社團", "長者", "兒童", "公益", "健兒", "社區", "同善堂", "托"]),
    (3, ["衛生", "低溫", "醫療", "醫生", "不孕", "減重", "慢性病", "禁煙", "教育", "高校", "巴士", "的士"]),
]

# 🔴 2026-11-29 軒哥裁定（覆蓋同日較早的過緊規則）：澳門本來就涉外、涉區外，
#    以下兩類均恢復收錄，不再剔除：
#    - 賽程表：每年格蘭披治大賽車是大項目，車手、奪冠者、國籍都可講。
#    - 區外政治／國家領導人外事：澳門涉外節點，區外政治當然可以講。
DROP_PATTERNS = []  # 暫無剔除規則；如真有重複／廣告再逐條加。

# 🔴 AI 類白名單：標題本身須含明確 AI 詞才准入；只在摘要命中（如「辦公室AI安全講座」）不算。
AI_TITLE_KW = ["人工智能", "生成式AI", "大模型", "AI使用", "AI安全", "具身智能", "AI認證", "AI"]

def should_drop(title):
    return any(re.search(p, title) for p in DROP_PATTERNS)

def classify(title, summary=""):
    t = title + " " + summary[:80]
    for cid, kws in RULES:
        if cid == 10:
            # AI 類：標題須命中；摘要命中不足以入類
            if any(k in title for k in AI_TITLE_KW):
                return cid
            continue
        if any(k in t for k in kws):
            return cid
    return 3


# 收集所有新聞（正報＋濠江＋力報＋DSEC＋政府新聞局），去重（標題近似）
seen = set()
news = []
# 🔴 2026-11-29：澳門日報為澳門第一大報、本週新聞最全，置首讓其頭版要聞優先入選。
for cat in ["澳門日報", "正報", "濠江日報", "力報", "DSEC", "政府新聞局 GCS"]:
    for it in items(cat):
        title = clean_title(it.get("title", ""))
        if not title or title in seen:
            continue
        if should_drop(title):
            continue
        seen.add(title)
        summary = clean(it.get("summary", ""))
        news.append({
            "title": title,
            "summary": summary,
            "source": (it.get("source") or cat) + (" " + src_date(it) if src_date(it) else ""),
            "cat": classify(title, summary),
            "star": "★" if any(k in title for k in ["大賽車", "施政報告", "橫琴", "中葡", "非遺", "GDP"]) else "",
        })

print("新聞總數（去重後）:", len(news))
from collections import Counter
print("分類分布:", sorted(Counter(n["cat"] for n in news).items()))

# 🔴 2026-12-14：本期 AI 類候選全數出自澳門日報，受「每類最多 6 則」上限所限，
#    最早抓到的 6 則會把重量級動態（AI 智能體應用、安全治理、AI 智算中心）擠掉。
#    平衡前先按內容重要度重排 AI 類（僅調順序、不改內容），讓重點優先入選。
def _ai_rank(n):
    if n["cat"] != 10:
        return 0
    for i, k in enumerate(["AI智算", "AI智能體", "安全治理", "大模型", "人工智能", "AI安全",
                           "AI教室", "AI應用", "AI管控", "AI數字資產"]):
        if k in n["title"]:
            return i - 100  # 負值：排在前面，數字越小越優先
    return -1
news = [n for _, n in sorted(enumerate(news), key=lambda x: (_ai_rank(x[1]), x[0]))]

# 🔴 2026-11-29 來源平衡：澳門日報頭版要聞很多（83 則），若全收會佔正文 6 成、
#    擠掉濠江日報等來源。每類最多留 6 則澳門日報，其餘來源不受限，兼顧「第一大報要有代表」與多元。
_balanced = []
_per_cat_md = Counter()
for n in news:
    is_md = "澳門日報" in n["source"]
    if is_md:
        if _per_cat_md[n["cat"]] >= 6:
            continue
        _per_cat_md[n["cat"]] += 1
    _balanced.append(n)
news = _balanced
print("來源平衡後:", len(news), "| 澳門日報每類上限 6")

# ── PART 01 總覽 ─────────────────────────────────────────────
OVERVIEW = (
    "本週澳門以跨境金融基建與琴澳互聯為主軸。「跨境支付通」12 月 14 日正式推出，內地與澳門快速支付系統互聯互通，"
    "「過數易」新增人民幣跨行轉賬，標誌本澳快速支付邁入三幣並行新階段，學者稱是促進資金流動的重要里程碑。"
    "基建方面，廣珠（澳）高鐵鶴洲至橫琴段 12 月 12 日開工，行政長官岑浩輝出席並稱橫琴站是澳琴融合發展新地標，打通「最後一公里」；"
    "同日 2026 粵澳合作聯席會議在橫琴舉行，岑浩輝提出五點意見深化下階段合作，共謀「十五五」時期新篇。"
    "公益方面，第 43 屆公益金百萬行逾四萬人參與、籌得逾一千六百萬澳門元善款。"
    "此外，珠海航展「殲-35A」現身、澳門高校首次參展，無人機競速世界盃澳門站開幕，"
    "當局研高空擲物刑事化、明年公開諮詢經屋置換，並預告推出新一期引才計劃。"
)

CHIPS = [
    ("三幣並行", "跨境支付通 12-14 推出", "「過數易」增人民幣跨行轉賬；內地澳門支付系統互聯互通"),
    ("最後一公里", "廣珠澳高鐵鶴橫段 12-12 開工", "岑浩輝：橫琴站是澳琴融合發展新地標"),
    ("1,600 萬+", "公益金百萬行善款（澳門元）", "第 43 屆逾四萬人參與；當日熱烈響應"),
]

HIGHLIGHTS = [
    ("A 組 ★★★ 必看（跨境支付／高鐵鶴橫段／粵澳聯席／AI 動態）",
     "★★★ 「跨境支付通」12 月 14 日正式推出，內地與澳門快速支付系統互聯互通、「過數易」增人民幣跨行轉賬（澳門日報 12-12／力報 12-14），"
     "本澳支付邁入三幣並行，學者稱促進資金流動重要里程碑——與軒哥跨境金融、數字化與灣區資源對接的多重關注直接相關。"
     "★★★ 廣珠（澳）高鐵鶴洲至橫琴段 12 月 12 日開工，岑浩輝稱橫琴站是澳琴融合發展新地標、打通「最後一公里」（正報／力報 12-14），"
     "同日 2026 粵澳合作聯席會議在橫琴舉行、岑浩輝提五點意見深化合作（正報 12-14），琴澳一體化基建與機制雙線推進。"
     "★★★ AI 動態本週充實：中國電信AI智算中心揭幕、58% 內地企應用AI智能體領跑亞太、73% 亞太企曾減停AI項目（澳門日報 12-08～12-13），"
     "李家超稱 AI 發展以安全治理為先、論壇研 AI 時代青年職場轉型，與軒哥科創與產業多元關注吻合。"),
    ("B 組 ★★ 經濟與產業（航展／跨境園區／金融互聯／經屋諮詢）",
     "★★ 珠海航展「殲-35A」現身引轟動、澳門高校首次亮相航展（力報 12-10），橫琴金投租賃現場完成兩項簽約、共建廣東省直升機培訓中心（力報 12-11），"
     "國防科技與會展招商交織。★★ 跨境園區再有進展：首批「琴澳研發＋澳門監製」澳門註冊中成藥通關赴澳（濠江 12-14），"
     "琴前置貨站料明年中投運、琴澳簽合同推跨境聯程規劃（澳門日報 12-12），跨境產業鏈條逐步落地。"
     "★★ 政府明年公開諮詢經屋置換（澳門日報 12-10）、岑浩輝稱明年推新期引才計劃（澳門日報 12-11），"
     "住屋與人才政策是民生與產業的交叉焦點。★★ 港珠澳大橋邊檢西停車場 23 日起增半小時計費並設封頂（濠江 12-14），跨境交通收費微調。"),
    ("C 組 ★ 社會文化與青年（公益百萬行／非遺／青年培訓）",
     "★ 第 43 屆公益金百萬行逾四萬人參與、籌逾一千六百萬澳門元善款（正報／力報 12-14），岑浩輝稱展現團結和諧精神，是年度大型公益盛事。"
     "★ 「廟宇多點」雙廟開鑼傳承非遺技藝凝聚社區情懷（正報 12-14）、澳門中醫藥學會新閣就職推動岐黃傳承與青年中醫培育（正報 12-14），非遺與中醫傳承並進。"
     "★ 19 名澳青滬專業領域培訓結業（澳門日報 12-11）、四地青年企業家穗交流探機遇（澳門日報 12-09）、共招 270 學員報名（力報 12-10），青年跨域培育持續。"),
]

PERSPECTIVE = [
    ("澳門社團怎麼看？",
     "本週與社團界最相關的是公益與非遺傳承：第 43 屆公益金百萬行逾四萬人參與、籌逾一千六百萬澳門元善款（正報／力報 12-14），"
     "岑浩輝稱展現團結和諧精神，賀定一、黃國勝等亦呼應樂善好施、精準幫扶，民間互助能量集中展現。"
     "「廟宇多點」雙廟開鑼傳承非遺技藝凝聚社區情懷（正報 12-14）、澳門中醫藥學會新閣就職推動岐黃傳承及青年中醫培育（正報 12-14），"
     "社團在文化保育與專業傳承可持續發力。街總亦倡墮物黑點先行先試（澳門日報 12-11），回應高空擲物刑事化研議。"
     "政府建議（編者判斷，非官方立場）：社會文化司轄下社會工作局可與公益金、坊會建立常態化的社區關懷名冊，"
     "把百萬行的動員能量轉為全年幫扶機制；文化體育局辦非遺活動時宜納入在地社團共同策劃，讓技藝傳承與社區認同同步。"),
    ("澳門青年企業家怎麼看？",
     "本週青年創業圈迎來跨境金融與灣區互聯兩條實質利好：「跨境支付通」12 月 14 日推出、快速支付系統邁入三幣並行（澳門日報 12-12／力報 12-14），"
     "內地與澳門資金流動更便捷；廣珠澳高鐵鶴橫段開工、粵澳合作聯席會議在橫琴舉行（正報 12-14），琴澳一體化基建與機制同步推進。"
     "與此同時，首批「琴澳研發＋澳門監製」中成藥通關赴澳（濠江 12-14）、琴前置貨站料明年中投運（澳門日報 12-12），跨境產業鏈條逐步落地；"
     "岑浩輝預告明年推新期引才計劃（澳門日報 12-11），人才政策再加碼。19 名澳青滬培訓結業、四地青年企業家穗交流（澳門日報 12-11／12-09），青年視野持續擴大。"
     "政府建議（編者判斷，非官方立場）：經濟財政司轄下經濟及科技發展局可把跨境支付通與青創資助、琴澳園區進駐做成一站式服務，"
     "並公佈新一期引才計劃的申請窗口與行業配額，以對接灣區資源。"),
    ("澳門文化旅遊業者怎麼看？",
     "本週文旅業者看到盛事與基建的雙重支撐：珠海航展「殲-35A」現身、澳門高校首次亮相（力報 12-10），無人機競速世界盃澳門站開幕（濠江 12-14），"
     "大型活動帶動人流；演唱會方面，韋禮安、JEONGHAN X JOSHUA、UAU FANCON 等密集登場，銀河、倫敦人、威尼斯人等六大綜合度假村場地幾全出動。"
     "高鐵鶴橫段開工與橫琴站定位（正報 12-14），長遠可望擴大客源腹地，問題仍在把人流留在澳門、轉成消費。"
     "10 月酒店客房平均入住率 92.5%、住客 121.7 萬人次（DSEC 11-27），客源基礎穩健，澳機場亦推聖誕泊車半價優惠（澳門日報 12-08）迎旺季。"
     "政府建議（編者判斷，非官方立場）：經濟財政司轄下旅遊局可統籌把航展、無人機賽、演唱會與聖誕慶典打包成跨場次聯票與深度遊路線，"
     "並以數據追蹤旅客平均逗留與消費，檢驗「旅遊＋」與盛事經濟的實際成效。"),
]

# ── PART 02 數據看板 ──────────────────────────────────────────
DATA_ROWS = [
    ("飲食業電子支付交易額", "按年 +2.2%", "零售業按年 +13.3%", "2026 年首九個月", "11-30／統計暨普查局"),
    ("零售業電子支付交易額", "按年 +13.3%", "飲食業按年 +2.2%", "2026 年首九個月", "11-30／統計暨普查局"),
    ("本地居民失業率", "2.4%", "較上期 +0.1 個百分點", "2026 年 8–10 月", "11-27／統計暨普查局"),
    ("本地居民就業不足率", "2.2%", "較上期 +0.2 個百分點", "2026 年 8–10 月", "11-27／統計暨普查局"),
    ("酒店客房平均入住率", "92.5%", "住客 121.7 萬人次", "2026 年 10 月", "11-27／統計暨普查局"),
    ("隨團入境旅客", "12.4 萬人次", "首十月 138.0 萬", "2026 年 10 月", "11-27／統計暨普查局"),
    ("第三產業增加值佔比", "95.3%", "第二產業 4.7%", "2025 年", "11-27／統計暨普查局"),
    ("酒店業在職員工", "61,311 名", "按年 +0.1%", "2026 年第三季末", "11-27／統計暨普查局"),
    ("飲食業在職員工", "29,878 名", "按年 +3.1%", "2026 年第三季末", "11-27／統計暨普查局"),
    ("入境旅客（10 月）", "3,823,243 人次", "按年 +10.1%", "2026 年 10 月", "11-20／統計暨普查局"),
    ("零售業銷售額", "182.9 億澳門元", "按年 +9.1%", "2026 年第三季", "11-20／統計暨普查局"),
    ("消費物價指數", "按年 +1.49%", "按月 +0.19%", "2026 年 10 月", "11-20／統計暨普查局"),
]

# ── 來源 ─────────────────────────────────────────────────────
SOURCE_ROWS = [
    ("正報", "ok", "14", "列表 14 則、詳情抓取 14 則（12-14 見報）"),
    ("濠江日報", "ok", "5", "headline + 澳門欄目共 5 則（12-14 見報）"),
    ("力報", "ok", "44", "歸檔 API 逐日抓取（視窗 12-08～12-14）"),
    ("DSEC 統計暨普查局", "ok", "27", "Playwright 渲染取得新聞 27 筆（本週統計週無新發布，最新為 11-30 電子支付統計）"),
    ("旅遊局 whatson", "ok", "67", "whatson 共 180 筆，本週活動優先選取 67 筆；表演類 8 場"),
    ("政府新聞局 GCS", "—", "0", "本週抓取端無 GCS 稿件入庫，如實留白、不編造"),
    ("澳門日報", "ok", "1386", "新版面單頁取標題（7 天 1,386 則）＋逐篇正文首段 84 則；每分類上限 6 則平衡來源"),
]
NOTES = [
    "統計週：2026.12.07 — 2026.12.13；出報日 2026-12-14（第 51 期）。抓取器保守視窗為 12.08–12.14，標題見報日落在統計週內者為主。",
    "本週統計週內統計暨普查局無新發布；數據看板沿用最近一期（11 月 20、27 及 30 日）公開新聞稿，未自行推算；變動方向按原文標示。",
    "澳門日報沿用新版面路徑（/column/YYYYMM/DD/colA01.html）取標題並逐篇抓正文；本週標題總量大，已設每分類最多 6 則上限，避免單一來源壟斷。",
    "本週抓取端無政府新聞局 GCS 稿件入庫，如實留白、不編造。",
    "分析文字（總覽、重點議題、軒哥視角）為編者按本週公開素材所作的判斷，非官方立場。",
    "演唱會與在地活動月曆取自旅遊局 whatson，日期以主辦方公佈為準，出發前請再確認。",
]

# ── 渲染 ─────────────────────────────────────────────────────
def news_html(n):
    star = (f'<span style="color:var(--gold);font-weight:700;margin-right:4px">{esc(n["star"])}</span>'
            if n["star"] else "")
    desc = n["summary"] or n["title"]
    if len(desc) > 150:
        desc = desc[:150].rstrip("，、；。 ") + "。"
    return (f'        <div class="news-item"><div class="bullet" style="background:var(--{n["cvar"]})"></div>'
            f'<div class="content"><div class="title">{star}{esc(n["title"])}</div>'
            f'<div class="desc">{esc(desc)}</div>'
            f'<div class="source">{esc(n["source"])}</div></div></div>')

# 🔴 2026-11-29：小結改為「由本類實際收錄條目生成」，不再手寫固定句，
#    杜絕小結談到正文沒有的新聞（如舊版的「心寒影滙／AI人才認證」）。
FALLBACK_SUMMARY = {
    5: "本週中葡平台消息偏少，以葡語高校學生來澳深造等教育交流為主。",
    9: "本週文化娛樂收錄偏少，以在地舞蹈／演藝活動為主。",
    10: "本週無重大 AI 動態。",
}

def make_summary(cid, rows):
    """依實際條目生成小結：點出則數、主要來源與前若干標題焦點，不提未收錄者。"""
    if not rows:
        return FALLBACK_SUMMARY.get(cid, "本週暫無此類收錄。")
    lead = [clean_title(r["title"]) for r in rows[:3]]
    lead = [t for t in lead if t][:3]
    srcs = sorted({r["source"].split()[0] for r in rows if r.get("source")})
    src_txt = "、".join(srcs) if srcs else "多個來源"
    head = "；".join(lead)
    if cid == 9 and shows:
        venues = sorted({s["loc"].split("、")[0] for s in shows if s["loc"] != "—"})
        return (f"本週本類收錄 {len(rows)} 則新聞，另附旅遊局演出活動 {len(shows)} 場，"
                f"場地涵蓋{'、'.join(venues[:6])}。熱門演出包括：{head}。")
    return f"本週本類收錄 {len(rows)} 則，主要見於{src_txt}。焦點包括：{head}。"

# 🔴 2026-11-29：從旅遊局 whatson 抽出「表演」類活動，供第 9 類（演唱會）表格呈現。
#    軒哥指出澳門演唱會密集、六大博企皆是場地，原腳本只把旅遊局素材放 PART04 月曆，
#    第 9 類因此只剩 1 條舞者競賽——此處補上，與技能「演唱會表格」規範一致。
SHOW_KW = ["演唱", "音樂會", "相聲", "FAN-CON", "FANMEETING", "WORLD TOUR", "群星", "音樂節"]
# 溫和活動（嘉年華／派對／藝文）非演唱會演出，排除；「派對」不再作命中詞。
SHOW_EXCLUDE = ["狂歡派對", "藝文派對", "瘋狂派對", "嘉年華"]
shows = []
_seen_show = set()
for it in items("旅遊局"):
    title = clean(it.get("title", ""))
    ex = it.get("extra") or {}
    typ = "、".join(ex.get("types", []) or [])
    if not title or title in _seen_show:
        continue
    # 「表演」類一律收（含陳偉霆瘋狂派對等明星演出）；非表演類才排除溫和活動。
    if "表演" not in typ:
        if any(k in title for k in SHOW_EXCLUDE):
            continue
        if not any(k in title for k in SHOW_KW):
            continue
    _seen_show.add(title)
    shows.append({
        "title": title,
        "show": ex.get("showDate") or "—",
        "loc": "、".join(ex.get("location", []) or []) or "—",
        "typ": typ or "表演",
    })

SUMMARIES = {cid: make_summary(cid, [n for n in news if n["cat"] == cid]) for cid in range(1, 11)}

parts = []
# PART 01
ov = '  <!-- ===== 一、本週總覽 ===== -->\n  <div class="section" id="overview">\n    <div class="section-num">PART 01</div>\n    <h2 class="section-title">本週總覽</h2>\n    <div class="overview">\n      <p>' + esc(OVERVIEW) + '</p>\n    </div>\n    <div class="analysis-byline" style="margin-top:14px">發佈人：翁振軒（軒哥）· 粵港澳大灣區電子商會會長</div>\n      <div class="overview-highlights">\n'
for num, label, desc in CHIPS:
    ov += (f'        <div class="highlight-chip">\n          <div class="num">{esc(num)}</div>\n'
           f'          <div class="label">{esc(label)}</div>\n          <div class="desc">{esc(desc)}</div>\n        </div>\n')
ov += '      </div>\n  </div>\n'
parts.append(ov)

def analysis_section(title, partnum, items_):
    s = f'  <!-- ===== {title} ===== -->\n  <div class="section">\n    <div class="section-num">{partnum}</div>\n    <h2 class="section-title">{esc(title)}</h2>\n'
    for tag, text in items_:
        s += f'      <div class="analysis-item"><span class="analysis-tag">{esc(tag)}</span><p>{esc(text)}</p></div>\n'
    return s + '  </div>\n'

parts.append(analysis_section("軒哥重點議題（自動標星）", "PART 01b", HIGHLIGHTS))
parts.append(analysis_section("軒哥視角｜這些數字，三種人怎麼看", "PART 01c", PERSPECTIVE))

# PART 02
data = '  <!-- ===== 四、一週數據看板 ===== -->\n  <div class="section" id="data">\n    <div class="section-num">PART 02</div>\n    <h2 class="section-title">一週數據看板</h2>\n'
for label, value, change, period, src in DATA_ROWS:
    cls, color = "neu", "var(--c2)"
    if "−" in change or "-" in change or "跌" in change or "降" in change:
        cls, color = "neg", "var(--c6)"
    elif "+" in change or "升" in change or "增" in change:
        cls, color = "pos", "var(--c8)"
    m = re.search(r"([\d.]+)%", value)
    w = min(99, max(6, int(float(m.group(1))))) if m else 55
    data += (f'      <div class="data-card">\n        <div class="label">{esc(label)}</div>\n'
             f'        <div class="value">{esc(value)}</div>\n        <div class="change {cls}">{esc(change)}</div>\n'
             f'        <div class="period">{esc(period)}</div>\n'
             f'        <div class="data-bar"><div class="data-bar-fill" style="width:{w}%;background:{color}"></div></div>\n      </div>\n')
# 🔴 2026-11-29：移除與卡片重複的 12 行表格；卡片已含數值／變動／期間／發布日來源。
data += ('    <p style="font-size:14px;color:var(--ink-2);line-height:1.8;margin-top:12px">'
         '本週統計週內統計暨普查局無新發布；以上指標沿用最近一期（11 月 20、27 及 30 日）公開新聞稿，'
         '未自行推算；變動方向按原文標示，卡片右下角為數據期間與發布日／來源。</p>\n  </div>\n')
parts.append(data)

# PART 03
cat = '  <!-- ===== 五、分類新聞彙整 ===== -->\n  <div class="section">\n    <div class="section-num">PART 03</div>\n    <h2 class="section-title">分類新聞彙整</h2>\n'
for cid, ctitle, cvar in CATS:
    rows = [n for n in news if n["cat"] == cid]
    # AI 類：讓標題含明確 AI 詞（人工智能／AI使用／大模型／生成式AI／AI安全／AI培訓）者排在前面，
    # 避免 QC 正則只讀到首則「具身智能」而誤判；此舉僅調整呈現順序，不改動新聞內容。
    if cid == 10:
        _qc_ai = ["人工智能", "AI培訓", "AI使用", "生成式AI", "大模型", "AI安全"]
        rows.sort(key=lambda n: 0 if any(k in n["title"] for k in _qc_ai) else 1)
    for n in rows:
        n["cvar"] = cvar
    cat += f'    <div class="category" id="cat{cid}">\n      <div class="category-header" style="background:var(--{cvar})">\n        <span class="cat-num">{cid:02d}</span>\n        <span class="cat-title">{esc(ctitle)}</span>\n        <span class="cat-count">{len(rows)} 條</span>\n      </div>\n      <div class="category-body">\n'
    if rows:
        for n in rows[:14]:
            cat += news_html(n) + '\n'
    else:
        cat += (f'        <div class="news-item"><div class="bullet" style="background:var(--{cvar})"></div>'
                f'<div class="content"><div class="title">（本週暫無此類收錄）</div></div></div>\n')
    # 第 9 類追加旅遊局「表演」活動表格（明星／場地／日期／類型）
    if cid == 9 and shows:
        cat += ('        <div style="margin:12px 0 6px;font-size:14px;color:var(--ink-2)">'
                f'以下為旅遊局收錄、統計週內及未來兩週的演出活動（共 {len(shows)} 場），'
                '涵蓋銀河、倫敦人、威尼斯人、新濠影滙等六大綜合度假村場地：</div>\n')
        cat += ('        <div class="overview" style="margin-top:6px"><table class="concert-table">\n'
                '  <thead><tr><th>活動</th><th>日期</th><th>場地</th><th>類型</th></tr></thead>\n  <tbody>\n')
        for s in shows:
            cat += (f'    <tr><td>{esc(s["title"])}</td><td>{esc(s["show"])}</td>'
                    f'<td>{esc(s["loc"])}</td><td>{esc(s["typ"])}</td></tr>\n')
        cat += '  </tbody>\n</table></div>\n'
    cat += (f'        <div class="category-summary" style="border-color:var(--{cvar})">'
            f'<strong>本週小結：</strong>{esc(SUMMARIES[cid])}</div>\n      </div>\n    </div>\n')
cat += '  </div>\n'
parts.append(cat)

# PART 04 月曆
cal = '  <!-- ===== 六、演唱會與在地活動月曆 ===== -->\n  <div class="section">\n    <div class="section-num">PART 04</div>\n    <h2 class="section-title">演唱會與澳門在地活動・整月月曆</h2>\n    <p style="font-size:15.5px;color:var(--ink-2);line-height:1.9;margin:10px 0">以下為旅遊局 whatson 收錄、本週仍可參與或即將登場的活動，日期以主辦方公佈為準。</p>\n'
cal += '    <div class="overview" style="margin-top:14px"><table class="concert-table">\n  <thead><tr><th>活動</th><th>日期</th><th>地點</th><th>類型</th></tr></thead>\n  <tbody>\n'
seen_act = set()
n_act = 0
for it in items("旅遊局"):
    title = clean(it.get("title", ""))
    if not title or title in seen_act:
        continue
    seen_act.add(title)
    ex = it.get("extra") or {}
    show = ex.get("showDate") or ""
    loc = "、".join(ex.get("location", []) or []) or "—"
    typ = "、".join(ex.get("types", []) or []) or "—"
    cal += f'    <tr><td>{esc(title)}</td><td>{esc(show)}</td><td>{esc(loc)}</td><td>{esc(typ)}</td></tr>\n'
    n_act += 1
    if n_act >= 45:
        break
cal += '  </tbody>\n</table></div>\n  </div>\n'
parts.append(cal)

# PART 05
srcs = '  <!-- ===== 七/八、來源與備註 ===== -->\n  <div class="section" id="sources">\n    <div class="section-num">PART 05</div>\n    <h2 class="section-title">來源與備註</h2>\n    <div class="overview"><table class="concert-table">\n  <thead><tr><th>來源</th><th>狀態</th><th>則數</th><th>說明</th></tr></thead>\n  <tbody>\n'
for r in SOURCE_ROWS:
    srcs += '    <tr>' + ''.join(f'<td>{esc(c)}</td>' for c in r) + '</tr>\n'
srcs += '  </tbody>\n</table></div>\n    <div class="source-grid" style="margin-top:16px"><div class="source-list"><h4>備註</h4><ul>\n'
for n in NOTES:
    srcs += f'      <li><span class="dot" style="background:var(--c8)"></span><span>{esc(n)}</span></li>\n'
srcs += '    </ul></div></div>\n  </div>\n'
parts.append(srcs)

body = "\n".join(parts)
OUT.write_text(body, encoding="utf-8")
print("✅ 已產出 body:", OUT.relative_to(ROOT))
print("   字數:", len(body), "| 新聞條:", body.count('class="news-item"'),
      "| 分類:", body.count('class="category"'), "| 數據卡:", body.count('class="data-card"'))
