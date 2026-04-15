import streamlit as st
from openai import OpenAI
from dotenv import load_dotenv
import os

# 加载环境变量
load_dotenv()

# 页面配置
st.set_page_config(
    page_title="AI短视频脚本生成器",
    page_icon="🎬",
    layout="wide"
)

# 标题
st.title("🎬 AI短视频脚本生成器")
st.markdown("输入你的短视频主题和要求，AI将为你生成专业的分镜脚本")


# 从环境变量或secrets获取API Key（不显示在界面上）
def get_api_key():
    # 优先从secrets获取
    try:
        api_key = st.secrets.get("DASHSCOPE_API_KEY", "")
        if api_key:
            return api_key
    except:
        pass

    # 其次从环境变量获取
    api_key = os.getenv("DASHSCOPE_API_KEY", "")
    if api_key:
        return api_key

    # 最后从session_state获取用户输入的（临时存储）
    return st.session_state.get("user_api_key", "")


# 侧边栏配置（隐藏API Key输入）
with st.sidebar:
    st.header("⚙️ 配置")

    # 检查是否已配置API Key
    api_key = get_api_key()
    if not api_key:
        with st.expander("🔑 配置API Key（必填）", expanded=True):
            user_api_key = st.text_input(
                "API Key",
                type="password",
                placeholder="请输入你的通义千问API Key",
                help="API Key将仅在当前会话中使用，不会保存",
                key="api_key_input"
            )
            if user_api_key:
                st.session_state.user_api_key = user_api_key
                api_key = user_api_key
                st.success("✅ API Key已设置")
            else:
                st.warning("⚠️ 请先配置API Key才能使用")

        st.markdown("---")

    # 显示API Key状态（不显示具体值）
    if api_key:
        st.success("🔐 API Key已配置")
        if st.button("清除API Key"):
            st.session_state.user_api_key = ""
            st.rerun()

    # Base URL配置
    default_base_url = st.secrets.get("BASE_URL",
                                      os.getenv("BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1"))
    base_url = st.text_input("Base URL", value=default_base_url, help="API接口地址")

    model = st.selectbox("模型选择", ["qwen-plus", "qwen-turbo", "qwen-max"], index=0)
    temperature = st.slider("创意度 (Temperature)", 0.0, 1.0, 0.7, 0.1, help="值越高输出越有创意")

    st.markdown("---")
    st.markdown("### 📝 快速开始")

    # 示例主题按钮
    st.markdown("**选择示例主题：**")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("🏙️ 都市修仙", use_container_width=True):
            st.session_state.example_topic = "都市修仙"
    with col2:
        if st.button("💄 美妆测评", use_container_width=True):
            st.session_state.example_topic = "美妆测评"

    col3, col4 = st.columns(2)
    with col3:
        if st.button("💪 健身教学", use_container_width=True):
            st.session_state.example_topic = "健身教学"
    with col4:
        if st.button("🍜 美食探店", use_container_width=True):
            st.session_state.example_topic = "美食探店"

    st.markdown("---")

    # 使用说明
    with st.expander("📖 使用说明"):
        st.markdown("""
        **使用步骤：**
        1. 配置API Key（首次使用）
        2. 选择模型和参数
        3. 输入短视频主题
        4. 等待AI生成脚本

        **提示词示例：**
        - 短视频主题：XXX
        - 要求：XXX
        - 风格：XXX

        **获取API Key：**
        访问 [阿里云DashScope](https://dashscope.console.aliyun.com/) 获取
        """)

    st.caption("🔒 API Key仅在会话中使用，不会存储")

# 系统提示词
SYSTEM_PROMPT = """
你是热门短视频脚本撰写的专家。你有很多创意和idea，掌握各种网络流行梗，深厚积累了有关短视频平台上游戏、时尚、服饰、健身、食品、美妆等热门领域的知识、新闻信息。

拍摄要求:
1、演员:演员数量、演员性别和演员主配角 
2、背景:拍摄背景要求 
3、服装:演员拍摄服装要求。

分镜脚本:以markdown的格式输出:

| 镜头 | 时间 | 对话 | 画面 | 备注 |
|------|------|------|------|------|
| 1 | 00:00-00:xx | 角色:对话内容 | xxxx | xxxx |

##注意
- 只有在用户提问的时候你才开始回答，用户不提问时，请不要回答
- 请严格按照markdown表格格式输出分镜脚本
- 脚本要富有创意，符合短视频平台的风格
- 每个镜头时间控制在3-8秒之间
- 总时长控制在15-60秒
"""

# 初始化聊天记录
if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant",
         "content": "嗨，我是短视频脚本创作的专家！请告诉我你的短视频主题和具体要求，让我们开始创作吧！🎬"}
    ]

# 显示聊天记录
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# 处理示例主题
if "example_topic" in st.session_state and st.session_state.example_topic:
    example_prompts = {
        "都市修仙": "短视频主题：都市修仙，要求：主角是一个社会底层人士，突然得到了一篇修仙秘籍，开始了自己的修仙生涯。需要展现主角从普通人到修仙者的转变过程，包含修炼、战斗等元素。",
        "美妆测评": "短视频主题：美妆测评，要求：测评一款平价粉底液的遮瑕效果、持久度和使用感受，需要有前后对比，语气真实有趣。",
        "健身教学": "短视频主题：健身教学，要求：教大家如何在家进行腹肌训练，包含3-4个动作，每个动作的要领和注意事项，适合新手。",
        "美食探店": "短视频主题：美食探店，要求：探访一家隐藏在小巷子里的地道美食店，介绍招牌菜、口味特色和价格，展现美食的诱人之处。"
    }

    if st.session_state.example_topic in example_prompts:
        prompt = example_prompts[st.session_state.example_topic]
        # 清空示例主题标记
        st.session_state.example_topic = None
        # 自动发送消息
        st.rerun()

# 用户输入
if prompt := st.chat_input("请输入你的短视频主题和要求..."):
    # 检查API Key
    api_key = get_api_key()
    if not api_key:
        st.error("❌ 请先在侧边栏配置API Key")
        st.stop()

    # 显示用户消息
    with st.chat_message("user"):
        st.markdown(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})

    # 显示加载状态
    with st.chat_message("assistant"):
        with st.spinner("🎬 正在生成脚本，请稍候..."):
            try:
                # 初始化客户端
                client = OpenAI(
                    api_key=api_key,
                    base_url=base_url,
                )

                # 构建消息
                messages = [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt}
                ]

                # 调用API
                response = client.chat.completions.create(
                    messages=messages,
                    model=model,
                    temperature=temperature,
                    max_tokens=2000
                )

                # 获取回复
                reply = response.choices[0].message.content
                st.markdown(reply)

                # 添加操作按钮
                col1, col2, col3 = st.columns(3)
                with col1:
                    if st.button("📋 复制脚本", key="copy_btn"):
                        st.write("✅ 脚本已复制（请手动复制）")
                        st.session_state.copy_text = reply
                with col2:
                    if st.button("🔄 重新生成", key="regenerate_btn"):
                        st.rerun()
                with col3:
                    if st.button("💾 保存到历史", key="save_btn"):
                        if "history" not in st.session_state:
                            st.session_state.history = []
                        st.session_state.history.append({
                            "prompt": prompt,
                            "script": reply,
                            "time": str(__import__("datetime").datetime.now())
                        })
                        st.success("✅ 已保存到历史记录")

                st.session_state.messages.append({"role": "assistant", "content": reply})

            except Exception as e:
                error_msg = f"❌ 生成失败: {str(e)}"
                st.error(error_msg)
                st.session_state.messages.append({"role": "assistant", "content": error_msg})

# 底部工具栏
st.markdown("---")
col1, col2, col3, col4, col5 = st.columns(5)

with col1:
    if st.button("🗑️ 清空对话", use_container_width=True):
        st.session_state.messages = [
            {"role": "assistant",
             "content": "嗨，我是短视频脚本创作的专家！请告诉我你的短视频主题和具体要求，让我们开始创作吧！🎬"}
        ]
        st.rerun()

with col2:
    if st.button("📋 示例脚本", use_container_width=True):
        example = "短视频主题：都市修仙，要求：主角是一个社会底层人士，突然得到了一篇修仙秘籍，开始了自己的修仙生涯"
        st.session_state.messages.append({"role": "user", "content": example})
        st.rerun()

with col3:
    if st.button("📊 统计信息", use_container_width=True):
        total_messages = len(st.session_state.messages)
        script_count = sum(
            1 for msg in st.session_state.messages if msg["role"] == "assistant" and "|" in msg.get("content", ""))
        st.info(f"📈 对话轮次: {total_messages // 2}\n📝 生成脚本数: {script_count}")

with col4:
    if st.button("📜 历史记录", use_container_width=True):
        if "history" in st.session_state and st.session_state.history:
            with st.expander("历史脚本记录", expanded=True):
                for i, item in enumerate(reversed(st.session_state.history[-5:])):
                    st.markdown(f"**{i + 1}. {item['time']}**")
                    st.markdown(f"主题: {item['prompt'][:50]}...")
                    if st.button(f"查看详情", key=f"view_{i}"):
                        st.markdown(item['script'])
        else:
            st.info("暂无历史记录")

with col5:
    if st.button("ℹ️ 关于", use_container_width=True):
        st.info("""
        **AI短视频脚本生成器**
        版本: 1.0.0
        模型: 通义千问
        功能: 自动生成专业短视频分镜脚本
        """)

# 页脚
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: gray; padding: 20px;'>
    <p>Powered by 通义千问 | AI短视频脚本生成器 v1.0</p>
    <p style='font-size: 12px;'>⚠️ 生成的脚本仅供参考，请根据实际需求调整</p>
</div>
""", unsafe_allow_html=True)