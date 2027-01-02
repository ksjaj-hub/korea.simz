"""공통 부품: 나라 상태(World), 주사위, 정책. 금액은 모두 만원, 집 하나 = 실제 약 1천 가구."""
from dataclasses import dataclass, field
from pathlib import Path
import numpy as np

YOUNG, FORTY, FIFTY, OLD = range(4)
SEOUL, REST = range(2)
OWN, JEONSE, RENT = range(3)
U = np.uint64


def dice(seed, month, what, ids):
    """0~1 주사위. (나라 번호, 달, 행동, 집)마다 따로 있어서 한 집이 달라져도 남의 운은 그대로다."""
    with np.errstate(over="ignore"):
        x = np.asarray(ids).astype(U) * U(0x9E3779B97F4A7C15) + U(seed) * U(0xBF58476D1CE4E5B9) \
            + U(month) * U(0x94D049BB133111EB) + U(what) * U(0xD6E8FEB86659FD93)
        for shift in (30, 27):
            x = (x ^ (x >> U(shift))) * U(0xBF58476D1CE4E5B9)
        x ^= x >> U(31)
    return (x >> U(11)).astype(float) * 2.0 ** -53


@dataclass
class Policy:
    """정부와 은행이 바꿀 수 있는 것. 실제 2026년 제도를 단순하게 옮겼다."""
    start_rate: float = 3.25                       # 한국은행 기준금리 (2026-11-26)
    shock: float = 0.0                             # 첫 달에 갑자기 바꾸는 금리 (%p)
    auto_rate: bool = True                         # 중앙은행이 경기를 보고 금리를 바꾼다
    ltv: tuple = (0.40, 0.70)                      # 집값 대비 대출 한도 (서울=규제지역, 그 외)
    first: tuple = (0.70, 0.70)                    # 생애최초 구입자의 LTV. 10·15 대책도 규제지역 70% 유지 (금융위 FAQ 2025-10-17)
    dsr: tuple = (0.40, 0.40)                      # 1년 원리금 / 1년 소득 한도 (서울, 그 외)
    cap: bool = True                               # 서울 집값 구간별 대출 금액 상한
    stress: tuple = (3.0, 1.5)                     # 한도 계산 때 더하는 금리 (%p)
    benefit: bool = True                           # 실업급여
    coupon: float = 0.0                            # 불황 때 1인당 소비쿠폰 (만원)
    law: str = "2026"                              # 제도의 해(v56, law.py): "2026" 2026년 제도 그대로, "2027" 2027년에 바뀐 제도(기준중위소득·장기요양·아동수당 나이·양도세 등)와 법에 적힌 2028년 몫
    tax: str = "2026"                              # 세금·보험료: "2026" 2026년 소득세법과 4대 보험(tax.py, v5부터 기본), "flat" 모든 집 같은 비율(v4까지)
    tax_shift: float = 0.0                         # 소득세 모든 구간 세율에 더하는 값 (0.01 = 1%p). "2026"일 때만
    pension: float = 0.095                         # 국민연금 보험료율 (근로자·회사 합계, 2026년 9.5%). "2026"일 때만
    welfare: str = "2026"                          # 복지(K2): "2026" 제도 규칙으로 지원금 계산(welfare.py, v6부터 기본), "off" v5처럼 소득 안에 섞음
    basic: float = 34.97                           # 기초연금 기준연금액 (만원/월, 2026년)
    child: float = 10.0                            # 아동수당 (만원/월, 수도권 기준, 9세 미만)
    eitc: float = 1.0                              # 근로·자녀장려금 배수 (1 = 2026년 제도)
    floor: float = 0.32                            # 생계급여 선정기준 (기준중위소득 대비)
    aid: float = 0.0                               # 첫 달에 한 번 주는 지원금 (만원/사람)
    aid_who: str = "all"                           # 지원금 대상: all 모두, low70 소득 하위 70%, kids 아이(18세 미만)만, old 65세 이상만
    spend: str = "2026"                            # 정부 지출(K2): "2026" 회사 매출에 정부 소비와 그 밖 수요를 넣음, "off" v5처럼 가계 소비만
    labor: str = "2026"                            # 노동(K3): "2026" 사람마다 시급·최저임금·회사 고용 반응(labor.py, v7부터 기본), "off" v6처럼
    min_wage: float = 1.032                        # 최저임금 (만원/시간, 2026년 10,320원)
    money: str = "2026"                            # 물가·금리·금융(K4): "2026" 물가·임금이 움직이고 중앙은행은 추정한 테일러 준칙(money.py, v8부터 기본), "off" v7처럼
    industry: str = "2026"                         # 산업·수출·환율·부가세(K5): "2026" 산업연관표로 산업별 일감(industry.py, v9부터 기본), "off" v8처럼
    vat: float = 0.10                              # 부가가치세율 (2026년 10%). K5를 켰을 때만
    prudence: str = "2026"                         # 소비의 경기 반응(v10): "2026" 실업이 늘면 모두 덜 쓰고(예비적 저축), 일감이 줄어 덜 번 만큼 덜 씀. "off" v9처럼
    replan: str = "2026"     # 집을 사고판 뒤 원리금 다시 계획(v11): "2026" 산 사람·판 사람 모두 새 원리금을 평소로 삼음. "off" v10처럼(산 사람만 늘어난 원리금의 절반만큼 덜 씀)
    afford: str = "2026"     # 집 살 사람 세기(v12): "2026" 사려는 사람마다 지금 있는 집 중 살 수 있는 몫을 더함. "off" v11처럼 '보통 첫 집'(Rule.typical) 값을 낼 수 있는 사람 수
    corp: str = "2026"       # 법인세·기업 이익(v13, corp.py): "2026" 이익이 경기·반도체 값에 반응하고 다음 해 3월·8월에 법인세로 걷힘. "off" v12처럼
    corp_rate: float = 0.0   # 법인세율 변화 (모든 구간, %p). 2026년 10·20·22·25%
    estate: str = "2026"     # 공급·전세·다주택·보유세(v14, estate.py): "2026" 다주택자가 세를 놓고, 전세금이 금리·집값에 따라 바뀌고, 보유세를 집마다 계산. "off" v13처럼
    supply: float = 0.0      # 2027년 아파트 입주 예정 물량(전국 21.6만, 서울 1.7만) 대비 변화 (0.2 = 20% 더)
    jongbu: str = "2026"     # 종부세 법: "2026" 2026년 법, "2027" 2026-12-02 국회 통과 개정법, "none" 없앰
    jongbu_x: float = 1.0    # 종부세 배수
    prop_x: float = 1.0      # 재산세 배수
    gap_ban: bool = True     # 서울 토지거래허가구역(10·15 대책, 실거주 2년)으로 갭투자 금지
    wolse: str = "2026"      # 전세가 월세로 바뀌는 속도(v46, estate.py 5): "2026" 총조사 2020~2025년 전세 비중 속도, "slow" 전세 가구 수 속도(느린 쪽), "off" v45처럼 갭투자 집은 모두 전세이고 만기가 돼도 그대로
    calib: str = "2026"      # 작은 묶음(v15): "2026" 연체 3달이면 채무조정·개인회생, 최저임금에 몰린 임금, 생계급여 소득인정액을 법대로. "off" v14처럼
    stocks: str = "2026"     # 주식·금융자산(v16, stocks.py): "2026" 가계 현금 일부가 주식이고, 주가가 이익·금리·상황에 반응하며, 평가이익의 일부를 쓰고, 증권거래세가 거래대금에 따라 걷힌다. "off" v15처럼
    stx: float = 0.0         # 증권거래세율(농특세 포함 0.20%) 변화 (%p, 0.05 = 0.25%로)
    oil: str = "2026"        # 유가·유류세(v17, oil.py): "2026" 국제유가가 물가와 기업 이익에 들어가고, 유류세 인하율이 주유소 값과 세수를 바꾼다. "off" v16처럼
    fuel_cut: float = 0.0    # 유류세 인하율 변화 (%p, 휘발유 15%·경유 25%에 같이 더함, 0~30%로 자름). −25면 인하를 모두 끝냄
    commodity: str = "2026"  # 곡물·금속 원자재(v20, commodity.py): "2026" 국제 곡물·금속 값이 물가, 기업 이익, 수출량에 들어간다. "off" v19처럼
    selfemp: str = "2026"    # 자영업(v21, self_emp.py): "2026" 가게 주인 집(25.7%)의 사업소득이 가게 매출·비용·이자에서 나오고, 이익이 줄면 폐업이 는다. "off" v18처럼
    shop_aid: float = 0.0    # 자영업 대출 이자 지원 (%p, 정부가 냄)
    fragile: str = "2026"    # 취약 자영업자와 연체(v27, self_emp.py): "2026" 연체율을 실제(2.04%, 취약 12.68%)에 맞춤, "off" v26처럼
    shop_move: str = "2026"  # 가게 주인의 이동(v35, self_emp.py): "2026" 닫은 주인이 재창업·취업·쉼으로 나뉘고, 빈 자리는 새 주인(직장인, 일자리 못 구한 사람)이 연다. "off" v28처럼
    fresh: float = 1.0       # 새출발기금 규모 (2026년의 배수, 0이면 없음, v28)
    fresh_cut: float = 0.73  # 새출발기금 매입형 원금 감면율 (v28)
    deal: str = "2026"       # 집 사고팔 때 세금(v22, deal.py): "2026" 취득세·양도소득세를 2026년 법으로 셈하고, 법을 바꾸면 그 차이를 내며 양도세가 늘면 집을 덜 내놓는다. "off" v21처럼
    cgt: str = "2026"        # 양도소득세 법: "2026" 다주택 중과 시행(2026-05-10~), "relief" 중과 유예(2022-05~2026-05), "2027" 2027년 +5/+10%p, 2028년 +10/+15%p로 낮춘 법 (v56)
    acq_x: float = 1.0       # 취득세 배수 (1 = 2026년 지방세법)
    basket: str = "2026"     # 소비 품목·계층별 물가(v23, basket.py): "2026" 식료품·차 기름·연료비 몫이 소득 분위마다 달라 집마다 물가가 다르고, 전기요금 손잡이가 있다. "off" v22처럼
    elec: float = 0.0        # 전기요금 변화 (%, 가정·회사 모두)
    gas: float = 0.0         # 도시가스 요금 변화 (%, 가정·회사 모두, v25)
    voucher: float = 1.0     # 에너지바우처 (2026년 금액의 배수, v25)
    margin: str = "2026"     # 빚투(신용융자)·반대매매 (v26, margin.py): "2026" 잔고 24.6조, "off" v25처럼
    mfloor: float = 1.4      # 담보유지비율 (v26)
    mcap: float = 1.0        # 신용융자 규모 (2026년 12월 잔고의 배수, v26)
    dividend: str = "2026"   # 배당소득세(v24, dividend.py): "2026" 가계 주식의 배당에 2026년 법(고배당기업 분리과세)으로 세금을 셈하고, 법을 바꾸면 그 차이를 낸다. "off" v23처럼
    div_law: str = "2026"    # 배당소득세 법: "2026" 고배당기업 분리과세 14~30%, "old" 2025년까지(15.4%, 2,000만 넘으면 종합과세), "all" 모든 배당 분리과세
    foreign: str = "2026"    # 외국인 노동자·고용허가제(v30, foreign.py): "2026" 쿼터·체류 기간을 바꾸면 E-9 노동자 수가 달라지고 업종 일손·내국인 일자리·임금·소비·세금이 따라 움직인다. "off" v27처럼
    e9: float = 80.0         # E-9 고용허가 쿼터 (천 명/년, 2026년 8만)
    e9_stay: float = 4.83    # E-9 체류 상한 (년, 2026년 4년 10개월)
    seasonal: str = "2026"   # 계절근로와 농산물 값(v40, seasonal.py): "2026"이면 배정 e8을 바꿨을 때 농어촌 일손·농산물 값·물가가 바뀐다. "off" v39처럼
    e8: float = 109.1        # 계절근로(E-8·C-4) 한 해 배정 (천 명, 2026년 10.9만)
    edu: str = "2026"        # 사교육비·교육 지원(v29, education.py): "2026" 학원비 세액공제·교육 바우처 손잡이가 움직임, "off" 손잡이를 꺼 그 전처럼
    edu_credit: float = 0.0  # 초중고 학원비 세액공제율 (%, 0 = 지금 법: 공제 안 됨). 학생 1명 연 300만 한도, 낸 세금까지
    edu_voucher: float = 0.0 # 교육 바우처 (학생 1명 월 만원, 학원·방과후에만)
    edu_who: str = "low50"   # 바우처 대상: low50 교육급여 대상(기준중위소득 50% 이하), half 소득 아래 50% 가구, all 모든 학생
    carbon: str = "2026"     # 탄소세·배출권(v31, carbon.py): "2026" 탄소 값 손잡이가 전기·기름·가스 값과 회사 비용, 나라 살림에 들어간다. "off" 넣기 전처럼
    ctax: float = 0.0        # 탄소세 (원/톤 CO2, 전환·산업·수송·건물 배출 모두)
    ets_x: float = 1.0       # 배출권 값 (2026-10 톤당 3만원의 배수)
    auction: float = 0.0     # 발전 부문 유상할당 비율 변화 (%p, 2027년 20%)
    co2_react: str = "2026"  # 배출 감소(v35, carbon.py): "2026" 탄소 값 신호가 오르면 배출이 천천히 줄고(OECD 2022) 세수도 준다, "off" v31처럼 배출 그대로
    cback: str = "none"      # 걷힌 탄소세·경매 수입: "none" 나라 살림에, "equal" 1인당 똑같이 돌려줌(탄소배당)
    split: str = "2026"      # v42: "2026" 떠안은 비용이 큰 업종 사람 임금이 더 덜 오르고(squeeze.wage_k), 최저임금 부담에서 자영업 가게(개인사업체) 몫을 빼고 회사법인 몫만 법인세에(labor.profit). "off" 넣기 전처럼
    mw_profit: str = "2026"  # 최저임금·회사 부담 보험료로 떠안은 인건비를 기업 이익에(v38, labor.profit): "2026" 값에 못 얹은 인건비만큼 이익(법인세·주가)이 준다. "off" v37처럼
    squeeze: str = "2026"    # 회사가 떠안은 비용 → 고용·임금(v34, squeeze.py): "2026" 유가·원자재·전기·가스·탄소 값을 값에 못 얹어 이익이 줄면 사람을 덜 쓰고 임금이 덜 오름, 에너지 많이 쓰는 업종일수록 더(v37). "even" v34처럼 모든 회사 같게. "off" v33처럼
    paid: str = "2026"       # 세금이 국고에 들어오는 달(v45, tax_flow.py): "2026" 원천징수는 다음 달, 부가세는 분기 다음 달, 법인세는 3~5월·8~9월로 나눠. "off" 생긴 달에 바로
    dart: str = "2026"       # 다트 실적으로 맞춘 기업 이익·법인세(v44, corp.py 5~8·squeeze.UTIL): "2026" 반도체 몫 0.55·레버리지 3.2·불황 배수 0.3, 대기업집단은 상반기 실적으로 8월에 중간예납, 확정신고 3~5월, 공기업(한전·가스공사)이 떠안는 에너지 값은 고용·임금에서 뺌. "off" v45처럼
    credit: str = "2026"     # 위기 때 은행의 대출 조임(v50, credit.py): "2026" 생산이 평소보다 1% 넘게 적으면 은행이 새 가계 대출을 줄이고, 못 빌린 돈의 12%만큼 덜 쓴다. "off" v49처럼
    invest: str = "2026"     # 큰 불황에 줄어드는 투자(v54, money.py): "2026" 생산이 평소보다 1% 넘게 적으면 더 적은 1%마다 설비투자가 5.2% 준다(v63, 건설은 그대로). "v54" 모든 투자가 1.5%. "off" v53처럼
    onset: str = "2026"      # 세계 수요가 바뀌는 상황에서 수출이 생산에 닿는 때(v63, industry.scenario): "2026" 첫 달부터(분기 자료에서 수출은 같은 분기의 GDP에 닿는다). 
                             # 그래서 평소 실업률도 첫 달이 지난 뒤가 아니라 시작할 때로 잰다(korea.build). "off" v60처럼 둘 다 옛 셈
    hire: str = "2026"       # 매출이 늘면 더 뽑는 회사(v55, company.HIRE): "2026" 매출이 평소보다 1% 많으면 자리를 0.5% 늘리고, 반도체 매출에는 사람이 덜 따라간다(industry.CHIP_JOB). "off" v54처럼
    depth: str = "2026"      # 불황의 깊이에 따라 줄어드는 일자리(v60, company.DEEP): "2026" 보통 불황에는 일자리가 v59까지보다 덜 줄고(Rule.okun 0.4), 생산이 평소보다 5% 넘게 적으면 넘은 몫만큼 더 준다. "off" v59처럼(okun 0.6, 깊이와 상관없이)
    numbers: str = "2026"    # 근거를 찾아 바꾼 숫자(v48 15개, v49 3개, v51 1개, v52 1개): "2026" 모두 새 값. "v51" 최저임금이 올라도 근로시간은 그대로(labor.HOURLOSS 없음), "v50" labor.ELAST도 옛 값(이름_V50), "v48" v49의 셋도 옛 값(이름_V48), "off" 모두 v45처럼(이름_V45)
    wealth: str = "2026"     # 시작할 때 집값·전세금·저축(v57, make_korea.py): "2026" 가계금융복지조사 2026의 거주주택·보증금·저축에 맞춘 값, "off" v56처럼(실물자산 × PIR, 금융자산 × 0.7)
    origin: str = "2026"     # 출발값(v61): "2026" 비싼 집의 수, 사람마다 매기는 종부세, 법대로 셈한 장려금, 빚마다 다른 갚는 방법, 연체율, 농가와 가게의 매출을 통계에 맞춘다. "off" v60처럼
    budget: str = "save"                           # 정책으로 세수·복지 지출이 달라진 만큼: save 빚(적자)으로 둔다, spend 정부가 그만큼 더(덜) 쓴다


@dataclass
class Rule:
    """통계가 없어 정한 행동 규칙. tune.py가 맞춘 값은 (맞춤)으로 표시."""
    talk: float = 0.7
    spread: float = 0.8
    forget: float = 0.9         # 집값 기대가 다음 달까지 남는 몫 (D)
    calm: float = 0.8           # 경기 걱정이 다음 달까지 남는 몫 (v48, B−). 소비자심리지수의 충격은 4~5달이면 반이 사라진다(2008~2026년 월별, 이번에 잼). v45까지 0.9
    news: float = 2.0
    cut: float = 0.05           # 걱정이 최대일 때 줄이는 소비 (v48, B−, 폭 0.02~0.15). 심리지수 10포인트에 소비 0.5~0.7%(2008~2026년, 이번에 잼). 외환위기부터 재면 0.9~1.0%라 작을 수 있다(macro_backtest.py). 기분이 좋을 때 늘리는 몫은 그 절반. v45까지 0.2
    quit: float = 0.006         # 매달 일을 그만두거나 잃는 비율
    okun: float = 0.4           # 매출이 줄 때 해고(0.25)와 취업(4)이 반응하는 정도에 곱하는 값 (v60, C, 폭 0.27~0.56). 노동(K3)을 켰을 때만. 생산이 오래 1% 적으면 일자리가 0.47% 준다(자료 0.49%, 1995~2015년, 외환위기 뺌, depth_check.py). 생산이 5% 넘게 적으면 company.DEEPER만큼 더 센다. v48부터 잃은 일자리 중 30%만 실업률에 잡힌다(self_emp.SEEN_U). v59까지 0.6
    find: float = 0.2382         # 매달 새 일을 찾는 비율 (맞춤)
    buy: tuple = (0.0218, 0.0088)    # 세입자가 집을 보러 가는 비율, 서울과 그 외 (맞춤)
    sell: float = 0.0037         # 집주인이 집을 내놓는 비율 (맞춤)
    gap: float = 0.0071          # 집주인이 갭투자로 집을 보러 가는 비율 (맞춤, v14)
    price: float = 1.0          # 살 사람이 많을 때 집값이 오르는 속도
    rate: float = 0.15          # 대출금리 1%p가 오르면 집 보러 가는 사람이 줄어드는 정도
    memory: float = 0.1         # 시작할 때 지난 분기 집값 변화를 얼마나 믿나 (variables/mood.py)
    # 아래는 모두 가정(D)이다. 민감도 분석(sensitivity.py)이 이 값들을 흔든다. 화면도 이 파일을 그대로 쓴다
    hope: float = 2.5           # 집값 기대가 사고팔 마음을 바꾸는 정도
    fear: float = 1.5           # 경기 걱정이 살 마음을 줄이는 정도
    pull: float = 3.0           # 집값이 오르면 살 마음이 줄어드는 정도 (집값^-pull)
    push: float = 2.0           # 집값이 오르면 팔 마음이 커지는 정도 (집값^push)
    typical: float = 0.3        # '보통 첫 집'으로 보는 집값 순위 (아래에서 30%)
    richer: float = 0.05        # 집값 1%가 오를 때 집주인이 더 쓰는 몫 (%)
    jeonse: float = 0.7         # 전세 가구 금융자산 중 보증금 몫
    react: tuple = (0.5, 0.1)   # 중앙은행이 소비 격차, 집값 상승률에 반응하는 정도


RULE_V56 = dict(find=0.2335, buy=(0.0462, 0.0111), sell=0.0037, gap=0.0087)   # Policy.wealth가 "off"일 때 쓰는 v56까지의 맞춤 값 (korea.build)
RULE_V60 = dict(find=0.2387, buy=(0.0219, 0.0084), sell=0.0037, gap=0.0070)   # Policy.origin이 "off"일 때 쓰는 v57~v60의 맞춤 값 (korea.build)
RULE_V59 = dict(okun=0.6)               # Policy.depth가 "off"일 때 쓰는 v59까지의 불황 일자리 반응 (korea.build)
RULE_V45 = dict(cut=0.2, calm=0.9)     # Policy.numbers가 "off"일 때 쓰는 v45까지의 규칙 (korea.build)


def pick(w, new, old, since=48):
    """근거를 찾아 바꾼 숫자. Policy.numbers가 "off"면 옛 값. v49에 바꾼 숫자(since=49)는 "v48"일 때도, v51에 바꾼 숫자(since=51)는 "v48"과 "v50"일 때도 옛 값.
    이름에 든 번호보다 뒤에 바꾼 숫자는 모두 옛 값이다."""
    return old if since > {"off": 0, "v48": 48, "v50": 50, "v51": 51}.get(w.policy.numbers, 99) else new


def start(w, new, old):
    """시작 재산(v57)을 바꾸며 다시 맞춘 숫자. Policy.wealth가 "off"면 옛 값."""
    return old if w.policy.wealth == "off" else new


def fixed(w):
    """출발값을 통계에 맞춘 세계인가 (v61). 시작 재산이 옛 값이면(wealth="off") 이것도 꺼진다."""
    return w.policy.origin != "off" and w.policy.wealth != "off"


@dataclass
class World:
    seed: int
    policy: Policy
    rule: Rule
    month: int = 0
    demand: float = 1.0         # 전체 소비 (시작 = 1)
    last_demand: float = 1.0
    treasury: float = 0.0       # 정부 금고의 변화
    ref: Policy = None          # 기준 세계의 정책 (v56, lab.py). 걷은 돈을 바로 쓰는 budget="spend"가 '정책으로 달라진 몫'을 셀 때의 잣대. 없으면 2026년 제도
    law_dip: float = 0.0        # 기준 제도가 2026년 제도에서 바뀌어 달라진 소비 수준 (v56). 불황 쿠폰이 이 몫을 불황으로 보지 않게 한다
    log: list = field(default_factory=list)


def load(path=Path(__file__).with_name("homes.csv")):
    raw = np.genfromtxt(path, delimiter=",", names=True)
    return {k: raw[k].astype(int) if k in ("age", "region", "size", "tenure") else raw[k] for k in raw.dtype.names}
