import streamlit as st
from openai import OpenAI

# -----------------------------------------------------------------------------
# 1. CONFIGURAÇÃO DA API DO DEEPSEEK
# -----------------------------------------------------------------------------
# AVISO: Em produção, use os.getenv("DEEPSEEK_API_KEY") para segurança.
API_KEY = "sk-3c9e9e64035a4f2bb590c7da3d7e41bf"
client = OpenAI(api_key=API_KEY, base_url="https://api.deepseek.com")

def traduzir_mensagem(texto, idioma_destino):
    """Usa o DeepSeek para traduzir a mensagem para o idioma materno do destinatário."""
    try:
        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=[
                {"role": "system", "content": f"Você é um tradutor automático. Traduza o texto a seguir de forma natural para o idioma: {idioma_destino}. Responda APENAS com a tradução, sem aspas ou explicações adicionais."},
                {"role": "user", "content": texto}
            ]
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"[Erro na tradução: {e}]"

# -----------------------------------------------------------------------------
# 2. BANCO DE DADOS SIMULADO (SESSÃO DO STREAMLIT)
# -----------------------------------------------------------------------------
if 'usuarios' not in st.session_state:
    # Formato: {"usuario": {"senha": "123", "foto": "😎", "idioma": "Português", "contatos": []}}
    st.session_state['usuarios'] = {}
if 'mensagens' not in st.session_state:
    # Formato: [{"de": "user1", "para": "user2", "original": "Hi", "traduzida": "Oi"}]
    st.session_state['mensagens'] = []
if 'usuario_logado' not in st.session_state:
    st.session_state['usuario_logado'] = None

# -----------------------------------------------------------------------------
# 3. INTERFACE DE REGISTRO E LOGIN
# -----------------------------------------------------------------------------
def tela_autenticacao():
    st.title("🌐 Chat Global Translator")
    aba1, aba2 = st.tabs(["Login", "Registrar"])

    with aba1:
        st.subheader("Entrar")
        login_user = st.text_input("Usuário", key="login_user")
        login_senha = st.text_input("Senha", type="password", key="login_senha")
        if st.button("Entrar"):
            if login_user in st.session_state['usuarios'] and st.session_state['usuarios'][login_user]['senha'] == login_senha:
                st.session_state['usuario_logado'] = login_user
                st.rerun()
            else:
                st.error("Usuário ou senha incorretos.")

    with aba2:
        st.subheader("Criar Perfil")
        reg_user = st.text_input("Novo Usuário", key="reg_user")
        reg_senha = st.text_input("Senha", type="password", key="reg_senha")
        reg_idioma = st.selectbox("Seu Idioma Materno", ["Português", "English", "Español", "Français", "Deutsch", "日本語", "中文"])
        reg_foto = st.selectbox("Escolha uma Foto de Perfil (Emoji)", ["😎", "🦊", "🐼", "🤖", "👽", "🦄", "🐶"])
        
        if st.button("Registrar"):
            if reg_user in st.session_state['usuarios']:
                st.warning("Este usuário já existe!")
            elif reg_user and reg_senha:
                st.session_state['usuarios'][reg_user] = {
                    "senha": reg_senha,
                    "foto": reg_foto,
                    "idioma": reg_idioma,
                    "contatos": []
                }
                st.success("Conta criada! Vá para a aba de Login para entrar.")
            else:
                st.warning("Preencha todos os campos.")

# -----------------------------------------------------------------------------
# 4. INTERFACE PRINCIPAL DO CHAT
# -----------------------------------------------------------------------------
def tela_chat():
    usuario_atual = st.session_state['usuario_logado']
    dados_usuario = st.session_state['usuarios'][usuario_atual]
    
    # Barra lateral: Perfil e Contatos
    with st.sidebar:
        st.title(f"{dados_usuario['foto']} {usuario_atual}")
        st.caption(f"Idioma: {dados_usuario['idioma']}")
        if st.button("Sair"):
            st.session_state['usuario_logado'] = None
            st.rerun()
            
        st.divider()
        st.subheader("Adicionar Contato")
        novo_contato = st.text_input("Nome do usuário")
        if st.button("Adicionar"):
            if novo_contato in st.session_state['usuarios'] and novo_contato != usuario_atual:
                if novo_contato not in dados_usuario['contatos']:
                    dados_usuario['contatos'].append(novo_contato)
                    st.success("Adicionado!")
                    st.rerun()
                else:
                    st.warning("Já está nos seus contatos.")
            else:
                st.error("Usuário não encontrado ou inválido.")

        st.divider()
        st.subheader("Seus Contatos")
        contato_selecionado = st.radio("Conversar com:", dados_usuario['contatos']) if dados_usuario['contatos'] else None

    # Área Principal de Mensagens
    if contato_selecionado:
        dados_contato = st.session_state['usuarios'][contato_selecionado]
        st.subheader(f"Conversando com {dados_contato['foto']} {contato_selecionado} (Traduzindo para {dados_contato['idioma']})")
        
        # Filtra o histórico de mensagens entre os dois usuários
        historico = [m for m in st.session_state['mensagens'] 
                     if (m['de'] == usuario_atual and m['para'] == contato_selecionado) or 
                        (m['de'] == contato_selecionado and m['para'] == usuario_atual)]
        
        # Exibe as mensagens
        for msg in historico:
            if msg['de'] == usuario_atual:
                st.chat_message("user", avatar=dados_usuario['foto']).write(f"**Você:** {msg['original']}")
            else:
                st.chat_message("assistant", avatar=dados_contato['foto']).write(f"**{msg['de']}:** {msg['traduzida']} *(Original: {msg['original']})*")
        
        # Input de nova mensagem
        nova_mensagem = st.chat_input("Digite sua mensagem...")
        if nova_mensagem:
            # Mostra a mensagem do usuário imediatamente
            st.chat_message("user", avatar=dados_usuario['foto']).write(f"**Você:** {nova_mensagem}")
            
            with st.spinner("DeepSeek está traduzindo..."):
                idioma_destino = dados_contato['idioma']
                texto_traduzido = traduzir_mensagem(nova_mensagem, idioma_destino)
                
                # Salva a mensagem no banco de dados simulado
                st.session_state['mensagens'].append({
                    "de": usuario_atual,
                    "para": contato_selecionado,
                    "original": nova_mensagem,
                    "traduzida": texto_traduzido
                })
            st.rerun()
    else:
        st.info("Adicione um contato na barra lateral para começar a conversar!")

# -----------------------------------------------------------------------------
# 5. CONTROLE DE FLUXO
# -----------------------------------------------------------------------------
if st.session_state['usuario_logado'] is None:
    tela_autenticacao()
else:
    tela_chat()