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

# 侧边栏配置
with st.sidebar:
    st.header("⚙️ 配置")

    # 从环境变量或secrets获取API Key
    default_api_key = st.secrets.get("DASHSCOPE_API_KEY", os.getenv("DASHSCOPE_API_KEY", ""))
    api_key = st.text_input(
        "API Key",
        value=default_api_key if default_api_key else "",
        type="password",
        help="请输入你的API Key，将会安全存储"
    )

    # Base URL配置
    default_base_url = st.secrets.get("BASE_URL",
                                      os.getenv("BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1"))
    base_url = st.text_input("Base URL", value=default_base_url)

    model = st.selectbox("模型选择", ["qwen-plus", "qwen-turbo", "qwen-max"], index=0)
    temperature = st.slider("Temperature", 0.0, 1.0, 0.7, 0.1)

    st.markdown("---")
    st.markdown("### 📝 示例主题")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("都市修仙", use_container_width=True):
            st.session_state.example_topic = "都市修仙"
    with col2:
        if st.button("美妆测评", use_container_width=True):
            st.session_state.example_topic = "美妆测评"

    col3, col4 = st.columns(2)
    with col3:
        if st.button("健身教学", use_container_width=True):
            st.session_state.example_topic = "健身教学"
    with col4:
        if st.button("美食探店", use_container_width=True):
            st.session_state.example_topic = "美食探店"

    st.markdown("---")
    st.caption("🔒 API Key将安全存储在会话中")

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
    # 显示用户消息
    with st.chat_message("user"):
        st.markdown(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})

    # 显示加载状态
    with st.chat_message("assistant"):
        with st.spinner("正在生成脚本..."):
            try:
                # 检查API Key
                if not api_key:
                    st.error("❌ 请先在侧边栏配置API Key")
                    st.stop()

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

                # 添加导出按钮
                col1, col2 = st.columns(2)
                with col1:
                    if st.button("📋 复制脚本"):
                        st.write("脚本已复制到剪贴板")
                        st.session_state.copy_text = reply

                st.session_state.messages.append({"role": "assistant", "content": reply})

            except Exception as e:
                error_msg = f"❌ 生成失败: {str(e)}"
                st.error(error_msg)
                st.session_state.messages.append({"role": "assistant", "content": error_msg})

# 底部按钮
col1, col2, col3, col4 = st.columns(4)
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
        # 直接添加到消息中
        st.session_state.messages.append({"role": "user", "content": example})
        st.rerun()
with col3:
    if st.button("💾 保存脚本", use_container_width=True):
        st.info("可以手动复制脚本内容保存")
with col4:
    if st.button("📊 统计信息", use_container_width=True):
        total_messages = len(st.session_state.messages)
        st.info(f"对话轮次: {total_messages // 2}")

# 页脚
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: gray;'>
    Powered by 通义千问 | AI短视频脚本生成器
</div>
""", unsafe_allow_html=True)