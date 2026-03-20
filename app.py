import json
from dataclasses import dataclass
from typing import Dict, List, Tuple

import streamlit as st

st.set_page_config(page_title="交通设施用地复合使用潜力评估系统", layout="wide")

# -----------------------------
# Thesis-consistent weights
# -----------------------------
B_WEIGHTS = {
    "B1 设施改造本底条件": 0.3657,
    "B2 复合可行性": 0.3343,
    "B3 综合效益": 0.3000,
}

C_WEIGHTS = {
    "C1 地块条件": 0.2033,
    "C2 改造限制": 0.1624,
    "C3 空间重构潜力": 0.1790,
    "C4 邻避消解": 0.1554,
    "C5 社会需求情况": 0.1685,
    "C6 经济可行性": 0.1315,
}

D_WEIGHTS = {
    "D1 区位价值": 0.0642,
    "D2 用地规模": 0.0721,
    "D3 现状建设强度": 0.0670,
    "D4 权属复杂度": 0.0845,
    "D5 规划兼容性": 0.0779,
    "D6 可重构潜力": 0.0635,
    "D7 可承载开发规模": 0.0577,
    "D8 可承载功能类型": 0.0577,
    "D9 邻避型或排他性因素及影响情况": 0.0886,
    "D10 安全隔离效果、可行性及成本综合评估": 0.0667,
    "D11 可承载功能短缺指数": 0.0366,
    "D12 区域交通改善指数": 0.0334,
    "D13 区域景观改善指数": 0.0370,
    "D14 区域公共活动空间改善指数": 0.0320,
    "D15 社会公众效益增强指数": 0.0295,
    "D16 项目 IRR": 0.0665,
    "D17 地均产出强度": 0.0650,
}

# Factor to indicators mapping from the thesis hierarchy
FACTOR_MAP = {
    "C1 地块条件": ["D1 区位价值", "D2 用地规模", "D3 现状建设强度"],
    "C2 改造限制": ["D4 权属复杂度", "D5 规划兼容性"],
    "C3 空间重构潜力": ["D6 可重构潜力", "D7 可承载开发规模", "D8 可承载功能类型"],
    "C4 邻避消解": ["D9 邻避型或排他性因素及影响情况", "D10 安全隔离效果、可行性及成本综合评估"],
    "C5 社会需求情况": ["D11 可承载功能短缺指数", "D12 区域交通改善指数", "D13 区域景观改善指数", "D14 区域公共活动空间改善指数", "D15 社会公众效益增强指数"],
    "C6 经济可行性": ["D16 项目 IRR", "D17 地均产出强度"],
}

# Map C factors to B criteria
B_MAP = {
    "B1 设施改造本底条件": ["C1 地块条件", "C2 改造限制"],
    "B2 复合可行性": ["C3 空间重构潜力", "C4 邻避消解"],
    "B3 综合效益": ["C5 社会需求情况", "C6 经济可行性"],
}

THRESHOLDS = [
    (81, 100, "高潜力", "可优先推进复合开发"),
    (61, 80, "中潜力", "推荐规划复合方向"),
    (41, 60, "中低潜力", "可根据实际需求择机推进"),
    (21, 40, "低潜力", "建议优化方向或暂缓开发"),
    (0, 20.9999, "无潜力", "不建议开展复合开发尝试"),
]

MODE_GUIDANCE = {
    "运行中块状设施地上+地下开发": "适用于地铁车辆段、公交枢纽等占地完整、结构承载较强的块状设施，重点关注竖向分层、减振降噪与运行安全。",
    "运行中块状设施上盖开发": "适用于运行中的地面块状设施，重点关注上盖荷载、结构加固、施工组织和运营干扰控制。",
    "运行中地面线性设施上盖": "适用于道路或轻轨走廊等线性设施，重点关注盖板连续性、分段实施和交通组织。",
    "运行中高架线性设施桥下空间": "适用于高架桥或架空轨道下部空间，重点关注净空、安全、照明与低干扰功能植入。",
    "运行中地面线性设施地下空间利用": "适用于道路或枢纽下方空间，重点关注地下连通、竖向组织和施工可达性。",
    "运行中交通设施边角空间复合使用": "适用于枢纽四角、路口转角等微空间，重点关注低成本、快实施、可逆性强的轻量化更新。",
    "废弃块状设施复合使用": "适用于废弃停车场、退役车站等大块地块，重点关注污染修复、整体重构和功能再植入。",
    "废弃线性设施复合使用": "适用于废弃铁路、废旧高架桥等线性空间，重点关注连续性修复、慢行系统和生态廊道构建。",
}

TYPE_TIPS = {
    "块状": "用地边界较完整，适合整体性开发或分层复合。",
    "线性": "带状延展明显，适合缝合、廊道、桥下与分段式更新。",
    "地面": "改造常涉及路权、施工组织与运营连续性。",
    "地下": "对地表干扰较小，但竖向连通与通风要求更高。",
    "架空": "会释放地表，但下部灰空间与净空约束需重点处理。",
    "运行": "安全与不停运施工是硬约束。",
    "废弃": "功能束缚解除，复合使用自由度较高。",
}

INDICATOR_HINTS = {
    "D1 区位价值": "区位等级、城市中心性、交通可达性和周边开发强度。",
    "D2 用地规模": "设施用地面积或可利用空间规模。",
    "D3 现状建设强度": "现有建成强度越高，改造弹性通常越小。",
    "D4 权属复杂度": "权属越复杂，推进难度越大。",
    "D5 规划兼容性": "与国土空间规划、专项规划和用途管制的一致程度。",
    "D6 可重构潜力": "结构和空间被重构、叠合或再组织的能力。",
    "D7 可承载开发规模": "可叠加开发体量或可新增空间规模。",
    "D8 可承载功能类型": "可兼容的功能种类广度。",
    "D9 邻避型或排他性因素及影响情况": "噪声、振动、污染、屏障效应等负面影响强度。",
    "D10 安全隔离效果、可行性及成本综合评估": "是否能以可接受成本实现安全隔离和功能分离。",
    "D11 可承载功能短缺指数": "周边公共服务或城市功能短板程度。",
    "D12 区域交通改善指数": "复合使用对交通组织与慢行系统的改善幅度。",
    "D13 区域景观改善指数": "对城市形象、景观和空间品质的改善幅度。",
    "D14 区域公共活动空间改善指数": "对公共活动空间供给的提升程度。",
    "D15 社会公众效益增强指数": "对社区公平、公共性和社会福祉的提升程度。",
    "D16 项目 IRR": "投资回报率，越高通常越有经济吸引力。",
    "D17 地均产出强度": "单位土地上的产出或税收贡献强度。",
}


def classify_level(score: float) -> Tuple[str, str]:
    for lo, hi, level, advice in THRESHOLDS:
        if lo <= score <= hi:
            return level, advice
    return "未分类", ""


def weighted_average(scores: Dict[str, float], keys: List[str], weights: Dict[str, float]) -> float:
    w_sum = sum(weights[k] for k in keys)
    if w_sum == 0:
        return 0.0
    return sum(scores[k] * weights[k] for k in keys) / w_sum


def compute_model(scores: Dict[str, float]) -> Dict[str, float]:
    c_scores = {}
    for c_name, d_list in FACTOR_MAP.items():
        c_scores[c_name] = weighted_average(scores, d_list, D_WEIGHTS)

    b_scores = {}
    for b_name, c_list in B_MAP.items():
        b_scores[b_name] = weighted_average(c_scores, c_list, C_WEIGHTS)

    total = sum(b_scores[b] * B_WEIGHTS[b] for b in B_WEIGHTS)
    return {**c_scores, **b_scores, "总分": total}


def suggest_mode(space_form: str, vertical: str, lifecycle: str) -> List[str]:
    suggestions = []
    if lifecycle == "运行":
        if space_form == "块状" and vertical == "地面":
            suggestions.append("运行中块状设施上盖开发")
            suggestions.append("运行中块状设施地上+地下开发")
        elif space_form == "线性" and vertical == "地面":
            suggestions.append("运行中地面线性设施上盖")
            suggestions.append("运行中地面线性设施地下空间利用")
        elif space_form == "线性" and vertical == "架空":
            suggestions.append("运行中高架线性设施桥下空间")
        suggestions.append("运行中交通设施边角空间复合使用")
    else:
        if space_form == "块状":
            suggestions.append("废弃块状设施复合使用")
        else:
            suggestions.append("废弃线性设施复合使用")
    return suggestions


def build_report(project_name: str, mode: str, score: float, level: str, advice: str, scores: Dict[str, float]) -> str:
    lines = [
        f"交通设施用地复合使用潜力评估报告",
        f"项目名称：{project_name}",
        f"匹配模式：{mode}",
        f"综合得分：{score:.2f}",
        f"潜力等级：{level}",
        f"决策建议：{advice}",
        "",
        "准则层得分：",
    ]
    for b in B_WEIGHTS:
        lines.append(f"- {b}：{scores[b]:.2f}")
    lines.append("")
    lines.append("因素层得分：")
    for c in C_WEIGHTS:
        lines.append(f"- {c}：{scores[c]:.2f}")
    lines.append("")
    lines.append("指标得分：")
    for d in D_WEIGHTS:
        lines.append(f"- {d}: {scores[d]:.2f}")
    return "\n".join(lines)


st.title("交通设施用地复合使用潜力评估系统 V1.0")
st.caption("依据你的论文构建：类型识别 → 模式初配 → 17项指标FAHP评估 → 五级分级决策")

with st.sidebar:
    st.header("项目基础信息")
    project_name = st.text_input("项目名称", value="示例项目")
    space_form = st.selectbox("空间形态", ["块状", "线性"])
    vertical = st.selectbox("垂直结构", ["地面", "地下", "架空"])
    lifecycle = st.selectbox("生命周期", ["运行", "废弃"])
    st.markdown("---")
    st.write("类型判别提示")
    st.info(f"{TYPE_TIPS[space_form]}\n\n{TYPE_TIPS[vertical]}\n\n{TYPE_TIPS[lifecycle]}")

st.subheader("第一步：模式初配")
suggestions = suggest_mode(space_form, vertical, lifecycle)
mode = st.selectbox("根据类型自动筛选的复合使用模式", suggestions)
st.success(MODE_GUIDANCE[mode])

st.subheader("第二步：17项指标打分（0-100）")
st.caption("建议：按论文中的指标含义进行打分，数值越高表示该指标越有利于复合使用潜力。")

scores: Dict[str, float] = {}
columns = st.columns(2)
for idx, d_name in enumerate(D_WEIGHTS.keys()):
    with columns[idx % 2]:
        scores[d_name] = st.slider(
            d_name,
            min_value=0,
            max_value=100,
            value=50,
            step=1,
            help=INDICATOR_HINTS.get(d_name, ""),
        )

result = compute_model(scores)
score = result["总分"]
level, advice = classify_level(score)

st.subheader("第三步：评估结果")
metric_cols = st.columns(4)
metric_cols[0].metric("综合得分", f"{score:.2f}")
metric_cols[1].metric("潜力等级", level)
metric_cols[2].metric("准则层 B1", f"{result['B1 设施改造本底条件']:.2f}")
metric_cols[3].metric("准则层 B2", f"{result['B2 复合可行性']:.2f}")

st.write(f"**决策建议：** {advice}")
if score >= 81:
    st.info("对应论文结论：高潜力对象，可优先推进复合开发。")
elif score >= 61:
    st.info("对应论文结论：中潜力对象，推荐规划复合方向。")
elif score >= 41:
    st.info("对应论文结论：中低潜力对象，可择机推进。")
elif score >= 21:
    st.info("对应论文结论：低潜力对象，建议优化方向或暂缓开发。")
else:
    st.warning("对应论文结论：无潜力对象，不建议开展复合开发尝试。")

st.subheader("分项结果")
left, right = st.columns(2)
with left:
    st.markdown("**准则层得分**")
    for b in B_WEIGHTS:
        st.write(f"{b}: {result[b]:.2f}")
    st.markdown("**因素层得分**")
    for c in C_WEIGHTS:
        st.write(f"{c}: {result[c]:.2f}")
with right:
    st.markdown("**模式解释**")
    st.write(MODE_GUIDANCE[mode])
    st.markdown("**指标权重依据**")
    st.write("本系统采用论文中 FAHP 得出的层级权重：B1=36.57%，B2=33.43%，B3=30.00%；17项因子权重已内置。")

report = build_report(project_name, mode, score, level, advice, result)
st.download_button("下载评估报告 TXT", data=report, file_name=f"{project_name}_评估报告.txt", mime="text/plain")

st.markdown("---")
st.subheader("软件说明")
st.write(
    "该原型严格按论文中的三层结构运行：类型识别阶段、模式初配阶段、潜力测度阶段、决策制定阶段。\n"
    "当前版本把论文中的FAHP权重、17项指标、五级分档和SOP流程都固化进软件。"
)
