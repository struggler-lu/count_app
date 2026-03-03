import streamlit as st

# === 配置页面 ===
st.set_page_config(page_title="数采计数器 Pro", layout="wide")

# === 核心数据配置 ===
FACE_CONFIGS = {
    "2种面": {"正面": 0.70, "反面": 0.30},
    "3种面": {"正面": 0.50, "侧面": 0.25, "立面": 0.25},
    "4种面": {"正面": 0.40, "反面": 0.30, "侧面": 0.15, "立面": 0.15},
    "5种面": {"正面": 0.35, "反面": 0.20, "侧面": 0.15, "立面": 0.15, "倒面": 0.15}
}

# === 初始化 Session State ===
if 'counts' not in st.session_state:
    st.session_state.counts = {} 
if 'targets' not in st.session_state:
    st.session_state.targets = {}
if 'total_target' not in st.session_state:
    st.session_state.total_target = 0

# === 关键功能：累加并清零的回调函数 ===
def accumulate_and_reset(target_key, input_widget_key):
    """
    这是一个回调函数，会在点击按钮的瞬间执行。
    1. 获取输入框的值
    2. 加到总数里
    3. 将输入框的值重置为0
    """
    # 获取要增加的数量
    val_to_add = st.session_state[input_widget_key]
    
    if val_to_add > 0:
        # 累加到总数
        st.session_state.counts[target_key] += val_to_add
        # 【关键步骤】清零输入框
        st.session_state[input_widget_key] = 0

# === 侧边栏：设置区域 ===
with st.sidebar:
    st.header("📋 任务设置")
    
    # 使用 form 来包裹设置，防止每次修改数字都刷新页面，只有点生成才刷新
    with st.form("setup_form"):
        total_input = st.number_input("计划采集总数", min_value=1, value=1000, step=10)
        face_type = st.selectbox("选择面数类型", list(FACE_CONFIGS.keys()))
        submitted = st.form_submit_button("🚀 生成/重置任务", type="primary")

    if submitted:
        st.session_state.counts = {} 
        st.session_state.total_target = total_input
        
        # 计算逻辑
        ratios = FACE_CONFIGS[face_type]
        success_total = int(total_input * 0.8)
        failure_total = total_input - success_total
        
        temp_targets = {}
        # 成功组计算
        curr_sum = 0
        for i, (k, r) in enumerate(ratios.items()):
            val = int(success_total * r) if i < len(ratios)-1 else success_total - curr_sum
            curr_sum += val
            temp_targets[f"success_{k}"] = val
            st.session_state.counts[f"success_{k}"] = 0 
            
        # 失败组计算
        curr_sum = 0
        for i, (k, r) in enumerate(ratios.items()):
            val = int(failure_total * r) if i < len(ratios)-1 else failure_total - curr_sum
            curr_sum += val
            temp_targets[f"failure_{k}"] = val
            st.session_state.counts[f"failure_{k}"] = 0 
            
        st.session_state.targets = temp_targets
        st.rerun()

    # 清零按钮独立在 form 外
    if st.button("⚠️ 数据全部清零"):
        for k in st.session_state.counts:
            st.session_state.counts[k] = 0
        st.rerun()

# === 核心渲染函数 ===
def render_group(title, color, prefix, total_group_target):
    # 标题栏
    st.markdown(f"### :{color}[{title}]")
    
    group_keys = [k for k in st.session_state.targets.keys() if k.startswith(prefix)]
    current_group_sum = sum([st.session_state.counts.get(k, 0) for k in group_keys])
    
    # 顶部总进度条
    if total_group_target > 0:
        pct = min(current_group_sum / total_group_target, 1.0)
        st.progress(pct)
        st.caption(f"该组总进度: **{current_group_sum}** / {total_group_target}")
    
    st.markdown("---")

    # 循环渲染每一行
    for key in group_keys:
        face_name = key.split("_")[1]
        target_val = st.session_state.targets[key]
        current_val = st.session_state.counts[key]
        
        # 定义输入框的唯一 Key
        input_key = f"add_input_{key}"
        
        # 使用卡片式布局
        with st.container():
            c1, c2, c3 = st.columns([1.5, 2, 1])
            
            # Column 1: 显示信息
            with c1:
                st.markdown(f"**{face_name}**")
                if current_val >= target_val:
                    st.markdown(f"✅ :green[{current_val}] / {target_val}")
                else:
                    st.markdown(f"⏳ :red[{current_val}] / {target_val}")

            # Column 2: 输入框 (增量)
            with c2:
                st.number_input(
                    "本次增量", 
                    min_value=0, 
                    step=1, 
                    label_visibility="collapsed",
                    key=input_key # 绑定 Key，方便回调函数清零
                )
                
            # Column 3: 累加按钮
            with c3:
                # 使用 on_click 回调，传入当前的目标key和输入框的key
                st.button(
                    "➕ 累加", 
                    key=f"btn_{key}", 
                    type="secondary",
                    on_click=accumulate_and_reset, # 绑定回调函数
                    args=(key, input_key)          # 传递参数
                )
            
            # 折叠区域：用于修正错误
            with st.expander(f"🛠️ 修正总数"):
                def update_total(k=key, val_key=f"fix_{key}"):
                    st.session_state.counts[k] = st.session_state[val_key]

                st.number_input(
                    f"直接修改当前总数",
                    value=current_val,
                    key=f"fix_{key}",
                    on_change=update_total # 修改后按回车直接生效
                )
                    
        st.divider()

# === 主逻辑 ===
if not st.session_state.targets:
    st.info("👈 请在左侧侧边栏设置并生成任务")
else:
    # 选项卡切换
    tab1, tab2 = st.tabs(["🔵 成功数据 (80%)", "🔴 失败数据 (20%)"])
    
    total_s = int(st.session_state.total_target * 0.8)
    total_f = st.session_state.total_target - total_s

    with tab1:
        render_group("成功组数据", "blue", "success", total_s)
    
    with tab2:
        render_group("失败组数据", "red", "failure", total_f)