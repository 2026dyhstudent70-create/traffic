import streamlit as st
import pandas as pd

# 웹페이지 설정
st.set_page_config(page_title="교통 신호 최적화 프로그램", page_icon="🚦", layout="centered")

st.title("🚦 대영고 & 가흥교 사거리 신호 최적화 시스템")
st.markdown("### 웹스터 공식 및 보행자 안전 제약조건 기반 웹 프로그램")
st.write("교통량, 횡단보도 길이, 보행 속도를 입력하면 최적의 신호 주기를 자동으로 계산합니다.")

st.divider()

# 사이드바 설정: 시간대 프리셋 및 추가 변수
st.sidebar.header("⚙️ 제어 파라미터 설정")
preset = st.sidebar.selectbox("시간대 선택 (기본 데이터 로드)", ["오전 출근 시간대", "오후 퇴근 시간대", "직접 입력 (대영고 현장조사용)"])

# 추가 변수: 보행 속도 (스쿨존 및 교통 약자 고려 변수)
walk_speed = st.sidebar.slider("🏃 보행자 이동 속도 (m/s)", 0.5, 1.2, 1.0, step=0.1, 
                               help="일반 표준은 1.0m/s이며, 스쿨존이나 실버존은 0.8m/s 이하로 설정합니다.")

# 기본값 세팅 (PPT 데이터 반영)
if preset == "오전 출근 시간대":
    # 1차 계산에서 아래쪽이 15.8초가 나오도록 역산한 가상 교통량 비율 적용
    default_q = [218, 145, 300, 420] 
    default_len = [11, 11, 8, 13] # 최소보행 18초 기준 (7 + 11/1.0 = 18)
elif preset == "오후 퇴근 시간대":
    default_q = [343, 223, 196, 438]
    default_len = [11, 11, 11, 11]
else:
    default_q = [100, 100, 100, 100]
    default_len = [15, 15, 15, 15]

# 데이터 입력 UI
st.subheader("📥 현장 실측 데이터 입력")
col1, col2 = st.columns(2)

with col1:
    st.markdown("**1️⃣ 방향별 교통량 입력 (대)**")
    q_north = st.number_input("위쪽 (시내 방면) 교통량", min_value=1, value=default_q[0])
    q_south = st.number_input("아래쪽 교통량", min_value=1, value=default_q[1])
    q_west = st.number_input("왼쪽 교통량", min_value=1, value=default_q[2])
    q_east = st.number_input("오른쪽 (서천 방면) 교통량", min_value=1, value=default_q[3])

with col2:
    st.markdown("**2️⃣ 방향별 횡단보도 길이 입력 (m)**")
    len_north = st.number_input("위쪽 횡단보도 길이", min_value=1, value=default_len[0])
    len_south = st.number_input("아래쪽 횡단보도 길이", min_value=1, value=default_len[1])
    len_west = st.number_input("왼쪽 횡단보도 길이", min_value=1, value=default_len[2])
    len_east = st.number_input("오른쪽 횡단보도 길이", min_value=1, value=default_len[3])

st.divider()

# 알고리즘 계산 연산
if st.button("🚀 최적 신호 예측 알고리즘 가동", type="primary"):
    traffic = {"위쪽": q_north, "아래쪽": q_south, "왼쪽": q_west, "오른쪽": q_east}
    crosswalk = {"위쪽": len_north, "아래쪽": len_south, "왼쪽": len_west, "오른쪽": len_east}
    
    total_traffic = sum(traffic.values())
    effective_green = 120 # 전체 주기 150초 - 손실시간 30초 고정
    
    # 1. 최소 보행 안전시간 산출 (7초 + 보행거리/보행속도)
    min_ped_time = {k: round(7 + (v / walk_speed), 1) for k, v in crosswalk.items()}
    
    # 2. 1차 웹스터 비례 배분
    allocated_time = {k: round(effective_green * (v / total_traffic), 1) for k, v in traffic.items()}
    
    # 3. 보행자 제약조건 보정 알고리즘 루프
    under_measured = {}
    normal_measured = {}
    
    for k, v in allocated_time.items():
        if v < min_ped_time[k]:
            under_measured[k] = min_ped_time[k]
        else:
            normal_measured[k] = traffic[k]
            
    final_time = {}
    status_msg = "✅ 모든 방향이 최소 보행 기준을 충족하여 정상 배분되었습니다."
    
    if under_measured:
        status_msg = "⚠️ 보행자 안전 제약조건 미달 방향 발견! 알고리즘 보정 재배분을 수행했습니다."
        fixed_total = sum(under_measured.values())
        remaining_green = effective_green - fixed_total
        remaining_traffic = sum(normal_measured.values())
        
        for k in traffic.keys():
            if k in under_measured:
                final_time[k] = under_measured[k]
            else:
                final_time[k] = round(remaining_green * (traffic[k] / remaining_traffic), 1)
    else:
        final_time = allocated_time

    # 결과 화면 출력
    st.subheader("📊 신호등 최적화 연산 결과")
    
    if under_measured:
        st.warning(status_msg)
    else:
        st.success(status_msg)
        
    # 결과 테이블 매핑
    res_df = pd.DataFrame({
        "교차로 방향": ["위쪽", "아래쪽", "왼쪽", "오른쪽"],
        "입력 교통량 (대)": [q_north, q_south, q_west, q_east],
        "최소 보행 필요시간": [f"{min_ped_time['위쪽']}초", f"{min_ped_time['아래쪽']}초", f"{min_ped_time['왼쪽']}초", f"{min_ped_time['오른쪽']}초"],
        "웹스터 이론값 (1차)": [f"{allocated_time['위쪽']}초", f"{allocated_time['아래쪽']}초", f"{allocated_time['왼쪽']}초", f"{allocated_time['오른쪽']}초"],
        "최종 최적 녹색시간": [f"{final_time['위쪽']}초", f"{final_time['아래쪽']}초", f"{final_time['왼쪽']}초", f"{final_time['오른쪽']}초"]
    })
    
    st.table(res_df)
    st.info(f"💡 **공학적 설정 데이터**: 전체 신호 주기 150초 | 총 손실 시간 30초 | 실질 배분 유효 녹색시간 120초")
