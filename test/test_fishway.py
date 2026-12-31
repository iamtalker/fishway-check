import csv
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from classify import RULES, problems


class Fishway(unittest.TestCase):
    def setUp(self):
        self.s = json.loads((ROOT / 'data/summary.json').read_text(encoding='utf-8'))
        with open(ROOT / 'data/notes.csv', encoding='utf-8-sig', newline='') as f:
            self.notes = list(csv.DictReader(f))

    def test_labels(self):
        cases = {
            '어도 개보수 필요': None, '': None,
            '입구부 단차로 어류이동이 제한적': {'입구 턱'},
            '낙차는 입구 35cm, 출구 25cm, 내부 40cm 로 높으며, 토사가 퇴적되어 있음.': {'입구 턱', '출구 턱', '흙과 자갈이 쌓임'},
            '낙차는 입구, 출구, 내부 모두 10~20cm이며, 경사도는 양호한 상태임.': set(),
            '출구와 내부의 낙차는 10~20cm 로 양호하나 입구의 낙차는 50cm 로 높아': {'입구 턱'},
            '어도 출구가 각낙으로 막혀 있어 어도 내로 물이 흐르지 않는 상태임': {'판으로 막아 둠', '물이 흐르지 않음'},
            '각낙판 설치 불가능한 보 형태': set(),
            '출구가 막힘이 없어 어도 내로 물이 잘 흐르고 있음.': set(),
        }
        for text, want in cases.items():
            self.assertEqual(problems(text), want, text)

    def test_saved_labels_and_counts(self):
        count = dict.fromkeys(RULES, 0)
        told = 0
        for r in self.notes:
            p = problems(r['개보수 전 운영상태 및 문제점'])
            told += p is not None
            for k in RULES:
                self.assertEqual(r[k], '' if p is None else str(int(k in p)))
                count[k] += p is not None and k in p
        self.assertEqual((len(self.notes), told, count), (self.s['개보수'], self.s['문제점이 적힌 기록'], self.s['문제'] | {}))

    def test_readme_numbers(self):
        text = (ROOT / 'README.md').read_text(encoding='utf-8')
        n = self.s['문제점이 적힌 기록']
        rows = [(int(a), int(b)) for a, b in re.findall(r'\| (\d+) \| (\d+)% \|', text)]
        self.assertEqual(rows, [(v, round(v / n * 100)) for v in self.s['문제'].values()])
        self.assertIn(f"{n}건 중 {self.s['턱이나 쌓임']}건({self.s['턱이나 쌓임'] / n:.0%})", text)
        self.assertIn(f"{self.s['어도']:,}개", text)

    def test_two_periods(self):
        text = [(ROOT / f).read_text(encoding='utf-8') for f in ('README.md', 'index.html')]
        for a, b in ((2014, 2020), (2021, 2025)):
            s = [r for r in self.notes if r['입구 턱'] != '' and a <= int(r['개보수 년도']) <= b]
            steep = sum(r['비탈이 가파름'] == '1' for r in s)
            step = sum('1' in (r['입구 턱'], r['출구 턱'], r['흙과 자갈이 쌓임']) for r in s)
            for t in text:
                self.assertIn(f"{a}~{b}년 {len(s)}건 중 {steep}건({steep / len(s):.0%})", t)
                self.assertIn(f"{'앞' if a == 2014 else '뒤'} 시기 {step / len(s):.0%}", t)

    def test_places(self):
        ways = json.loads((ROOT / 'data/fishways.json').read_text(encoding='utf-8'))
        self.assertEqual(len(ways), self.s['어도'])
        self.assertEqual(sum(not w[7] for w in ways), self.s['좌표 의심'])
        self.assertTrue(all(33 < w[7] < 38.7 and 124.5 < w[8] < 131 for w in ways if w[7]))


if __name__ == '__main__':
    unittest.main()
