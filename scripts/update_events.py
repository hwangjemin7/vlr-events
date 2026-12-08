"""VLR.gg 대회 목록을 읽어 events.json에 새 대회를 추가합니다."""
import json, re, sys, urllib.request
from bs4 import BeautifulSoup

BASE = "https://www.vlr.gg"
HEADERS = {"User-Agent": "Mozilla/5.0 (personal hobby project; once a day)"}
MONTHS = {m: i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}

WORDS = [("Valorant Champions", "챔피언스"), ("Valorant Masters", "마스터스"),
         ("Champions Tour", "VCT"), ("Game Changers", "게임 체인저스"),
         ("Kickoff", "킥오프"), ("Stage", "스테이지"), ("Qualifier", "예선"),
         ("Playoffs", "플레이오프"), ("Open", "오픈"), ("Final", "결승"),
         ("Pacific", "퍼시픽"), ("Americas", "아메리카"), ("China", "중국"),
         ("Championship", "챔피언십"), ("Threshold", "스레숄드")]


def get(url):
    req = urllib.request.Request(url, headers=HEADERS)
    return urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")


def iso(text):
    m = re.match(r"([A-Z][a-z]{2}) (\d{1,2}), (\d{4})", text)
    return "%s-%02d-%02d" % (m.group(3), MONTHS[m.group(1)], int(m.group(2)))


def region(name):
    n = name.lower()
    for key, val in [("game changers", "게임 체인저스"), ("pacific", "퍼시픽"), ("china", "중국"),
                     ("americas", "아메리카"), ("emea", "EMEA"), ("champions 20", "국제"),
                     ("masters", "국제")]:
        if key in n:
            return val
    return "기타"


def korean(name):
    out = name
    for en, ko in WORDS:
        out = out.replace(en, ko)
    return out


def event_info(eid, slug):
    html = get("%s/event/%s/%s" % (BASE, eid, slug))
    soup = BeautifulSoup(html, "html.parser")
    title = soup.find("h1")
    name = title.get_text(" ", strip=True) if title else slug.replace("-", " ").title()
    text = soup.get_text(" ", strip=True)
    m = re.search(r"Dates\s+([A-Z][a-z]{2} \d{1,2}, \d{4})(?:\s*[-–]\s*([A-Z][a-z]{2} \d{1,2}, \d{4}))?", text)
    if not m:
        return None
    start = iso(m.group(1))
    end = iso(m.group(2)) if m.group(2) else start
    return [korean(name), name, region(name), start, end, int(eid)]


def main():
    path = "events.json"
    events = json.load(open(path, encoding="utf-8"))
    known = {e[5] for e in events if e[5]}
    soup = BeautifulSoup(get(BASE + "/events"), "html.parser")
    found = {}
    for a in soup.find_all("a", href=True):
        m = re.match(r"^/event/(\d+)/([^/?#]+)$", a["href"])
        if m:
            found[int(m.group(1))] = m.group(2)
    if not found:
        print("대회를 하나도 찾지 못했습니다. 기존 목록을 그대로 둡니다.")
        sys.exit(0)
    added = 0
    for eid, slug in found.items():
        if eid in known:
            continue
        try:
            info = event_info(eid, slug)
        except Exception as err:
            print("건너뜀", eid, err)
            continue
        if info:
            events.append(info)
            added += 1
            print("추가:", info[1])
    if added:
        json.dump(events, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print("새 대회 %d개" % added)


if __name__ == "__main__":
    main()
