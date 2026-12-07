"""소문: 사람들이 친구에게 말하고, 뉴스로 듣고, 조금씩 잊는다."""
import numpy as np
from base import dice


def setup(w, word):
    """친구 6집. 4집은 나이와 지역이 같고 2집은 전국 아무나."""
    group = w.age * 2 + w.region
    order = np.argsort(group, kind="stable")
    start = np.searchsorted(group[order], np.arange(8))
    count = np.bincount(group, minlength=8)
    w.friends = np.empty((w.n, 6), int)
    for k in range(6):
        d = dice(7, 0, 100 + k, w.ids)
        w.friends[:, k] = order[start[group] + (d * count[group]).astype(int)] if k < 4 else (d * w.n).astype(int)
        me = w.friends[:, k] == w.ids
        w.friends[me, k] = (w.ids[me] + 1) % w.n
    w.trust = 0.3 + 0.7 * dice(7, 0, 110, w.ids)
    w.worry, w.hope = np.zeros(w.n), np.zeros(w.n)      # 경기 걱정(-1~1), 집값 기대(-1~1)
    if word:                                            # word = (주제, 강도, 들은 집 번호들)
        topic, power, homes = word
        if topic not in ("worry", "hope") or not -1 <= power <= 1:
            raise ValueError("주제는 worry나 hope, 강도는 -1~1")
        getattr(w, topic)[homes] = power


def gossip(w, belief, what):
    r = w.rule
    speak = np.flatnonzero((np.abs(belief) >= 0.15) & (dice(w.seed, w.month, what, w.ids) < r.talk))
    if len(speak) == 0:
        return belief
    to = w.friends[speak, (dice(w.seed, w.month, what + 1, speak) * 6).astype(int)]
    strong = np.argsort(np.abs(belief[speak]), kind="stable")   # 한 집에 여러 명이 말하면 가장 확신하는 말을 듣는다
    heard = np.zeros(w.n)
    heard[to[strong]] = belief[speak[strong]]
    hit = np.abs(heard) > np.abs(belief)
    return np.where(hit, belief + (heard - belief) * r.spread * w.trust, belief)


def surprise(change, dull):
    """작은 변화는 뉴스가 안 된다."""
    return np.sign(change) * np.maximum(0, np.abs(change) - dull)


def step(w):
    r = w.rule
    w.worry = gossip(w, w.worry, 1) * r.forget + r.news * surprise(w.last_demand - w.demand, 0.004)
    w.hope = gossip(w, w.hope, 3) * r.forget + r.news * surprise(w.price_move, 0.004)[w.region]
    np.clip(w.worry, -1, 1, out=w.worry)
    np.clip(w.hope, -1, 1, out=w.hope)
