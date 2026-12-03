import os
import smtplib
from email.message import EmailMessage


def enviar_recuperacao(para: str, nome: str, link: str):
    host = os.getenv("SMTP_HOST")
    if not host:
        print(f"\n[RECUPERAÇÃO DE SENHA] SMTP não configurado. Link para {para}:\n{link}\n")
        return
    msg = EmailMessage()
    msg["Subject"] = "Passo - redefinir sua senha"
    msg["From"] = os.getenv("SMTP_FROM") or os.getenv("SMTP_USER", "")
    msg["To"] = para
    msg.set_content(
        f"Olá, {nome}!\n\nPara criar uma nova senha, acesse o link abaixo. Ele vale por "
        f"30 minutos e só pode ser usado uma vez:\n{link}\n\nSe você não pediu isso, ignore esta mensagem.")
    try:
        with smtplib.SMTP(host, int(os.getenv("SMTP_PORT", "587")), timeout=15) as s:
            s.starttls()
            s.login(os.getenv("SMTP_USER", ""), os.getenv("SMTP_PASSWORD", ""))
            s.send_message(msg)
    except Exception as e:  # não derruba a API se o e-mail falhar
        print("[ERRO AO ENVIAR E-MAIL]", e)
