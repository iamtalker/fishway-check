"""work/의 원자료로 data/를 만든다."""
import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

from classify import RULES, problems

ROOT = Path(__file__).parent
NOTE = '개보수 전 운영상태 및 문제점'


def read(name):
    with open(ROOT / 'work' / name, encoding='cp949', newline='') as f:
        return list(csv.DictReader(f))


def degrees(r, w):
    return sum(float(r[f'어도 위치정보({w}-{u})'].strip() or 0) / k for u, k in (('도', 1), ('분', 60), ('초', 3600)))


def doubtful(rows):
    """우리나라 밖이거나 같은 시군 어도들의 가운데에서 45 km 넘게 떨어진 좌표는 잘못 적힌 것으로 본다."""
    ok = lambda p: 33 < p[0] < 38.7 and 124.5 < p[1] < 131
    pos = [(degrees(r, '위도'), degrees(r, '경도')) for r in rows]
    group = defaultdict(list)
    for r, p in zip(rows, pos):
        if ok(p):
            group[r['어도 위치 광역지방자치단체'], r['어도 위치 기초지방자치단체']].append(p)
    out = []
    for r, p in zip(rows, pos):
        g = group.get((r['어도 위치 광역지방자치단체'], r['어도 위치 기초지방자치단체']))
        bad = not ok(p) or math.hypot((p[0] - median(x for x, _ in g)) * 111, (p[1] - median(y for _, y in g)) * 89) > 45
        out.append(None if bad else p)
    return out


def main():
    ways, fixes = read('15106094.raw'), read('15148483.raw')
    pos = doubtful(ways)
    rows = [[r['어도 명칭'].strip(), r['어도가 위치한 하천(하위)'].strip(), r['어도 위치'].strip(), r['어도 관리기관'].strip(),
             r['세부 형식명'].strip(), r['어도 위치 광역지방자치단체'].strip(), r['어도 위치 기초지방자치단체'].strip(),
             round(p[0], 5) if p else 0, round(p[1], 5) if p else 0] for r, p in zip(ways, pos)]
    rows.sort(key=lambda r: (r[5], r[6], r[1], r[0]))
    (ROOT / 'data/fishways.json').write_text(json.dumps(rows, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')

    coded = [(r, problems(r[NOTE])) for r in fixes]
    with open(ROOT / 'data/notes.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['어도 명', '개보수 년도', '하천명', NOTE, *RULES])
        for r, p in coded:
            w.writerow([r['어도 명'], r['개보수 년도'], r['하천명'], ' '.join(r[NOTE].split()), *('' if p is None else int(k in p) for k in RULES)])
    told = [p for _, p in coded if p is not None]
    count = Counter(k for p in told for k in p)
    summary = {
        '어도': len(rows), '좌표 의심': sum(p is None for p in pos), '개보수': len(fixes), '문제점이 적힌 기록': len(told),
        '첫해': min(r['개보수 년도'] for r in fixes), '마지막 해': max(r['개보수 년도'] for r in fixes),
        '문제': dict(count.most_common()), '턱이나 쌓임': sum(bool(p & {'입구 턱', '출구 턱', '흙과 자갈이 쌓임'}) for p in told),
    }
    (ROOT / 'data/summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False)); print(sorted(Counter(r[5] for r in rows).items()), len({(r[5], r[6]) for r in rows}))


if __name__ == '__main__':
    main()
