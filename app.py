import streamlit as st
import psycopg2 as ps
import os
import time
from groq import Groq
from dotenv import load_dotenv
import bcrypt

load_dotenv()

#conexao com o bd
conexao = ps.connect(
    host = os.getenv("DB_HOST"),
    database = os.getenv("DB_NAME"),
    user = os.getenv("DB_USER"),
    password = os.getenv("DB_PASS")
)
cursor = conexao.cursor()

cliente = Groq(api_key=os.getenv("GROQ_API_KEY"))



if "usuario" not in st.session_state:
    st.session_state.usuario = None

if "tela" not in st.session_state:
    st.session_state.tela = "login"
#tela de login
if st.session_state.usuario is None and st.session_state.tela == "login":
    st.title('Login')

    usuario = st.text_input("Usuário")
    senha = st.text_input("Senha", type="password")
    
    if st.button("Entrar"):
        cursor.execute(
            "SELECT id, senha FROM usuarios WHERE username=%s",
            (usuario, ) 
        )
        
        resultado_consulta = cursor.fetchone()
        
        if resultado_consulta:
            user_id = resultado_consulta[0]
            senha_hash = resultado_consulta[1]
            #verifica se a senha digitada bate com a hash do banco
            if bcrypt.checkpw(senha.encode(), senha_hash.encode()):
                st.session_state.usuario = user_id
                st.success("Login realizado")
                time.sleep(2)
                st.rerun()
            else:
                st.error("Senha incorreta")
        else:
            st.error("Login Inválido")

    if st.button("Criar conta"):
        st.session_state.tela = "cadastro"
        st.rerun()

#tela cadastro
elif st.session_state.tela == "cadastro":

    st.title("Cadastro")

    novo_usuario = st.text_input("Usuário")
    nova_senha = st.text_input("Senha", type="password")

    if st.button("Cadastrar"):
        if novo_usuario == "" or nova_senha == "":
            st.warning("Preencha todos os campos")
        else:

            senha_hash = bcrypt.hashpw(
                nova_senha.encode(),
                bcrypt.gensalt()
            ).decode()

            try:
                cursor.execute(
                    "INSERT INTO usuarios (username, senha) VALUES (%s, %s)", 
                    (novo_usuario, senha_hash)
                )
                conexao.commit()

                st.success("Conta criada!")
                time.sleep(2)
                st.session_state.tela = "login"
                st.rerun()

            except Exception as e:
                st.error(e)

    if st.button("Voltar"):
        st.session_state.tela = "login"
        st.rerun()


#tela chatbot            
else:
    st.title("Lúmen - ChatBot")
    with st.sidebar:
        st.write("Menu")
        if st.button("Logout"):
            st.session_state.usuario = None
            st.rerun()

    #carregar historico
    cursor.execute(
        "SELECT role, mensagem FROM mensagens WHERE usuario_id =%s ORDER BY data_envio",
        (st.session_state.usuario,)
    )
    historico = cursor.fetchall()

    for role, mensagem in historico:
        with st.chat_message(role):
            st.markdown(mensagem)
    #input
    prompt = st.chat_input("Digite a sua mensagem")
    if prompt:
        with st.chat_message("user"):
            st.markdown(prompt)
        
        cursor.execute(
            "INSERT INTO mensagens (usuario_id, role, mensagem) VALUES (%s,%s,%s)",
            (st.session_state.usuario, "user", prompt)
        )

        conexao.commit()

        #conexao com o Groq
        response = cliente.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=[
                {"role": "user", "content": prompt}
            ]
        )
        resposta = response.choices[0].message.content

        with st.chat_message("assistant"):
            st.markdown(resposta)

        cursor.execute(
            "INSERT INTO mensagens (usuario_id, role, mensagem) VALUES (%s,%s,%s)",
            (st.session_state.usuario, "assistant", resposta)
        )
        conexao.commit()