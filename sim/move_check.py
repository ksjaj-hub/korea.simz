"""v35 가게 주인의 이동 확인: 닫은 주인의 길(재창업·취업·쉼), 새 주인(창업), 과밀, 구직하는 전 주인이 실업률에 더해지는 것.
이동을 켰을 때(2026)와 껐을 때(off, v28) 같은 정책 실험의 차이를 견준다. 실행: python3 move_check.py (코어 4개로 약 6분)"""
import functools
import numpy as np
from multiprocessing import Pool
import korea, lab, self_emp
import verdict
from base import Policy, load

homes = load()
SEEDS = range(1, 21)
KEYS = ("shop", "shut", "shop_new", "demand", "jobless", "output", "fiscal", "cpi")
lab.SERIES = tuple(dict.fromkeys(lab.SERIES + KEYS))
MODE = {"on": "2026", "off": "off"}


def one(args):
    seed, c, mode = args
    korea.Policy = functools.partial(Policy, shop_move=MODE[mode])     # lab.world가 만드는 기본 정책의 스위치만 바꾼다
    return lab.world(homes, seed, c)


def diff(pool, c, base, mode):
    c = {**lab.BASE26, **c}
    b = {**lab.BASE26, **(base or {"auto": c["auto"]})}
    x = pool.map(one, [(s, b, mode) for s in SEEDS])
    y = pool.map(one, [(s, c, mode) for s in SEEDS])
    d = {k: np.mean([np.array(q["series"][k]) - np.array(p["series"][k]) for p, q in zip(x, y)], 0) for k in KEYS}
    spend = np.mean([[(q["spent"][g] - p["spent"][g]) / p["spent"][g] * 100 for g in range(5)] for p, q in zip(x, y)], 0)
    return d, spend


if __name__ == "__main__":
    w = korea.build(homes, 1, None, None, None)
    print(f"1. 미리 돌린 정상 상태 (시드 1): 가게 자리 {w.shop_n * w.scale:.0f}만, 평소 열린 가게 {w.shop_open0 * w.scale:.1f}만, 일을 찾는 전 주인 {w.shop_seek0 * w.scale:.1f}만 "
          f"(실업률에 {w.shop_seek0 / w.works.sum() * 100:.2f}%p 몫, 이미 실제 실업률 안), 상태별 자리 수(만) 열림·재창업 대기·구직·취업·쉼 = "
          + " ".join(f"{v * w.scale:.1f}" for v in np.bincount(w.shop_path, minlength=5)))
    print(f"   견줄 것: 닫은 주인 취업 41.4%·재창업 26.9%·쉼 29.3% (중기부 조사), 새 주인 중 '일자리 못 구해서' 21.7% (2026-08 부가조사)")
    with Pool(4) as pool:
        print("\n2. 기준 세계 (시드 20개, 2년 평균): 켬 / 끔")
        calm = {}
        for mode in ("on", "off"):
            runs = pool.map(one, [(s, lab.BASE26, mode) for s in SEEDS])
            L = lambda k: np.mean([r["series"][k] for r in runs], 0)
            calm[mode] = [L(k).mean() for k in ("shut", "jobless", "demand")]
            print(f"   {mode:<3} 폐업률 {L('shut').mean():.2f}%, 가게 이익 {L('shop').mean():.1f}, 실업률 {L('jobless').mean():.3f}%, 새로 연 가게 1년 {L('shop_new').sum() / 2:.1f}만, 소비 {L('demand').mean():.2f}")
        print("\n3. 정책·상황 하나만 바꿨을 때 차이 (시드 20개 평균). 위 줄 = 이동 켬(v35), 아래 줄 = 끔(v28)")
        for name, c, base in (("금리 +1%p (고정)", dict(rate=4.25, auto=False), None), ("경기 소문 300만 가구", dict(scenario="worry"), dict(scenario="none")),
                              ("수출 급감", dict(scenario="export"), dict(scenario="none")), ("최저임금 +16.4%", dict(min_wage=round(1.032 * 1.164, 4)), None),
                              ("이자 지원 1%p", dict(shop_aid=1.0), None)):
            for mode in ("on", "off"):
                d, spend = diff(pool, c, base, mode)
                if mode == "on" and name != "이자 지원 1%p":
                    verdict.true(f"{name}: 폐업률이 오르고 실업률이 안 내림", d["shut"][:12].mean() > 0 and d["jobless"][:12].mean() > 0, "가게에 나쁜 일")
                print(f"{name if mode == 'on' else '':<20}{mode:<4} 가게 이익 1년 {d['shop'][11]:+.2f}% 2년 {d['shop'][23]:+.2f}%, 폐업률 1년 {d['shut'][:12].mean():+.2f}%p, 새 가게 1년 {d['shop_new'][:12].sum():+.2f}만, "
                      f"실업률 1년 평균 {d['jobless'][:12].mean():+.3f}%p 최대 {max(d['jobless'], key=abs):+.3f}, 소비 1년 {d['demand'][11]:+.2f}%p, 생산 1년 {d['output'][11]:+.2f}%p, 2년 살림 {d['fiscal'][-1]:+.1f}조, "
                      f"분위별 2년 소비 " + " ".join(f"{v:+.2f}" for v in spend))
    verdict.within("폐업률 (%)", calm["on"][0], 8.56, 9.56, "국세청 2025 9.06 (맞춤) ± .5")
    verdict.within("실업률 (%)", calm["on"][1], 2.3, 3.3, "경제활동인구조사 2.8 ± .5")
    verdict.within("이동을 켜고 끌 때 평소 소비의 차이 (%)", calm["on"][2] - calm["off"][2], -0.05, 0.05, "평소 흐름은 이미 실제 실업률 안에 있다")
    verdict.done()
