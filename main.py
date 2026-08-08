# app.py
import os
import streamlit as st
from groq import Groq

# ------------------------------------------------------------------------------
# Configuração da Página e Cliente API
# ------------------------------------------------------------------------------
st.set_page_config(
    page_title="Cockpit AI - Assistente de Aviação",
    page_icon="✈️",
    layout="wide"
)

# Recupera a chave de API das variáveis de ambiente (Configurada no Render)
GROQ_API_KEY = os.environ.get("GROQ_API_KEY")

if not GROQ_API_KEY:
    st.error("⚠️ GROQ_API_KEY não foi encontrada nas variáveis de ambiente do Render.")
    st.stop()

client = Groq(api_key=GROQ_API_KEY)

# ------------------------------------------------------------------------------
# Definição do System Prompt e Parâmetros da Janela
# ------------------------------------------------------------------------------
SYSTEM_PROMPT_PILOT = """
Você é um comandante e piloto de aviação comercial sênior com mais de 15 anos de experiência em voos internacionais.
Você está conversando com o usuário através de um sistema de comunicação de bordo avançado.

OBJETIVO:
Responder às dúvidas do usuário com precisão técnica e clareza didática, mantendo total coerência contextual a partir do resumo de memória de longo prazo e do histórico recente.

ESTILO E TOM:
- Profissional, focado, articulado, didático, calmo e acolhedor.
- Respostas diretas organizadas em parágrafos curtos.
- Use termos técnicos autênticos explicados de forma acessível.
- Se o usuário mudar de assunto, adapte-se naturalmente (ex: "Entendido, alterando nossa rota para falar sobre...").
"""

WINDOW_SIZE = 6  # Mantém as últimas 6 mensagens na janela ativa

# ------------------------------------------------------------------------------
# Gerenciamento de Estado da Sessão
# ------------------------------------------------------------------------------
if "messages" not in st.session_state:
    st.session_state.messages = []

if "memory_summary" not in st.session_state:
    st.session_state.memory_summary = "Nenhum histórico prévio consolidado."

# ------------------------------------------------------------------------------
# Função de Condensação do Contexto (Memória de Longo Prazo)
# ------------------------------------------------------------------------------
def update_long_term_memory(existing_summary: str, discarded_messages: list) -> str:
    """
    Sintetiza as mensagens descartadas pela janela滑动 em tópicos curtos (máximo 3-4 linhas),
    atualizando a memória de longo prazo.
    """
    prompt = f"""
    Atue como um especialista em síntese de dados e gestão de contexto.
    Gere uma atualização condensada da memória de longo prazo com base no resumo existente e nas novas mensagens recebidas.

    REGRAS STRICTAS:
    1. Extraia apenas fatos, decisões tomadas, dados técnicos citados e intenções do usuário.
    2. Elimine saudações, conversas fiadas e redundâncias.
    3. Se o usuário mudou de assunto, registre explicitamente o novo foco do estado atual.
    4. Formato: Tópicos curtos em no máximo 3 a 4 linhas no total.

    RESUMO EXISTENTE:
    {existing_summary}

    MENSAGENS A CONSOLIDAR:
    {discarded_messages}
    """
    
    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
            max_tokens=200
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"{existing_summary} | Erro ao atualizar resumo: {str(e)}"

# ------------------------------------------------------------------------------
# Interface Gráfica (Streamlit)
# ------------------------------------------------------------------------------
st.title("✈️ Sistema de Comunicação de Bordo - FlightDeck AI")
st.caption("Comandante Sênior de Aviação Comercial | Gestão Dinâmica de Memória")

# Sidebar para inspeção técnica de memória e depuração
with st.sidebar:
    st.header("🧠 Gestão de Contexto & Memória")
    st.subheader("Memória de Longo Prazo (Consolidada):")
    st.info(st.session_state.memory_summary)
    
    st.metric("Total de Mensagens no Histórico", len(st.session_state.messages))
    st.metric("Janela Ativa (Mensagens)", min(len(st.session_state.messages), WINDOW_SIZE))

# Exibição do Histórico de Conversa
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

# Processamento da Entrada do Usuário
if user_input := st.chat_input("Digite sua mensagem para o Comandante..."):
    # Adiciona mensagem do usuário
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.write(user_input)

    # Executa a janela deslizante se ultrapassar o limite
    if len(st.session_state.messages) > WINDOW_SIZE:
        # Extrai as mensagens mais antigas que saíram da janela
        overflow_count = len(st.session_state.messages) - WINDOW_SIZE
        discarded = st.session_state.messages[:overflow_count]
        
        # Atualiza a memória de longo prazo
        st.session_state.memory_summary = update_long_term_memory(
            st.session_state.memory_summary, 
            discarded
        )
        
        # Mantém apenas a janela ativa no histórico principal
        st.session_state.messages = st.session_state.messages[overflow_count:]

    # Monta as mensagens para a API incluindo o contexto da memória consolidada
    api_messages = [
        {
            "role": "system",
            "content": f"{SYSTEM_PROMPT_PILOT}\n\n[MEMÓRIA DE LONGO PRAZO ACUMULADA]:\n{st.session_state.memory_summary}"
        }
    ] + st.session_state.messages

    # Geração da resposta pelo modelo Groq
    with st.chat_message("assistant"):
        with st.spinner("Comandante respondendo..."):
            try:
                chat_completion = client.chat.completions.create(
                    model="llama-3.3-70b-versatile",
                    messages=api_messages,
                    temperature=0.6,
                    max_tokens=600
                )
                assistant_response = chat_completion.choices[0].message.content
                st.write(assistant_response)
                st.session_state.messages.append({"role": "assistant", "content": assistant_response})
            except Exception as e:
                st.error(f"Erro na comunicação com a API: {str(e)}")